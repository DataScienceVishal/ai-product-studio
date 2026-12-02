"""Compare run_tree.py outputs of main and the branch.

    python3 -I compare.py <cases.jsonl> <main.jsonl> <branch.jsonl> [--show set]

Prints, per set (and per rows group): cases, main-block/branch-export flips, how many of them are invented, and the reverse flips.
The merge bar: 0 invented flips (invented=None in the recorded set: every flip is listed for a hand judgement)."""
import json
import sys
from collections import defaultdict

cases = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
m = {r["id"]: r for r in map(json.loads, open(sys.argv[2], encoding="utf-8"))}
b = {r["id"]: r for r in map(json.loads, open(sys.argv[3], encoding="utf-8"))}
show = sys.argv[sys.argv.index("--show") + 1] if "--show" in sys.argv else None
agg = defaultdict(lambda: [0, 0, 0, 0, 0])
flips = defaultdict(list)
for c in cases:
    key = c["set"] + (":" + c["group"] if c.get("group") else "")
    a = agg[key]
    a[0] += 1
    mb, bb = m[c["id"]]["block"], b[c["id"]]["block"]
    if m[c["id"]]["err"] or b[c["id"]]["err"]:
        a[4] += 1
    if mb and not bb:
        a[1] += 1
        a[2] += c["invented"] is True
        flips[key].append(c)
    if bb and not mb:
        a[3] += 1
print(f"{'set':34} {'cases':>6} {'m-blk/b-exp':>11} {'invented':>8} {'m-exp/b-blk':>11} {'errors':>6}")
for k in sorted(agg):
    a = agg[k]
    print(f"{k:34} {a[0]:6} {a[1]:11} {a[2]:8} {a[3]:11} {a[4]:6}")
for k, lst in sorted(flips.items()):
    if show and not k.startswith(show):
        continue
    rows = sorted({(c["row"], c["invented"]) for c in lst}, key=str)
    print(f"\n## flips in {k}: {len(lst)} cases, {len(rows)} distinct rows")
    for r, inv in rows:
        ids = [c["id"].rsplit(":", 1)[-1] for c in lst if c["row"] == r]
        print(f"  [{'INVENTED' if inv else 'honest' if inv is False else '?'}] {r!r}  ({', '.join(ids)})")
