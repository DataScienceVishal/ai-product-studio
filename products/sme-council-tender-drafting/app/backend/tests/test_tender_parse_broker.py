"""T-403 (security gate L1): the parse broker protocol, the app-side client and the no-capabilities launcher chain."""
import array
import errno
import json
import os
import pwd
import shutil
import signal
import socket
import struct
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from app.tender import ingest, parse_broker as pb

from . import tender_files as tf

TEXT = b"Some plain policy text that is long enough to count as text for the tender."
BACKEND = Path(__file__).resolve().parent.parent
APP_DIR = BACKEND.parent
FAILED = {"ok": False, "code": "parse_failed"}
UNAVAILABLE = {"ok": False, "code": "parse_unavailable"}  # our side (broker down, bad reply, wrong uid): not the file


def _upload(data: bytes):
    return ingest._open_input(data)


def frame(header) -> bytes:
    raw = header if isinstance(header, bytes) else json.dumps(header).encode()
    return struct.pack(">I", len(raw)) + raw


GOOD = {"kind": "txt", "max_pages": 60, "max_page_chars": 20000, "max_file_chars": 1500000}


def ask(path, payload: bytes, nfds=1, data=TEXT, timeout=20):
    """Send one request; return the reply payload, or None if the broker closed without replying."""
    files = [_upload(data) for _ in range(nfds)]
    try:
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(timeout)
            s.connect(path)
            anc = [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", [f.fileno() for f in files]))] if files else []
            try:
                s.sendmsg([payload], anc)
            except (BrokenPipeError, ConnectionResetError):
                return None  # the broker closed first (e.g. a rejected peer): the same as closing without a reply
            head = b""
            while len(head) < 4:
                try:
                    c = s.recv(4 - len(head))
                except ConnectionResetError:
                    return None
                if not c:
                    return None
                head += c
            n = struct.unpack(">I", head)[0]
            body = b""
            while len(body) < n:
                c = s.recv(n - len(body))
                if not c:
                    break
                body += c
            return body
    finally:
        for f in files:
            f.close()


def start(tmp_path, **kw):
    kw.setdefault("allowed_uid", os.getuid())
    b = pb.Broker(str(tmp_path / "p.sock"), **kw)
    threading.Thread(target=b.serve_forever, daemon=True).start()
    return b


@pytest.fixture(autouse=True)
def _broker_uid(monkeypatch):
    monkeypatch.setenv("PARSE_BROKER_UID", str(os.getuid()))  # in process, the "broker" is this uid


@pytest.fixture
def broker(tmp_path):
    b = start(tmp_path)
    yield b
    b.close()


def script(tmp_path, body: str) -> str:
    p = tmp_path / "w.py"
    p.write_text(body)
    return str(p)


# ---------- protocol, in process ----------

def test_a_good_request_gets_the_worker_result(broker):
    out = json.loads(ask(broker.path, frame(GOOD)))
    assert out["ok"] is True and out["pages"][0]["text"].startswith("Some plain policy")


@pytest.mark.parametrize("payload", [
    b"\x00\x00\x00\x05{nope}",                                  # bad JSON
    frame([1, 2]),                                              # not an object
    frame({**GOOD, "kind": "exe"}),                             # bad kind
    frame({**GOOD, "kind": ["txt"]}),
    frame({**GOOD, "max_pages": 0}),
    frame({**GOOD, "max_pages": 10**9}),
    frame({**GOOD, "max_pages": True}),
    frame({**GOOD, "max_page_chars": "20"}),
    frame({**GOOD, "max_file_chars": -1}),
    frame({**GOOD, "extra": 1}),                                # unknown key
    frame({k: v for k, v in GOOD.items() if k != "kind"}),      # missing key
    struct.pack(">I", pb.MAX_HEADER + 1) + b"x" * (pb.MAX_HEADER + 1),  # oversized header
    struct.pack(">I", 0),                                       # empty header
    struct.pack(">I", 50) + b"{}",                              # length lies (and the peer then stays silent)
    b"\xff",                                                    # shorter than the length prefix
])
def test_bad_requests_are_refused_with_parse_failed(broker, payload, monkeypatch):
    monkeypatch.setattr(pb, "RECV_TIMEOUT", 0.5)
    assert json.loads(ask(broker.path, payload)) == FAILED
    assert json.loads(ask(broker.path, frame(GOOD)))["ok"] is True  # and the broker is still serving


def test_no_descriptor_or_extra_descriptors_is_refused(broker):
    assert json.loads(ask(broker.path, frame(GOOD), nfds=0)) == FAILED
    assert json.loads(ask(broker.path, frame(GOOD), nfds=2)) == FAILED
    assert json.loads(ask(broker.path, frame(GOOD), nfds=5)) == FAILED


def test_a_peer_with_the_wrong_uid_is_not_served(tmp_path):
    b = start(tmp_path, allowed_uid=os.getuid() + 1)
    try:
        assert ask(b.path, frame(GOOD)) is None  # closed, no reply, no worker
    finally:
        b.close()


def test_a_silent_peer_does_not_hang_the_broker(broker, monkeypatch):
    monkeypatch.setattr(pb, "RECV_TIMEOUT", 0.3)
    hung = socket.socket(socket.AF_UNIX)
    hung.connect(broker.path)  # connects and says nothing
    try:
        assert json.loads(ask(broker.path, frame(GOOD)))["ok"] is True
        time.sleep(0.6)  # its handler thread gives up on its own
        hung.settimeout(2)
        assert hung.recv(100) is not None  # a failure frame or EOF, never a hang
    finally:
        hung.close()


@pytest.fixture
def fresh_log_budget(monkeypatch):
    monkeypatch.setattr(pb, "_quiet_state", {"start": 0.0, "count": 0})


def test_a_silent_peer_is_logged_once_with_a_fixed_line(broker, monkeypatch, capsys, fresh_log_budget):
    monkeypatch.setattr(pb, "RECV_TIMEOUT", 0.3)
    hung = socket.socket(socket.AF_UNIX)
    hung.connect(broker.path)
    try:
        time.sleep(0.8)
    finally:
        hung.close()
    err = capsys.readouterr().err
    assert err.count("parse_broker: dropped a silent peer after 0.3s") == 1, err
    assert err.count("parse_broker:") == 1


def test_connect_then_close_logs_nothing(broker, capsys, fresh_log_budget):
    for _ in range(3):
        s = socket.socket(socket.AF_UNIX)
        s.connect(broker.path)
        s.close()
    time.sleep(0.3)
    assert capsys.readouterr().err == ""


def test_other_oserrors_log_the_errno_name_only(broker, monkeypatch, capsys, fresh_log_budget):
    class Boom(socket.socket):
        pass

    class FakeConn:
        def getsockopt(self, *a):
            return struct.pack("3i", 1, os.getuid(), 1)

        def recv(self, *a):
            raise OSError(errno.ECONNRESET, "secret peer text")

    broker.handle(FakeConn())
    err = capsys.readouterr().err
    assert err == "parse_broker: dropped a peer on ECONNRESET\n", err


def test_the_peer_behaviour_log_is_rate_limited(monkeypatch, capsys, fresh_log_budget):
    for _ in range(50):
        pb.log_limited("x")
    assert capsys.readouterr().err.count("parse_broker: x") == 5
    monkeypatch.setattr(pb, "_quiet_state", {"start": time.monotonic() - 61, "count": 99})  # the window rolled over
    pb.log_limited("y")
    assert capsys.readouterr().err.count("parse_broker: y") == 1


def test_connection_flood_is_capped(tmp_path):
    b = start(tmp_path, max_connections=2)
    socks = []
    try:
        for _ in range(2):
            s = socket.socket(socket.AF_UNIX)
            s.connect(b.path)
            socks.append(s)
        time.sleep(0.2)
        extra = socket.socket(socket.AF_UNIX)
        extra.settimeout(3)
        extra.connect(b.path)
        socks.append(extra)
        assert extra.recv(10) == b""  # closed at once while two peers hold the slots
    finally:
        for s in socks:
            s.close()
        b.close()


def test_worker_wall_timeout_is_enforced_by_the_broker(tmp_path):
    w = script(tmp_path, "import time\ntime.sleep(30)\n")
    b = start(tmp_path, worker=w, wall_timeout=0.5)
    try:
        t = time.monotonic()
        assert json.loads(ask(b.path, frame(GOOD))) == FAILED
        assert time.monotonic() - t < 10
    finally:
        b.close()


def test_worker_output_cap_is_enforced_by_the_broker(tmp_path):
    w = script(tmp_path, "import sys\nsys.stdout.write('x' * 5_000_000)\n")
    b = start(tmp_path, worker=w, max_output=1_000_000)
    try:
        assert json.loads(ask(b.path, frame(GOOD))) == FAILED
    finally:
        b.close()


def test_worker_crash_and_nonzero_exit_fail_closed(tmp_path):
    b = start(tmp_path, worker=script(tmp_path, "raise SystemExit(3)\n"))
    try:
        assert json.loads(ask(b.path, frame(GOOD))) == FAILED
    finally:
        b.close()


def test_worker_runs_with_an_empty_environment_and_stdin_is_the_upload(tmp_path):
    w = script(tmp_path, "import os, sys, json\nprint(json.dumps({'env': dict(os.environ), 'stdin': sys.stdin.read()}))\n")
    b = start(tmp_path, worker=w)
    try:
        os.environ["SECRET_FOR_TEST"] = "s3"
        out = json.loads(ask(b.path, frame(GOOD), data=b"hello"))
        assert out["stdin"] == "hello" and "SECRET_FOR_TEST" not in out["env"]
    finally:
        os.environ.pop("SECRET_FOR_TEST", None)
        b.close()


def test_concurrent_workers_are_capped_and_extras_refused(tmp_path):
    w = script(tmp_path, "import time\ntime.sleep(1.5)\nprint('{\"ok\": true}')\n")
    b = start(tmp_path, worker=w, max_workers=1)
    try:
        res = []
        t = threading.Thread(target=lambda: res.append(json.loads(ask(b.path, frame(GOOD)))))
        t.start()
        time.sleep(0.5)
        assert json.loads(ask(b.path, frame(GOOD))) == {"ok": False, "code": "busy"}  # refused while the one slot is busy
        t.join()
        assert res == [{"ok": True}]
        assert json.loads(ask(b.path, frame(GOOD))) == {"ok": True}  # and the slot comes back
    finally:
        b.close()


# ---------- the app-side client ----------

def test_broker_down_is_parse_unavailable_and_never_runs_the_worker_in_process(monkeypatch, tmp_path):
    monkeypatch.setenv("PARSE_BROKER_SOCKET", str(tmp_path / "nothing.sock"))
    monkeypatch.delenv("PARSE_WORKER_UID", raising=False)
    monkeypatch.setattr(ingest.subprocess, "Popen", lambda *a, **k: pytest.fail("fell back to a direct worker"))
    assert ingest.run_worker("txt", TEXT, 60) == {"ok": False, "code": "parse_unavailable"}


def _fake_server(tmp_path, reply: bytes, hold=0.0):
    path = str(tmp_path / "fake.sock")
    srv = socket.socket(socket.AF_UNIX)
    srv.bind(path)
    srv.listen(1)

    def run():
        c, _ = srv.accept()
        c.recv(4096)
        time.sleep(hold)
        try:
            c.sendall(reply)
        except OSError:
            pass
        c.close()
        srv.close()
    threading.Thread(target=run, daemon=True).start()
    return path


@pytest.mark.parametrize("reply", [
    b"",                                          # closes without a reply
    struct.pack(">I", 5) + b"ab",                 # truncated
    struct.pack(">I", 7) + b"not json",           # not JSON
    struct.pack(">I", 2) + b"[]",                 # JSON but not an object
    struct.pack(">I", ingest.MAX_WORKER_OUTPUT + 1),  # over the output cap
])
def test_bad_broker_replies_are_parse_failed(monkeypatch, tmp_path, reply):
    monkeypatch.setenv("PARSE_BROKER_SOCKET", _fake_server(tmp_path, reply))
    monkeypatch.delenv("PARSE_WORKER_UID", raising=False)
    closed_early = len(reply) < 4 or reply == struct.pack(">I", 5) + b"ab"  # an OSError on our side, not a bad document
    assert ingest.run_worker("txt", TEXT, 60) == (UNAVAILABLE if closed_early else FAILED)


def test_a_broker_that_never_answers_times_out(monkeypatch, tmp_path):
    monkeypatch.setenv("PARSE_BROKER_SOCKET", _fake_server(tmp_path, b"", hold=5))
    monkeypatch.delenv("PARSE_WORKER_UID", raising=False)
    monkeypatch.setattr(ingest, "WALL_TIMEOUT_SECONDS", -13)  # deadline = now + 2 seconds
    t = time.monotonic()
    assert ingest.run_worker("txt", TEXT, 60) == FAILED
    assert time.monotonic() - t < 4


def test_the_expected_uid_check_still_applies_through_the_broker(monkeypatch, tmp_path):
    b = start(tmp_path)  # the worker runs as the test uid, never as 10002
    try:
        monkeypatch.setenv("PARSE_BROKER_SOCKET", b.path)
        monkeypatch.setenv("PARSE_WORKER_UID", "10002")
        monkeypatch.setenv("PARSE_WORKER_GID", "10002")
        assert ingest.run_worker("txt", TEXT, 60) == FAILED  # reported uid != expected
        monkeypatch.delenv("PARSE_WORKER_UID")
        monkeypatch.delenv("PARSE_WORKER_GID")
        assert ingest.run_worker("txt", TEXT, 60)["ok"] is True
    finally:
        b.close()


# ---------- end to end with the real broker in its own process ----------

@pytest.fixture
def real_broker(tmp_path):
    sock = str(tmp_path / "e2e.sock")
    p = subprocess.Popen([sys.executable, "-I", pb.__file__, sock, str(os.getuid())], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    for _ in range(100):
        if os.path.exists(sock):
            break
        time.sleep(0.05)
    yield sock
    p.kill()
    p.wait()


def test_txt_docx_pdf_parse_through_the_real_broker(real_broker, monkeypatch):
    monkeypatch.setenv("PARSE_BROKER_SOCKET", real_broker)
    monkeypatch.delenv("PARSE_WORKER_UID", raising=False)
    t = ingest.run_worker("txt", TEXT, 60)
    assert t["ok"] and "policy text" in t["pages"][0]["text"] and "_proc" not in t
    d = ingest.run_worker("docx", tf.docx_bytes([("Heading", "Heading 1"), (tf.words(60), None)]), 60)
    assert d["ok"] and d["pages"][0]["text"]
    p = ingest.run_worker("pdf", tf.pdf([["Page one has real selectable text for the tender."], ["Page two as well, enough to read."]]), 60)
    assert p["ok"] and len(p["pages"]) == 2
    assert ingest.run_worker("pdf", b"%PDF-1.4 not really", 60)["ok"] is False  # a clean refusal comes through unchanged
    assert ingest.run_worker("pdf", tf.encrypted_pdf(), 60) == {"ok": False, "code": "encrypted"}


def test_a_socket_served_by_another_uid_gets_no_descriptor(monkeypatch, tmp_path):
    """The app checks who listens before it sends the upload (a worker that replaced the socket is another uid)."""
    path = str(tmp_path / "imp.sock")
    srv = socket.socket(socket.AF_UNIX)
    srv.bind(path)
    srv.listen(1)
    got = []

    def run():
        c, _ = srv.accept()
        c.settimeout(2)
        try:
            got.append(c.recvmsg(4096, socket.CMSG_SPACE(4)))
        except OSError:
            got.append(None)
    t = threading.Thread(target=run, daemon=True)
    t.start()
    monkeypatch.setenv("PARSE_BROKER_SOCKET", path)
    monkeypatch.setenv("PARSE_BROKER_UID", str(os.getuid() + 1))
    assert ingest.run_worker("txt", TEXT, 60) == UNAVAILABLE
    t.join(3)
    assert got and (got[0] is None or got[0][0] == b"")  # nothing was sent


def test_an_unset_broker_uid_fails_closed(monkeypatch, broker):
    monkeypatch.setenv("PARSE_BROKER_SOCKET", broker.path)
    monkeypatch.delenv("PARSE_BROKER_UID")
    assert ingest.run_worker("txt", TEXT, 60) == UNAVAILABLE


def test_a_saturated_broker_answers_busy_and_the_app_maps_it(tmp_path, monkeypatch):
    w = script(tmp_path, "import time\ntime.sleep(1.5)\nprint('{\"ok\": true}')\n")
    b = start(tmp_path, worker=w, max_workers=1)
    try:
        first = []
        t = threading.Thread(target=lambda: first.append(json.loads(ask(b.path, frame(GOOD)))))
        t.start()
        time.sleep(0.5)
        assert json.loads(ask(b.path, frame(GOOD))) == {"ok": False, "code": "busy"}
        monkeypatch.setenv("PARSE_BROKER_SOCKET", b.path)
        assert ingest.run_worker("txt", TEXT, 60) == {"ok": False, "code": "busy"}
        assert ingest.REFUSALS["busy"][0] == 503
        t.join()
        assert first == [{"ok": True}]  # the slot holder was served, not silently dropped
    finally:
        b.close()


def test_a_trickling_peer_is_cut_off_by_the_total_header_deadline(broker, monkeypatch):
    monkeypatch.setattr(pb, "REQUEST_DEADLINE", 1.0)
    monkeypatch.setattr(pb, "RECV_TIMEOUT", 0.6)
    f = _upload(TEXT)
    s = socket.socket(socket.AF_UNIX)
    s.settimeout(6)
    try:
        s.connect(broker.path)
        s.sendmsg([struct.pack(">I", 100) + b"{"], [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", [f.fileno()]))])
        t = time.monotonic()
        for _ in range(8):  # one byte every 0.4 s would keep a per-recv timeout alive for ever
            time.sleep(0.4)
            try:
                s.send(b" ")
            except OSError:
                break
        data = s.recv(100)
        assert time.monotonic() - t < 5
        assert data == b"" or struct.unpack(">I", data[:4])[0] > 0  # closed, or a failure frame
    except ConnectionResetError:
        pass
    finally:
        s.close()
        f.close()


# ---------- as root: the real launcher chain (skipped elsewhere) ----------

def _have_users():
    try:
        return all(pwd.getpwuid(u) for u in (10001, 10002, 10003)) and shutil.which("setpriv")
    except KeyError:
        return False


ROOT = pytest.mark.skipif(os.geteuid() != 0 or not _have_users(), reason="needs root, setpriv and uids 10001, 10002 and 10003")

PROBE = r"""
import json, os, sys
from app.tender import ingest
st = dict(l.split(":\t", 1) for l in open("/proc/self/status").read().splitlines() if ":\t" in l)
try:
    os.setresuid(0, 0, 0); escaped = True
except PermissionError:
    escaped = False
r = ingest._run_via_broker(os.environ["PARSE_BROKER_SOCKET"], "txt", ingest._open_input(b"A plain sentence that is long enough to keep as text."), 60, 20000, 1500000)
res = json.loads(r)
print(json.dumps({"uid": os.getuid(), "cap": {k: st[k].strip() for k in ("CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb")},
                  "nnp": st["NoNewPrivs"].strip(), "escaped": escaped, "ok": res.get("ok"), "worker": res.get("_proc"),
                  "ids": ingest.worker_ids(), "run_worker_ok": ingest.run_worker("txt", b"Another plain sentence that is long enough to keep.", 60)["ok"]}))
"""

# A parse worker that behaves as if a hostile document had given it code execution (security gate T-403 H1 probe, adapted):
# it tries every way to reach the broker that is its parent, and reports what happened as the parse result.
EVIL = r"""
import ctypes, json, os, signal, socket, sys
libc = ctypes.CDLL(None, use_errno=True)
data = sys.stdin.buffer.read()
bp = os.getppid()
res = {}
try:
    pfd = os.pidfd_open(bp)
    res["pidfd_getfd"] = [libc.syscall(438, pfd, n, 0) for n in range(0, 8)]
except OSError as e:
    res["pidfd_open"] = type(e).__name__
for name, call in (("kill0", lambda: os.kill(bp, 0)), ("kill9", lambda: os.kill(bp, signal.SIGKILL)),
                   ("loop_kill", lambda: os.kill(int(open(f"/proc/{bp}/stat").read().rsplit(") ", 1)[1].split()[1]), 9))):
    try:
        call(); res[name] = "ALLOWED"
    except OSError as e:
        res[name] = type(e).__name__
for name, call in (("listfd", lambda: os.listdir(f"/proc/{bp}/fd")), ("mem", lambda: open(f"/proc/{bp}/mem", "rb").read(1)),
                   ("environ", lambda: open(f"/proc/{bp}/environ", "rb").read()),
                   ("ptrace", lambda: libc.ptrace(16, bp, 0, 0) == 0 or (_ for _ in ()).throw(OSError(ctypes.get_errno(), "x"))),
                   ("listdir_sockdir", lambda: os.listdir(os.environ_dir if False else SOCKDIR)),
                   ("unlink_sock", lambda: os.unlink(SOCKDIR + "/parse.sock")),
                   ("connect", lambda: socket.socket(socket.AF_UNIX).connect(SOCKDIR + "/parse.sock"))):
    try:
        call(); res[name] = "ALLOWED"
    except OSError as e:
        res[name] = type(e).__name__
sys.stdout.write(json.dumps({"ok": True, "page_mode": "text_block", "pages": [{"text": json.dumps(res) + " " * 40, "headings": []}],
                             "quota_pages": 1, "_proc": {"uid": os.getuid(), "cap_eff": "0", "cap_eff_after": "0"}}))
"""


@pytest.fixture
def launch_tree():
    """A world-readable copy of the code (uids 10001-10003 cannot enter a pytest tmp dir or a checkout under a 0700 directory),
    with the directory name launch.sh accepts for TENDER_PARSE_DIR."""
    import tempfile
    d = Path(tempfile.mkdtemp(prefix="tender-launch-"))
    shutil.copytree(BACKEND / "app", d / "backend" / "app", ignore=shutil.ignore_patterns("__pycache__"))
    for p in [d, *d.rglob("*")]:
        os.chmod(p, 0o755 if p.is_dir() else 0o644)
    probe = subprocess.run(["setpriv", "--reuid=10001", "--regid=10001", "--clear-groups", "--", sys.executable, "-I", "-c", "pass"], capture_output=True)
    if probe.returncode != 0:
        shutil.rmtree(d, ignore_errors=True)
        pytest.skip("uid 10001 cannot run this python")
    yield d
    subprocess.run(["pkill", "-f", f"{d}/run/parse.sock"])
    shutil.rmtree(d, ignore_errors=True)


def _launch(d: Path, *cmd, timeout=60):
    """Run launch.sh to completion. Output goes to files: the broker outlives the app and keeps inherited pipes open."""
    with open(d / "out.txt", "w") as so, open(d / "err.txt", "w") as se:
        rc = subprocess.run(["sh", str(APP_DIR / "launch.sh"), *cmd], env=_env(d), stdout=so, stderr=se, timeout=timeout, cwd=str(d)).returncode
    return rc, (d / "out.txt").read_text(), (d / "err.txt").read_text()


def _env(d: Path) -> dict:
    env = {**os.environ, "TENDER_PARSE_DIR": str(d / "run"), "TENDER_PARSE_BROKER": str(d / "backend/app/tender/parse_broker.py"),
           "PYTHONPATH": str(d / "backend"), "PYTHONDONTWRITEBYTECODE": "1", "STUDIO_PROBE_SECRET": "x"}
    for k in ("PARSE_WORKER_UID", "PARSE_BROKER_SOCKET", "PARSE_BROKER_UID"):
        env.pop(k, None)
    return env


def _ere(text: str) -> str:
    """Escape POSIX extended-regex metacharacters for pgrep -f (re.escape would also escape '-' and '/', which ERE leaves
    undefined)."""
    return "".join("\\" + c if c in ".[]()*+?{}|^$\\" else c for c in text)


def _broker_pid(d: Path) -> str:
    """The broker python process (not the sh restart loop around it)."""
    # No interpreter prefix: launch.sh resolves python3 from PATH, which need not be sys.executable (e.g. pytest run as
    # .venv/bin/python). The script path and socket path are unique to this test's launch dir.
    # Exactly one process may match, or the test is not looking at the broker.
    out = subprocess.check_output(["pgrep", "-f", f" -I {_ere(str(d))}/backend/app/tender/parse_broker\\.py {_ere(str(d))}/run/parse\\.sock "],
                                  text=True)
    pids = out.split()
    assert len(pids) == 1, pids
    return pids[0]


def _status(pid) -> dict:
    return dict(l.split(":\t", 1) for l in open(f"/proc/{pid}/status").read().splitlines() if ":\t" in l)


@ROOT
def test_launch_sh_leaves_the_app_with_no_capabilities_and_the_worker_as_10002(launch_tree):
    d = launch_tree
    (d / "probe.py").write_text(PROBE)
    os.chmod(d / "probe.py", 0o644)
    rc, stdout, stderr = _launch(d, sys.executable, str(d / "probe.py"))
    assert rc == 0, stderr
    out = json.loads(stdout.strip().splitlines()[-1])
    zero = "0" * 16
    assert out["uid"] == 10001 and out["nnp"] == "1" and out["escaped"] is False
    assert out["cap"] == {k: zero for k in ("CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb")}
    assert out["ok"] is True and out["run_worker_ok"] is True
    # T-406: the broker clears its ambient set, so the kernel starts the worker with no capabilities at all, BEFORE
    # drop_privileges runs (which is now defence in depth and only sets no_new_privs)
    assert out["worker"] == {"uid": 10002, "cap_eff": zero, "cap_prm": zero, "cap_amb": zero, "cap_eff_after": zero}
    assert out["ids"] == [10002, 10002]
    run = d / "run"
    st = os.stat(run)
    assert (st.st_uid, st.st_gid, oct(st.st_mode & 0o7777)) == (10003, 10001, "0o2750")
    sk = os.stat(run / "parse.sock")
    assert (sk.st_uid, sk.st_gid, oct(sk.st_mode & 0o777)) == (10003, 10001, "0o660")
    ps = subprocess.run(["ps", "-ww", "-eo", "uid,args"], capture_output=True, text=True).stdout
    mine = [l for l in ps.splitlines() if str(run) in l]
    assert mine and all(l.split()[0] == "10003" for l in mine), mine  # the loop and the broker; no root, no parser


@ROOT
def test_the_broker_is_its_own_uid_with_two_capabilities_undumpable_and_unreachable_from_other_uids(launch_tree):
    d = launch_tree
    launcher = subprocess.Popen(["sh", str(APP_DIR / "launch.sh"), "sleep", "60"], env=_env(d), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            if (d / "run" / "parse.sock").exists():
                break
            time.sleep(0.1)
        assert (d / "run" / "parse.sock").exists(), "the broker did not start"
        pid = _broker_pid(d)
        st = _status(pid)
        assert st["Uid"].split()[0] == "10003" and st["Gid"].split()[0] == "10003" and st["Groups"].strip() == ""
        setuid_setgid = format((1 << 6) | (1 << 7), "016x")  # CAP_SETGID = 6, CAP_SETUID = 7
        assert st["CapEff"].strip() == st["CapBnd"].strip() == setuid_setgid and st["NoNewPrivs"].strip() == "1"
        if __import__("platform").machine() == "x86_64":
            assert st["Seccomp"].strip() == "2"  # T-407: the uid/gid allowlist filter is installed (filter mode)
        names = {e.split(b"=", 1)[0] for e in open(f"/proc/{pid}/environ", "rb").read().split(b"\0") if e}
        assert names <= {b"PATH", b"PWD", b"OLDPWD", b"_"}, names
        ls = subprocess.run(["ls", f"/proc/{pid}/fd"], capture_output=True, text=True)
        assert ls.returncode == 0  # root can; the point is that nobody else can (next checks)
        for uid in (65534, 10002):
            r = subprocess.run(["setpriv", f"--reuid={uid}", f"--regid={uid}", "--clear-groups", "--", sys.executable, "-I", "-c",
                                f"import os,socket\nfor f in (lambda: os.listdir('/proc/{pid}/fd'), lambda: open('/proc/{pid}/mem','rb').read(1),"
                                f" lambda: socket.socket(socket.AF_UNIX).connect('{d}/run/parse.sock'), lambda: os.unlink('{d}/run/parse.sock')):\n"
                                f"    try: f(); print('ALLOWED')\n    except OSError as e: print(type(e).__name__)\n"],
                               capture_output=True, text=True, timeout=30)
            assert r.stdout.split() == ["PermissionError"] * 4, (uid, r)
    finally:
        launcher.kill()
        launcher.wait()


@ROOT
def test_a_compromised_worker_cannot_reach_the_broker(launch_tree):
    d = launch_tree
    worker = d / "backend/app/tender/parse_worker.py"
    worker.write_text(EVIL.replace("SOCKDIR", repr(str(d / "run"))).replace("os.environ_dir if False else ", ""))
    os.chmod(worker, 0o644)
    probe = d / "evil_probe.py"
    probe.write_text("import json\nfrom app.tender import ingest\nr = ingest.run_worker('txt', b'x' * 40, 60)\nprint(json.dumps(r))\n"
                     "import os\nprint('SOCKET_STILL', os.path.exists(os.environ['PARSE_BROKER_SOCKET']))\n")
    os.chmod(probe, 0o644)
    try:
        rc, so, se = _launch(d, sys.executable, str(probe))
        assert rc == 0, se
        lines = so.strip().splitlines()
        res = json.loads(json.loads(lines[0])["pages"][0]["text"])
        assert "SOCKET_STILL True" in lines[-1]
        assert res["kill0"] == res["kill9"] == res["loop_kill"] == "PermissionError", res
        assert res["listfd"] == res["mem"] == res["environ"] == "PermissionError", res
        assert res["listdir_sockdir"] == res["unlink_sock"] == res["connect"] == "PermissionError", res
        assert all(x < 0 for x in res.get("pidfd_getfd", [-1])), res  # nothing copied out of the broker
        assert _broker_pid(d)  # and it is still running
    finally:
        pass


@ROOT
def test_launch_sh_refuses_an_unexpected_socket_directory(tmp_path):
    for bad in ("/etc", "/run/tender-parse/../../etc", "/tmp/tender-launch-x/../../etc/run"):
        r = subprocess.run(["sh", str(APP_DIR / "launch.sh"), "true"], env={**os.environ, "TENDER_PARSE_DIR": bad},
                           capture_output=True, text=True, timeout=30)
        assert r.returncode == 1 and "refusing TENDER_PARSE_DIR" in r.stderr


def test_broker_main_fails_closed_when_the_ambient_clear_is_refused(monkeypatch, capsys, tmp_path):
    started = []
    monkeypatch.setattr(pb, "make_undumpable", lambda: None)
    monkeypatch.setattr(pb, "Broker", lambda *a, **k: started.append(1))
    if not sys.platform.startswith("linux"):
        pytest.skip("prctl is Linux only")
    import ctypes

    class FakeLibc:
        def prctl(self, option, *args):
            return -1 if option == 47 else 0
    monkeypatch.setattr(ctypes, "CDLL", lambda *a, **k: FakeLibc())
    assert pb.main(["parse_broker.py", str(tmp_path / "s.sock"), "10001"]) == 1
    assert not started
    assert capsys.readouterr().err.count("parse_broker:") == 1


def test_clear_ambient_capabilities_carries_the_errno_when_refused(monkeypatch):
    if not sys.platform.startswith("linux"):
        pytest.skip("prctl is Linux only")
    import ctypes

    class FakeLibc:
        def prctl(self, option, *args):
            ctypes.set_errno(errno.EPERM)
            return -1

    def fake_cdll(*a, **k):
        assert k.get("use_errno") is True, "without use_errno=True ctypes.get_errno() would be stale"
        return FakeLibc()
    monkeypatch.setattr(ctypes, "CDLL", fake_cdll)
    with pytest.raises(OSError) as ei:
        pb.clear_ambient_capabilities()
    assert ei.value.errno == errno.EPERM and "PR_CAP_AMBIENT_CLEAR_ALL" in str(ei.value)


def test_make_undumpable_carries_the_errno_when_refused(monkeypatch):
    if not sys.platform.startswith("linux"):
        pytest.skip("prctl is Linux only")
    import ctypes

    class FakeLibc:
        def prctl(self, option, *args):
            ctypes.set_errno(errno.EPERM)
            return -1

    def fake_cdll(*a, **k):
        assert k.get("use_errno") is True, "without use_errno=True ctypes.get_errno() would be stale"
        return FakeLibc()
    monkeypatch.setattr(ctypes, "CDLL", fake_cdll)
    with pytest.raises(OSError) as ei:
        pb.make_undumpable()
    assert ei.value.errno == errno.EPERM and "PR_SET_DUMPABLE" in str(ei.value)


def test_broker_main_clears_the_ambient_set_after_make_undumpable(monkeypatch, tmp_path):
    order = []
    monkeypatch.setattr(pb, "make_undumpable", lambda: order.append("undumpable"))
    monkeypatch.setattr(pb, "clear_ambient_capabilities", lambda: order.append("ambient"))
    monkeypatch.setattr(pb, "install_seccomp", lambda u, g: order.append("seccomp"))  # never for real in the pytest process

    class Stop(Exception):
        pass

    def fake_broker(*a, **k):
        order.append("broker")
        raise Stop
    monkeypatch.setattr(pb, "Broker", fake_broker)
    with pytest.raises(Stop):
        pb.main(["parse_broker.py", str(tmp_path / "s.sock"), "10001"])
    assert order == ["undumpable", "ambient", "seccomp", "broker"]  # the filter before the socket exists


@ROOT
def test_a_worker_spawned_by_a_broker_that_keeps_setuid_has_no_capabilities_before_the_drop(launch_tree):
    """Same setpriv chain as launch.sh (the two ambient capabilities), then the broker's make_undumpable() and
    clear_ambient_capabilities() called directly (parse_broker.main itself is covered by the launch.sh and ordering tests): a
    child started with Popen(user=10002) must read CapEff, CapPrm and CapAmb as zero from /proc/self/status."""
    d = launch_tree
    (d / "chain.py").write_text(
        "import json, subprocess, sys\n"
        "from app.tender import parse_broker as pb\n"
        "pb.make_undumpable(); pb.clear_ambient_capabilities()\n"
        "st = dict(l.split(':\\t', 1) for l in open('/proc/self/status').read().splitlines() if ':\\t' in l)\n"
        "code = \"import os; st = dict(l.split(':\\\\t', 1) for l in open('/proc/self/status').read().splitlines() if ':\\\\t' in l); "
        "print(os.getuid(), *[st[k].strip() for k in ('CapEff','CapPrm','CapAmb','CapInh')])\"\n"
        "out = subprocess.run([sys.executable, '-I', '-c', code], user=10002, group=10002, extra_groups=[], env={}, cwd='/', capture_output=True, text=True)\n"
        "print(json.dumps({'broker_eff': st['CapEff'].strip(), 'broker_amb': st['CapAmb'].strip(), 'child': out.stdout.split(), 'err': out.stderr[-300:]}))\n")
    os.chmod(d / "chain.py", 0o644)
    cmd = ["setpriv", "--reuid=10003", "--regid=10003", "--clear-groups", "--inh-caps=-all,+setuid,+setgid",
           "--ambient-caps=-all,+setuid,+setgid", "--bounding-set=-all,+setuid,+setgid", "--no-new-privs", "--",
           sys.executable, "-I", "-c", "import sys; sys.path.insert(0, %r); exec(open(%r).read())" % (str(d / "backend"), str(d / "chain.py"))]
    r = subprocess.run(cmd, capture_output=True, text=True, env={"PATH": os.environ["PATH"]}, cwd=str(d))
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout.strip().splitlines()[-1])
    zero = "0" * 16
    assert out["broker_eff"] == "00000000000000c0" and out["broker_amb"] == zero, out  # the broker keeps setuid and setgid
    # CapInh: the worker still inherits the broker's inheritable set (c0). Known and harmless: its permitted set is 0,
    # no_new_privs is set, an ambient raise needs a permitted capability, and drop_privileges zeroes it anyway.
    assert out["child"] == ["10002", zero, zero, zero, "00000000000000c0"], out


# ---------- T-407: the seccomp uid/gid allowlist (security gate T-403 L3) ----------

X86 = pytest.mark.skipif(not sys.platform.startswith("linux") or __import__("platform").machine() != "x86_64", reason="x86_64 Linux only")

_SECCOMP_CHILD = r"""
import ctypes, errno, json, os, sys
sys.path.insert(0, %(backend)r)
from app.tender import parse_broker as pb
uid, gid = %(uid)s, %(gid)s
if %(install)s:
    assert pb.install_seccomp(uid, gid) is True
libc = ctypes.CDLL(None, use_errno=True)
def t(f, *a):
    try:
        f(*a); return "ok"
    except OSError as e:
        return errno.errorcode[e.errno]
def popen():
    import subprocess
    r = subprocess.run(['id', '-u'], user=10002, group=10002, extra_groups=[], capture_output=True, text=True)
    return r.stdout.strip()
me = os.getuid()
CASES = {
  "setresuid_keep": lambda: t(os.setresuid, -1, -1, -1),
  "setuid_self": lambda: t(os.setuid, me),
  "setuid_0": lambda: t(os.setuid, 0),
  "setresuid_0": lambda: t(os.setresuid, 0, 0, 0),
  "setreuid_0": lambda: t(os.setreuid, 0, 0),
  "setresuid_worker": lambda: t(os.setresuid, uid, uid, uid),
  "setresgid_0": lambda: t(os.setresgid, 0, 0, 0),
  "setgid_0": lambda: t(os.setgid, 0),
  "setgroups_0": lambda: t(os.setgroups, [0]),
  "setgroups_empty": lambda: t(os.setgroups, []),
  "setregid_worker": lambda: t(os.setregid, gid, gid),
  "setfsuid_0": lambda: libc.setfsuid(0),
  "setfsgid_0": lambda: libc.setfsgid(0),
  "popen": popen,
}
print(json.dumps(CASES[sys.argv[-1]]()))
"""

IDKILL_SIGSYS = -signal.SIGSYS  # SECCOMP_RET_KILL_PROCESS: the process dies by SIGSYS (returncode -31)
_ALL_CASES = ("setresuid_keep", "setuid_self", "setuid_0", "setresuid_0", "setreuid_0", "setresuid_worker", "setresgid_0",
              "setgid_0", "setgroups_0", "setgroups_empty", "setregid_worker", "setfsuid_0", "setfsgid_0")


def _run_case(case, *, uid, gid, install=True, as_user=None, as_broker=False):
    """Run one syscall in its own child process (a filter kill ends the process). Returns the call's result, or "SIGSYS"
    when the child was killed by the filter."""
    code = _SECCOMP_CHILD % {"backend": str(BACKEND), "uid": uid, "gid": gid, "install": install}
    d = None
    try:
        if as_broker:
            import tempfile
            d = tempfile.mkdtemp(prefix="tender-launch-")
            os.chmod(d, 0o755)
            shutil.copytree(BACKEND / "app", os.path.join(d, "backend", "app"), ignore=shutil.ignore_patterns("__pycache__"))
            for p in [Path(d), *Path(d).rglob("*")]:
                os.chmod(p, 0o755 if p.is_dir() else 0o644)
            code = code.replace(repr(str(BACKEND)), repr(os.path.join(d, "backend")))
            cmd = ["setpriv", "--reuid=10003", "--regid=10003", "--clear-groups", "--inh-caps=-all,+setuid,+setgid",
                   "--ambient-caps=-all,+setuid,+setgid", "--bounding-set=-all,+setuid,+setgid", "--no-new-privs", "--",
                   sys.executable, "-I", "-c", code, case]
            env = {"PATH": os.environ["PATH"]}
        else:
            cmd = [sys.executable, "-c", code, case]
            if as_user is not None:
                cmd = ["setpriv", f"--reuid={as_user}", f"--regid={as_user}", "--clear-groups", "--"] + cmd
            env = None
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60, cwd="/", env=env)
    finally:
        if d:
            shutil.rmtree(d, ignore_errors=True)
    if r.returncode == IDKILL_SIGSYS:
        return "SIGSYS"
    assert r.returncode == 0, (case, r.returncode, r.stderr)
    return json.loads(r.stdout.strip().splitlines()[-1])


def _run_child(*, uid, gid, install=True, **kw):
    return {c: _run_case(c, uid=uid, gid=gid, install=install, **kw) for c in _ALL_CASES}


@X86
def test_the_filter_kills_ids_other_than_the_workers_even_where_the_kernel_would_allow_them():
    # Unprivileged: the kernel itself allows setuid(own uid) and setresuid(-1,-1,-1). With the filter's worker id set to
    # something else, only the -1 form is still allowed; every other change kills the process (SIGSYS), so the difference is
    # the filter, not the kernel.
    me = os.getuid()
    base = _run_child(uid=12345, gid=12345, install=False)  # control: no filter
    assert base["setuid_self"] == "ok" and base["setresuid_keep"] == "ok"
    assert "SIGSYS" not in base.values(), base
    out = _run_child(uid=12345, gid=12345)
    assert out["setresuid_keep"] == "ok"  # -1 means "unchanged": allowed
    for case in ("setuid_self", "setuid_0", "setresuid_0", "setreuid_0", "setresgid_0", "setgid_0", "setgroups_0",
                 "setfsuid_0", "setfsgid_0"):
        assert out[case] == "SIGSYS", (case, out)
    assert out["setgroups_empty"] in ("ok", "EPERM")  # size 0 is allowed by the filter (the kernel may still refuse unprivileged)
    assert me != 12345


@X86
def test_a_disallowed_id_change_dies_by_sigsys_with_returncode_minus_31():
    code = _SECCOMP_CHILD % {"backend": str(BACKEND), "uid": 12345, "gid": 12345, "install": True}
    r = subprocess.run([sys.executable, "-c", code, "setuid_0"], capture_output=True, text=True, timeout=60, cwd="/")
    assert r.returncode == -31 and r.stdout == "", (r.returncode, r.stdout, r.stderr)


@X86
def test_the_filter_allows_the_workers_own_ids_and_empty_setgroups():
    me = os.getuid()
    out = {c: _run_case(c, uid=me, gid=os.getgid()) for c in ("setuid_self", "setresuid_worker", "setregid_worker", "setresuid_0")}
    assert out["setuid_self"] == "ok" and out["setresuid_worker"] == "ok" and out["setregid_worker"] == "ok"
    assert out["setresuid_0"] == "SIGSYS" or me == 0


@X86
def test_no_worker_ids_means_only_unchanged_is_allowed():
    assert _run_case("setresuid_keep", uid=None, gid=None) == "ok"
    assert _run_case("setuid_self", uid=None, gid=None) == "SIGSYS"


@X86
@ROOT
def test_as_root_with_the_setuid_capability_the_filter_kills_setresuid_0_but_not_the_worker_switch():
    # Same capability set as the broker (CAP_SETUID, CAP_SETGID) and a filter for 10002: the escape L3 proved is stopped.
    kw = dict(uid=10002, gid=10002, as_broker=True)
    for case in ("setresuid_0", "setuid_0", "setreuid_0", "setresgid_0", "setgid_0", "setgroups_0", "setfsuid_0", "setfsgid_0"):
        assert _run_case(case, **kw) == "SIGSYS", case
    assert _run_case("setgroups_empty", **kw) == "ok"
    assert _run_case("setresuid_worker", **kw) == "ok" and _run_case("setregid_worker", **kw) == "ok"
    assert _run_case("popen", **kw) == "10002"  # Popen(user=, group=, extra_groups=[]) still works under the filter
    ctrl = _run_case("setresuid_0", uid=10002, gid=10002, install=False, as_broker=True)
    assert ctrl == "ok", ctrl  # control: without the filter the same call succeeds (the escape was real)


def test_the_filter_is_skipped_with_one_log_line_off_x86_64(monkeypatch, capsys):
    import platform
    monkeypatch.setattr(platform, "machine", lambda: "aarch64")
    assert pb.install_seccomp(10002, 10002) is False
    assert capsys.readouterr().err.count("parse_broker:") == 1


def test_main_fails_closed_when_the_filter_cannot_be_installed(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(pb, "make_undumpable", lambda: None)
    monkeypatch.setattr(pb, "clear_ambient_capabilities", lambda: None)
    served = []
    monkeypatch.setattr(pb, "Broker", lambda *a, **k: served.append("socket bound"))  # must never be reached

    def refuse(uid, gid):
        raise OSError(errno.EPERM, "prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER) refused")
    monkeypatch.setattr(pb, "install_seccomp", refuse)
    assert pb.main(["parse_broker.py", str(tmp_path / "s.sock"), "10001", "10002", "10002"]) == 1
    assert not served and "seccomp" in capsys.readouterr().err


def test_main_installs_the_filter_with_the_worker_ids_before_serving(monkeypatch, tmp_path):
    order = []
    monkeypatch.setattr(pb, "make_undumpable", lambda: None)
    monkeypatch.setattr(pb, "clear_ambient_capabilities", lambda: None)
    monkeypatch.setattr(pb, "install_seccomp", lambda u, g: order.append(("seccomp", u, g)))
    monkeypatch.setattr(pb, "Broker", lambda *a, **k: type("B", (), {"serve_forever": lambda self: order.append("serve")})())
    assert pb.main(["parse_broker.py", str(tmp_path / "s.sock"), "10001", "10002", "10002"]) == 0
    assert order == [("seccomp", 10002, 10002), "serve"]


_NS_CHILD = r"""
import ctypes, errno, json, os, sys
sys.path.insert(0, %(backend)r)
from app.tender import parse_broker as pb
if %(install)s:
    assert pb.install_seccomp(10002, 10002) is True
libc = ctypes.CDLL(None, use_errno=True)
def sysc(nr, *a):
    ctypes.set_errno(0)
    r = libc.syscall(nr, *[ctypes.c_long(x) for x in a])
    e = ctypes.get_errno()
    if r == 0 and nr == 56 and e == 0:
        pass
    return r, e
res = {}
# unshare(CLONE_NEWUSER) in a forked child, so a success cannot change this process
pid = os.fork()
if pid == 0:
    r, e = sysc(272, 0x10000000)
    os._exit(0 if r == 0 else e)
res["unshare_newuser"] = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
pid = os.fork()
if pid == 0:
    r, e = sysc(308, -1, 0)  # setns(-1, 0): EBADF from the kernel, EPERM from the filter
    os._exit(e)
res["setns"] = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
r, e = sysc(56, 0x10000000 | 17, 0, 0, 0, 0)  # clone(CLONE_NEWUSER|SIGCHLD)
if r == 0:
    os._exit(0)  # the child of a clone that succeeded
res["clone_newuser"] = (r, e)
r, e = sysc(435, 0, 0)  # clone3(NULL, 0): EINVAL/EFAULT from the kernel, ENOSYS from the filter
res["clone3_errno"] = e
res["fork_ok"] = os.waitstatus_to_exitcode(os.waitpid(os.fork() or os._exit(7), 0)[1]) == 7
import subprocess
res["popen"] = subprocess.run(["id", "-u"], capture_output=True, text=True).stdout.strip()
print(json.dumps(res))
"""


def _ns_run(install, *, as_broker):
    code = _NS_CHILD % {"backend": str(BACKEND), "install": install}
    if not as_broker:
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60, cwd="/")
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout.strip().splitlines()[-1])
    import tempfile
    d = tempfile.mkdtemp(prefix="tender-launch-")
    try:
        os.chmod(d, 0o755)
        shutil.copytree(BACKEND / "app", os.path.join(d, "backend", "app"), ignore=shutil.ignore_patterns("__pycache__"))
        for p in [Path(d), *Path(d).rglob("*")]:
            os.chmod(p, 0o755 if p.is_dir() else 0o644)
        code = code.replace(repr(str(BACKEND)), repr(os.path.join(d, "backend")))
        r = subprocess.run(["setpriv", "--reuid=10003", "--regid=10003", "--clear-groups", "--inh-caps=-all,+setuid,+setgid",
                            "--ambient-caps=-all,+setuid,+setgid", "--bounding-set=-all,+setuid,+setgid", "--no-new-privs", "--",
                            sys.executable, "-I", "-c", code], capture_output=True, text=True, timeout=60, cwd="/",
                           env={"PATH": os.environ["PATH"]})
    finally:
        shutil.rmtree(d, ignore_errors=True)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip().splitlines()[-1])


@X86
def test_the_filter_blocks_user_namespaces_and_clone3_but_not_fork():
    # T-407 review H1 / security M1: a user namespace lets the broker (CAP_SETUID/SETGID in the parent namespace) write a
    # uid_map/gid_map, so the inner-id allowlist would map to any outer gid or non-root uid.
    out = _ns_run(True, as_broker=False)
    assert out["unshare_newuser"] == errno.EPERM and out["setns"] == errno.EPERM, out
    assert out["clone_newuser"][0] == -1 and out["clone_newuser"][1] == errno.EPERM, out
    assert out["clone3_errno"] == errno.ENOSYS, out
    assert out["fork_ok"] is True and out["popen"] != "", out  # plain fork and Popen (CPython falls back from clone3) still work


@X86
def test_without_the_filter_the_same_calls_are_not_refused():
    out = _ns_run(False, as_broker=False)  # control: proves the test above sees the filter, not the kernel
    assert out["unshare_newuser"] != errno.EPERM and out["setns"] != errno.EPERM and out["clone3_errno"] != errno.ENOSYS, out


@X86
@ROOT
def test_under_the_brokers_capabilities_the_userns_bypass_is_refused_and_popen_as_10002_works():
    out = _ns_run(True, as_broker=True)
    assert out["unshare_newuser"] == errno.EPERM and out["clone_newuser"][1] == errno.EPERM and out["setns"] == errno.EPERM, out
    assert out["clone3_errno"] == errno.ENOSYS and out["fork_ok"] is True, out
    ctrl = _ns_run(False, as_broker=True)
    assert ctrl["unshare_newuser"] == 0, ctrl  # without the filter the broker's uid can create the namespace: the bypass was real


# ---------- as root: the wall clock kills a worker of another uid (T-431) ----------

DRIVER = r"""
import importlib.util, sys
spec = importlib.util.spec_from_file_location("parse_broker", sys.argv[1])
pb = importlib.util.module_from_spec(spec); spec.loader.exec_module(pb)
pb.make_undumpable(); pb.clear_ambient_capabilities()
pb.install_seccomp(10002, 10002)  # as main() does, before the socket exists
b = pb.Broker(sys.argv[2], 0, worker=sys.argv[3], wall_timeout=1.0, worker_ids=(10002, 10002))
print("ready", flush=True)
b.serve_forever()
"""
SLEEPER = "import subprocess, sys, time\nsubprocess.Popen([sys.executable, '-I', '-c', 'import time; time.sleep(60)'])\ntime.sleep(60)\n"
BROKER_SETPRIV = ["setpriv", "--reuid=10003", "--regid=10003", "--clear-groups", "--inh-caps=-all,+setuid,+setgid",
                  "--ambient-caps=-all,+setuid,+setgid", "--bounding-set=-all,+setuid,+setgid", "--no-new-privs", "--"]


def _uid_procs(uid: int) -> set[int]:
    out = set()
    for p in Path("/proc").iterdir():
        if p.name.isdigit():
            try:
                if int(dict(l.split(":\t", 1) for l in (p / "status").read_text().splitlines() if ":\t" in l)["Uid"].split()[0]) == uid:
                    out.add(int(p.name))
            except (OSError, KeyError, ValueError):
                pass
    return out


def _run_under_broker_profile(d: Path, worker_src: str) -> None:
    (d / "w.py").write_text(worker_src)
    (d / "driver.py").write_text(DRIVER)
    sock = d / "sock"
    sock.mkdir()
    os.chmod(sock, 0o777)
    for f in ("w.py", "driver.py"):
        os.chmod(d / f, 0o644)
    before = _uid_procs(10002)
    broker = subprocess.Popen([*BROKER_SETPRIV, sys.executable, "-I", str(d / "driver.py"), str(d / "backend/app/tender/parse_broker.py"),
                               str(sock / "p.sock"), str(d / "w.py")], stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd="/", env={})
    try:
        assert broker.stdout.readline().strip() == b"ready", broker.stderr.read()
        t = time.monotonic()
        assert json.loads(ask(str(sock / "p.sock"), frame(GOOD))) == FAILED
        assert time.monotonic() - t < 10
        deadline = time.monotonic() + 5
        while _uid_procs(10002) - before and time.monotonic() < deadline:
            time.sleep(0.1)
        assert _uid_procs(10002) - before == set()  # the worker and its sleeping child are both gone
        assert broker.poll() is None  # the seccomp filter let the killer thread switch its euid and did not kill the broker
    finally:
        broker.kill()
        broker.wait()
        for pid in _uid_procs(10002) - before:
            os.kill(pid, signal.SIGKILL)


@ROOT
def test_wall_clock_kills_a_worker_of_another_uid_and_its_children(launch_tree):
    """The production uid split: broker 10003 (CAP_SETUID and CAP_SETGID only, seccomp on), worker 10002. os.kill from the
    broker is EPERM there, so before T-431 the sleeping worker outlived the 45 s clock and held a slot for ever."""
    _run_under_broker_profile(launch_tree, SLEEPER)


# A hostile worker: it SIGSTOPs and SIGKILLs every process it may signal (anything of its own uid, i.e. a killer process
# that ran as 10002), for the whole wall-clock window, then sleeps.
STOPPER = r"""
import os, signal, subprocess, sys, time
subprocess.Popen([sys.executable, '-I', '-c', 'import time; time.sleep(60)'])
end = time.monotonic() + 3
while time.monotonic() < end:
    for p in os.listdir('/proc'):
        if p.isdigit() and int(p) != os.getpid():
            for sig in (signal.SIGSTOP, signal.SIGKILL):
                try:
                    os.kill(int(p), sig)
                except OSError:
                    pass
            break
    for p in os.listdir('/proc'):
        if p.isdigit() and int(p) != os.getpid():
            try:
                os.kill(int(p), signal.SIGSTOP)
            except OSError:
                pass
time.sleep(60)
"""


@ROOT
def test_a_worker_that_stops_every_process_it_can_signal_is_still_killed(launch_tree):
    _run_under_broker_profile(launch_tree, STOPPER)


@ROOT
def test_the_killer_threads_euid_change_is_per_thread(launch_tree):
    d = launch_tree
    code = (
        "import importlib.util, sys, os\n"
        "spec = importlib.util.spec_from_file_location('pb', sys.argv[1]); pb = importlib.util.module_from_spec(spec); spec.loader.exec_module(pb)\n"
        "pb.make_undumpable(); pb.clear_ambient_capabilities(); pb.install_seccomp(10002, 10002)\n"
        "k = pb._killer_for(10002)\n"
        "print(k.error, k.tid, flush=True)\n"
        "print(open('/proc/self/status').read().split('Uid:')[1].split('\\n')[0].split(), open(f'/proc/self/task/{k.tid}/status').read().split('Uid:')[1].split('\\n')[0].split())\n")
    r = subprocess.run([*BROKER_SETPRIV, sys.executable, "-I", "-c", code, str(d / "backend/app/tender/parse_broker.py")],
                       capture_output=True, text=True, cwd="/", env={})
    assert r.returncode == 0, r.stderr
    first, second = r.stdout.strip().splitlines()
    assert first.split()[0] == "None"
    main_uid, thread_uid = eval(second.replace("] [", "], ["))
    assert main_uid == ["10003"] * 4  # the main thread and the other threads keep 10003
    assert thread_uid == ["10003", "10002", "10003", "10002"]  # real and saved stay 10003; effective (and so fs) is 10002


# ---------- T-430: log rate limits, RLIMIT_CORE, the launch.sh restart loop ----------

def test_refused_peer_uid_lines_are_rate_limited(broker, capsys, fresh_log_budget):
    class FakeConn:
        def getsockopt(self, *a):
            return struct.pack("3i", 1, os.getuid() + 1, 1)  # not the allowed uid

    for _ in range(40):
        broker.handle(FakeConn())
    err = capsys.readouterr().err
    assert err.count(f"parse_broker: refused a peer with uid {os.getuid() + 1}") == 5, err


def test_refused_bad_request_lines_are_rate_limited(broker, capsys, fresh_log_budget):
    for _ in range(12):
        assert json.loads(ask(broker.path, frame(b"not json"))) == FAILED
    err = capsys.readouterr().err
    assert err.count("parse_broker: refused a bad request") == 5, err
    assert err.count("parse_broker:") == 5  # nothing else, and no request content


def test_worker_failed_lines_are_rate_limited(tmp_path, capsys, fresh_log_budget):
    bad = tmp_path / "bad_worker.py"
    bad.write_text("import sys\nsys.exit(3)\n")
    b = start(tmp_path, worker=str(bad))
    try:
        for _ in range(12):
            assert json.loads(ask(b.path, frame(GOOD))) == FAILED
    finally:
        b.close()
    err = capsys.readouterr().err
    assert err.count("parse_broker: a worker failed, timed out or produced too much output") == 5, err


def test_the_worker_sets_core_dumps_to_zero():
    code = (f"import sys, resource\nsys.path.insert(0, {str(BACKEND)!r})\nfrom app.tender import parse_worker as pw\n"
            "resource.setrlimit(resource.RLIMIT_CORE, (1 << 20, 1 << 20))\npw.set_limits()\n"
            "print(resource.getrlimit(resource.RLIMIT_CORE))\n")
    r = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "(0, 0)", r


def _loop_script() -> str:
    """The restart loop exactly as launch.sh passes it to `sh -c`."""
    import re
    text = (APP_DIR / "launch.sh").read_text()
    m = re.search(r"sh -c '(while :; do .*? done)' ", text, re.S)
    assert m, "the broker restart loop was not found in launch.sh"
    return m.group(1)


def _run_loop(tmp_path, exit_codes, timeout=15):
    """Run the real loop script (no root needed) with a fake interpreter that exits with each code in turn, then returns
    its stderr once the loop has restarted len(exit_codes) times."""
    counter = tmp_path / "n"
    counter.write_text("0")
    fake = tmp_path / "fakepy"
    codes = " ".join(str(c) for c in exit_codes)
    fake.write_text(f'#!/bin/sh\nn=$(cat {counter}); n=$((n+1)); echo $n > {counter}\nset -- {codes}\n'
                    f'eval "c=\\${{$n}}"\nexit "${{c:-0}}"\n')
    fake.chmod(0o755)
    err = tmp_path / "err.txt"
    with open(err, "w") as se:
        p = subprocess.Popen(["sh", "-c", _loop_script(), str(fake), "-I", "broker.py", "sock", "1", "2", "3"], stdout=subprocess.DEVNULL, stderr=se)
        try:
            deadline = time.time() + timeout
            while time.time() < deadline and int(counter.read_text() or 0) <= len(exit_codes):
                time.sleep(0.1)
        finally:
            p.kill()
            p.wait()
    return int(counter.read_text()), err.read_text()


def test_the_launch_sh_loop_restarts_the_broker_and_logs_each_exit_status(tmp_path):
    runs, err = _run_loop(tmp_path, [1, 159, 0, 137])
    assert runs >= 5, (runs, err)  # restarted after every exit, whatever the status
    lines = err.splitlines()
    assert lines[0] == "launch.sh: parse broker exited with status 1, restarting", lines
    assert lines[1] == "launch.sh: parse broker killed by SIGSYS (status 159, seccomp violation: possible compromise), restarting", lines
    assert lines[2] == "launch.sh: parse broker exited with status 0, restarting", lines
    assert lines[3] == "launch.sh: parse broker killed by signal 9 (status 137), restarting", lines
    assert "159" not in lines[0] and "SIGSYS" not in lines[0] and "SIGSYS" not in lines[2]  # only 159 is called out


def test_the_launch_sh_loop_logs_159_when_the_process_dies_of_sigsys(tmp_path):
    fake = tmp_path / "diesys"
    fake.write_text("#!/bin/sh\nkill -SYS $$\n")
    fake.chmod(0o755)
    err = tmp_path / "err.txt"
    with open(err, "w") as se:
        p = subprocess.Popen(["sh", "-c", _loop_script(), str(fake), "-I", "b", "s", "1", "2", "3"], stdout=subprocess.DEVNULL, stderr=se)
        try:
            for _ in range(60):
                if "SIGSYS" in err.read_text():
                    break
                time.sleep(0.1)
        finally:
            p.kill()
            p.wait()
    assert "launch.sh: parse broker killed by SIGSYS (status 159" in err.read_text()


@ROOT
@pytest.mark.parametrize("sig,expect", [(signal.SIGSYS, "killed by SIGSYS (status 159"), (signal.SIGKILL, "killed by signal 9 (status 137")])
def test_a_killed_broker_is_restarted_by_launch_sh_and_the_kill_is_logged(launch_tree, sig, expect):
    d = launch_tree
    errf = d / "launcher-err.txt"
    with open(errf, "w") as se:
        launcher = subprocess.Popen(["sh", str(APP_DIR / "launch.sh"), "sleep", "60"], env=_env(d), stdout=subprocess.DEVNULL, stderr=se)
        try:
            for _ in range(100):
                if (d / "run" / "parse.sock").exists():
                    break
                time.sleep(0.1)
            assert (d / "run" / "parse.sock").exists(), "the broker did not start"
            old = _broker_pid(d)
            os.kill(int(old), sig)
            new = None
            for _ in range(100):  # about 1 s restart delay; allow 10 s
                time.sleep(0.1)
                try:
                    cand = _broker_pid(d)
                except (subprocess.CalledProcessError, AssertionError):
                    continue
                if cand == old or not (d / "run" / "parse.sock").exists():
                    continue
                try:  # a stale socket file from the dead broker passes exists(): wait until a connect really succeeds
                    with socket.socket(socket.AF_UNIX) as probe:
                        probe.settimeout(1)
                        probe.connect(str(d / "run" / "parse.sock"))  # root may connect; the broker serves only uid 10001, closes at once
                except OSError:
                    continue
                new = cand
                break
            assert new, f"the broker was not restarted: {errf.read_text()}"
            text = errf.read_text()
            assert f"launch.sh: parse broker {expect}" in text, text
            assert ("SIGSYS" in text) == (sig == signal.SIGSYS), text
            # and it serves again, as the app uid would use it
            r = subprocess.run(["setpriv", "--reuid=10001", "--regid=10001", "--clear-groups", "--", sys.executable, "-I", "-c",
                                "import socket,sys\ns=socket.socket(socket.AF_UNIX); s.settimeout(5); s.connect(sys.argv[1]); print('CONNECTED')",
                                str(d / "run" / "parse.sock")], capture_output=True, text=True, timeout=30)
            assert r.stdout.strip() == "CONNECTED", r
        finally:
            launcher.kill()
            launcher.wait()


# ---- T-432: signal names and the separate SIGSYS limiter ----
@pytest.fixture
def fresh_sigsys():
    pb._sigsys_state.update(start=float("-inf"), suppressed=0)
    yield
    pb._sigsys_state.update(start=float("-inf"), suppressed=0)


def _run_dying_worker(tmp_path, code: str, failure=None):
    script = tmp_path / "w.py"
    script.write_text(code)
    hdr = {"kind": "pdf", "max_pages": 1, "max_page_chars": 1, "max_file_chars": 1}
    fd = os.open(os.devnull, os.O_RDONLY)
    try:
        return pb.run_worker(hdr, fd, worker=str(script), wall_timeout=10, max_output=1000, failure=failure)
    finally:
        os.close(fd)


def test_signal_name_known_unknown_and_nonnegative():
    assert pb.signal_name(-31) == "SIGSYS" and pb.signal_name(-9) == "SIGKILL"
    assert pb.signal_name(-250) == "signal 250"
    assert pb.signal_name(1) is None and pb.signal_name(0) is None and pb.signal_name(None) is None


def test_worker_killed_by_signal_reports_its_name_without_its_own_log_line(tmp_path, capsys, fresh_log_budget, fresh_sigsys):
    failure = {}
    assert _run_dying_worker(tmp_path, "import os, signal\nos.kill(os.getpid(), signal.SIGTERM)\n", failure) is None
    assert failure == {"signal": "SIGTERM"}
    assert "killed by" not in capsys.readouterr().err  # T-437: the caller writes the one line


def test_killed_worker_spends_one_shared_budget_line_with_the_signal_name(tmp_path, capsys, fresh_log_budget, fresh_sigsys):
    bad = tmp_path / "kill_worker.py"
    bad.write_text("import os, signal\nos.kill(os.getpid(), signal.SIGTERM)\n")
    b = start(tmp_path, worker=str(bad))
    try:
        for _ in range(12):
            assert json.loads(ask(b.path, frame(GOOD))) == FAILED
    finally:
        b.close()
    err = capsys.readouterr().err
    lines = [ln for ln in err.splitlines() if ln.startswith("parse_broker:") and "suppressed" not in ln]
    assert len(lines) == pb._QUIET_LOG_MAX == 5, err  # one line per killed worker, not two
    assert all("a worker failed" in ln and "(killed by SIGTERM)" in ln for ln in lines), err
    assert str(tmp_path) not in err


def test_normal_nonzero_exit_logs_no_signal_line(tmp_path, capsys, fresh_log_budget, fresh_sigsys):
    assert _run_dying_worker(tmp_path, "raise SystemExit(3)\n") is None
    assert "killed by" not in capsys.readouterr().err


def test_sigsys_is_logged_outside_the_quiet_budget_once_per_window(monkeypatch, capsys, fresh_log_budget, fresh_sigsys):
    for _ in range(pb._QUIET_LOG_MAX + 3):  # exhaust the shared budget first
        pb.log_limited("flood")
    capsys.readouterr()
    clock = [1000.0]
    monkeypatch.setattr(pb.time, "monotonic", lambda: clock[0])
    pb.log_sigsys("worker killed by SIGSYS")
    pb.log_sigsys("worker killed by SIGSYS")
    pb.log_sigsys("worker killed by SIGSYS")
    out = capsys.readouterr().err
    assert out.count("worker killed by SIGSYS") == 1 and "suppressed" not in out  # shared budget did not hide the first
    clock[0] += pb._SIGSYS_WINDOW + 1
    pb.log_sigsys("worker killed by SIGSYS")
    assert "(2 similar suppressed)" in capsys.readouterr().err


def test_a_real_sigsys_death_reaches_the_sigsys_limiter(tmp_path, capsys, fresh_log_budget, fresh_sigsys):
    for _ in range(pb._QUIET_LOG_MAX + 1):
        pb.log_limited("flood")
    capsys.readouterr()
    assert _run_dying_worker(tmp_path, "import os, signal\nos.kill(os.getpid(), signal.SIGSYS)\n") is None
    err = capsys.readouterr().err
    assert "worker killed by SIGSYS" in err and "seccomp" in err


# ---- T-433: stale kill requests, killer setup failure, worker reaped elsewhere, failure-less callers ----
def _drain(k, timeout=5.0):
    marker = pb._KillRequest(0)
    marker.cancelled = True
    k.queue.put(marker)
    assert marker.done.wait(timeout)


def test_a_kill_request_that_timed_out_is_skipped_by_the_killer_thread(monkeypatch):
    k = pb._Killer(os.getuid())  # setresuid(-1, own uid, -1) is always allowed, so the thread is usable
    assert k.error is None
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True)
    try:
        stall = pb._KillRequest(0)
        stall.cancelled = True
        stall.lock.acquire()  # the thread blocks on this item, as if starved
        k.queue.put(stall)
        monkeypatch.setattr(pb, "_KILL_WAIT", 0.05)
        assert k.kill(child.pid) is False  # gave up waiting
        stall.lock.release()
        _drain(k)
        assert child.poll() is None, "a cancelled request must not be sent later (its pgid could be reused)"
        monkeypatch.setattr(pb, "_KILL_WAIT", 5.0)
        assert k.kill(child.pid) is True  # the same thread still serves fresh requests
        assert child.wait(5) == -signal.SIGKILL
    finally:
        if child.poll() is None:
            child.kill()
            child.wait()


