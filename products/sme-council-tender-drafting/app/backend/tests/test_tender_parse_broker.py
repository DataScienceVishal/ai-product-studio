"""T-403 (security gate L1): the parse broker protocol, the app-side client and the no-capabilities launcher chain."""
import array
import json
import os
import pwd
import shutil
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
            s.sendmsg([payload], anc)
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
        assert json.loads(ask(b.path, frame(GOOD))) == FAILED  # refused while the one slot is busy
        t.join()
        assert res == [{"ok": True}]
        assert json.loads(ask(b.path, frame(GOOD))) == {"ok": True}  # and the slot comes back
    finally:
        b.close()


# ---------- the app-side client ----------

def test_broker_down_is_parse_failed_and_never_runs_the_worker_in_process(monkeypatch, tmp_path):
    monkeypatch.setenv("PARSE_BROKER_SOCKET", str(tmp_path / "nothing.sock"))
    monkeypatch.delenv("PARSE_WORKER_UID", raising=False)
    monkeypatch.setattr(ingest.subprocess, "Popen", lambda *a, **k: pytest.fail("fell back to a direct worker"))
    assert ingest.run_worker("txt", TEXT, 60) == FAILED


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
    assert ingest.run_worker("txt", TEXT, 60) == FAILED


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


# ---------- as root: the real launcher chain (skipped elsewhere) ----------

def _have_users():
    try:
        return pwd.getpwuid(10001) and pwd.getpwuid(10002) and shutil.which("setpriv")
    except KeyError:
        return False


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
                  "env_has_key": "STUDIO_PROBE_SECRET" in os.environ,
                  "ids": ingest.worker_ids()}))
"""


@pytest.fixture
def open_tmp():
    """A world-traversable scratch directory (pytest's own tmp_path is 0700, which uids 10001 and 10002 cannot enter)."""
    import tempfile
    d = Path(tempfile.mkdtemp(prefix="tender-launch-"))
    os.chmod(d, 0o755)
    yield d
    shutil.rmtree(d, ignore_errors=True)


@pytest.mark.skipif(os.geteuid() != 0 or not _have_users(), reason="needs root, setpriv and uids 10001 and 10002")
def test_launch_sh_leaves_the_app_with_no_capabilities_and_the_worker_as_10002(open_tmp):
    tmp_path = open_tmp
    d = tmp_path / "run"
    probe = tmp_path / "probe.py"
    probe.write_text(PROBE)
    os.chmod(tmp_path, 0o755)
    os.chmod(probe, 0o644)
    env = {**os.environ, "TENDER_PARSE_DIR": str(d), "TENDER_PARSE_BROKER": pb.__file__, "PYTHONPATH": str(BACKEND),
           "PYTHONDONTWRITEBYTECODE": "1", "STUDIO_PROBE_SECRET": "x"}
    for k in ("PARSE_WORKER_UID", "PARSE_BROKER_SOCKET"):
        env.pop(k, None)
    r = subprocess.run(["sh", str(APP_DIR / "launch.sh"), sys.executable, str(probe)], env=env, capture_output=True, text=True, timeout=60, cwd=str(BACKEND))
    try:
        assert r.returncode == 0, r.stderr
        out = json.loads(r.stdout.strip().splitlines()[-1])
        zero = "0" * 16
        assert out["uid"] == 10001 and out["nnp"] == "1" and out["escaped"] is False
        assert out["cap"] == {k: zero for k in ("CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb")}
        assert out["ok"] is True and out["worker"]["uid"] == 10002
        assert out["ids"] == [10002, 10002]
        st = os.stat(d)
        assert (st.st_uid, st.st_gid, oct(st.st_mode & 0o7777)) == (10002, 10001, "0o2750")
        sk = os.stat(d / "parse.sock")
        assert (sk.st_uid, sk.st_gid, oct(sk.st_mode & 0o777)) == (10002, 10001, "0o660")
        ps = subprocess.run(["ps", "-eo", "user,args"], capture_output=True, text=True).stdout
        assert [l for l in ps.splitlines() if str(d) in l and l.startswith("parser")]  # broker and its loop run as parser
        assert not [l for l in ps.splitlines() if str(d) in l and l.startswith("root")]  # no lingering root process
    finally:
        subprocess.run(["pkill", "-f", str(d / "parse.sock")])


@pytest.mark.skipif(os.geteuid() != 0 or not _have_users(), reason="needs root, setpriv and uids 10001 and 10002")
def test_other_uids_cannot_reach_the_broker_and_its_environment_is_empty(open_tmp):
    d = open_tmp / "run"
    env = {**os.environ, "TENDER_PARSE_DIR": str(d), "TENDER_PARSE_BROKER": pb.__file__, "STUDIO_PROBE_SECRET": "x"}
    app = open_tmp / "other.py"
    app.write_text("import socket, sys\ns = socket.socket(socket.AF_UNIX)\n"
                   "try:\n    s.connect(sys.argv[1]); print('connected')\nexcept PermissionError:\n    print('denied')\n")
    os.chmod(app, 0o644)
    launcher = subprocess.Popen(["sh", str(APP_DIR / "launch.sh"), "sleep", "30"], env=env, stderr=subprocess.PIPE)
    try:
        for _ in range(100):
            if (d / "parse.sock").exists():
                break
            time.sleep(0.1)
        out = subprocess.run(["setpriv", "--reuid=65534", "--regid=65534", "--clear-groups", "--", sys.executable, str(app), str(d / "parse.sock")],
                             capture_output=True, text=True, timeout=30)
        assert out.stdout.strip() == "denied", out
        pid = subprocess.check_output(["pgrep", "-f", f"parse_broker.py {d}/parse.sock"], text=True).split()[-1]
        names = {e.split(b"=", 1)[0] for e in open(f"/proc/{pid}/environ", "rb").read().split(b"\0") if e}
        assert names <= {b"PATH", b"PWD", b"OLDPWD", b"_"}, names  # no AI key, no database URL, nothing of the app's environment
        assert "NoNewPrivs:\t1" in open(f"/proc/{pid}/status").read()
        assert "CapBnd:\t0000000000000000" in open(f"/proc/{pid}/status").read()
    finally:
        launcher.kill()
        launcher.wait()
        subprocess.run(["pkill", "-f", str(d / "parse.sock")])
