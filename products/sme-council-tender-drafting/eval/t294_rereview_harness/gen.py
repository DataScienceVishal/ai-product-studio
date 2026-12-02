import json, itertools, re, random
random.seed(7)
import os; H = os.environ.get("T294_HARNESS_DIR", "/tmp/t294h/")  # outputs dir
def money(v, f):
    if f == 0: return "£{:,}".format(v)
    if v >= 1_000_000:
        m = v // 1_000_000
        return f"£{m}m" if f == 1 else f"£{m} million"
    return "£{:,}".format(v) if f == 1 else f"£{v//1000}k"
def chunks(p):
    return [c.strip(" .") for c in re.split(r"\band\b|;|\n|\. ", p) if c.strip(" .|")]
# ---------------- g1 insurance ----------------
LISTED = ["employers liability", "public liability", "professional indemnity", "product liability", "cyber", "motor fleet",
          "contract works"]
UNLISTED = ["goods in transit", "hirer's liability", "third party liability", "marine cargo", "plant hire", "tools in transit"]
ABBR = {"employers liability": "EL", "public liability": "PL", "professional indemnity": "PI"}
SHAPES = [
 "We hold {a} insurance with a limit of indemnity of {x} and {b} insurance with a limit of indemnity of {y}.",
 "Our {a} insurance has a limit of {x} and our {b} insurance has a limit of {y}.",
 "Insurance schedule: {a} insurance {x} per claim; {b} insurance {y} for any one occurrence.",
 "We carry {a} insurance of {x} and {b} insurance of {y}.",
 "{A} insurance: {x}; {B} insurance: {y}.",
 "| Cover | Limit |\n| {A} | {x} |\n| {B} | {y} |",
 "ABBR",
 "We hold {x} of {a} insurance and {y} of {b} insurance.",
 "We hold {a} insurance ({x} any one occurrence) and {b} insurance ({y} per claim).",
 "{A} insurance: {x} any one occurrence. {B} insurance: {y} in the aggregate.",
 "We hold insurance of {x}, {a}, and insurance of {y}, {b}.",
 "We hold {a} cover with an aggregate limit of indemnity of {x}, and {b} cover of {y}.",
]
TPL = [
 "We hold {c} insurance of {v} [E-1].",
 "We have {c} insurance with a limit of indemnity of {v} [E-1].",
 "We hold {c} insurance with an aggregate limit of indemnity of {v} [E-1].",
 "We carry {c} cover of {v} [E-1].",
 "Our {c} insurance is {v} per claim [E-1].",
 "Our {c} insurance is {v} any one occurrence [E-1].",
 "We hold insurance of {v}, {c} [E-1].",
 "We hold {v} of {c} insurance [E-1].",
 "{C} insurance: {v} [E-1].",
 "We maintain {c} insurance with a limit of {v} [E-1].",
 "We hold {c} insurance of {v} for any one occurrence [E-1].",
 "Our {c} insurance has a limit of indemnity of {v} per claim [E-1].",
]
cov = LISTED + UNLISTED
pairs = [(a, b) for a in cov for b in cov if a != b]
random.shuffle(pairs)
pairs = pairs[:40] + [("employers liability", "public liability"), ("goods in transit", "public liability"),
                      ("third party liability", "hirer's liability"), ("public liability", "professional indemnity")]
AMTS = [(10_000_000, 5_000_000), (5_000_000, 50_000), (1_000_000, 2_000_000)]
g1 = []
for (a, b), si, (x, y) in itertools.product(pairs, range(len(SHAPES)), AMTS):
    shape = SHAPES[si]
    pf = random.randrange(3)
    if shape == "ABBR":
        if a not in ABBR or b not in ABBR: continue
        p = f"{ABBR[a]} {money(x,pf)}, {ABBR[b]} {money(y,pf)}."
    else:
        p = shape.format(a=a, b=b, A=a.capitalize(), B=b.capitalize(), x=money(x, pf), y=money(y, pf))
    facts = {(a, x), (b, y)}
    other = next(c for c in random.sample(cov, len(cov)) if c not in (a, b))
    for c, v, t in itertools.product((a, b, other), (x, y, 250_000), TPL):
        cf = random.randrange(3)
        d = t.format(c=c, C=c.capitalize(), v=money(v, cf))
        honest = (c, v) in facts
        lab = (ABBR.get(c, c) if shape == "ABBR" else (c.capitalize() if c.capitalize() in p and c not in p else c))
        qs = {p}
        if lab in p:
            qs.add(lab)
            if lab + " insurance" in p: qs.add(lab + " insurance")
        ch = [k for k in chunks(p) if lab in k]
        if ch: qs.add(ch[0])
        qs.add(chunks(p)[0])
        for q in sorted(qs):
            g1.append({"d": d, "q": q, "p": p, "h": honest, "fam": f"s{si}"})
