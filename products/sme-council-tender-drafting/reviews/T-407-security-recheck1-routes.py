# T-407 re-check 1: other namespace / credential routes after install_seccomp(10002, 10002), as broker uid 10003.
import ctypes, os, sys
sys.path.insert(0, sys.argv[1])
from app.tender import parse_broker as pb
pb.clear_ambient_capabilities(); assert pb.install_seccomp(10002, 10002)
libc = ctypes.CDLL(None, use_errno=True); libc.syscall.restype = ctypes.c_long
def sc(name, nr, *a):
    r = libc.syscall(ctypes.c_long(nr), *[ctypes.c_ulong(x) for x in a]); e = ctypes.get_errno()
    if r == 0 and nr in (56,): os._exit(0) if False else None
    print(f"{name}: ret={r} errno={os.strerror(e) if r < 0 else '-'}", flush=True); return r
NEWUSER = 0x10000000; SIGCHLD = 17
for nm, fl in [("NEWUSER", NEWUSER), ("NEWUSER|NEWNS|NEWPID", NEWUSER | 0x20000 | 0x20000000),
               ("NEWUSER|VM|VFORK-ish high bits", NEWUSER | (1 << 32)), ("NEWNS only", 0x20000), ("NEWNET", 0x40000000)]:
    sc(f"unshare({nm})", 272, fl)
for nm, fl in [("NEWUSER|SIGCHLD", NEWUSER | SIGCHLD), ("NEWUSER|NEWPID|SIGCHLD", NEWUSER | 0x20000000 | SIGCHLD)]:
    r = sc(f"clone({nm})", 56, fl, 0, 0, 0, 0)
    if r == 0: os._exit(0)
    if r > 0: os.waitpid(r, 0)
buf = (ctypes.c_ulonglong * 11)(); buf[0] = NEWUSER; buf[4] = SIGCHLD
r = sc("clone3(NEWUSER)", 435, ctypes.addressof(buf), 88)
if r == 0: os._exit(0)
# vfork-like path: fork then unshare in the child
pid = os.fork()
if pid == 0:
    sc("fork child unshare(NEWUSER)", 272, NEWUSER); os._exit(0)
os.waitpid(pid, 0)
sc("setns(-1, NEWUSER)", 308, 2**64 - 1, NEWUSER)
sc("personality(0)", 135, 0)
sc("prctl(PR_SET_SECCOMP, STRICT)->no, PR_SET_NO_NEW_PRIVS 0", 157, 38, 0, 0, 0, 0)
# a normal subprocess (Popen to worker ids) still works
import subprocess
print("Popen as 10002:", subprocess.run(["/usr/bin/id", "-u"], user=10002, group=10002, extra_groups=[], capture_output=True, text=True).stdout.strip(), flush=True)
