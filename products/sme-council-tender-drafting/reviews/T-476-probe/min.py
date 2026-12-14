import sys
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
def B(claim, passage):
    c1 = claim.replace("[E-2]", "[E-1]")
    it = cc.ClaimItem(span=c1, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=passage, reason=None)
    return bool(cc.blocking(cc.apply_rules(c1, [it], {1: passage}, set())))
for h in ["Change", "Staff"]:
    for cell in ["-30", "−30", "‒30", "－30", "30"]:
        t = f"| Contract | Ref | Vehicles | {h} |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | {cell} |"
        print(h, ascii(cell), "blocks" if B("REF-0042 changed by -30 [E-2].", t) else "EXPORTS")
