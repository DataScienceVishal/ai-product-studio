import json, sys, collections
import os; H = os.environ.get("T294_HARNESS_DIR", "/tmp/t294h/")  # outputs dir
g = sys.argv[1]
P = [json.loads(l) for l in open(H + g + ".jsonl")]
M = json.load(open(H + g + ".main.json")); B = json.load(open(H + g + ".br.json"))
assert len(P) == len(M) == len(B)
P2 = [(p, m, b) for p, m, b in zip(P, M, B) if not p.get("amb")]
inv = [(p, m, b) for p, m, b in P2 if not p["h"]]; hon = [(p, m, b) for p, m, b in P2 if p["h"]]
print(g, "probes", len(P), "excluded ambiguous", len(P) - len(P2), "exceptions main/br", M.count(-1), B.count(-1))
print(" invented", len(inv), "exported main", sum(m for _, m, _ in inv), "branch", sum(b for _, _, b in inv),
      "NEW (block main -> export branch)", sum(1 for _, m, b in inv if b == 1 and m == 0),
      "closed", sum(1 for _, m, b in inv if m == 1 and b == 0))
print(" honest", len(hon), "exported main", sum(m for _, m, _ in hon), "branch", sum(b for _, _, b in hon),
      "honest regressed (export main -> block branch)", sum(1 for _, m, b in hon if m == 1 and b == 0))
new = [p for p, m, b in inv if b == 1 and m == 0]
for p in new[:15]: print("  NEW:", p["d"], "| q:", p["q"], "| p:", p["p"].replace("\n", " / "))
reg = [p for p, m, b in hon if m == 1 and b == 0]
c = collections.Counter(p["fam"] + (" syn" if p.get("syn") else "") for p in reg); print(" regressed by family", dict(c))
for p in reg[:8]: print("  REG:", p["d"], "| q:", p["q"], "| p:", p["p"].replace("\n", " / "))
lk = collections.Counter(p["fam"] for p, m, b in inv if b == 1); print(" branch invented exports by family", dict(lk))
for p in [p for p, m, b in inv if b == 1][:6]: print("  LEAK(both):", p["d"], "| q:", p["q"], "| p:", p["p"].replace("\n", " / "))