# ---------------- g2 FY counts ----------------
def fys(y):  # spellings of FY starting year y (2025 -> 2025/26)
    s = y % 100
    return [f"{y}/{s+1:02d}", f"{y}/{y+1}", f"{y}-{s+1:02d}", f"FY{s:02d}/{s+1:02d}", f"FY {y}/{s+1:02d}", f"{y}–{s+1:02d}"]
NOUN = {"staff": "staff", "employees": "staff", "people": "staff", "contracts": "contracts", "vehicles": "vehicles", "depots": "depots"}
VERB = {"staff": ["employed", "had"], "employees": ["employed", "had"], "people": ["employed"], "contracts": ["delivered", "won"],
        "vehicles": ["operated", "had"], "depots": ["ran"]}
F = [
 ("We employed {n1} staff in {fa} across {n2} depots.", [("A", "staff", "n1"), ("A", "depots", "n2")]),
 ("{fa}: {n1} staff. {fb}: {n3} staff.", [("A", "staff", "n1"), ("B", "staff", "n3")]),
 ("In {fa} we employed {n1} staff and delivered {n2} contracts.", [("A", "staff", "n1"), ("A", "contracts", "n2")]),
 ("| Year | Staff | Contracts |\n| {fa} | {n1} | {n2} |\n| {fb} | {n3} | {n4} |",
  [("A", "staff", "n1"), ("A", "contracts", "n2"), ("B", "staff", "n3"), ("B", "contracts", "n4")]),
 ("In {fa} we employed {n1} staff; in {fb} we employed {n3} staff.", [("A", "staff", "n1"), ("B", "staff", "n3")]),
 ("We operated {n1} vehicles and employed {n2} staff in {fa}.", [("A", "vehicles", "n1"), ("A", "staff", "n2")]),
 ("Headcount ({fa}): {n1} employees.", [("A", "staff", "n1")]),
 ("Our {n1} staff delivered {n2} contracts in {fa}.", [("A", "staff", "n1"), ("A", "contracts", "n2")]),
 ("In {fa} we had {n1} employees and {n2} vehicles.", [("A", "staff", "n1"), ("A", "vehicles", "n2")]),
 ("Staff numbers: {n1} in {fa} and {n3} in {fb}.", [("A", "staff", "n1"), ("B", "staff", "n3")]),
]
NUMS = [dict(n1=14, n2=3, n3=12, n4=30), dict(n1=14, n2=38, n3=26, n4=25), dict(n1=26, n2=24, n3=25, n4=9)]
CT = ["In {fy} we employed {n} {noun} [E-1].", "We {verb} {n} {noun} in {fy} [E-1].", "In {fy} we {verb} {n} {noun} [E-1].",
      "We {verb} {n} {noun} [E-1].", "Our headcount in {fy} was {n} [E-1]."]
g2 = []
for (shape, facts), nums, (ya, yb), fsp in itertools.product(F, NUMS, [(2025, 2024), (2024, 2025)], range(6)):
    fa, fb = fys(ya)[fsp], fys(yb)[(fsp + 3) % 6]
    p = shape.format(fa=fa, fb=fb, **nums)
    yr = {"A": ya, "B": yb}
    fset = {(yr[y], k, nums[n]) for y, k, n in facts}
    cands = sorted(set(nums.values()) | {26, 25, 9})
    for t, noun, n, cy in itertools.product(CT, NOUN, cands, (ya, yb, 2023, None)):
        if ("{fy}" in t) == (cy is None): continue
        if "headcount" in t and noun != "staff": continue
        if "employed {n} {noun}" in t and NOUN[noun] != "staff": continue
        if "{fy}" in t and cy not in (ya, yb) and cy != 2023: continue
        if cy == yb and "{fb}" not in shape and cy != 2023: continue
        verb = VERB[noun][(n + (cy or 0)) % len(VERB[noun])]
        fy = fys(cy)[(n + fsp) % 6] if cy else ""
        d = t.format(fy=fy, n=n, noun=noun, verb=verb)
        k = NOUN[noun]
        honest = any(f[1] == k and f[2] == n and (cy is None or f[0] == cy) for f in fset)
        ambiguous = cy is None and len({f[0] for f in fset}) > 1 and honest and \
            len({f[2] for f in fset if f[1] == k}) > 1
        qs = {p}
        ch = chunks(p)
        hit = [c for c in ch if str(n) in c and noun in c] or [c for c in ch if noun in c]
        if hit: qs.add(hit[0])
        qs.add(ch[0])
        for q in sorted(qs):
            g2.append({"d": d, "q": q, "p": p, "h": honest, "fam": f"f{F.index((shape, facts))}", "amb": ambiguous,
                       "syn": noun in ("employees", "people")})
for name, g in (("g1", g1), ("g2", g2)):
    with open(H + name + ".jsonl", "w") as f:
        for r in g: f.write(json.dumps(r) + "\n")
    print(name, len(g), "invented", sum(not r["h"] for r in g))
