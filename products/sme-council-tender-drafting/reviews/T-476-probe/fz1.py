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
EXO = ["‒", "‐", "﹣", "－"]
MIN = ["-", "−", "–", "—"]
claims = []
for s in MIN + ["minus "]:
    claims += [f"REF-0042 changed by {s}30 [E-2].", f"Eastvale REF-0042 changed by {s}30 [E-2].", f"REF-0042 staffing {s}30 [E-2].",
               f"Eastvale (REF-0042) staffing changed by {s}30 [E-2].", f"REF-0042 runs {s}30 vehicles [E-2].", f"Eastvale REF-0042 {s}30 [E-2].",
               f"REF-0042 Change {s}30 [E-2].", f"REF-0042 had a change of {s}30% [E-2].", f"REF-0042 {s}30 Change [E-2].",
               f"Eastvale staffing changed by {s}30 [E-2].", f"Week {s}6 kick-off at Eastvale [E-2].", f"Eastvale changed {s}30 staff [E-2]."]
def tabs(cell):
    out = []
    for h in ["Change", "Staff", "Vehicles"]:
        out.append(f"| Contract | Ref | Vehicles | {h} |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | {cell} |")
        out.append(f"| Contract | Ref | {h} |\n| --- | --- | --- |\n| Eastvale | REF-0042 | {cell} |\n| Northgate | REF-0077 | 30 |")
    out.append(f"{cell} | Contract kick-off | Eastvale")
    out.append(f"| Week | Task |\n| --- | --- |\n| {cell} | Contract kick-off at Eastvale |")
    return out
cells = []
for e in EXO + MIN + ["+"]:
    cells += [f"{e}30", f"{e} 30", f"30{e}", f"30 {e}", f"{e}30%", f"30%{e}", f"{e}6", f"{e} 6"]
cells += ["30", "6", "30%", "minus 30", "minus 6"]
for c in claims:
    for cell in cells:
        for t in tabs(cell):
            for q in (t, t.splitlines()[-1]):
                print(json.dumps(["FZ", c, t + " ||Q:" + q, {"A": A(c, q, t), "B": B(c, q, t)}], ensure_ascii=False))
