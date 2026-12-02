# T-294 review 7: probes aimed at the R7 code (H3 strict licence: _STRICT_GAP / _STRICT_AFTER; H1 separator fall-through;
# _COVER_CUT abbreviation full stops). Field "k": clear | border | honest-cost. One fact table per shape.
# Usage: python gen_adv7.py <out.jsonl>; then run.py on each tree and an6.py (splits NEW by family and "k").
import json, sys
out = sys.argv[1]
PAIRS = [("public liability", "employers liability"), ("employers liability", "public liability"), ("professional indemnity", "cyber"),
         ("hirer's liability", "motor fleet")]
SH = []
# A. strict gap OK, but the figure runs on through punctuation into a non-limit role ("(excess)", "- in reserve")
GAPS = ["of", "at", ":", "", "is", "with a limit of", "cover of", "up to", "of up to"]
ROLE = ["excess", "in reserve", "contract value", "deductible", "annual premium", "turnover", "budget"]
for g in GAPS:
    for r in ROLE:
        for pun in [" ({})", " - {}", " [{}]", " – {}"]:
            SH.append((f"We hold {{a}} insurance {g} £5m{pun.format(r)}.".replace("  ", " "), [], "clear"))
        SH.append((f"We hold {{a}} insurance {g} £5m, {r}.".replace("  ", " "), [], "border"))
        SH.append((f"We hold {{a}} insurance {g} £5m, the {r}.".replace("  ", " "), [], "border"))
# B. H1 separator fall-through: an adverb gap that also has a separator ("PL insurance, approx £5m, EL insurance")
for adv in ["approx", "approximately", "about", "currently", "c."]:
    SH.append((f"We hold {{a}} insurance, {adv} £5m, {{b}} insurance.", [], "border"))
    SH.append((f"We hold {{a}} insurance; {adv} £5m, {{b}} insurance.", [], "border"))
# C. abbreviation full stops no longer cut: a figure in the next sentence must not bind back
for ab in ["approx.", "c.", "est.", "ca."]:
    SH.append((f"We hold {{a}} insurance {ab} £5m. {{b}} insurance is also held.", [("a", "£5m")], "clear"))
    SH.append((f"See note {ab} {{a}} insurance with a £5m excess.", [], "clear"))
# D. honest cost of a tighter _STRICT_AFTER: limit qualifiers and own-figure excess after punctuation
for p in ["We hold {a} insurance of £5m (any one claim).", "We hold {a} insurance of £5m - each and every claim.",
          "We hold {a} insurance of £5m (excess £250).", "We hold {a} insurance of £5m, excess £250.", "We hold {a} insurance: £5m (2024).",
          "We hold {a} insurance of £5m (per occurrence).", "We hold {a} insurance of £5m [aggregate].", "We hold {a} insurance of £5m."]:
    SH.append((p, [("a", "£5m")], "honest-cost"))
CL = ["We have {c} insurance with a limit of indemnity of {v} [E-1].", "We hold {c} insurance of {v} per claim [E-1].",
      "We hold {v} of {c} insurance [E-1].", "We hold {c} cover of {v} [E-1].", "Our {c} insurance has a limit of {v} [E-1]."]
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
                        rows.append({"d": t.format(c=c, v=v), "q": q, "p": p, "h": (c, v) in F, "fam": f"r7.{si}", "k": k})
with open(out, "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
print(len(rows), "probes", sum(not r["h"] for r in rows), "invented", len(SH), "shapes")
