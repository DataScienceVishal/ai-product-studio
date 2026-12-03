"""T-302 review probes: signed cells vs unsigned claims (INV), honest shapes (HON). Usage: python T-302-probe.py <backend dir>.
Prints [tag, claim, evidence tail, {A, B}] (True = blocks), same A/B harness as T-293d-attack-r8.py."""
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
def tab(cell, h="Staff", ref="REF-0042"):
    return f"| Contract | Ref | Vehicles | {h} |\n| --- | --- | --- | --- |\n| Eastvale | {ref} | 12 | {cell} |"
rows=[]
def r(tag, claim, ev, quote=None):
    q = quote if quote is not None else ev
    rows.append([tag, claim, ev[-40:], {"A":A(claim,q,ev),"B":B(claim,q,ev)}])
for c in ["-30","– 30","−30","—30","+30","30-","30 –","±30","(30)","-£30","£-30"]:
    r("INV","Eastvale employs 30 staff [E-2].",tab(c))
    r("INV","Eastvale (REF-0042) employs 30 staff [E-2].",tab(c))
    r("INV","Eastvale employs 12 – 30 staff [E-2].",tab(c))
    r("INV","Eastvale employs 12 - 30 staff [E-2].",tab(c))
    r("INV","Eastvale — 30 staff — is our largest site [E-2].",tab(c))
    r("INV","Eastvale has a team of - 30 staff [E-2].",tab(c))
    r("INV","Eastvale employs (30) staff [E-2].",tab(c))
    r("INV","Eastvale employs 30 staff [E-2].","Report dated 30 June 2024.\n"+tab(c))
    r("INV","Eastvale employs 30 staff [E-2].",tab(c), quote="Eastvale")
for c,cl in [("-£30","Eastvale costs £30 per visit [E-2]."),("£-30","Eastvale costs £30 per visit [E-2]."),("-30%","Eastvale is 30% complete [E-2]."),("30% -","Eastvale is 30% complete [E-2]."),("- 30 %","Eastvale is 30% complete [E-2].")]:
    r("INV",cl,tab(c,h="Cost"))
# honest
r("HON","Eastvale employs 30 staff [E-2].",tab("30"))
r("HON","Eastvale employs 30+ staff [E-2].",tab("30+"))
r("HON","Eastvale employs over 30 staff [E-2].",tab("30+"))
r("HON","Eastvale employs 12-30 staff [E-2].",tab("12-30"))
r("HON","Eastvale employs 12 – 30 staff [E-2].",tab("12 – 30"))
r("HON","In 2024-25 Eastvale employs 30 staff [E-2].","| Year | Staff |\n| --- | --- |\n| 2024-25 | 30 |")
r("HON","Eastvale follows procedure QMS-07 [E-2].","| Procedure | Owner |\n| --- | --- |\n| QMS-07 | Quality lead |")
r("HON","Eastvale staffing rose by 30 [E-2].","| Contract | Change |\n| --- | --- |\n| Eastvale | +30 |")
r("HON","Eastvale staffing fell by 30 [E-2].","| Contract | Change |\n| --- | --- |\n| Eastvale | -30 |")
r("HON","Week -6 is contract kick-off [E-2].","-6 | Contract kick-off | | -2 | Mobilise |")
r("HON","Eastvale employs 30 staff [E-2].","Eastvale employs 30 staff across two depots.")
r("HON","The temperature fell to -30 degrees [E-2].","The temperature fell to -30 degrees.")
for x in rows: print(json.dumps(x, ensure_ascii=False))
