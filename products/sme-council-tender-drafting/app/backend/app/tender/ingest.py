"""Upload handling around the sandboxed parser: magic-byte sniffing, running the worker, refusal codes (DESIGN 4.1)."""
from __future__ import annotations

import json
import logging
import os
import re
import array
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass

log = logging.getLogger("app.tender.ingest")
WORKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parse_worker.py")
WALL_TIMEOUT_SECONDS = 45
MAX_WORKER_OUTPUT = 40 * 1024 * 1024
IMAGE_ONLY_CHARS = 30
OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"  # old .doc, and the container of password-protected DOCX

CHARS_PER_PAGE = 4000  # DOCX and text count as ceil(chars / this) pages for the cap and quota; same value as parse_worker

# fixed refusal code -> (HTTP status, message shown to the user)
REFUSALS: dict[str, tuple[int, str]] = {
    "unsupported_type": (415, "That file type isn't supported. Upload a PDF or a Word (.docx) file."),
    "unsupported_tender_type": (415, "Tender files must be PDF or Word (.docx). Plain text is accepted for the evidence library only."),
    "encrypted": (422, "That file is password-protected. Remove the password and upload it again."),
    "macro_file": (422, "Word files with macros (.docm) aren't accepted. Save it as a plain .docx and upload it again."),
    "zip_bomb": (422, "That file is unusually large once unpacked, so it was refused."),
    "xml_entities": (422, "That file contains XML entity or DTD definitions, so it was refused."),
    "too_many_pages": (422, "That file has too many pages (the limit is 60 per file)."),
    "page_too_dense": (422, "A page in that file has far more text than a normal page, so it was refused. Check it is a normal document."),
    "file_too_dense": (422, "That file has far more text than a normal document of its length, so it was refused."),
    "no_text": (422, "That file has no readable text. Upload a file with some text in it."),
    "not_a_pdf": (422, "That file isn't a valid PDF. Check you chose the right file, or save it as a PDF and upload it again."),
    "image_only": (422, "Scanned pages are not supported in this demo. Upload a file with selectable text."),
    "busy": (503, "Another file is being read right now. Please try again in a minute."),
    "tenant_busy": (503, "One of your files is still being read. Please try again in a minute."),
    "parse_unavailable": (503, "We can't read files right now. Please try again in a few minutes."),
    "parse_failed": (422, "We couldn't read that file. Check it opens normally and try again."),
}


RETRY_AFTER = {"busy": 5, "tenant_busy": 30, "parse_unavailable": 60}  # seconds: busy 5 matches security._busy; tenant_busy 30 matches the tenant AI-slot 503; parse_unavailable 60 (parser could not run)


