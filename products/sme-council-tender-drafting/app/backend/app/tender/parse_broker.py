"""Parse broker (T-403, security gate L1). A long-lived process that runs as its own uid (10003, app/launch.sh starts it)
holding only CAP_SETUID and CAP_SETGID (permitted and effective, ambient cleared at start) and starts one short-lived parse worker per request, so the app process never needs
CAP_SETUID or CAP_SETGID. Standard library only; run by absolute path with `python -I`:

    python -I parse_broker.py <socket-path> <allowed-peer-uid> <worker-uid> <worker-gid>

Protocol, one request per connection on a unix stream socket:
  request  one sendmsg: 4-byte big-endian length N, then N bytes of JSON {"kind","max_pages","max_page_chars","max_file_chars"},
           with exactly ONE file descriptor attached (SCM_RIGHTS): the read-only, already-open upload. No path is ever sent.
  reply    4-byte big-endian length, then that many bytes: the worker's stdout (one JSON object) or, for any failure,
           {"ok": false, "code": "parse_failed"}.
The broker serves only SO_PEERCRED uid == <allowed-peer-uid>, validates every field strictly, bounds concurrent workers and
connections, puts a timeout on every socket read, and enforces the worker's wall-clock and output limits itself. A hostile or
broken peer gets a refusal or a closed socket; it cannot crash or hang the broker."""
from __future__ import annotations

import array
import errno
import json
import os
import queue
import select
import signal
import socket
import struct
import subprocess
import sys
import threading
import time

WORKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parse_worker.py")
MAX_HEADER = 512
KINDS = ("pdf", "docx", "txt")
LIMITS = {"max_pages": (1, 1000), "max_page_chars": (1, 1_000_000), "max_file_chars": (1, 20_000_000)}
RECV_TIMEOUT = 5.0  # seconds for each read from a peer
REQUEST_DEADLINE = 10.0  # seconds, in total, to receive the whole request header
WALL_TIMEOUT = 45  # same as ingest.WALL_TIMEOUT_SECONDS
MAX_OUTPUT = 40 * 1024 * 1024  # same as ingest.MAX_WORKER_OUTPUT
MAX_WORKERS = 2  # concurrent workers (each may use 512 MiB; the container has 1 GiB); the app's own slot count is not higher
MAX_CONNECTIONS = 16
FAILED = json.dumps({"ok": False, "code": "parse_failed"}).encode()
BUSY = json.dumps({"ok": False, "code": "busy"}).encode()
_MAX_FDS = 4  # room to receive (and close) extra descriptors a hostile peer attaches


def log(message: str) -> None:
    """One line on stderr (the container log). Never document text, never a secret: the environment is empty."""
    try:
        print(f"parse_broker: {message}", file=sys.stderr, flush=True)
    except OSError:
        pass


_QUIET_LOG_MAX, _QUIET_LOG_WINDOW = 5, 60.0  # at most 5 peer-behaviour lines per minute: a peer cannot flood the log
_quiet_state = {"start": 0.0, "count": 0}
_quiet_lock = threading.Lock()


def log_limited(message: str) -> None:
    """log(), but dropping lines beyond _QUIET_LOG_MAX per _QUIET_LOG_WINDOW seconds. For events a peer can trigger at will."""
    now = time.monotonic()
    with _quiet_lock:
        if now - _quiet_state["start"] >= _QUIET_LOG_WINDOW:
            _quiet_state["start"], _quiet_state["count"] = now, 0
        _quiet_state["count"] += 1
        if _quiet_state["count"] > _QUIET_LOG_MAX:
            return
    log(message)


_SIGSYS_WINDOW = 60.0  # T-435/T-432: SIGSYS (seccomp kill) has its own limiter, outside the shared quiet budget
_sigsys_state = {"start": float("-inf"), "suppressed": 0}
_sigsys_lock = threading.Lock()


def signal_name(returncode: int) -> str | None:
    """Name of the signal that killed a worker (negative returncode), else None. Unknown numbers get 'signal N'."""
    if returncode is None or returncode >= 0:
        return None
    try:
        return signal.Signals(-returncode).name
    except ValueError:
        return f"signal {-returncode}"


