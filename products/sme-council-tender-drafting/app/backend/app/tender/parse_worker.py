"""Sandboxed document parser (DESIGN 4.1). Run as a standalone script by absolute path:

    python -I /app/app/tender/parse_worker.py <pdf|docx|txt> <max-pages> [<max-page-chars> <max-file-chars>]

with an empty environment and the document on stdin: an already-unlinked, seekable file the parent wrote and rewound,
so the worker is never given a path to any upload. It imports only the standard library, pypdf and python-docx, never `app` (`-I` drops the
working directory from sys.path). It sets its own resource limits before importing the parsers, prints one JSON
object on stdout and exits 0 for both success and a clean refusal:

    {"ok": true, "page_mode": "...", "pages": [{"text": "...", "headings": [...]}]}
    {"ok": false, "code": "<fixed refusal code>"}

Any crash, timeout or limit hit is turned into `parse_failed` by the caller."""
from __future__ import annotations

import json
import re
import os
import sys
import unicodedata

MAX_AS_BYTES = 512 * 1024 * 1024
MAX_CPU_SECONDS = 15  # page and file character caps (T-251) keep honest parses far under this
MAX_PAGE_CHARS = 20_000  # defaults; the caller passes the configured values as argv[3] and argv[4]
MAX_FILE_CHARS = 1_500_000
ZIP_MAX_ENTRIES = 2000
ZIP_MAX_UNCOMPRESSED = 50 * 1024 * 1024
ZIP_MAX_RATIO = 100
BLOCK_WORDS = 400  # a "page" of a DOCX without page breaks, or of a text file, is a block of paragraphs
IMAGE_ONLY_CHARS = 30
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f﻿]")


class Refuse(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def clean(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return unicodedata.normalize("NFC", _CONTROL.sub("", text))


def make_undumpable() -> None:
    """prctl(PR_SET_DUMPABLE, 0): a same-uid process (another parse worker) can no longer read this process's memory through
    /proc/<pid>/mem or open /proc/<pid>/fd/0, so it cannot reach another tenant's upload. Linux only: where there is no
    prctl (macOS, Windows, dev machines) it does nothing. On Linux a refusal raises, and the parse fails closed."""
    if not sys.platform.startswith("linux"):
        return
    import ctypes
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(4, 0, 0, 0, 0) != 0:  # PR_SET_DUMPABLE = 4
        raise OSError(ctypes.get_errno(), "prctl(PR_SET_DUMPABLE, 0) refused")


def drop_privileges() -> None:
    """Give up every Linux capability and forbid gaining any (T-388, T-389 L2, T-403, T-406). Defence in depth. The deployed
    worker is started by the parse broker (parse_broker.py), which clears its ambient capability set at start, so the kernel
    already hands the worker zero capabilities at execve and this drop changes nothing there except setting no_new_privs. It
    still matters where that might not hold: direct mode (no broker), where the app may pass CAP_SETUID and CAP_SETGID on exec,
    or a broker started without the ambient clear. A worker that kept them could become the app's uid again, so: clear the
    ambient set, zero the effective, permitted and inheritable sets (capset), set no_new_privs. A refusal raises and the parse
    fails closed. Linux only; elsewhere it does nothing."""
    if not sys.platform.startswith("linux"):
        return
    import ctypes
    libc = ctypes.CDLL(None, use_errno=True)

    class Header(ctypes.Structure):
        _fields_ = [("version", ctypes.c_uint32), ("pid", ctypes.c_int)]

    class Data(ctypes.Structure):
        _fields_ = [("effective", ctypes.c_uint32), ("permitted", ctypes.c_uint32), ("inheritable", ctypes.c_uint32)]

    if libc.prctl(47, 4, 0, 0, 0) != 0 and ctypes.get_errno() != 22:  # PR_CAP_AMBIENT, CLEAR_ALL (EINVAL: kernel without ambient caps)
        raise OSError(ctypes.get_errno(), "prctl(PR_CAP_AMBIENT_CLEAR_ALL) refused")
    header = Header(0x20080522, 0)  # _LINUX_CAPABILITY_VERSION_3
    data = (Data * 2)()  # all zero
    if libc.capset(ctypes.byref(header), data) != 0:
        raise OSError(ctypes.get_errno(), "capset refused")
    if libc.prctl(38, 1, 0, 0, 0) != 0:  # PR_SET_NO_NEW_PRIVS
        raise OSError(ctypes.get_errno(), "prctl(PR_SET_NO_NEW_PRIVS) refused")


def process_info() -> dict:
    """uid and effective capability mask of this process, for the parent's one-time log line (no secrets, no document data)."""
    info = {"uid": os.getuid(), "cap_eff": "unknown", "cap_prm": "unknown", "cap_amb": "unknown"}
    keys = {"CapEff:": "cap_eff", "CapPrm:": "cap_prm", "CapAmb:": "cap_amb"}
    try:
        for line in open("/proc/self/status"):
            if line.split(":")[0] + ":" in keys:
                info[keys[line.split(":")[0] + ":"]] = line.split()[1]
    except OSError:
        pass
    return info


def set_limits() -> None:
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (MAX_AS_BYTES, MAX_AS_BYTES))
    resource.setrlimit(resource.RLIMIT_CPU, (MAX_CPU_SECONDS, MAX_CPU_SECONDS))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))  # backup for file core patterns; the kernel ignores RLIMIT_CORE for a piped core_pattern, where PR_SET_DUMPABLE 0 (make_undumpable, before stdin is read) is the real guard (T-430)
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))  # the parser writes nothing
    resource.setrlimit(resource.RLIMIT_NPROC, (0, 0))  # and starts nothing (best effort: counted per user)
    resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))


