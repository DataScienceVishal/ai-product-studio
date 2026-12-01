import json, sys, collections
P = [json.loads(l) for l in open(sys.argv[1])]; M = json.load(open(sys.argv[2])); B = json.load(open(sys.argv[3]))
inv = [(p, m, b) for p, m, b in zip(P, M, B) if not p["h"]]; hon = [(p, m, b) for p, m, b in zip(P, M, B) if p["h"]]
print("exceptions", M.count(-1), B.count(-1))
print("invented", len(inv), "exp main", sum(m for _, m, _ in inv), "exp br", sum(b for _, _, b in inv),
      "NEW", sum(1 for _, m, b in inv if m == 0 and b == 1), "closed", sum(1 for _, m, b in inv if m == 1 and b == 0))
print("honest", len(hon), "exp main", sum(m for _, m, _ in hon), "exp br", sum(b for _, _, b in hon),
      "regressed", sum(1 for _, m, b in hon if m == 1 and b == 0))
new = [p for p, m, b in inv if m == 0 and b == 1]
print("NEW by fam", dict(collections.Counter(p["fam"] for p in new)))
for p in new[:25]: print("  NEW:", p["d"], "| q:", p["q"][:60], "| p:", p["p"])
reg = [p for p, m, b in hon if m == 1 and b == 0]
print("REG by fam", dict(collections.Counter(p["fam"] for p in reg)))
for p in reg[:6]: print("  REG:", p["d"], "| q:", p["q"][:60], "| p:", p["p"])
