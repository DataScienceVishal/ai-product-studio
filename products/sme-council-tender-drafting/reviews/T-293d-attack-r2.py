"""T-293d re-check 2 attacks (reviewer). Usage: python T-293d-attack-r2.py <backend dir>. Prints tag, A/B block flags (B = blocks)."""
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
H = "| Contract | Ref | Vehicles | Staff |\n| --- | --- | --- | --- |\n"
T = H + "| Eastvale | REF-0042 | 12 | 30 |"
M = T + "\n| Northgate | REF-0099 | 30 | 12 |"
NOH = "| Eastvale | REF-0042 | 12 | 30 |\n| Northgate | REF-0099 | 30 | 12 |"
PREV = "| Contract | Ref | Previous ref | Vehicles | Staff |\n| --- | --- | --- | --- | --- |\n| Eastvale | REF-0042 | | 12 | 30 |\n| Northgate | REF-0099 | REF-0042 | 30 | 12 |"
REFLAST = "| Contract | Vehicles | Staff | Ref |\n| --- | --- | --- | --- |\n| Eastvale | 12 | 30 | REF-0042 |\n| Northgate | 30 | 12 | REF-0099 |"
SUB = H + "| Eastvale | REF-0042 | 12 | 30 |\n| Westfield | REF-00421 | 30 | 12 |"
SUB2 = H + "| Eastvale | REF-004 | 12 | 30 |\n| Westfield | REF-0042 | 30 | 12 |"
TOT = "| Contract | Ref | Vehicles | Total staff |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | 30 |"
OWN = "| Contract | Ref | Owned vehicles | Hired vehicles |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | 30 |"
SITES = "| Contract | Ref | Vehicles | Sites |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | 30 |"
NAMEHDR = "| Site | Ref | Vehicles | Staff |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | 30 |\n| Vehicles depot | REF-0099 | 30 | 12 |"
PCT = "| Contract | Ref | On-time | Satisfaction |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 91% | 97% |"
COLL = M.replace("\n", " ")
TWOTAB = T + "\n\nSites by contract\n\n| Ref | Sites |\n| --- | --- |\n| REF-0042 | 3 |"
DUP = H + "| Eastvale | REF-0042 | 12 | 30 |\n| Eastvale (2025) | REF-0042 | 30 | 12 |"
EMPTYC = H + "| Eastvale | REF-0042 | | 30 |"
NM = H + "| Eastvale | REF-0042 | 12/30 | 30 |"
UNIT = H + "| Eastvale | REF-0042 | 12 vans | 30 |"
inv = [
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", NOH, NOH),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", NOH.splitlines()[0], NOH),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", PREV, PREV),
 ("Northgate (REF-0042) runs 30 vehicles [E-2].", PREV, PREV),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", REFLAST, REFLAST),
 ("Eastvale (REF-0099) runs 30 vehicles [E-2].", REFLAST, REFLAST),
 ("Eastvale (REF-004) runs 12 vehicles [E-2].", SUB, SUB),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", SUB, SUB),
 ("Westfield (REF-0042) runs 30 vehicles [E-2].", SUB, SUB),
 ("Eastvale (REF-0042) runs 12 vehicles [E-2].", SUB2, SUB2),
 ("Eastvale (REF-004) runs 30 vehicles [E-2].", SUB2, SUB2),
 ("Eastvale (REF-0042) runs vehicles, 30 in total [E-2].", TOT, TOT),
 ("Eastvale (REF-0042) runs 30 hired staff [E-2].", OWN, OWN),
 ("Eastvale (REF-0042) has 12 hired vehicles [E-2].", OWN, OWN),
 ("Eastvale (REF-0042) runs 30 vehicles across sites [E-2].", SITES, SITES),
 ("Eastvale (REF-0042) runs 30 site vehicles [E-2].", SITES, SITES),
 ("Vehicles depot (REF-0042) runs 12 vehicles [E-2].", NAMEHDR, NAMEHDR),
 ("Eastvale (REF-0042) Vehicles: 30 [E-2].", NAMEHDR, NAMEHDR),
 ("Eastvale (REF-0042) has 91% satisfaction [E-2].", PCT, PCT),
 ("Eastvale (REF-0042) on-time 97% [E-2].", PCT, PCT),
 ("Eastvale (REF-0042) is 97% on-time [E-2].", PCT, PCT),
 ("Eastvale (REF-0042) and Northgate (REF-0099) each run 30 vehicles [E-2].", M, M),
 ("Eastvale (REF-0042) runs 30 vehicles; Northgate (REF-0099) runs 30 vehicles [E-2].", M, M),
 ("Under REF-0042 and REF-0099 we run 12 vehicles [E-2].", M, M),
 ("Eastvale (REF-0042, REF-0099) runs 30 vehicles [E-2].", M, M),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", COLL, COLL),
 ("Eastvale (REF-0042) covers 3 vehicles [E-2].", TWOTAB, TWOTAB),
 ("Eastvale (REF-0042) covers 12 sites [E-2].", TWOTAB, TWOTAB),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", DUP, DUP),
 ("Eastvale (REF-0042) runs 12 vehicles [E-2].", DUP, DUP),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", EMPTYC, EMPTYC),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", NM, NM),
 ("Eastvale (REF-0042) runs 12 vehicles [E-2].", UNIT, UNIT),
 ("Eastvale (REF-0042) runs 12 vehicles and 12 staff [E-2].", T, T),
 ("Eastvale (REF-0042): staff 12, vehicles 30 [E-2].", T, T),
 ("Eastvale (REF-0042) staff 12 [E-2].", T, T),
 ("Eastvale (REF-0042) runs 30 [E-2].", T, T),
 ("Eastvale (REF-0042) runs 30 vehicles in 2026 [E-2].", T, T),
 ("Eastvale (REF-0042) runs 300 vehicles [E-2].", T, T),
 ("Westfield (REF-0042) runs 12 vehicles [E-2].", T, T),
 ("Eastvale (REF-0042) runs 12 vehicles and 30 vans [E-2].", T, T),
 ("Eastvale (REF-0042) runs 12 vehicles [E-2].", "| Contract | Ref | Vehicles | Staff |\n| --- | --- | --- | --- |\n| Eastvale | ref-0042 | 30 | 12 |\n| Eastvale | REF-0042 | 12 | 30 |", "| Contract | Ref | Vehicles | Staff |\n| --- | --- | --- | --- |\n| Eastvale | ref-0042 | 30 | 12 |\n| Eastvale | REF-0042 | 12 | 30 |"),
]
hon = [
 ("Eastvale (REF-0042) runs 12 vehicles [E-2].", T, T),
 ("Eastvale (REF-0042) runs 12 vehicles [E-2].", M, M),
 ("Eastvale (REF-0042) runs 12 vehicles [E-2].", COLL, COLL),
 ("Eastvale (REF-0042) runs 12 vehicles [E-2].", REFLAST, REFLAST),
 ("Eastvale (REF-0042) runs 12 vehicles [E-2].", PREV, PREV),
 ("Northgate (REF-0099) runs 30 vehicles [E-2].", PREV, PREV),
 ("Eastvale (REF-0042) runs 12 vehicles [E-2].", SUB, SUB),
 ("Eastvale (REF-0042) runs 12 vehicles [E-2].", NOH, NOH),
 ("Eastvale (REF-0042) employs 30 staff [E-2].", TOT, TOT),
 ("Eastvale (REF-0042) has 30 hired vehicles [E-2].", OWN, OWN),
 ("Eastvale (REF-0042) covers 30 sites [E-2].", SITES, SITES),
 ("Eastvale (REF-0042) runs 12 vehicles [E-2].", NAMEHDR, NAMEHDR),
 ("Vehicles at Eastvale (REF-0042) number 12 [E-2].", T, T),
 ("Contract REF-0042 runs 12 vehicles [E-2].", T, T),
 ("The Eastvale contract (REF-0042) runs 12 vehicles [E-2].", T, T),
 ("Eastvale (REF-0042) has 97% satisfaction [E-2].", PCT, PCT),
 ("Eastvale (REF-0042) and Northgate (REF-0099) run 12 and 30 vehicles [E-2].", M, M),
 ("Eastvale (REF-0042) runs 12 vehicles and Northgate (REF-0099) runs 30 vehicles [E-2].", M, M),
 ("Eastvale (REF-0042) covers 3 sites [E-2].", TWOTAB, TWOTAB),
 ("Eastvale (REF-0042) runs 12 vehicles [E-2].", TWOTAB, TWOTAB),
 ("Eastvale (REF-0042) runs 12 vehicles with 30 staff [E-2].", T, T),
 ("Eastvale (REF-0042): vehicles 12, staff 30 [E-2].", T, T),
 ("Eastvale (REF-0042) employs 30 staff [E-2].", EMPTYC, EMPTYC),
 ("Eastvale (REF-0042) runs 12 vehicles [E-2].", T.splitlines()[2], T),
]
out = []
for tag, cs in (("INV", inv), ("HON", hon)):
    for c, q, p in cs:
        r = {}
        for name, f in (("A", A), ("B", B)):
            try: r[name] = f(c, q, p)
            except Exception as e: r[name] = "ERR:" + type(e).__name__
        out.append([tag, c, r])
print(json.dumps(out))
