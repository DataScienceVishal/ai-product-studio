import json, os, sys, threading, time
sys.path.insert(0, "/tmp/t403sec2")
from app.tender import ingest
S = os.environ["PARSE_BROKER_SOCKET"]
def raw(b):
    try:
        with ingest._open_input(b) as fh:
            return ingest._run_via_broker(S, "txt", fh, 60, 20000, 1500000).decode()[:400]
    except Exception as e:
        return "EXC " + type(e).__name__
res = {}
t = threading.Thread(target=lambda: res.__setitem__("victimA", raw(b"VICTIM tenant-A confidential bid price GBP 412,000")))
t.start(); time.sleep(0.8)
res["steal"] = raw(b"STEAL")
t.join()
res["takeover"] = raw(b"TAKEOVER")
time.sleep(2)
r = ingest.run_worker("txt", b"tenant-C secret method statement, long enough to keep as text here.", 60)
res["tenantC_via_run_worker"] = json.dumps(r)[:300]
r = ingest.run_worker("txt", b"tenant-D harmless upload, long enough to keep as text in the parse.", 60)
res["tenantD_via_run_worker"] = json.dumps(r)[:400]
for k, v in res.items(): print(k, "=>", v)
