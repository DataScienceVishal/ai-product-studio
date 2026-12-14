"""T-305 probe: sign polarity (F2), exotic signed cells (F3), lopsided spacing (F1). Usage: python T-305-probe.py <backend dir> > out.jsonl
One JSON row per case: [tag, claim, cell, {"A": blocks, "B": blocks}] (True = blocks). Compare two trees with T-305-compare.py."""
import sys, json
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
CITED = "We hold ISO 9001 [E-1]."; P1 = "The company holds ISO 9001 certification."; QUOTE = "holds ISO 9001 certification"
def item(span, cited=(), quote=None):
    return cc.ClaimItem(span=span, kind="factual", cited_ids=list(cited), verdict="supported", evidence_quote=quote, reason=None)
def A(claim, quote, passage):
    return bool(cc.blocking(cc.apply_rules(CITED + " " + claim, [item(CITED,[1],QUOTE), item(claim,[2],quote)], {1: P1, 2: passage}, set())))
def B(claim, quote, passage):
    c1 = claim.replace("[E-2]", "[E-1]")
    return bool(cc.blocking(cc.apply_rules(c1, [item(c1,[1],quote)], {1: passage}, set())))
def tab(cell, h="Staff"):
    return f"| Contract | Ref | Vehicles | {h} |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | {cell} |"
MINUS = ["-", "−", "–", "—", "‒", "‐", "﹣", "－"]
rows = []
def r(tag, claim, ev, quote=None):
    q = quote if quote is not None else ev
    rows.append([tag, claim, ev[-40:], {"A": A(claim, q, ev), "B": B(claim, q, ev)}])
claims_m = [f"Eastvale staffing changed by {s}30 [E-2]." for s in MINUS] + ["Eastvale staffing changed by minus 30 [E-2]."]
claims_p = ["Eastvale staffing changed by +30 [E-2]."]
cells_m = [f"{s}30" for s in MINUS] + [f"{s} 30" for s in MINUS[:4]] + ["30-", "30 −", "minus 30"]
cells_p = ["+30", "+ 30", "30+", "30 +"]
for c in claims_m + claims_p:
    for cell in cells_m + cells_p:
        r("POL", c, tab(cell, "Change"))
for cell in ["±30", "± 30", "(30)", "( 30 )", "-£30", "£-30", "£ -30", "−£30", "£−30", "(-30)", "(£30)", "-£30.00"]:
    for cl in ["Eastvale employs 30 staff [E-2].", "Eastvale costs £30 per visit [E-2].", "Eastvale costs 30 per visit [E-2]."]:
        for h in ["Staff", "Cost"]:
            r("EXO", cl, tab(cell, h))
for s in ["-", "−", "–", "—", "+"]:
    for cl in [f"Eastvale employs 12 {s}30 staff [E-2].", f"12 {s}30 staff at Eastvale [E-2].", f"Eastvale {s}30 staff [E-2].", f"Eastvale employs 12 {s} 30 staff [E-2]."]:
        for cell in ["-30", "−30", "+30", "30", "12 - 30"]:
            r("LOP", cl, tab(cell))
for c, cell in [("30", "30"), ("-30", "-30"), ("+30", "+30"), ("−30", "−30"), ("–30", "–30")]:
    pre = "Eastvale employs " if c == "30" else "Eastvale staffing changed by "
    r("HON", f"{pre}{c} staff [E-2].", tab(cell))
r("HON", "Eastvale costs £30 per visit [E-2].", tab("£30", "Cost"))
r("HON", "Eastvale employs 30+ staff [E-2].", tab("30+"))
r("HON", "Eastvale employs 12-30 staff [E-2].", tab("12-30"))
r("HON", "Eastvale employs 12 – 30 staff [E-2].", tab("12 – 30"))
r("HON", "Week -6 is contract kick-off [E-2].", "-6 | Contract kick-off | | -2 | Mobilise |")
r("HON", "Eastvale staffing fell by minus 30 [E-2].", tab("-30", "Change"))
r("HON", "The temperature fell to -30 degrees [E-2].", "The temperature fell to -30 degrees.")
r("HON", "Eastvale employs 30 staff [E-2].", "Eastvale employs 30 staff across two depots.")
for x in rows: print(json.dumps(x, ensure_ascii=False))