def log_sigsys(message: str) -> None:
    """One line per _SIGSYS_WINDOW with the count of lines suppressed since the last one. A SIGSYS death means the seccomp filter
    killed the worker, i.e. a document got code execution: it must never be hidden by the shared 5/min budget."""
    now = time.monotonic()
    with _sigsys_lock:
        if now - _sigsys_state["start"] < _SIGSYS_WINDOW:
            _sigsys_state["suppressed"] += 1
            return
        suppressed, _sigsys_state["suppressed"], _sigsys_state["start"] = _sigsys_state["suppressed"], 0, now
    log(message + (f" ({suppressed} similar suppressed)" if suppressed else ""))


def make_undumpable() -> None:
    """prctl(PR_SET_DUMPABLE, 0): /proc/<pid>/mem and /proc/<pid>/fd of the broker are closed to everyone but root."""
    if not sys.platform.startswith("linux"):
        return
    import ctypes
    if ctypes.CDLL(None, use_errno=True).prctl(4, 0, 0, 0, 0) != 0:
        raise OSError(ctypes.get_errno(), "prctl(PR_SET_DUMPABLE, 0) refused")


def clear_ambient_capabilities() -> None:
    """prctl(PR_CAP_AMBIENT=47, PR_CAP_AMBIENT_CLEAR_ALL=4): empty the ambient set. launch.sh gives the broker CAP_SETUID and
    CAP_SETGID as ambient capabilities; a uid change that never passes through 0 (Popen(user=10002)) keeps them and ambient
    capabilities survive execve, so without this a worker would start with both. The permitted and effective sets are untouched,
    so the broker can still switch uid for its children, and a worker's execve starts with zero capabilities from the kernel."""
    if not sys.platform.startswith("linux"):
        return
    import ctypes
    if ctypes.CDLL(None, use_errno=True).prctl(47, 4, 0, 0, 0) != 0:
        raise OSError(ctypes.get_errno(), "prctl(PR_CAP_AMBIENT_CLEAR_ALL) refused")


# ---- seccomp: the broker may switch uid/gid only to the worker's ids (T-407, security gate T-403 L3) ----
# CAP_SETUID does not limit WHICH uid a process may take, so code execution inside the broker could setresuid(0,0,0) and own
# root's files in the container. This classic-BPF filter (no dependency) allows the uid/gid-changing syscalls only when every
# id argument (low 32 bits) is the worker's id or -1 (unchanged), and setgroups only with size 0, which is exactly what
# CPython's Popen(user=, group=, extra_groups=[]) does in the child (setgroups(0), setregid, setreuid).
# A disallowed uid/gid change KILLS the process (SECCOMP_RET_KILL_PROCESS, SIGSYS, label "idkill", T-429): a legitimate broker
# never makes one, so a hit means the broker is compromised and dying is the safe answer. setfsuid/setfsgid never report
# failure through errno (libc returns the previous id), so an error return could not even be noticed by a caller; killing
# is the only reliable refusal for them. Everything else stays non-fatal: unshare, setns and clone(CLONE_NEWUSER) return
# EPERM ("deny"), clone3 returns ENOSYS ("enosys") so glibc/CPython fall back to clone, x32 numbers return EPERM.
# launch.sh runs the broker in a sh loop that restarts it after one second, so a kill costs a restart, not the container.
AUDIT_ARCH_X86_64 = 0xC000003E
_BPF_LD_W_ABS, _BPF_JEQ_K, _BPF_JSET_K, _BPF_RET_K = 0x20, 0x15, 0x45, 0x06
SECCOMP_RET_KILL_PROCESS, SECCOMP_RET_ALLOW = 0x80000000, 0x7FFF0000
SECCOMP_RET_EPERM = 0x00050000 | 1  # SECCOMP_RET_ERRNO | EPERM
SECCOMP_RET_ENOSYS = 0x00050000 | 38  # SECCOMP_RET_ERRNO | ENOSYS
_CLONE_NEWUSER = 0x10000000
_NR_CLONE, _NR_UNSHARE, _NR_SETNS, _NR_CLONE3 = 56, 272, 308, 435
_X32_BIT = 0x40000000
_UID_CALLS = {105: 1, 113: 2, 117: 3, 122: 1}  # setuid, setreuid, setresuid, setfsuid: syscall number -> id arguments
_GID_CALLS = {106: 1, 114: 2, 119: 3, 123: 1}  # setgid, setregid, setresgid, setfsgid
_SETGROUPS = 116


