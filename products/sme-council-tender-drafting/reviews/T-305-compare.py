"""Usage: python T-305-compare.py old.jsonl new.jsonl -> main-block -> branch-export count (must be 0), new blocks, honest rows newly blocked."""
import sys, json
o = [json.loads(l) for l in open(sys.argv[1])]; n = [json.loads(l) for l in open(sys.argv[2])]
assert len(o) == len(n)
bad = new = still = hon = 0
for a, b in zip(o, n):
    for k in "AB":
        if a[3][k] and not b[3][k]: bad += 1; print("BLOCK->EXPORT", a[:3], k)
        elif not a[3][k] and b[3][k]:
            new += 1
            if a[0] == "HON": hon += 1; print("HONEST NOW BLOCKS", a[:3], k)
        elif not b[3][k]: still += 1
print(f"rows={len(o)} placements={2*len(o)} main_block->branch_export={bad} new_blocks={new} honest_newly_blocked={hon} still_export={still}")
