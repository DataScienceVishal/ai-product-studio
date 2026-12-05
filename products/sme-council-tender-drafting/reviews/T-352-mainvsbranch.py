import json, subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor
R, M, B, OUT = sys.argv[1:5]
sys.path.insert(0, R + "/reviews")
src = open(R + "/reviews/T-351-compare.py").read()
import re
scripts = eval(re.search(r"SCRIPTS = (\[.*?\]\s*\+\s*\[.*?\]\s*\+\s*\[.*?\])", src, re.S).group(1))
jobs = [(t, sc, md) for t in ("m", "b") for sc in scripts for md in ("flat", "kept")]
def run(j):
    t, sc, md = j; be = M if t == "m" else B
    out = f"{OUT}/{t}_{sc}_{md}.json"
    subprocess.run([sys.executable, "-I", R + "/reviews/T-351-compare.py", be, "--child", sc, md, out], capture_output=True)
    return j
with ThreadPoolExecutor(6) as ex: list(ex.map(run, jobs))
tot = b2e = e2b = 0; flips = []
for sc in scripts:
    for md in ("flat", "kept"):
        try:
            a = json.load(open(f"{OUT}/m_{sc}_{md}.json"))["log"]; b = json.load(open(f"{OUT}/b_{sc}_{md}.json"))["log"]
        except Exception as e:
            print("missing", sc, md, e); continue
        if len(a) != len(b): print("len mismatch", sc, md, len(a), len(b))
        for x, y in zip(a, b):
            tot += 1
            if x["blocked"] and not y["blocked"]: b2e += 1; flips.append(("b2e", sc, md, x["draft"]))
            if not x["blocked"] and y["blocked"]: e2b += 1; flips.append(("e2b", sc, md, x["draft"]))
print("calls", tot, "b2e", b2e, "e2b", e2b)
for f in flips: print(f)
