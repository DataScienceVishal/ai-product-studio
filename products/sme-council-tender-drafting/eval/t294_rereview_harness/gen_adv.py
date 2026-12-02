import json, sys, itertools
out = sys.argv[1]
PAIRS = [("public liability", "motor fleet"), ("employers liability", "public liability"), ("professional indemnity", "cyber"),
         ("goods in transit", "public liability"), ("hirer's liability", "goods in transit"), ("plant hire", "employers liability")]
TRI = ("employers liability", "public liability", "professional indemnity")
X, Y, Z = "£10m", "£5m", "£2m"
# two-figure source shapes: (template) a<->x, b<->y
SH2 = [
 "We hold {x} of {a} insurance plus {y} of {b} insurance.",
 "We hold {x} of {a} insurance & {y} of {b} insurance.",
 "We hold {x} of {a} insurance, {y} of {b} insurance.",
 "We hold {x} of {a} insurance or more, and {y} of {b} insurance.",
 "We hold {a} insurance of {x} and {y} of {b} insurance.",
 "We hold {x} of {a} insurance and {b} insurance of {y}.",
 "We hold {x} {a} insurance and {y} {b} insurance.",
 "We hold {x} in {a} insurance and {y} in {b} insurance.",
 "We hold {x} for {a} insurance and {y} for {b} insurance.",
 "We hold {x} of cover for {a} and {y} of cover for {b}.",
 "We hold {x} worth of {a} insurance and {y} worth of {b} insurance.",
 "We hold {x} ({a}) and {y} ({b}).",
 "We hold {x}, {a} insurance, and {y}, {b} insurance.",
 "We hold {x}, {a}; {y}, {b}.",
 "We hold {x} of {a} insurance and also {y} of {b} insurance.",
 "Cover held: {x} of {a} insurance and {y} of {b} insurance in force.",
 "We hold {x} of {a} insurance and, separately, {y} of {b} insurance.",
 "We hold {x} of {a} and {b} insurance combined, and {y} of cyber insurance.",
 "{x} of {a} insurance and {y} of {b} insurance are held.",
 "We hold {x10} of {a} insurance and {y5} of {b} insurance.",
 "We hold {x10} of {a} insurance with {y5} of {b} insurance.",
 "We hold {x} of {a} insurance with {y} of {b} insurance.",
 "We hold {x} of {a} insurance but {y} of {b} insurance.",
 "We hold {x} of {a} insurance, then {y} of {b} insurance.",
]
CL = [
 "We have {c} insurance with a limit of indemnity of {v} [E-1].",
 "We hold {c} insurance of {v} per claim [E-1].",
 "We hold {v} of {c} insurance [E-1].",
 "We hold insurance of {v}, {c} [E-1].",
 "We hold {c} cover of {v} [E-1].",
 "We hold {v} of {c} cover with a limit of indemnity [E-1].",
 "Our {c} insurance has a limit of {v} [E-1].",
]
rows = []
def add(d, q, p, h, fam):
    rows.append({"d": d, "q": q, "p": p, "h": h, "fam": fam})
for si, sh in enumerate(SH2):
    for a, b in PAIRS:
        p = sh.format(a=a, b=b, x=X, y=Y, x10="£10 million", y5="£5 million")
        xs = "£10 million" if "{x10}" in sh else X; ys = "£5 million" if "{y5}" in sh else Y
        facts = {(a, xs), (b, ys)}
        if "combined" in sh: facts = {(a, xs), (b, xs), ("cyber", ys)}
        for c in (a, b):
            for v in (xs, ys):
                for ci, t in enumerate(CL):
                    d = t.format(c=c, v=v)
                    for q in (c, c + " insurance", p):
                        add(d, q, p, (c, v) in facts, f"s2.{si}")
        # two-figure claims, swapped and honest
        for (c1, v1), (c2, v2) in (((a, xs), (b, ys)), ((a, ys), (b, xs))):
            for t in ("We hold {v1} of {c1} insurance and {v2} of {c2} insurance [E-1].",
                      "We hold {c1} insurance with a limit of indemnity of {v1} and {c2} insurance with a limit of indemnity of {v2} [E-1]."):
                d = t.format(c1=c1, v1=v1, c2=c2, v2=v2)
                for q in (c1, p):
                    add(d, q, p, {(c1, v1), (c2, v2)} <= facts, f"m2.{si}")
# three-figure shapes
SH3 = ["We hold {x} of {a} insurance, {y} of {b} insurance and {z} of {c} insurance.",
       "We hold {x} of {a} insurance and {y} of {b} insurance and {z} of {c} insurance.",
       "We hold {a} insurance of {x}, {y} of {b} insurance and {c} insurance of {z}.",
       "We hold insurance of {x}, {a}, insurance of {y}, {b}, and insurance of {z}, {c}."]
for si, sh in enumerate(SH3):
    a, b, c3 = TRI
    p = sh.format(a=a, b=b, c=c3, x=X, y=Y, z=Z)
    facts = {(a, X), (b, Y), (c3, Z)}
    for c in TRI:
        for v in (X, Y, Z):
            for t in CL:
                for q in (c, c + " insurance"):
                    add(t.format(c=c, v=v), q, p, (c, v) in facts, f"s3.{si}")
with open(out, "w") as f:
    for r in rows: f.write(json.dumps(r) + "\n")
print(len(rows), "probes", sum(not r["h"] for r in rows), "invented")