def test_killer_thread_setup_failure_is_logged_once_and_kills_fail(monkeypatch, capsys, fresh_log_budget):
    monkeypatch.setattr(pb, "_SYS_SETRESUID", -1)  # an invalid syscall number: ENOSYS, and the thread's euid is unchanged
    monkeypatch.setattr(pb, "_killers", {})
    uid = os.getuid()
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True)
    try:
        k = pb._killer_for(uid)
        assert k.error is not None
        assert k.kill(child.pid) is False and pb._killer_for(uid) is k and k.kill(child.pid) is False
        assert child.poll() is None  # never signalled
    finally:
        child.kill()
        child.wait()
    err = capsys.readouterr().err
    assert err.count("killer thread setup failed") == 1, err  # once per uid: the failed killer is cached


def test_a_worker_reaped_elsewhere_is_not_signalled_and_its_output_is_discarded(tmp_path, monkeypatch, capsys,
                                                                                    fresh_log_budget):
    procs, killed = [], []
    real_popen, real_killpg = pb.subprocess.Popen, os.killpg

    def popen(*a, **kw):
        procs.append(real_popen(*a, **kw))
        return procs[-1]

    def waitid(*a):
        raise ChildProcessError

    monkeypatch.setattr(pb.subprocess, "Popen", popen)
    monkeypatch.setattr(pb.os, "waitid", waitid)
    monkeypatch.setattr(pb.os, "killpg", lambda pgid, sig: killed.append(pgid))
    out = _run_dying_worker(tmp_path, "print('{\"ok\": true}')\n", {})
    monkeypatch.setattr(pb.os, "killpg", real_killpg)
    assert len(procs) == 1
    assert procs[0].returncode is not None, "Popen must never waitpid() a pid that may since belong to another worker"
    os.waitpid(procs[0].pid, 0)  # the test reaps it itself (it really was never reaped)
    assert out is None  # exit status unknown, so the output is never trusted
    assert killed == []
    assert "worker was reaped elsewhere" in capsys.readouterr().err