CHARS_PER_PAGE = 4000  # a DOCX or text "page" for the page cap and daily quota (a real page is about this); keep in step with ingest
MAX_PIECES_FACTOR = 5  # a DOCX/text file may not have more than max_pages * this stored pieces (bounds rows from many page breaks)
SPLIT_CHARS = 10_000  # a DOCX or text paragraph longer than this is split (single newlines first, then at spaces)


def split_long(text: str) -> list[str]:
    if len(text) <= SPLIT_CHARS:
        return [text]
    out: list[str] = []
    for line in text.split("\n"):
        while len(line) > SPLIT_CHARS:
            cut = line.rfind(" ", 0, SPLIT_CHARS)
            cut = cut if cut > 0 else SPLIT_CHARS
            out.append(line[:cut].strip())
            line = line[cut:].strip()
        if line.strip():
            out.append(line)
    return out or [text[:SPLIT_CHARS]]


def split_table(text: str) -> list[str]:
    """A pipe table over SPLIT_CHARS as several tables of whole rows, each repeating the header and separator (a row is never cut here
    unless it alone is over the limit)."""
    if len(text) <= SPLIT_CHARS:
        return [text]
    rows = text.split("\n")
    sep = 2 if len(rows) > 1 and re.fullmatch(r"[\s|:\-]+", rows[1]) else 0
    head, body = rows[:sep], rows[sep:]
    hl = sum(len(r) + 1 for r in head)
    out, cur, n = [], [], hl
    for r in body:
        if cur and n + len(r) + 1 > SPLIT_CHARS:
            out.append("\n".join(head + cur)); cur, n = [], hl
        cur.append(r); n += len(r) + 1
    if cur:
        out.append("\n".join(head + cur))
    return [piece for t in out for piece in split_long(t)]


def blocks(paragraphs: list[tuple[str, bool]]) -> list[dict]:
    """Group (text, is_heading) paragraphs into blocks of about BLOCK_WORDS words."""
    paragraphs = [(piece, h) for t, h in paragraphs for piece in (split_table(t) if t.startswith("|") else split_long(t))]
    pages, cur, words, heads = [], [], 0, []
    for text, is_head in paragraphs:
        n = len(text.split())
        if cur and words + n > BLOCK_WORDS:
            pages.append({"text": "\n\n".join(cur), "headings": heads})
            cur, words, heads = [], 0, []
        cur.append(text)
        words += n
        if is_head:
            heads.append(text)
    if cur:
        pages.append({"text": "\n\n".join(cur), "headings": heads})
    return pages


def parse_txt(stream) -> tuple[str, list[dict]]:
    raw = stream.read()
    if b"\x00" in raw:
        raise Refuse("unsupported_type")
    try:
        text = raw.decode("utf-8")  # strict
    except UnicodeDecodeError:
        raise Refuse("unsupported_type")
    paragraphs = [(p.strip(), False) for p in re.split(r"\n\s*\n", clean(text)) if p.strip()]
    return "text_block", blocks(paragraphs)


class CharBudget:
    """Refuses one page over `page` characters and a file over `file` characters, as soon as the page is seen."""

    def __init__(self, page: int, file: int):
        self.page, self.file, self.total = page, file, 0

    def add(self, text: str, check_page: bool = True) -> None:
        if check_page and len(text) > self.page:
            raise Refuse("page_too_dense")
        self.total += len(text)
        if self.total > self.file:
            raise Refuse("file_too_dense")


def parse_pdf(stream, max_pages: int, budget: CharBudget | None = None) -> tuple[str, list[dict]]:
    from pypdf import PdfReader
    reader = PdfReader(stream, strict=False)
    if reader.is_encrypted:
        raise Refuse("encrypted")
    if len(reader.pages) > max_pages:
        raise Refuse("too_many_pages")
    out = []
    for page in reader.pages:
        text = clean(page.extract_text() or "").strip()
        if budget is not None:
            budget.add(text)  # before the next page is extracted: a dense page ends the parse at once
        out.append({"text": text, "headings": []})
    return "pdf_page", out