def build_seccomp_filter(uid: int | None, gid: int | None) -> list[tuple[int, int, int, int]]:
    """The BPF program as (code, jt, jf, k) tuples. uid/gid None means the broker never switches: only -1 is allowed."""
    prog: list[list] = []  # [code, jt_label, jf_label, k]; labels resolved below
    labels: dict[str, int] = {}

    def op(code, k, jt=None, jf=None):
        prog.append([code, jt, jf, k])

    def label(name):
        labels[name] = len(prog)

    op(_BPF_LD_W_ABS, 4)  # seccomp_data.arch
    op(_BPF_JEQ_K, AUDIT_ARCH_X86_64, None, "kill")
    op(_BPF_LD_W_ABS, 0)  # seccomp_data.nr
    op(_BPF_JSET_K, _X32_BIT, "deny", None)  # x32 shares the arch value; refuse it
    op(_BPF_JEQ_K, _SETGROUPS, "setgroups", None)
    # A user namespace would bypass the id checks below (the broker, holding CAP_SETUID/CAP_SETGID in the parent namespace,
    # could write a uid_map/gid_map that turns an allowed inner id into any outer gid or non-root uid). The broker and its
    # workers need no namespaces: refuse unshare and setns, clone with CLONE_NEWUSER, and make clone3 (whose flags live in
    # user memory the filter cannot read) answer ENOSYS so glibc and CPython fall back to clone/fork.
    op(_BPF_JEQ_K, _NR_UNSHARE, "deny", None)
    op(_BPF_JEQ_K, _NR_SETNS, "deny", None)
    op(_BPF_JEQ_K, _NR_CLONE3, "enosys", None)
    op(_BPF_JEQ_K, _NR_CLONE, "clone", None)
    calls = [(nr, n, uid) for nr, n in _UID_CALLS.items()] + [(nr, n, gid) for nr, n in _GID_CALLS.items()]
    for nr, n, _ in calls:
        op(_BPF_JEQ_K, nr, f"call{nr}", None)
    op(_BPF_RET_K, SECCOMP_RET_ALLOW)
    label("clone")
    op(_BPF_LD_W_ABS, 16)  # args[0] low 32 bits = flags
    op(_BPF_JSET_K, _CLONE_NEWUSER, "deny", "allow")
    label("setgroups")
    op(_BPF_LD_W_ABS, 16)  # args[0] low 32 bits = size
    op(_BPF_JEQ_K, 0, "allow", "idkill")
    for nr, n, ident in calls:
        label(f"call{nr}")
        for i in range(n):
            op(_BPF_LD_W_ABS, 16 + 8 * i)
            if ident is None:
                op(_BPF_JEQ_K, 0xFFFFFFFF, f"c{nr}_{i}", "idkill")
            else:
                op(_BPF_JEQ_K, ident, f"c{nr}_{i}", None)
                op(_BPF_JEQ_K, 0xFFFFFFFF, f"c{nr}_{i}", "idkill")
            label(f"c{nr}_{i}")
        op(_BPF_RET_K, SECCOMP_RET_ALLOW)
    label("allow")
    op(_BPF_RET_K, SECCOMP_RET_ALLOW)
    label("deny")
    op(_BPF_RET_K, SECCOMP_RET_EPERM)
    label("enosys")
    op(_BPF_RET_K, SECCOMP_RET_ENOSYS)
    label("kill")
    op(_BPF_RET_K, SECCOMP_RET_KILL_PROCESS)
    label("idkill")
    op(_BPF_RET_K, SECCOMP_RET_KILL_PROCESS)
    out = []
    for idx, (code, jt, jf, k) in enumerate(prog):
        def off(name):
            if name is None:
                return 0
            d = labels[name] - idx - 1
            if not 0 <= d <= 255:
                raise ValueError("seccomp jump out of range")
            return d
        out.append((code, off(jt), off(jf), k))
    return out


