"""T-361: ONE structural reader for markdown pipe tables, shared by the plan / FY-column / thousands checks.

It reads structure, never words. The same result comes from a table written one row per line AND from the same table flattened by whitespace
(one line, rows split by blank lines, \\f, U+2028 ...), which is what the upload path (chunk_pages) and keep_lines' rare-separator fallback produce.

Grammar:   caption?  HEADER  SEP  BODY*  trailer?
  SEP     `|` (`:`? `--`+ `:`?) `|` ... with or without the final pipe: its dash-group count N is the table's width.
  HEADER  the N cells just before SEP (N + 1 pipes).
  BODY    rows of exactly N cells: the cell stream after SEP is cut every N cells, so an empty cell is a cell, never a row boundary.
          Between two rows only whitespace may sit (the trailing pipe of one row and the leading pipe of the next).
  caption the text before the header's first pipe: the last non-empty line of it, else its last 200 characters.
  trailer text after the last whole row.

LINE FORM (header, separator and rows each on their own line, rows led by a pipe) is read per line, as GFM does: a short row is padded, extra trailing
EMPTY cells are dropped, `\\|` is an escaped pipe, a row needs no final pipe. FLAT form has no row boundaries, so the cell stream is cut every N cells.
A run that has a separator row but cannot be read (header narrower than SEP, or in a flat run wider, a row with a non-empty extra cell, a flat run whose cell count is
not a multiple of N, a cell broken over lines, pipes left over after the last whole row) is returned in `Read.unreadable`: never silently dropped. A pipe-led block of 2+ lines with no separator
row is read line by line as before (header = first line). Pure, linear time (one pass over the pipes, every gap looked at a constant number of
times), input capped at CAP characters.
"""
from __future__ import annotations

import re
from functools import lru_cache
from bisect import bisect_left
from dataclasses import dataclass, field

CAP = 12000
CAPTION_CHARS = 200
MAX_TABLES = 40

_G = r"[ \t]*(?::-+:?|-+:|-{2,})[ \t]*"
_SEP = re.compile(r"\|" + _G + r"(?:\|" + _G + r")*\|?")   # the final pipe is optional
_UPIPE = re.compile(r"(?<!\\)\|")                            # a pipe that is not an escaped `\|`
_BREAK = re.compile(r"[\n\r\v\f\x1c\x1d\x1e\x85  ]")
_SEP_LINE = re.compile(r"[\s|:\-]+")

Table = tuple[list[str], list[list[str]], str]


@dataclass
class Read:
    tables: list[Table] = field(default_factory=list)
    unreadable: list[str] = field(default_factory=list)   # text of each pipe run that could not be read
    prose: list[str] = field(default_factory=list)        # non-empty lines outside every pipe run (captions and trailers included)


_SENT = re.compile(r"(?<=[a-z)%])[.!?][\"')\]]*\s+(?=[A-Z])")   # not "Exhibit 1. Visits": a numbering dot is not a sentence end


def _norm(g: str) -> str:
    return " ".join(g.replace("\\|", "|").split())


def _caption(gap: str) -> str:
    if _BREAK.search(gap):
        for ln in reversed(re.split(r"[\n\r\v\f\x1c\x1d\x1e\x85  ]", gap)):
            if ln.strip():
                return " ".join(ln.split())[-CAPTION_CHARS:]
        return ""
    w = " ".join(gap.split())[-CAPTION_CHARS:]
    last = None
    for m in _SENT.finditer(w):   # the caption starts after the last sentence break inside the window (structural: punctuation + capital)
        last = m
    return w[last.end():] if last and last.end() < len(w) else w


def _cells_of_line(line: str) -> list[str]:
    s = line.strip()
    parts = _UPIPE.split(s)
    if s.startswith("|"):
        parts = parts[1:]
    if s.endswith("|") and not s.endswith("\\|") and parts:
        parts = parts[:-1]
    return [_norm(c) for c in parts]


def _trimmed_len(line: str) -> int:
    c = _cells_of_line(line)
    while c and c[-1] == "":
        c.pop()
    return len(c)


def _wide_gap(g: str) -> bool:
    """A short cell-like text (at most 3 words, no sentence end) just left of a header's first pipe: a header cell the separator does not have."""
    w = g.split()
    return 0 < len(w) <= 3 and not _BREAK.search(g.strip()) and not re.search(r"[.!?:;]$", w[-1])


