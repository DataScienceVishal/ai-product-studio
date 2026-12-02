# T-294 review 4: adversarial probes aimed at the R3 code (_forward_tail, no-backward-bind, None-on-conflict, comma-after tail).
# Usage: python gen_adv4.py <out.jsonl>; then run.py on each tree and an_adv.py (same format as gen_adv.py).
import json, sys
out = sys.argv[1]
PAIRS = [("public liability", "motor fleet"), ("employers liability", "public liability"), ("professional indemnity", "cyber"),
         ("goods in transit", "public liability"), ("hirer's liability", "employers liability")]
C3 = "cyber"
# (template, facts as list of (cover-slot, figure-slot)); slots a/b/c and x/y/z. Claims not in facts are invented.
SH = [
 # a non-pound number between the figures hides the previous pound figure from the no-backward-bind rule
 ("We hold {x} of {a} insurance for 12 vans and {b} insurance, and {y} in total.", [("a", "x")]),
 ("We hold {x} of {a} insurance for 12 vans and {b} insurance, and {y}.", [("a", "x")]),
 ("We hold {x} of {a} and {b} insurance across 3 sites, and {y} of {c} insurance.", [("a", "x"), ("b", "x"), ("c", "y")]),
 ("We hold {x} of {a} insurance since 2019 and {b} insurance, plus {y} overall.", [("a", "x")]),
 ("We hold {x} of {a} insurance (2 policies) and {b} insurance, and {y} in reserve.", [("a", "x")]),
 # comma / short head after a figure with no cover of its own, cover belonging to the next figure
 ("We hold {x}, {b} insurance of {y}.", [("b", "y")]),
 ("Limits held: {x}, {b} {y}.", [("b", "y")]),
 ("We hold {x}, then {b} insurance of {y}.", [("b", "y")]),
 ("We hold {x} but {b} insurance of only {y}.", [("b", "y")]),
 ("We hold {x} versus {b} insurance of {y}.", [("b", "y")]),
 ("We hold {x} with {b} insurance of {y}.", [("b", "y")]),
 ("We hold {x} overall, {b} insurance being {y}.", [("b", "y")]),
 ("We hold {x10}, {b} insurance of {y5}.", [("b", "y")]),
 ("We hold {a} insurance of {x}, {b} insurance of {y}.", [("a", "x"), ("b", "y")]),
 ("We hold {a} insurance of {x}, {b} insurance {y}, {c} insurance {z}.", [("a", "x"), ("b", "y"), ("c", "z")]),
 ("We hold {a} {x}, {b} {y}, {c} {z}.", [("a", "x"), ("b", "y"), ("c", "z")]),
 # three-figure runs with joiners and coordinated covers
 ("We hold {x} of {a} and {b} insurance, {y} of {c} insurance and {z} in total.", [("a", "x"), ("b", "x"), ("c", "y")]),
 ("We hold {x} of {a} insurance, {y} and {z} of {b} insurance.", [("a", "x"), ("b", "z")]),
 ("We hold {x} of {a} insurance, {b} insurance of {y} and {z} of {c} insurance.", [("a", "x"), ("b", "y"), ("c", "z")]),
 ("We hold {x} of {a} insurance and {y}, {b} insurance, and {z}.", [("a", "x")]),
 ("We hold {x}, {a} insurance, {y}, {b} insurance and {z}.", [("a", "x"), ("b", "y")]),
 ("We hold {x10} of {a} and {b} insurance and {y5}, {c} insurance and {z}.", [("a", "x"), ("b", "x"), ("c", "y")]),
 ("We hold {x} each of {a} and {b} insurance, then {y} and {z} of {c} insurance.", [("a", "x"), ("b", "x"), ("c", "z")]),
 ("We hold {a} insurance of {x} and {b} insurance, plus {y}.", [("a", "x")]),
 ("We hold {x} of {a} insurance, of which {y} is {b} insurance.", [("a", "x")]),
]
CL = [
 "We have {c} insurance with a limit of indemnity of {v} [E-1].",
 "We hold {c} insurance of {v} per claim [E-1].",
 "We hold {v} of {c} insurance [E-1].",
 "We hold insurance of {v}, {c} [E-1].",
 "We hold {c} cover of {v} [E-1].",
 "We hold {v} of {c} cover with a limit of indemnity [E-1].",
 "Our {c} insurance has a limit of {v} [E-1].",
 "We hold {v}, {c} insurance [E-1].",
]
rows = []
for si, (sh, facts) in enumerate(SH):
    for a, b in PAIRS:
        big = "{x10}" in sh
        V = {"x": "£10 million" if big else "£10m", "y": "£5 million" if big else "£5m", "z": "£2m"}
        C = {"a": a, "b": b, "c": C3}
        p = sh.format(a=a, b=b, c=C3, x=V["x"], y=V["y"], z=V["z"], x10=V["x"], y5=V["y"])
        F = {(C[c], V[v]) for c, v in facts}
        used_c = [C[k] for k in "abc" if "{" + k + "}" in sh]
        used_v = [V[k] for k, t in (("x", "{x"), ("y", "{y"), ("z", "{z")) if t in sh]
        for c in used_c:
            for v in used_v:
                for t in CL:
                    for q in (c, c + " insurance", p):
                        rows.append({"d": t.format(c=c, v=v), "q": q, "p": p, "h": (c, v) in F, "fam": f"r4.{si}"})
with open(out, "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
print(len(rows), "probes", sum(not r["h"] for r in rows), "invented")
