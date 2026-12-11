# Re-check 1 driver, run as the app (uid 10001) by the real launch.sh: tenant A in flight, attacker parse concurrently,
# then check the broker still serves; plus app-side identity and forged peer checks.
import json, os, sys, threading, time, socket, struct, array
sys.path.insert(0, os.environ["RC1_CODE"])
from app.tender import ingest
S = os.environ["PARSE_BROKER_SOCKET"]
def st():
    return {l.split(":")[0]: " ".join(l.split(":", 1)[1].split()) for l in open("/proc/self/status")
            if l.split(":")[0] in ("Uid", "Gid", "Groups", "CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb", "NoNewPrivs")}
print("APP", json.dumps(st()))
for name, f in [("setresuid0", lambda: os.setresuid(0, 0, 0)), ("setuid10003", lambda: os.setuid(10003)), ("setuid10002", lambda: os.setuid(10002))]:
    try: f(); print("APP", name, "OK!!")
    except OSError as e: print("APP", name, "errno", e.errno)
def raw(b):
    try:
        with ingest._open_input(b) as fh:
            return ingest._run_via_broker(S, "txt", fh, 60, 20000, 1500000).decode()[:20000]
    except Exception as e:
        return "EXC " + type(e).__name__ + " " + str(e)[:200]
# broker pid from SO_PEERCRED
s = socket.socket(socket.AF_UNIX); s.connect(S)
bpid, buid, bgid = struct.unpack("3i", s.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)); s.close()
print("BROKER peer", bpid, buid, bgid)
for name, f in [("app_kill0_broker", lambda: os.kill(bpid, 0)), ("app_broker_fd", lambda: os.listdir(f"/proc/{bpid}/fd")),
                ("app_broker_environ", lambda: open(f"/proc/{bpid}/environ", "rb").read()), ("app_unlink_sock", lambda: os.unlink(S)),
                ("app_pidfd_open", lambda: os.pidfd_open(bpid))]:
    try: r = f(); print("APP", name, "OK", repr(r)[:100])
    except OSError as e: print("APP", name, "errno", e.errno)
res = {}
t = threading.Thread(target=lambda: res.__setitem__("victimA", raw(b"VICTIM tenant-A confidential bid price GBP 412,000")))
t.start(); time.sleep(1.0)
res["attack"] = raw(b"ATTACK")
t.join()
time.sleep(1.5)
res["after"] = raw(b"after attack, tenant C upload")
s = socket.socket(socket.AF_UNIX); s.connect(S)
res["broker_after"] = struct.unpack("3i", s.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)); s.close()
for k, v in res.items(): print(k, "=>", v)