def check_zip(source) -> None:  # a path or a seekable binary file object
    import zipfile
    try:
        zf = zipfile.ZipFile(source)
    except zipfile.BadZipFile:
        raise Refuse("unsupported_type")
    with zf:
        infos = zf.infolist()
        if len(infos) > ZIP_MAX_ENTRIES:
            raise Refuse("zip_bomb")
        total = 0
        for info in infos:
            total += info.file_size
            ratio_bomb = info.file_size > 1024 and info.file_size > ZIP_MAX_RATIO * max(info.compress_size, 1)
            if total > ZIP_MAX_UNCOMPRESSED or ratio_bomb:
                raise Refuse("zip_bomb")
        names = {i.filename for i in infos}
        if len(names) != len(infos):  # duplicate entry names: a reader may take a different copy than the scanner
            raise Refuse("unsupported_type")
        if any(n.lower().endswith("vbaproject.bin") for n in names):
            raise Refuse("macro_file")
        if "word/document.xml" not in names:
            raise Refuse("unsupported_type")
        for info in infos:  # every entry, any name or encoding: no DTDs, entities or macro content types (XXE, billion laughs)
            body = zf.read(info)  # by ZipInfo, so every copy of a name is the one scanned
            if info.filename == "[Content_Types].xml" and _has(body, "macroenabled", "vbaproject"):
                raise Refuse("macro_file")
            if _has(body, "<!doctype", "<!entity"):
                raise Refuse("xml_entities")


def _has(body: bytes, *needles: str) -> bool:
    """Case-insensitive search that also sees UTF-16 (BOM or not) and UTF-32 encodings of the text."""
    low = body.lower()
    for encoding in ("utf-8", "utf-16-le", "utf-16-be", "utf-32-le", "utf-32-be"):
        for needle in needles:
            if needle.encode(encoding) in low or needle.encode(encoding) in body:
                return True
    for encoding in ("utf-16", "utf-32"):  # decode by BOM, then compare
        try:
            text = body.decode(encoding).lower()
        except (UnicodeDecodeError, ValueError):
            continue
        if any(n in text for n in needles):
            return True
    return False


def _cell_text(text: str) -> str:
    """One cell as one line of a pipe table: newlines and tabs become spaces, a literal `|` becomes `/` (the readers split on every `|`)."""
    return " ".join(clean(text).replace("|", "/").split())


def table_markdown(table) -> str:
    """A DOCX table as GFM pipe rows, one table per string (rows joined by single newlines so it stays one block):
    `| h1 | h2 |`, a `| --- | --- |` separator after the first row when there are 2+ rows, then body rows. Every row keeps the full grid
    width, so columns stay aligned: empty cells stay empty; a horizontally merged cell (python-docx repeats one cell object across its
    span, compared by `_tc` identity) is written once and followed by empty cells for the rest of its span; rows that start late or end early
    (`gridBefore` / `gridAfter`) are padded. A first row that is one non-empty cell spanning the whole table is a caption line above the
    table, not a header. A row with no text is skipped. A one-row table has no separator."""
    rows: list[list[str]] = []
    for row in table.rows:
        cells, prev = [], None
        for c in row.cells:
            if prev is not None and c._tc is prev:
                cells.append("")  # the rest of a merged span
                continue
            prev = c._tc
            cells.append(_cell_text(c.text))
        try:
            before, after = int(row.grid_cols_before or 0), int(row.grid_cols_after or 0)
        except Exception:
            before = after = 0
        cells = [""] * before + cells + [""] * after
        if any(cells):
            rows.append(cells)
    if not rows:
        return ""
    width = max(len(r) for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows]
    caption = ""
    if width > 1 and len(rows) > 1 and rows[0][0] and not any(rows[0][1:]):
        caption, rows = rows[0][0], rows[1:]
    lines = ["| " + " | ".join(r) + " |" for r in rows]
    if len(rows) >= 2:
        lines.insert(1, "| " + " | ".join(["---"] * width) + " |")
    return "\n".join(([caption] if caption else []) + lines)


def _flag_tables(pages: list[dict]) -> list[dict]:
    """Mark a page holding a DOCX pipe table so chunk_pages keeps the table whole (never a heading, split only between rows). Text and markdown
    uploads carry no flag and chunk exactly as before (the sealed evidence map pins that)."""
    for page in pages:
        if any(ln.startswith("|") for ln in page["text"].split("\n")):
            page["tables"] = True
    return pages