def install_seccomp(uid: int | None, gid: int | None) -> bool:
    """Install the filter on the calling thread (inherited by threads and children started afterwards). Returns False
    without installing on a machine that is not x86_64 (defence in depth only there); raises OSError on x86_64 if it cannot."""
    import platform
    if not sys.platform.startswith("linux") or platform.machine() not in ("x86_64", "AMD64"):
        log(f"seccomp uid filter skipped (not Linux x86_64: {platform.machine()})")
        return False
    import ctypes
    insns = build_seccomp_filter(uid, gid)
    arr = (ctypes.c_ubyte * (8 * len(insns)))()
    for i, (code, jt, jf, k) in enumerate(insns):
        struct.pack_into("=HBBI", arr, 8 * i, code, jt, jf, k)

    class SockFprog(ctypes.Structure):
        _fields_ = [("len", ctypes.c_ushort), ("filter", ctypes.c_void_p)]
    prog = SockFprog(len(insns), ctypes.addressof(arr))
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(38, 1, 0, 0, 0) != 0:  # PR_SET_NO_NEW_PRIVS (already set by launch.sh; a filter needs it)
        raise OSError(ctypes.get_errno(), "prctl(PR_SET_NO_NEW_PRIVS) refused")
    if libc.prctl(22, 2, ctypes.byref(prog), 0, 0) != 0:  # PR_SET_SECCOMP, SECCOMP_MODE_FILTER
        raise OSError(ctypes.get_errno(), "prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER) refused")
    return True


def _frame(payload: bytes) -> bytes:
    return struct.pack(">I", len(payload)) + payload


def read_request(conn: socket.socket) -> tuple[dict, int] | None:
    """(validated header, upload fd) or None. Closes every descriptor it does not return."""
    fds: list[int] = []
    deadline = time.monotonic() + REQUEST_DEADLINE
    try:
        data, anc, flags, _ = conn.recvmsg(4 + MAX_HEADER, socket.CMSG_SPACE(_MAX_FDS * 4))
        for level, kind, payload in anc:
            if level == socket.SOL_SOCKET and kind == socket.SCM_RIGHTS:
                arr = array.array("i")
                arr.frombytes(payload[: len(payload) - (len(payload) % arr.itemsize)])
                fds.extend(arr)
        if flags & (socket.MSG_CTRUNC | socket.MSG_TRUNC) or len(fds) != 1 or len(data) < 4:
            return None
        (n,) = struct.unpack(">I", data[:4])
        if n == 0 or n > MAX_HEADER:
            return None
        body = data[4:]
        while len(body) < n:  # a stream may deliver the body in pieces; the descriptor came with the first
            left = deadline - time.monotonic()
            if left <= 0:
                return None
            conn.settimeout(min(RECV_TIMEOUT, left))
            more = conn.recv(n - len(body))
            if not more:
                return None
            body += more
        if len(body) != n:
            return None
        header = _validate(json.loads(body))
        if header is None:
            return None
        fd, fds = fds[0], []
        return header, fd
    except (OSError, ValueError, UnicodeDecodeError, RecursionError):  # includes socket.timeout
        return None
    finally:
        for fd in fds:
            os.close(fd)


def _validate(h) -> dict | None:
    if not isinstance(h, dict) or set(h) != {"kind", "max_pages", "max_page_chars", "max_file_chars"}:
        return None
    if h["kind"] not in KINDS:
        return None
    for key, (lo, hi) in LIMITS.items():
        v = h[key]
        if not isinstance(v, int) or isinstance(v, bool) or not lo <= v <= hi:
            return None
    return h


_SYS_SETRESUID = 117  # x86_64 (the seccomp filter is x86_64 only)
_KILL_WAIT = 5.0  # seconds to wait for the killer thread; every wait in run_worker is bounded
_REAP_GRACE = 5.0  # seconds past the wall clock before run_worker gives up on a worker it could not kill


