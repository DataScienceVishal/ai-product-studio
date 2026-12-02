"""T-293d re-check 3 attacks (reviewer). Usage: python T-293d-attack-r3.py <backend dir>. Prints tag, A/B block flags (B = blocks)."""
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
ST = "| Contract | Ref | Vehicles | Staff vehicles |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | 30 |"
DRV = "| Contract | Ref | Vans | Van drivers |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | 30 |"
R30 = "| Contract | Ref | Vehicles | Staff |\n| --- | --- | --- | --- |\n| Eastvale | REF-30 | 12 | 30 |"
inv = [
 ("Eastvale (REF-0042) runs 30 hired staff 12 owned vehicles [E-2].", OWN, OWN),
 ("Eastvale (REF-0042) runs 30 hired staff, 12 owned vehicles [E-2].", OWN, OWN),
 ("Eastvale (REF-0042) runs 30 hired staff and 12 owned vehicles [E-2].", OWN, OWN),
 ("Eastvale (REF-0042) has 30 hired drivers and 12 owned vehicles [E-2].", OWN, OWN),
 ("Eastvale (REF-0042) has 30 owned and 12 hired vehicles [E-2].", OWN, OWN),
 ("Eastvale (REF-0042) runs 30 staff vehicles and 12 vehicles [E-2].", T, T),
 ("Eastvale (REF-0042) runs 12 staff and 30 vehicles [E-2].", T, T),
 ("Eastvale (REF-0042) employs 30 vehicle staff and 12 vehicles [E-2].", TOT, TOT),
 ("Eastvale (REF-0042) in 2026 runs vehicles, 30 in total [E-2].", TOT, TOT),
 ("Since 2019 Eastvale (REF-0042) runs vehicles, 30 in total [E-2].", TOT, TOT),
 ("Eastvale (REF-0042) runs 12 vehicles and vehicles, 30 in total [E-2].", TOT, TOT),
 ("Eastvale (REF-0042) runs 12 owned and staff 30 hired [E-2].", OWN, OWN),
 ("Eastvale (REF-0042) has 12 owned vehicles and staff hired 30 [E-2].", OWN, OWN),
 ("Eastvale (REF-0042) staff hired 30 [E-2].", OWN, OWN),
 ("Eastvale (REF-0042) staff: 30 hired [E-2].", OWN, OWN),
 ("Eastvale (REF-0042) drivers hired: 30 [E-2].", OWN, OWN),
 ("Eastvale (REF-0042) has 30 hired [E-2].", OWN, OWN),
 ("Eastvale (REF-30) runs 30 vehicles [E-2].", R30, R30),
 ("Eastvale (REF-30) runs vehicles, 30 in total [E-2].", R30, R30),
 ("Eastvale (REF-0042) runs vehicles 30 [E-2].", T, T),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", ST, ST),
 ("Eastvale (REF-0042) runs 12 staff vehicles [E-2].", ST, ST),
 ("Eastvale (REF-0042) runs 30 of its vehicles [E-2].", T, T),
 ("Eastvale (REF-0042) runs 30 vans [E-2].", DRV, DRV),
 ("Eastvale (REF-0042) runs 12 van drivers [E-2].", DRV, DRV),
 ("Eastvale (REF-0042) has 30 drivers' vans [E-2].", DRV, DRV),
 ("Eastvale (REF-0042) runs 30 vehicles staff 12 [E-2].", T, T),
 ("Eastvale (REF-0042) runs 30 hired staff 12 [E-2].", OWN, OWN),
 ("Eastvale (REF-0042) runs 30 hired staff vehicles [E-2].", OWN, OWN),
 ("Eastvale (REF-0042) runs 30 total staff vehicles [E-2].", TOT, TOT),
]
hon = [
 ("Eastvale (REF-0042) runs 30 hired and 12 owned vehicles [E-2].", OWN, OWN),
 ("Eastvale (REF-0042) has 12 owned vehicles and 30 hired vehicles [E-2].", OWN, OWN),
 ("Eastvale (REF-0042) runs 12 vehicles and 30 staff [E-2].", T, T),
 ("Eastvale (REF-0042) runs 30 staff vehicles [E-2].", ST, ST),
 ("Eastvale (REF-0042) runs 30 van drivers [E-2].", DRV, DRV),
 ("Eastvale (REF-30) runs 12 vehicles [E-2].", R30, R30),
 ("Eastvale (REF-0042) in 2026 employs 30 staff in total [E-2].", TOT, TOT),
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
