# T-294 review 6: an_adv.py plus a split of NEW (block main -> export branch) by shape kind and family.
# Usage: python an6.py <probes.jsonl> <main.json> <branch.json>
import json, sys, collections
P = [json.loads(l) for l in open(sys.argv[1])]; M = json.load(open(sys.argv[2])); B = json.load(open(sys.argv[3]))
print("exceptions", M.count(-1), B.count(-1))
for k in sorted({p["k"] for p in P}):
    inv = [(p, m, b) for p, m, b in zip(P, M, B) if p["k"] == k and not p["h"]]
    hon = [(p, m, b) for p, m, b in zip(P, M, B) if p["k"] == k and p["h"]]
    new = [p for p, m, b in inv if m == 0 and b == 1]
    print(f"[{k}] invented {len(inv)} exp main {sum(m for _, m, _ in inv)} exp br {sum(b for _, _, b in inv)} NEW {len(new)}"
          f" | honest {len(hon)} exp main {sum(m for _, m, _ in hon)} exp br {sum(b for _, _, b in hon)}"
          f" regressed {sum(1 for _, m, b in hon if m == 1 and b == 0)} gained {sum(1 for _, m, b in hon if m == 0 and b == 1)}")
    fams = collections.Counter(p["fam"] for p in new)
    for fam, n in fams.most_common():
        ex = next(p for p in new if p["fam"] == fam)
        print(f"   {fam} {n}: {ex['d']} | q: {ex['q'][:50]} | p: {ex['p']}")