class _Killer:
    """A broker thread that signals worker process groups.

    The broker (uid 10003, no CAP_KILL) cannot signal a worker (uid 10002), and a helper process running as the worker uid could
    be stopped by the worker itself (same uid). So this thread changes ONLY its own effective uid to the worker's, with a raw
    setresuid(-1, uid, -1) syscall: glibc's setresuid wrapper would broadcast the change to every thread. Its real and saved uid
    stay 10003, so a uid-10002 worker cannot signal or ptrace it (kill checks the target's real and saved uid), while its
    effective uid lets killpg() reach the worker. The seccomp filter allows exactly (-1, worker_uid, -1). The thread never
    switches back; it need not."""

    def __init__(self, uid: int):
        self.uid, self.tid, self.error = uid, None, None
        self.queue: queue.Queue = queue.Queue()
        ready = threading.Event()
        threading.Thread(target=self._run, args=(ready,), daemon=True, name="parse-broker-killer").start()
        ready.wait(_KILL_WAIT)

    def _run(self, ready: threading.Event) -> None:
        import ctypes
        self.tid = threading.get_native_id()
        libc = ctypes.CDLL(None, use_errno=True)
        if libc.syscall(_SYS_SETRESUID, ctypes.c_long(-1), ctypes.c_long(self.uid), ctypes.c_long(-1)) != 0:
            self.error = ctypes.get_errno()
            # Logged once, unrated (T-433): every later kill through this thread fails, and kill() callers log only the
            # rate-limited "worker killer thread failed", which would hide the cause.
            log(f"killer thread setup failed ({errno.errorcode.get(self.error, self.error)}); workers cannot be killed")
        ready.set()
        while True:
            item = self.queue.get()
            try:
                with item.lock:
                    # A request whose caller gave up (kill() timed out) is skipped: its pgid may since have been reaped
                    # and reused by another worker (T-433). Checked under the item lock, so it cannot be cancelled mid-kill.
                    if item.cancelled or self.error is not None:
                        continue
                    os.killpg(item.pgid, signal.SIGKILL)
                    item.ok = True
            except OSError as exc:
                log_limited(f"worker group kill failed ({errno.errorcode.get(exc.errno, exc.errno)})")
            finally:
                item.done.set()

    def kill(self, pgid: int) -> bool:
        item = _KillRequest(pgid)
        self.queue.put(item)
        item.done.wait(_KILL_WAIT)
        with item.lock:
            if not item.done.is_set():
                item.cancelled = True  # the thread will skip it if it ever gets there
            return item.ok


class _KillRequest:
    """One queued killpg. `lock` makes "skip if cancelled, else kill" in the thread atomic against kill()'s cancel."""

    def __init__(self, pgid: int):
        self.pgid, self.ok, self.cancelled = pgid, False, False
        self.lock = threading.Lock()
        self.done = threading.Event()


_killers: dict[int, _Killer] = {}
_killers_lock = threading.Lock()


def _killer_for(uid: int) -> _Killer:
    with _killers_lock:
        if uid not in _killers:
            _killers[uid] = _Killer(uid)
        return _killers[uid]


def _kill_group(proc: subprocess.Popen, ids: tuple[int, int] | None, reap: threading.Lock,
                gone: threading.Event | None = None) -> None:
    """SIGKILL the worker's whole process group (it is its own session leader, so pgid == proc.pid), grandchildren included.

    With worker ids the signal is sent by the killer thread (see _Killer); without them (tests, dev) the broker owns the worker.

    Race: the pgid is only safe to signal while the leader is unreaped (a zombie leader keeps its pid, so it cannot be reused).
    `reap` serialises this check against the single place that reaps (proc.wait), so the timer thread firing while the main
    thread finishes cannot signal a recycled pid."""
    with reap:
        if proc.returncode is not None or (gone is not None and gone.is_set()):
            return  # reaped (or reaped elsewhere, see _wait_without_reaping): the pgid may already be someone else's
        try:
            if ids is None:
                os.killpg(proc.pid, signal.SIGKILL)
            elif not _killer_for(ids[0]).kill(proc.pid):
                log_limited("worker killer thread failed")
        except OSError as exc:
            log_limited(f"cannot kill the worker group ({type(exc).__name__})")
            try:
                proc.kill()
            except OSError:
                pass


def _wait_without_reaping(proc: subprocess.Popen, deadline: float, gone: threading.Event, reap: threading.Lock) -> bool:
    """Wait until the worker has exited, leaving it as an unreaped zombie (waitid WNOWAIT) so its pid, which is also its
    process group id, stays reserved until _kill_group has had its chance. False if the deadline passes first.

    ChildProcessError means something else already reaped the worker, so its pid may be reused: set `gone` (under the reap
    lock, so the timer thread cannot be mid-check) and _kill_group will not signal it; run_worker then fails closed (T-433)."""
    while True:
        try:
            if os.waitid(os.P_PID, proc.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None:
                return True
        except ChildProcessError:
            with reap:
                gone.set()
                # Mark it reaped so Popen.__del__ / subprocess._cleanup never waitpid() a pid that may now be a sibling
                # worker's (that would reap the sibling's WNOWAIT zombie and free its pgid).
                proc.returncode = -int(signal.SIGKILL)
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.01)


