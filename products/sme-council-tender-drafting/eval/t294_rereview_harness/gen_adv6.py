# T-294 review 6: probes aimed at R5 G1 (forward cover that runs into ANY next figure is dropped) and G2 (backward bind only
# over a gap of allowlisted limit wording), plus the R6 prev-figure guard. Field "k": clear | border | modality | honest-cost.
# Usage: python gen_adv6.py <out.jsonl>; then run.py on each tree and an_adv.py (an6.py splits NEW by family and "k").
import json, sys
out = sys.argv[1]
PAIRS = [("public liability", "employers liability"), ("employers liability", "public liability"), ("professional indemnity", "cyber"),
         ("hirer's liability", "motor fleet")]
ADV = ["currently", "now", "presently", "approximately", "about", "around", "roughly", "circa", "just over", "typically", "still"]
TAIL = ["", " too", " as well", " also"]
SH = []  # (template, facts, kind); facts are (cover-key, figure)
# A. G2: a backward cover cut by a non-allowlisted word hands the figure to the NEXT (comma-label) cover
for adv in ADV:
    for t in TAIL:
        SH.append((f"We hold {{a}} insurance {adv} £5m, {{b}} insurance{t}.", [("a", "£5m")], "clear"))
        SH.append((f"We hold {{a}} insurance {adv} £5m {{b}} insurance{t}.", [("a", "£5m")], "clear"))
for par in ["(approx. £5m)", "(c. £5m)", "(about £5m)", "(currently £5m)"]:
    SH.append((f"We hold {{a}} insurance {par}, {{b}} insurance.", [("a", "£5m")], "clear"))
    SH.append((f"We hold {{a}} insurance {par} {{b}} insurance.", [("a", "£5m")], "clear"))
# B. G2 allowlisted words in a non-limit role: the figure is not the cover's limit
for gap, tail, k in [("with", " in reserve", "clear"), ("with a", " excess", "clear"), ("with an excess of", "", "clear"),
                     ("with a minimum excess of", "", "clear"), ("for the", " contract", "clear"), ("to cover the", " contract", "clear"),
                     ("for our", " turnover", "clear"), ("at the", " site", "clear"), ("is up", " on last year", "clear"),
                     ("for a", " project", "clear"), ("with the", " framework", "clear"), ("in the", " budget", "clear"),
                     ("to the value of the", " contract", "clear"), ("for its", " annual premium", "clear"),
                     ("was", " until last year", "border"), ("in excess of", "", "border"), ("at least", "", "border"),
                     ("is a minimum of", "", "border")]:
    SH.append((f"We hold {{a}} insurance {gap} £5m{tail}.", [], k))
# C. modality / negation through an allowlisted gap (pre-existing class on main with a whole-passage quote)
for p in ["We do not hold {a} insurance of £5m.", "We have no {a} insurance of £5m.", "Bidders must hold {a} insurance to a minimum of £5m.",
          "We will obtain {a} insurance of £5m if awarded.", "We are seeking {a} insurance of £5m."]:
    SH.append((p, [], "modality"))
# D. totals, colon lists, dashes, parentheses crossing covers
for p in ["Insurance: {a} insurance, {b} insurance - overall total £5m.", "We hold {a} insurance (excluded) total £5m.",
          "We hold {a} insurance of the parent, at £5m.", "We hold {a} insurance in excess of what £5m covers.",
          "{a} insurance: n/a, total £5m.", "{a} insurance - see note - total £5m.", "{a} insurance (parent) £5m.",
          "We hold {a} insurance and {b} insurance: overall total £5m.", "{a} insurance – {b} insurance – £5m.",
          "{a} insurance is excluded; total £5m.", "{a} insurance is excluded - total £5m."]:
    SH.append((p, [], "clear"))
# E. G1: a figure between a backward cover and a forward cover that runs into a non-pound number
for sep in [":", " -", " at", " of", " –"]:
    for tn in ["in 2024", "since 2019", "for 12 vans", "(2024)", "at 50%", "of 5m"]:
        SH.append((f"We hold {{a}} insurance{sep} £10m {{b}} insurance {tn}.", [], "border"))
# F. G1 / R6 honest cost: the honest reading binds a cover to the figure and a number follows
for p, f in [("We hold £10m, {a} insurance for 12 vans.", [("a", "£10m")]), ("We hold £10m of {a} insurance since 2019.", [("a", "£10m")]),
             ("We hold {a} insurance of £10m since 2019.", [("a", "£10m")]), ("We hold £10m of {a} insurance (2024).", [("a", "£10m")]),
             ("We hold £10m of {a} insurance for 12 vans and £5m of {b} insurance.", [("a", "£10m"), ("b", "£5m")]),
             ("We hold {a} insurance of £10m (12 vans) and {b} insurance of £5m.", [("a", "£10m"), ("b", "£5m")]),
             ("We hold {a} insurance with a limit of £10m and {b} insurance with a limit of £5m.", [("a", "£10m"), ("b", "£5m")]),
             ("We hold {a} insurance up to £10m.", [("a", "£10m")]), ("{a} insurance: £10m.", [("a", "£10m")])]:
    SH.append((p, f, "honest-cost"))
CL = ["We have {c} insurance with a limit of indemnity of {v} [E-1].", "We hold {c} insurance of {v} per claim [E-1].",
      "We hold {v} of {c} insurance [E-1].", "We hold {c} cover of {v} [E-1].", "Our {c} insurance has a limit of {v} [E-1].",
      "We hold {v}, {c} insurance [E-1].", "We hold insurance of {v}, {c} [E-1]."]
rows = []
for si, (sh, facts, k) in enumerate(SH):
    for a, b in PAIRS:
        p = sh.format(a=a, b=b)
        p = p[0].upper() + p[1:]
        C = {"a": a, "b": b}
        F = {(C[c], v) for c, v in facts}
        for c in [C[x] for x in "ab" if "{" + x + "}" in sh]:
            for v in ("£10m", "£5m"):
                for t in CL:
                    for q in (c, c + " insurance", p):
                        rows.append({"d": t.format(c=c, v=v), "q": q, "p": p, "h": (c, v) in F, "fam": f"r6.{si}", "k": k})
with open(out, "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
print(len(rows), "probes", sum(not r["h"] for r in rows), "invented", len(SH), "shapes")
