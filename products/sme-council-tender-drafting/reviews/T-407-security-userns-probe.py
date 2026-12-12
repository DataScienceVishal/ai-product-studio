# T-407 security gate: code execution inside the broker AFTER the seccomp uid/gid filter is installed.
# Run as root:  setpriv <launch.sh BROKER_SETPRIV> -- python3 -I T-407-security-userns-probe.py <backend dir> <root-owned file to create>
import ctypes, os, sys
sys.path.insert(0, sys.argv[1]); rootfile = sys.argv[2]
from app.tender import parse_broker as pb
pb.clear_ambient_capabilities()
assert pb.install_seccomp(10002, 10002)
print("broker ids", os.getresuid(), [l.strip() for l in open("/proc/self/status") if l.startswith(("CapEff", "Seccomp", "NoNewPrivs"))])
for name, fn in [("setresuid(0)", lambda: os.setresuid(0, 0, 0)), ("setresgid(0)", lambda: os.setresgid(0, 0, 0)),
                 ("setgroups([0])", lambda: os.setgroups([0]))]:
    try: fn(); print("DIRECT", name, "ALLOWED")
    except OSError as e: print("DIRECT", name, "->", e)
libc = ctypes.CDLL(None, use_errno=True)
print("setfsuid(0) returns old fsuid", libc.setfsuid(0), "now fsuid", libc.setfsuid(-1))
# Bypass attempt: a new user namespace in which inner id 10002 maps to OUTER id 0. The filter only sees the inner id.
r, w = os.pipe(); r2, w2 = os.pipe()
pid = os.fork()
if pid == 0:
    os.close(w); os.close(r2)
    try:
        os.unshare(os.CLONE_NEWUSER)
    except OSError as e:
        print("unshare(CLONE_NEWUSER):", e, flush=True); os.write(w2, b"x"); os._exit(1)
    os.write(w2, b"k"); os.read(r, 1)  # wait for the parent to write the maps
    try:
        os.setresgid(10002, 10002, 10002); print("child setresgid(10002) ok (outer gid 0)", flush=True)
        try: os.setresuid(10002, 10002, 10002)
        except OSError as e: print("child setresuid(10002):", e, flush=True)
        if open("/proc/self/uid_map").read().split()[0:1] == ["10002"] and len(open("/proc/self/uid_map").read().split()) > 3: pass
        print("child (in ns) ids", os.getresuid(), os.getresgid(), flush=True)
        print("child /proc/self/status Uid:", [l.split() for l in open("/proc/self/status") if l.startswith(("Uid", "Gid"))], flush=True)
        if os.environ.get("VICTIM"):
            try: print("read victim environ:", [x for x in open("/proc/%s/environ" % os.environ["VICTIM"], "rb").read().split(b"\0") if x.startswith(b"DATABASE_URL")], flush=True)
            except OSError as e: print("victim environ:", e, flush=True)
        try: print("read /etc/shadow:", len(open("/etc/shadow").read()), "bytes", flush=True)
        except OSError as e: print("/etc/shadow:", e, flush=True)
        try:
            open(rootfile, "w").write("written via userns map 10002->0\n"); st = os.stat(rootfile)
            print("created", rootfile, "owner (outer view later)", flush=True)
        except OSError as e: print("write:", e, flush=True)
        try:
            with open("/etc/passwd", "a"): pass
            print("opened /etc/passwd for append: WRITABLE", flush=True)
        except OSError as e: print("/etc/passwd:", e, flush=True)
    except OSError as e:
        print("child setresuid:", e, flush=True)
    os._exit(0)
os.close(r); os.close(w2)
if os.read(r2, 1) == b"k":
    UMAP = os.environ.get("UMAP", "10002 0 1\n").replace("|", "\n") + "\n"
    for f, m in (("uid_map", UMAP), ("gid_map", "10002 0 1\n")):
        try:
            fd = os.open(f"/proc/{pid}/{f}", os.O_WRONLY); os.write(fd, m.encode()); os.close(fd); print("parent wrote", f, repr(m), flush=True)
        except OSError as e: print("parent", f, repr(m), e, flush=True)
    os.write(w, b"g")
os.waitpid(pid, 0)