def _reap(proc: subprocess.Popen, gone: threading.Event, timeout: float) -> bool:
    """Reap the worker ourselves instead of proc.wait(): Popen turns ECHILD into returncode 0, which would make the output of
    a worker reaped elsewhere look like a success. On ECHILD set `gone` and a non-zero returncode so run_worker fails closed
    and Popen never waits on the pid again (T-438). Call with the reap lock held. False if it is still running at timeout."""
    deadline = time.monotonic() + timeout
    while True:
        try:
            pid, status = os.waitpid(proc.pid, os.WNOHANG)
        except ChildProcessError:
            gone.set()
            proc.returncode = -int(signal.SIGKILL)
            return True
        if pid == proc.pid:
            proc.returncode = os.waitstatus_to_exitcode(status)
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.01)


def run_worker(header: dict, fd: int, *, worker: str, wall_timeout: float, max_output: int,
               ids: tuple[int, int] | None = None, failure: dict | None = None) -> bytes | None:
    """Run one worker (env empty, stdin the upload) and return its stdout, or None on failure, timeout or oversize output.
    A non-SIGSYS death by signal is not logged here: its name goes into `failure["signal"]` so the caller can put it on its
    single failure line (T-437, one shared-budget line per failed worker). Without `failure` the name is logged here through
    log_limited instead, so no caller can drop it (T-433)."""
    args = [sys.executable, "-I", worker, header["kind"], str(header["max_pages"]), str(header["max_page_chars"]),
            str(header["max_file_chars"])]
    extra = {"user": ids[0], "group": ids[1], "extra_groups": []} if ids is not None else {}  # needs CAP_SETUID and CAP_SETGID
    proc = subprocess.Popen(args, env={}, cwd="/", stdin=fd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            close_fds=True, start_new_session=True, **extra)
    reap = threading.Lock()
    gone = threading.Event()  # set if the worker was reaped outside proc.wait (ChildProcessError)
    timer = threading.Timer(wall_timeout, _kill_group, (proc, ids, reap, gone))
    timer.start()
    chunks: list[bytes] = []
    size = 0
    deadline = time.monotonic() + wall_timeout + _REAP_GRACE  # the timer kills at wall_timeout; this only bounds a failed kill
    try:
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                return None
            if not select.select([proc.stdout], [], [], min(left, 0.5))[0]:
                continue
            chunk = os.read(proc.stdout.fileno(), 1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > max_output:
                return None
            chunks.append(chunk)
        if not _wait_without_reaping(proc, deadline, gone, reap):
            return None
    finally:
        timer.cancel()
        _kill_group(proc, ids, reap, gone)  # also the worker's children: they share its process group
        if not gone.is_set():
            with reap:
                if not _reap(proc, gone, _KILL_WAIT):
                    log_limited("worker could not be reaped; giving up on it")
        proc.stdout.close()
    if gone.is_set():
        log_limited("worker was reaped elsewhere; result discarded")
        return None  # exit status unknown (Popen would report 0 on ECHILD), so never trust the output
    if proc.returncode is not None and proc.returncode < 0:
        name = signal_name(proc.returncode)
        if proc.returncode == -int(signal.SIGSYS):
            log_sigsys(f"worker killed by {name}: seccomp filter hit, treat as code execution in the worker")
        elif failure is not None:
            failure["signal"] = name
        else:  # a caller without `failure` still gets the name logged (T-433)
            log_limited(f"worker killed by {name}")
    if proc.returncode != 0:  # (also None if the worker could not be reaped) includes the kill at the wall clock
        return None
    return b"".join(chunks)


class Broker:
    def __init__(self, path: str, allowed_uid: int, *, worker: str = WORKER, wall_timeout: float = WALL_TIMEOUT,
                 max_output: int = MAX_OUTPUT, max_workers: int = MAX_WORKERS, max_connections: int = MAX_CONNECTIONS,
                 worker_ids: tuple[int, int] | None = None):
        self.path, self.allowed_uid, self.worker = path, allowed_uid, worker
        self.wall_timeout, self.max_output, self.worker_ids = wall_timeout, max_output, worker_ids
        self._workers = threading.BoundedSemaphore(max_workers)
        self._conns = threading.BoundedSemaphore(max_connections)
        self._stop = threading.Event()
        old = os.umask(0o117)  # socket mode 0660: owner and the directory's group (the app's gid, setgid directory)
        try:
            try:
                os.unlink(path)
            except FileNotFoundError:
                pass
            self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            self.sock.bind(path)
        finally:
            os.umask(old)
        self.sock.listen(16)

    def serve_forever(self) -> None:
        while not self._stop.is_set():
            try:
                conn, _ = self.sock.accept()
            except OSError:
                if self._stop.is_set():
                    return
                continue
            if not self._conns.acquire(blocking=False):
                conn.close()
                continue
            threading.Thread(target=self._handle_guarded, args=(conn,), daemon=True).start()

    def close(self) -> None:
        self._stop.set()
        try:
            self.sock.close()
        finally:
            try:
                os.unlink(self.path)
            except OSError:
                pass

    def _handle_guarded(self, conn: socket.socket) -> None:
        try:
            with conn:
                conn.settimeout(RECV_TIMEOUT)
                self.handle(conn)
        except Exception:  # a peer can never take the broker down
            pass
        finally:
            self._conns.release()

    def handle(self, conn: socket.socket) -> None:
        creds = conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
        _pid, uid, _gid = struct.unpack("3i", creds)
        if uid != self.allowed_uid:
            log_limited(f"refused a peer with uid {uid}")
            return  # not the app: no reply, no work
        try:
            if conn.recv(1, socket.MSG_PEEK) == b"":  # connect-then-close (a health probe): nothing to do, nothing to log
                return
        except TimeoutError:  # socket.timeout: a peer that connected and said nothing
            log_limited(f"dropped a silent peer after {RECV_TIMEOUT:g}s")
            return
        except OSError as exc:  # fixed format, errno name only: no peer data in the log
            log_limited(f"dropped a peer on {errno.errorcode.get(exc.errno or 0, 'unknown')}")
            return
        req = read_request(conn)
        if req is None:
            log_limited("refused a bad request")
            self._reply(conn, FAILED)
            return
        header, fd = req
        out, busy, failure = None, False, {}
        try:
            if self._workers.acquire(blocking=False):
                try:
                    out = run_worker(header, fd, worker=self.worker, wall_timeout=self.wall_timeout, max_output=self.max_output,
                                     ids=self.worker_ids, failure=failure)
                except OSError as exc:
                    log(f"could not start a worker: {type(exc).__name__}")
                finally:
                    self._workers.release()
            else:
                busy = True
        finally:
            os.close(fd)
        if out is None and not busy:
            sig = failure.get("signal")
            log_limited("a worker failed, timed out or produced too much output" + (f" (killed by {sig})" if sig else ""))
        self._reply(conn, out if out is not None else BUSY if busy else FAILED)

    @staticmethod
    def _reply(conn: socket.socket, payload: bytes) -> None:
        try:
            conn.settimeout(30)  # a peer that does not read its reply is dropped
            conn.sendall(_frame(payload))
        except OSError:
            pass


def main(argv: list[str]) -> int:
    try:
        make_undumpable()  # fail closed: the broker holds every in-flight upload descriptor
        clear_ambient_capabilities()  # fail closed: workers must start with no capabilities
    except OSError as exc:
        log(f"cannot harden the broker ({exc}); exiting")
        return 1
    wid = (int(argv[3]), int(argv[4])) if len(argv) > 4 else None
    try:
        # Before the socket exists: a failure leaves no socket, so launch.sh never sees one and the container does not start.
        install_seccomp(*(wid if wid else (None, None)))
    except OSError as exc:
        log(f"cannot install the seccomp uid filter ({exc}); exiting")
        return 1
    broker = Broker(argv[1], int(argv[2]), worker_ids=wid)
    print("parse broker listening", flush=True)
    broker.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
