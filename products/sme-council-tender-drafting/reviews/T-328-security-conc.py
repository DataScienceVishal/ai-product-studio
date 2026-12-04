import os, sys, time, threading, signal, logging, subprocess
from app.tender import claimcheck as cc
def fds(): return len(os.listdir("/proc/self/fd"))
def kids():
    me = str(os.getpid()); out = []
    for p in os.listdir("/proc"):
        if p.isdigit():
            try:
                st = open(f"/proc/{p}/stat").read().split(") ")[-1].split()
                if st[1] == me: out.append((p, st[0]))
            except Exception: pass
    return out
def tree_count():
    return int(subprocess.run(["bash","-c",f"pgrep -c -P {os.getpid()}; pgrep -f forkserver | wc -l"],capture_output=True,text=True).stdout.split()[0] or 0)
def main():
    logging.basicConfig(level=logging.ERROR)
    M1 = "| 12" + " " * 29000 + "x [E-1]."
    mc = [cc.ClaimItem(span=M1, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=M1, reason=None)]
    cc.apply_rules_guarded("We hold ISO 9001.", [], {}, set())   # warm the forkserver
    print("warm: fds", fds(), "kids", kids())
    for _ in range(300): cc.apply_rules_guarded("We hold ISO 9001 [E-1].", [], {1: "We hold ISO 9001."}, set())
    print("after 300 quick: fds", fds(), "kids", kids())
    res = []; peak = [0]
    def w(): res.append(cc.apply_rules_guarded(M1, mc, {1: M1[:1700]}, set(), time_limit_s=3))
    stop = False
    def mon():
        while not stop:
            fs = kids(); peak[0] = max(peak[0], len(fs)); time.sleep(0.05)
    m = threading.Thread(target=mon); m.start()
    t = time.monotonic(); ths = [threading.Thread(target=w) for _ in range(32)]
    [x.start() for x in ths]; [x.join() for x in ths]; stop = True; m.join()
    print(f"32 concurrent M1 (limit 3s): wall={time.monotonic()-t:.2f}s all_blocking={all(cc.blocking(r) for r in res)} n={len(res)}")
    print("after concurrent: fds", fds(), "kids", kids(), "peak direct children", peak[0])
    # forkserver children are children of the forkserver, not of us; count grandchildren
    fsp = [p for p, s in kids()]
    print("forkserver pids", fsp)
    for p in fsp:
        os.kill(int(p), signal.SIGKILL)
    time.sleep(0.3)
    r = cc.apply_rules_guarded("We hold ISO 9001 [E-1].", [], {1: "We hold ISO 9001."}, set())
    print("after killing forkserver: blocking", cc.blocking(r), [c.verdict for c in r], "kids", kids())
if __name__ == "__main__": main()
