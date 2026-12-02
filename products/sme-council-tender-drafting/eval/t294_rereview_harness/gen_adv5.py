# T-294 review 5: probes aimed at R4 F1 (last pound figure is prev), F2 (forward tail not the next pound figure's label) and
# S1 (no backward bind across a joiner). Figures followed by "(N vans)", a year or a percentage; non-pound currency figures.
# Usage: python gen_adv5.py <out.jsonl>; then run.py on each tree and an_adv.py.
import json, sys
out = sys.argv[1]
PAIRS = [("public liability", "motor fleet"), ("employers liability", "public liability"), ("professional indemnity", "cyber"),
         ("hirer's liability", "employers liability")]
NP = ["€5m", "$5m", "GBP 5m", "5m", "5 million pounds", "50%", "EUR 5m"]   # second figure that is not a "£" figure
SH = [  # (template, facts); {y} is a "£" figure, {w} is a non-pound figure
 ("We hold £10m, {b} insurance of {w}.", [("b", "w")]),
 ("We hold £10m with {b} insurance of {w}.", [("b", "w")]),
 ("We hold £10m, {b} insurance at {w}.", [("b", "w")]),
 ("We hold £10m (12 vans), {b} insurance of £5m.", [("b", "£5m")]),
 ("We hold £10m (2024), {b} insurance of £5m.", [("b", "£5m")]),
 ("We hold £10m (100%), {b} insurance of £5m.", [("b", "£5m")]),
 ("We hold £10m of {a} insurance (12 vans) and {b} insurance with £5m in reserve.", [("a", "£10m")]),
 ("We hold £10m of {a} insurance in 2024 {b} insurance £5m.", [("a", "£10m")]),
 ("We hold {w} of {a} insurance and {b} insurance, and £5m.", []),
 ("We hold {w} of {a} and {b} insurance £5m.", []),
 ("We hold {w} of {a} insurance for {b} insurance £5m.", []),
 ("We hold {a} insurance but £5m in reserve.", []),
 ("We hold {a} insurance while £5m is held in reserve.", []),
 ("We hold {a} insurance whereas £5m is self-insured.", []),
 ("We hold {a} insurance besides £5m of {b} insurance.", [("b", "£5m")]),
 ("We hold {a} insurance, also £5m of {b} insurance.", [("b", "£5m")]),
 ("We hold {a} insurance (12 vans) £5m.", []),
 ("We hold {a} insurance for 12 vans £5m.", []),
 ("We hold £10m of {a} insurance, 50% {b} insurance and £5m.", [("a", "£10m")]),
 ("We hold £10m of {a} insurance (since 2019) {b} insurance £5m.", [("a", "£10m")]),
 ("We hold {a} insurance of £10m (12 vans) and {b} insurance £5m.", [("a", "£10m"), ("b", "£5m")]),
]
CL = ["We have {c} insurance with a limit of indemnity of {v} [E-1].", "We hold {c} insurance of {v} per claim [E-1].",
      "We hold {v} of {c} insurance [E-1].", "We hold {c} cover of {v} [E-1].", "Our {c} insurance has a limit of {v} [E-1].",
      "We hold {v}, {c} insurance [E-1].", "We hold insurance of {v}, {c} [E-1]."]
rows = []
for si, (sh, facts) in enumerate(SH):
    for w in (NP if "{w}" in sh else [None]):
        for a, b in PAIRS:
            p = sh.format(a=a, b=b, w=w)
            C = {"a": a, "b": b}
            F = {(C[c], w if v == "w" else v) for c, v in facts}
            covs = [C[k] for k in "ab" if "{" + k + "}" in sh]
            for c in covs:
                for v in ("£10m", "£5m"):
                    for t in CL:
                        for q in (c, c + " insurance", p):
                            rows.append({"d": t.format(c=c, v=v), "q": q, "p": p, "h": (c, v) in F, "fam": f"r5.{si}"})
with open(out, "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
print(len(rows), "probes", sum(not r["h"] for r in rows), "invented")