def parse_docx(stream) -> tuple[str, list[dict]]:
    check_zip(stream)
    stream.seek(0)
    import docx  # python-docx's parser is built with resolve_entities=False
    from docx.oxml.ns import qn
    document = docx.Document(stream)
    pages: list[list[tuple[str, bool]]] = [[]]
    saw_break = False
    heading_style: dict = {}

    def para_text(p) -> str:
        return clean(p.text).strip()

    for child in document.element.body.iterchildren():
        if child.tag == qn("w:p"):
            from docx.text.paragraph import Paragraph
            p = Paragraph(child, document)
            if child.xpath("./w:pPr/w:pageBreakBefore"):
                saw_break = True
                pages.append([])
            text = para_text(p)
            sid = (child.xpath("./w:pPr/w:pStyle/@w:val") or [None])[0]  # the style lookup is slow: once per style id
            if sid not in heading_style:
                heading_style[sid] = (p.style is not None and (p.style.name or "").lower().startswith(("heading", "title")))
            is_head = heading_style[sid]
            if text:
                pages[-1].append((text, is_head))
            if child.xpath(".//w:br[@w:type='page']"):
                saw_break = True
                pages.append([])
        elif child.tag == qn("w:tbl"):
            from docx.table import Table
            md = table_markdown(Table(child, document))
            if md:
                pages[-1].append((md, False))
    if saw_break:
        out = []
        for page in pages:
            if not page:
                continue
            joined = "\n\n".join(t for t, _ in page)
            n = len(joined)  # measured as the app measures it: the joined text, "\n\n" included
            if n > SPLIT_CHARS:  # a stretch between page breaks that is not one printed page
                parts = blocks(page)
                n = sum(len(part["text"]) for part in parts)  # the stored pieces, exactly as the app counts them
                parts[0]["q"] = -(-n // CHARS_PER_PAGE)  # quota pages for the whole stretch, carried on its first block
                out.extend(parts)
            else:
                out.append({"text": joined, "headings": [t for t, h in page if h],
                            "q": max(1, -(-n // CHARS_PER_PAGE))})
        return "docx_break", _flag_tables(out)
    return "docx_block", _flag_tables(blocks(pages[0]))


def main(argv: list[str], stream=None) -> int:
    """argv: script, kind, max_pages, max_page_chars, max_file_chars. The document is read from `stream` (default: the
    inherited stdin, a seekable file the parent opened and unlinked); the worker is never given a path to it."""
    started_as = None
    kind, max_pages = argv[1], int(argv[2])
    budget = CharBudget(int(argv[3]) if len(argv) > 3 else MAX_PAGE_CHARS, int(argv[4]) if len(argv) > 4 else MAX_FILE_CHARS)
    stream_is_stdin = stream is None
    if stream is None:
        stream = sys.stdin.buffer
    set_limits()
    try:
        make_undumpable()  # before the upload is read; a failure is parse_failed below
        if stream_is_stdin:  # the real worker process only; tests call main() in their own process with a stream
            started_as = process_info()
            drop_privileges()
            started_as["cap_eff_after"] = process_info()["cap_eff"]
        if kind == "pdf":
            mode, pages = parse_pdf(stream, max_pages, budget)
        elif kind == "docx":
            mode, pages = parse_docx(stream)
        elif kind == "txt":
            mode, pages = parse_txt(stream)
        else:
            raise Refuse("unsupported_type")
        if kind == "pdf":
            if len(pages) > max_pages:
                raise Refuse("too_many_pages")
        else:  # a Word or text page is counted by characters, so a long tender without page breaks is not over-counted
            chars = sum(len(p["text"]) for p in pages)
            if mode == "docx_break":  # explicit page breaks are real pages; an over-long stretch counts by characters
                quota = sum(p.get("q", 0) for p in pages)
            else:
                quota = -(-chars // CHARS_PER_PAGE)
            quota = max(1, quota)
            if quota > max_pages or len(pages) > max_pages * MAX_PIECES_FACTOR:
                raise Refuse("too_many_pages")
        if kind != "pdf":  # PDF pages were counted as they were read; only a PDF page is a physical page
            for page in pages:
                budget.add(page["text"], check_page=False)  # DOCX and text pieces were split above; the file cap applies
        if kind != "pdf":
            for page in pages:
                page.pop("q", None)
        result = {"ok": True, "page_mode": mode, "pages": pages, "quota_pages": len(pages) if kind == "pdf" else quota}
    except Refuse as refusal:
        result = {"ok": False, "code": refusal.code}
    except BaseException as exc:  # includes MemoryError at the RLIMIT_AS ceiling; no document text in the message
        result = {"ok": False, "code": "parse_failed", "detail": type(exc).__name__}
    if started_as is not None:
        result["_proc"] = started_as  # the parent logs it once and removes it (ingest.run_worker)
    sys.stdout.write(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
