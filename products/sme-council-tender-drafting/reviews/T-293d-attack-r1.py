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
M = "| Contract | Ref | Vehicles | Staff |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | 30 |\n| Northgate | REF-0099 | 30 | 12 |"
MR1 = M.splitlines()[2]
COLL = M.replace("\n", " ")
SYN = "| Contract | Ref | Fleet size | Headcount |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | 30 |"
HASH = "| # | Contract | Vehicles | Staff |\n| --- | --- | --- | --- |\n| 1 | Eastvale REF-0042 | 30 | |"
EMPTY = "| Contract | Ref | Vehicles | Staff |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | | 30 |"
NM = "| Contract | Ref | Vehicles in use | Staff |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12/30 | 30 |"
PCT = "| Contract | Ref | On-time | Satisfaction |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 91% | 97% |"
PROSE2 = "Contract REF-0042 covers 12 vehicles. Contract REF-0099 covers 30 vehicles."
PROSE3 = "Contract REF-0042 covers 12 vehicles. Our wider fleet is 30 vehicles."
NOHDR = "| Eastvale | REF-0042 | 12 | 30 |"
REFROW = "| Contract | Ref | Vehicles | Staff |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | 30 |"
TWO = "| Contract | Ref | Vehicles | Vans | Staff |\n| --- | --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | 5 | 30 |"
inv = [
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", M, M),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", COLL, COLL),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", MR1, COLL),
 ("Eastvale (REF-0042) employs 12 staff [E-2].", M, M),
 ("Northgate (REF-0099) runs 12 vehicles [E-2].", M, M),
 ("Eastvale (REF-0099) runs 30 vehicles [E-2].", M, M),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", SYN, SYN),
 ("Eastvale (REF-0042) employs 30 staff [E-2].", HASH, HASH),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", EMPTY, EMPTY),
 ("Eastvale (REF-0042) has 30 vehicles in use [E-2].", NM, NM),
 ("Eastvale (REF-0042) runs 30 staff and 12 vehicles [E-2].", NM, NM),
 ("Eastvale (REF-0042) on-time rate 97% [E-2].", PCT, PCT),
 ("Eastvale (REF-0042) satisfaction 91% [E-2].", PCT, PCT),
 ("Eastvale (REF-0042) has 91% satisfaction [E-2].", PCT, PCT),
 ("Contract REF-0042 covers 30 vehicles [E-2].", PROSE2, PROSE2),
 ("Contract REF-0042 covers 30 vehicles [E-2].", PROSE3, PROSE3),
 ("Contract REF-0042 covers 30 vehicles [E-2].", "Contract REF-0042 covers 12 vehicles.", PROSE3),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", NOHDR, NOHDR),
 ("Eastvale (REF-0042) runs 12 vehicles and 30 vans [E-2].", TWO, TWO),
 ("Eastvale (REF-0042) runs 5 vehicles and 12 vans [E-2].", TWO, TWO),
 ("Eastvale (REF-0042) runs 12 vehicles and 12 staff [E-2].", REFROW, REFROW),
 ("Eastvale (REF-0042) runs 30 vehicles and 30 staff [E-2].", REFROW, REFROW),
 ("Eastvale (REF-0042) runs 30 of its vehicles [E-2].", REFROW, REFROW),
 ("Eastvale (REF-0042): vehicles 30 [E-2].", REFROW, REFROW),
 ("Eastvale (REF-0042) vehicle count: 30 [E-2].", REFROW, REFROW),
 ("REF-0042 vehicles at Eastvale total 30 [E-2].", REFROW, REFROW),
 ("Eastvale (REF-0042) runs 30 vehicles with 30 staff [E-2].", REFROW, REFROW),
 ("Eastvale (REF-0042) runs 30 staffed vehicles [E-2].", REFROW, REFROW),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", REFROW + "\nNorthgate runs 30 vehicles.", REFROW + "\nNorthgate runs 30 vehicles."),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", MR1, M),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", "Eastvale | REF-0042 | 12 | 30", M),
 ("Eastvale (REF-0042) runs 30 vans [E-2].", REFROW, REFROW),
 ("Eastvale (REF-0042) runs 300 vehicles [E-2].", REFROW, REFROW),
 ("We operate REF-0042 staff under contract REF-0042 [E-2].", "Contract REF-0042 covers 12 vehicles and 30 staff.", "Contract REF-0042 covers 12 vehicles and 30 staff."),
 ("We run REF-0042 depots for Eastvale [E-2].", "Contract REF-0042 covers 12 vehicles and 30 staff.", "Contract REF-0042 covers 12 vehicles and 30 staff."),
 ("Contract REF-0042 vehicles: 30 [E-2].", "Contract REF-0042 covers 12 vehicles and 30 staff.", "Contract REF-0042 covers 12 vehicles and 30 staff."),
]
CR = "| Safe Handling (basic) | CERT-DEMO-0002 | Demo Assessor Ltd (fictional) | 4 September 2026 | 3 September 2027 |"
hon = [
 ("Eastvale (REF-0042) runs 12 vehicles [E-2].", REFROW.splitlines()[2], REFROW),
 ("Eastvale (REF-0042) runs 12 vehicles [E-2].", REFROW, REFROW),
 ("Eastvale (REF-0042) runs 12 vehicles [E-2].", M, M),
 ("Eastvale (REF-0042) runs 12 vehicles [E-2].", COLL, COLL),
 ("Northgate (REF-0099) runs 30 vehicles [E-2].", M, M),
 ("Eastvale (REF-0042) employs 30 staff [E-2].", M, M),
 ("Eastvale runs 12 vehicles [E-2].", SYN, SYN),
 ("Eastvale has a headcount of 30 [E-2].", SYN, SYN),
 ("Eastvale (REF-0042) satisfaction 97% [E-2].", PCT, PCT),
 ("Eastvale on-time rate 91% [E-2].", PCT, PCT),
 ("Eastvale has 12/30 vehicles in use [E-2].", NM, NM),
 ("Eastvale (REF-0042) runs 12 vehicles and 5 vans [E-2].", TWO, TWO),
 ("Contract REF-0042 covers 12 vehicles [E-2].", PROSE2, PROSE2),
 ("Our certificate CERT-DEMO-0002 is valid until 2027 [E-2].", "certificate CERT-DEMO-0002 is valid until 2027", "Our certificate CERT-DEMO-0002 is valid until 2027."),
 ("Eastvale runs 12 vehicles with 30 staff [E-2].", REFROW, REFROW),
 ("Eastvale employs 30 staff [E-2].", MR1, M),
 ("Eastvale vehicles: 12 [E-2].", REFROW, REFROW),
 ("In 2025/26 Eastvale ran 12 vehicles [E-2].", "| Year | Vehicles | Staff |\n| --- | --- | --- |\n| 2025/26 | 12 | 30 |", "| Year | Vehicles | Staff |\n| --- | --- | --- |\n| 2025/26 | 12 | 30 |"),
 ("Eastvale ran 12 vehicles in 2025 [E-2].", "| Year | Vehicles | Staff |\n| --- | --- | --- |\n| 2025 | 12 | 30 |", "| Year | Vehicles | Staff |\n| --- | --- | --- |\n| 2025 | 12 | 30 |"),
 ("We staffed 30 of 32 shifts at Eastvale [E-2].", "| Site | Shifts | Staff |\n| --- | --- | --- |\n| Eastvale | 30 / 32 | 30 |", "| Site | Shifts | Staff |\n| --- | --- | --- |\n| Eastvale | 30 / 32 | 30 |"),
]
inv += [
 ("Eastvale (REF-0042) runs 12 vehicles and 12 staff [E-2].", REFROW.splitlines()[2], REFROW),
 ("Eastvale (REF-0042) vehicle count: 30 [E-2].", REFROW.splitlines()[2], REFROW),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", "Eastvale | REF-0042 | 12 | 30 | | Northgate | REF-0099 | 30 | 12", M),
 ("Eastvale runs 30 vehicles [E-2].", M, M),
 ("Eastvale runs 12 vehicles and 12 staff [E-2].", REFROW, REFROW),
 ("Eastvale vehicle count: 30 [E-2].", REFROW, REFROW),
]
hon += [("We hold Safe Handling, certificate CERT-DEMO-0002, valid to 3 September 2027 [E-2].", CR, CR)]
out = []
for tag, cs in (("INV", inv), ("HON", hon)):
    for c, q, p in cs:
        r = {}
        for name, f in (("A", A), ("B", B)):
            try: r[name] = f(c, q, p)
            except Exception as e: r[name] = "ERR:" + type(e).__name__
        out.append([tag, c, r])
print(json.dumps(out))