@lru_cache(maxsize=128)
def read(text: str) -> Read:
    """Cached by text: callers must not mutate the result."""
    t = text[:CAP]
    out = Read()
    found: list[tuple[int, str, object]] = []   # (position, "t" | "u", payload): restored to text order at the end
    pipes = [m.start() for m in _UPIPE.finditer(t)]
    npipe = len(pipes)

    def rawgap(i: int) -> str:   # text between pipe i and pipe i+1 (after the last pipe: to the end)
        return t[pipes[i] + 1:pipes[i + 1] if i + 1 < npipe else len(t)]

    gap = rawgap
    covered: list[tuple[int, int]] = []
    lines, off, pos = [], [], 0
    for ln in t.split("\n"):
        lines.append(ln)
        off.append(pos)
        pos += len(ln) + 1

    def lead(i: int) -> int:
        return off[i] + (len(lines[i]) - len(lines[i].lstrip()))

    # pass A, LINE FORM: a pipe-led header line directly above a separator line, then pipe-led rows. Read per line (GFM), never by cell count.
    a_ranges: list[tuple[int, int]] = []
    i = 1
    while i < len(lines) and len(found) < MAX_TABLES:
        sl = lines[i].strip()
        hl = lines[i - 1].strip()
        if not (sl.startswith("|") and hl.startswith("|") and _SEP.fullmatch(sl)):
            i += 1
            continue
        n = sl.count("|") - (1 if sl.endswith("|") else 0)
        j = i + 1
        while j < len(lines) and lines[j].strip().startswith("|") and not (j + 1 < len(lines) and _SEP.fullmatch(lines[j + 1].strip()) and lines[j + 1].strip().startswith("|")):
            j += 1
        hdr = _cells_of_line(hl)
        while len(hdr) > n and hdr[-1] == "":
            hdr.pop()
        w = len(hdr)          # a header wider than the separator keeps its own width: every column has its label
        bad = w < n
        if w > n and not all(_trimmed_len(lines[r]) > n for r in range(i + 1, j)):
            bad = True    # T-367 F2: a wider header unless EVERY body row (trailing empty cells trimmed) is wider than the separator: the alignment is ambiguous
        rows = []
        for r in range(i + 1, j):
            cells = _cells_of_line(lines[r])
            if len(cells) > w:
                if any(cells[w:]):
                    bad = True        # a longer row with a non-empty extra cell: which column is it?
                cells = cells[:w]
            rows.append(cells + [""] * (w - len(cells)))
        a, b = lead(i - 1), off[j - 1] + len(lines[j - 1])
        if bad:
            found.append((a, "u", t[a:b]))
        elif rows:
            k = i - 2
            while k >= 0 and not lines[k].strip():
                k -= 1
            cap = " ".join(lines[k].split())[-CAPTION_CHARS:] if k >= 0 and not lines[k].strip().startswith("|") else ""
            found.append((a, "t", (hdr, rows, cap)))
        a_ranges.append((a, b))
        covered.append((a, b))
        i = j + 1

    # candidate separator rows, in order
    cands = []
    for m in _SEP.finditer(t):
        g = m.group(0)
        ep = g.endswith("|")
        cands.append((bisect_left(pipes, m.start()), g.count("|") - (1 if ep else 0), m.start(), ep))
    prev_end = 0          # character offset after the last pipe owned by the previous table
    prev_end_idx = -1     # index of that pipe
    ai = 0
    ci = 0
    while ci < len(cands) and len(found) < MAX_TABLES:
        si, n, spos, ep = cands[ci]
        ci += 1
        while ai < len(a_ranges) and a_ranges[ai][1] <= spos:   # line-form tables already read before this separator
            prev_end = max(prev_end, a_ranges[ai][1])
            prev_end_idx = max(prev_end_idx, bisect_left(pipes, a_ranges[ai][1]) - 1)
            ai += 1
        if ai < len(a_ranges) and a_ranges[ai][0] <= spos:
            continue
        if si <= prev_end_idx or si >= npipe:
            continue   # a dashes row inside the previous table's body
        # does the separator carry a closing pipe? In a flat run the pipe after its last dash group may be the next row's leading pipe
        sep_tr = ep and (si + n + 1 >= npipe or not gap(si + n).strip())
        sep_last = si + n if sep_tr else si + n - 1
        # the next separator that starts after this one's own rows bounds this table's chain
        limit = npipe
        for sj, nj, _, _e in cands[ci:]:
            hj = sj - (nj + 1)
            if sj > sep_last and hj > sep_last:
                limit = max(hj, sep_last + 1)
                break
        htr = si - (n + 1) >= 0 and not gap(si - 1).strip()   # header with a closing pipe
        hi = si - (n + 1) if htr else si - n
        hdr_end = si - 1 if htr else si
        header_ok = hi >= 0 and hi > prev_end_idx
        if header_ok:
            header_ok = not any(_BREAK.search(gap(k)) for k in range(hi, hdr_end - 1))
            if header_ok and not htr:
                header_ok = not _BREAK.search(gap(hdr_end - 1).rstrip())
        if header_ok and hi - 1 > prev_end_idx and not _BREAK.search(gap(hi - 1)):
            # a cell sits left of the header's first pipe: line form (the header's own line ends before the separator), or a flat run where a short
            # cell-like text sits there. The header is wider than the separator; guessing an alignment would shift columns, so the run is unreadable.
            if (htr and _BREAK.search(gap(si - 1))) or _wide_gap(gap(hi - 1)):
                header_ok = False
        start_idx = hi if header_ok else si
        bad = not header_ok
        rows: list[list[str]] = []
        if htr:
            # chain: pipes reachable from the separator's last pipe through cell-like gaps (whitespace anywhere, or text without a line break)
            j = sep_last
            while j + 1 < limit:
                g = gap(j)
                if not g.strip() or not _BREAK.search(g):
                    j += 1
                else:
                    break
            chain_end = j
            run_end = pipes[chain_end] + 1
            k = sep_last
            while k + 1 <= chain_end:
                if (k > sep_last or sep_tr) and gap(k).strip():
                    break                       # text between two pipes where a row boundary must be: the table ended
                if k + 1 + n > chain_end:
                    bad = True                  # not enough pipes left for a whole row
                    break
                cells = []
                for c in range(n):
                    g = gap(k + 1 + c)
                    if _BREAK.search(g):
                        bad = True
                        break
                    cells.append(_norm(g))
                if bad:
                    break
                rows.append(cells)
                k += 1 + n
            if k != chain_end:
                bad = True                      # pipes left over after the last whole row
        else:
            # rows without a closing pipe: n pipes and n cells per row; the last cell of the run is cut at its first line break
            e = sep_last
            while e + 1 < limit:
                e += 1
                if _BREAK.search(gap(e).rstrip()):
                    break
            chain_end = e
            lastg = gap(e)
            m = _BREAK.search(lastg.rstrip())
            lastcell = lastg[:m.start()] if m else lastg.rstrip()
            run_end = pipes[e] + 1 + len(lastcell)
            if e > sep_last:
                if (e - sep_last) % n:
                    bad = True
                else:
                    for k in range(sep_last, e, n):
                        rows.append([_norm(lastcell if k + c + 1 == e else gap(k + c + 1)) for c in range(n)])
        run_start = pipes[start_idx]
        if not bad and not rows:
            if chain_end == sep_last:
                prev_end, prev_end_idx = run_end, chain_end   # header and separator only: nothing to read, nothing lost
                covered.append((run_start, run_end))
                continue
            bad = True
        covered.append((run_start, run_end))
        if bad:
            found.append((run_start, "u", t[run_start:run_end]))
        else:
            found.append((run_start, "t", ([_norm(gap(x)) for x in range(hi, hdr_end)], rows, _caption(t[prev_end:pipes[hi]]))))
        prev_end, prev_end_idx = run_end, chain_end
    # pipe-led blocks without a separator row (line form only): header = first line, as before T-361
    cov_i = 0

    def is_covered(o: int) -> bool:
        nonlocal cov_i
        while cov_i < len(covered) and covered[cov_i][1] <= o:
            cov_i += 1
        return cov_i < len(covered) and covered[cov_i][0] <= o
    covered.sort()
    i, extra = 0, []
    while i < len(lines):
        s = lines[i].strip()
        if s.startswith("|") and not is_covered(lead(i)):
            j, blk = i, []
            while j < len(lines) and lines[j].strip().startswith("|") and not is_covered(lead(j)):
                if not (_SEP_LINE.fullmatch(lines[j].strip()) and "-" in lines[j]):
                    blk.append(_cells_of_line(lines[j]))
                j += 1
            k = i - 1
            while k >= 0 and not lines[k].strip():
                k -= 1
            cap = lines[k] if k >= 0 and not lines[k].strip().startswith("|") else ""
            if len(blk) >= 2 and len(found) < MAX_TABLES:
                found.append((off[i], "t", (blk[0], blk[1:], cap)))
            extra.append((off[i], off[j - 1] + len(lines[j - 1])))
            i = j
        else:
            i += 1
    for _p, kind, payload in sorted(found, key=lambda f: f[0]):
        (out.tables if kind == "t" else out.unreadable).append(payload)   # type: ignore[arg-type]
    # prose: the text outside every pipe run, by line
    spans = sorted(covered + extra)
    pieces, cur = [], 0
    for a, b in spans:
        if a > cur:
            pieces.append(t[cur:a])
        cur = max(cur, b)
    pieces.append(t[cur:])
    out.prose = [ln for ln in "\n".join(pieces).split("\n") if ln.strip() and not ln.strip().startswith("|")][:300]
    return out