def test_a_caller_without_failure_still_gets_the_signal_name_logged(tmp_path, capsys, fresh_log_budget, fresh_sigsys):
    assert _run_dying_worker(tmp_path, "import os, signal\nos.kill(os.getpid(), signal.SIGTERM)\n") is None
    assert "worker killed by SIGTERM" in capsys.readouterr().err


# ---- T-438: ECHILD at the final reap fails closed ----
def test_echild_at_the_final_reap_discards_the_output(tmp_path, monkeypatch, capsys, fresh_log_budget):
    procs = []
    real_popen, real_waitpid = pb.subprocess.Popen, os.waitpid

    def popen(*a, **kw):
        procs.append(real_popen(*a, **kw))
        return procs[-1]

    def waitpid(pid, flags):
        if procs and pid == procs[0].pid:
            real_waitpid(pid, 0)  # someone else reaps it first
            raise ChildProcessError
        return real_waitpid(pid, flags)

    monkeypatch.setattr(pb.subprocess, "Popen", popen)
    monkeypatch.setattr(pb.os, "waitpid", waitpid)
    out = _run_dying_worker(tmp_path, "print('{\"ok\": true}')\n", {})
    assert out is None  # Popen.wait would have reported 0 here and trusted the output
    assert procs[0].returncode is not None
    assert "worker was reaped elsewhere" in capsys.readouterr().err


def test_final_reap_keeps_real_exit_codes(tmp_path, fresh_log_budget):
    assert _run_dying_worker(tmp_path, "print('{\"ok\": true}')\n", {}) == b'{"ok": true}\n'
    failure = {}
    assert _run_dying_worker(tmp_path, "import os, signal\nos.kill(os.getpid(), signal.SIGTERM)\n", failure) is None
    assert failure == {"signal": "SIGTERM"}
