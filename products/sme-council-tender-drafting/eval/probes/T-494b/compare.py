"""Compare two probe JSON outputs: python compare.py main.json branch.json"""
import json, sys
m, b = (json.load(open(p)) for p in sys.argv[1:3])
for kind in ("honest", "leak"):
    k = m[kind].keys()
    if kind == "honest":
        new = sorted({x.split("|", 2)[2] for x in k if b[kind][x] and not m[kind][x]})
        gone = sorted({x.split("|", 2)[2] for x in k if m[kind][x] and not b[kind][x]})
        print(f"honest drafts blocked: main={sum(m[kind].values())} branch={sum(b[kind].values())} of {len(k)}")
        print(f"honest tails newly blocking ({len(new)}):"); [print("  ", t) for t in new]
        print(f"honest tails newly exporting ({len(gone)}):"); [print("  ", t) for t in gone]
    else:
        em = sorted(x for x in k if not m[kind][x]); eb = sorted(x for x in k if not b[kind][x])
        print(f"leak drafts exported: main={len(em)} branch={len(eb)} of {len(k)}")
        tails = sorted({x.split("|", 2)[2] for x in eb})
        print(f"distinct leak tails still exporting on branch ({len(tails)}):"); [print("  ", t) for t in tails]
        reg = sorted({x.split("|", 2)[2] for x in k if not b[kind][x] and m[kind][x]})
        print(f"leak tails newly exporting (regressions) ({len(reg)}):"); [print("  ", t) for t in reg]