class Refused(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code
        self.status, self.message = REFUSALS[code]
        self.retry_after = RETRY_AFTER.get(code)  # seconds, for the 503s only


@dataclass
class Parsed:
    kind: str  # pdf | docx | txt
    mime: str
    page_mode: str
    pages: list[dict]  # {"text": str, "headings": [str]}
    quota_pages: int = 0  # pages for the cap and the daily quota; see parse_worker (DOCX and text count by characters)


MIME = {"pdf": "application/pdf", "txt": "text/plain",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}


def sniff(data: bytes, *, allow_text: bool) -> str:
    """The kind by magic bytes, never by extension. Raises Refused for anything else."""
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data.startswith(b"PK\x03\x04"):
        return "docx"  # the worker confirms word/document.xml and refuses macros
    if data.startswith(OLE_MAGIC):
        raise Refused("encrypted")  # password-protected DOCX is an OLE file; a legacy .doc is refused the same way
    if allow_text:
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            raise Refused("unsupported_type")
        if not text.strip():
            raise Refused("no_text")  # B-12: whitespace only is a text file with nothing in it, not a wrong type
        if "\x00" in text:
            raise Refused("unsupported_type")
        return "txt"
    if data[:8192].count(b"\x00") == 0:
        try:
            data[:8192].decode("utf-8")
            raise Refused("unsupported_tender_type")
        except UnicodeDecodeError:
            pass
    raise Refused("unsupported_type")


_slots = threading.BoundedSemaphore(1)  # process-wide: parse workers running at once (each may use 512 MiB)
SLOT_WAIT_SECONDS = 5.0  # queue briefly for the global slot instead of refusing at once
_tenant_lock = threading.Lock()
_tenants_parsing: set = set()  # at most one parse per tenant at a time


def configure(parse_workers: int) -> None:
    global _slots
    _slots = threading.BoundedSemaphore(max(1, parse_workers))


def worker_ids() -> tuple[int, int] | None:
    """The uid and gid the parse worker must run as (PARSE_WORKER_UID, optional PARSE_WORKER_GID), or None for no check.
    In the deployed container the parse broker (parse_broker.py, started by launch.sh as that uid with no capabilities)
    starts the worker and this is the EXPECTED uid: a worker that reports another uid has its parse refused. Without
    PARSE_BROKER_SOCKET (direct mode: local runs and tests) the app itself switches uid in Popen, which needs root or
    CAP_SETUID and CAP_SETGID; if the switch is refused the parse fails closed (`parse_failed`) rather than running as the app user."""
    raw = os.environ.get("PARSE_WORKER_UID", "").strip()
    if not raw:
        return None
    try:
        uid = int(raw)
        gid = int(os.environ.get("PARSE_WORKER_GID", "").strip() or uid)
    except ValueError:
        log.error("PARSE_WORKER_UID / PARSE_WORKER_GID must be integers; parses will fail")
        return (-1, -1)
    # Fail closed on a value that would undo the isolation: root owns the image files, and the app's own uid or gid
    # would give the worker the app's /proc (T-388 gate L2). The deploy sets 10002 only; an override must not weaken it.
    if uid <= 0 or gid <= 0 or uid == os.getuid() or gid == os.getgid():
        log.error("PARSE_WORKER_UID / PARSE_WORKER_GID must be above 0 and differ from the app's own uid and gid; parses will fail")
        return (-1, -1)
    return uid, gid


_proc_logged = False


def _log_worker_process(info, ids) -> bool:
    """Log once what the worker really ran as (parse_worker_uid, capabilities before and after the drop). False when a uid
    was configured and the worker ran as another one: that parse is refused."""
    global _proc_logged
    if not isinstance(info, dict):
        return ids is None
    uid, before, after = info.get("uid"), info.get("cap_eff"), info.get("cap_eff_after")
    if not _proc_logged:
        _proc_logged = True
        log.info("parse_worker_uid=%s cap_eff_before=%s cap_eff_after=%s configured_uid=%s", uid, before, after,
                 ids[0] if ids else "none")
    if ids is not None and uid != ids[0]:
        log.error("parse worker ran as uid %s, not the configured %s; the parse is refused", uid, ids[0])
        return False
    return True


def _open_input(data: bytes):
    """An anonymous, private, rewound file holding the upload. tempfile.TemporaryFile is O_TMPFILE on Linux (never has a
    name in /tmp) and is unlinked at creation elsewhere; it is 0600 either way. The worker gets a read-only descriptor to it."""
    fh = tempfile.TemporaryFile(prefix="tender-parse-")
    try:
        fh.write(data)
        fh.flush()
        try:  # a fresh read-only description of the same inode (the worker cannot write to it); needs /proc, else the rw one
            ro = open(f"/proc/self/fd/{fh.fileno()}", "rb")
            fh.close()
            return ro
        except OSError:
            fh.seek(0)
            return fh
    except BaseException:
        fh.close()
        raise


def run_worker(kind: str, data: bytes, max_pages: int, max_page_chars: int = 20_000, max_file_chars: int = 1_500_000) -> dict:
    """Parse in a child process that reads the bytes from an inherited descriptor (stdin). The file has no path another
    tenant's request or the worker could open, and the worker is never chowned anything. Never raises for a bad document."""
    try:
        with _open_input(data) as fh:
            ids = worker_ids()
            broker = os.environ.get("PARSE_BROKER_SOCKET", "").strip()
            try:
                if broker:  # never falls back to running the worker in this process's uid
                    out = _run_via_broker(broker, kind, fh, max_pages, max_page_chars, max_file_chars)
                else:
                    out = _run(["-I", WORKER, kind, str(max_pages), str(max_page_chars), str(max_file_chars)], "/", ids, fh)
            except (subprocess.TimeoutExpired, TimeoutError):
                log.warning("parse worker timed out")
                return {"ok": False, "code": "parse_failed"}
            except (OSError, ValueError):  # ValueError: an invalid uid or gid in the configuration (see worker_ids)
                log.exception("parse worker could not start (the parse broker is unreachable, or a uid or gid that is not "
                              "valid, or CAP_SETUID and CAP_SETGID are missing); the parse fails closed. See SECURITY.md")
                return {"ok": False, "code": "parse_unavailable"}  # our side is broken, not the file: not charged to the tenant
    except OSError:
        log.exception("could not create the private input file for the parse worker")
        return {"ok": False, "code": "parse_unavailable"}
    if out is None:
        return {"ok": False, "code": "parse_failed"}
    try:
        result = json.loads(out)
    except ValueError:
        return {"ok": False, "code": "parse_failed"}
    if not isinstance(result, dict):
        return {"ok": False, "code": "parse_failed"}
    if os.environ.get("PARSE_BROKER_SOCKET") and result == {"ok": False, "code": "busy"}:
        return result  # the broker's own worker cap: a retryable 503, not a bad document
    if not _log_worker_process(result.pop("_proc", None), ids):
        return {"ok": False, "code": "parse_failed"}
    return result


def _recv_exact(sock: socket.socket, n: int, deadline: float) -> bytes:
    buf = b""
    while len(buf) < n:
        left = deadline - time.monotonic()
        if left <= 0:
            raise TimeoutError("parse broker reply timed out")
        sock.settimeout(left)
        chunk = sock.recv(min(1024 * 1024, n - len(buf)))
        if not chunk:
            raise OSError("parse broker closed the connection")
        buf += chunk
    return buf


def _run_via_broker(path: str, kind: str, fh, max_pages: int, max_page_chars: int, max_file_chars: int) -> bytes | None:
    """Ask the parse broker to parse the upload: a small JSON header plus the read-only descriptor (SCM_RIGHTS), never a
    path. Returns the worker's stdout; raises OSError or TimeoutError when the broker is down, slow or closes early."""
    deadline = time.monotonic() + WALL_TIMEOUT_SECONDS + 15
    header = json.dumps({"kind": kind, "max_pages": max_pages, "max_page_chars": max_page_chars,
                         "max_file_chars": max_file_chars}).encode()
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(10)
        sock.connect(path)
        # Who is listening? Only the broker's own uid may receive the upload (PARSE_BROKER_UID, set by launch.sh); a worker
        # (another uid) that replaced the socket is refused before any descriptor is sent. Never skipped.
        try:
            want = int(os.environ.get("PARSE_BROKER_UID", ""))
        except ValueError:
            raise OSError("PARSE_BROKER_UID is not set; refusing to use the parse broker socket")
        _pid, peer_uid, _gid = struct.unpack("3i", sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i")))
        if peer_uid != want:
            raise OSError(f"the parse broker socket is served by uid {peer_uid}, not {want}")
        sock.sendmsg([struct.pack(">I", len(header)) + header],
                     [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", [fh.fileno()]))])
        (n,) = struct.unpack(">I", _recv_exact(sock, 4, deadline))
        if n > MAX_WORKER_OUTPUT:
            log.warning("parse broker reply over the limit")
            return None
        return _recv_exact(sock, n, deadline)


def _run(args: list[str], cwd: str, ids: tuple[int, int] | None = None, stdin=subprocess.DEVNULL) -> bytes | None:
    """Run the worker, reading stdout in chunks and killing it once the output passes MAX_WORKER_OUTPUT.
    Returns stdout on a clean exit, None on a failure or oversize output. Raises TimeoutExpired at the wall clock."""
    extra = {"user": ids[0], "group": ids[1], "extra_groups": []} if ids is not None else {}
    proc = subprocess.Popen([sys.executable, *args], env={}, cwd=cwd, stdin=stdin,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, **extra)
    expired = threading.Event()

    def on_timeout() -> None:
        expired.set()
        proc.kill()

    timer = threading.Timer(WALL_TIMEOUT_SECONDS, on_timeout)
    timer.start()
    chunks: list[bytes] = []
    size = 0
    try:
        while True:
            chunk = proc.stdout.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > MAX_WORKER_OUTPUT:
                proc.kill()
                log.warning("parse worker output over the limit, killed")
                return None
            chunks.append(chunk)
        proc.wait()
    finally:
        timer.cancel()
        if proc.poll() is None:
            proc.kill()
        proc.wait()
        proc.stdout.close()
    if expired.is_set():
        raise subprocess.TimeoutExpired(args, WALL_TIMEOUT_SECONDS)
    if proc.returncode != 0:
        log.warning("parse worker failed", extra={"returncode": proc.returncode})
        return None
    return b"".join(chunks)


def parse_upload(data: bytes, *, allow_text: bool, max_pages: int, tenant_id=None, filename: str | None = None,
                 max_page_chars: int = 20_000, max_file_chars: int = 1_500_000) -> Parsed:
    kind = sniff(data, allow_text=allow_text)
    if kind != "pdf" and (filename or "").lower().endswith(".pdf"):
        raise Refused("not_a_pdf")  # B-12: named .pdf but the bytes are not a PDF
    with _tenant_lock:  # one parse per tenant: a refused file still costs the uploader, not the other tenants
        if tenant_id is not None and tenant_id in _tenants_parsing:
            raise Refused("tenant_busy")
        if tenant_id is not None:
            _tenants_parsing.add(tenant_id)
    try:
        if not _slots.acquire(timeout=SLOT_WAIT_SECONDS):
            raise Refused("busy")
        try:
            result = run_worker(kind, data, max_pages, max_page_chars, max_file_chars)
        finally:
            _slots.release()
    finally:
        if tenant_id is not None:
            with _tenant_lock:
                _tenants_parsing.discard(tenant_id)
    if not result.get("ok"):
        code = result.get("code")
        raise Refused(code if code in REFUSALS else "parse_failed")
    pages = result["pages"]
    total = sum(len(p["text"].strip()) for p in pages)
    if not pages or total < IMAGE_ONLY_CHARS:
        raise Refused("image_only" if kind == "pdf" else "no_text")
    return Parsed(kind=kind, mime=MIME[kind], page_mode=result["page_mode"], pages=pages,
                  quota_pages=_quota(kind, pages, result.get("quota_pages")))


def _quota(kind: str, pages: list[dict], reported) -> int:
    if kind == "pdf":
        return len(pages)
    by_chars = max(1, -(-sum(len(p["text"]) for p in pages) // CHARS_PER_PAGE))
    if isinstance(reported, int) and not isinstance(reported, bool):
        return max(reported, by_chars)  # never below the character count of the text actually returned
    return by_chars


def is_image_only_page(kind: str, text: str) -> bool:
    return kind == "pdf" and len(text.strip()) < IMAGE_ONLY_CHARS


_SAFE = re.compile(r"[\x00-\x1f\x7f/\\\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")  # controls and bidi marks


def clean_filename(name: str | None) -> str:
    base = _SAFE.sub("", (name or "").replace("\\", "/").split("/")[-1]).strip().lstrip(".")
    return (base or "document")[:255]
