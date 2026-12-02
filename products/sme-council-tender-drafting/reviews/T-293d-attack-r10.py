"""T-293d re-check 10 attacks (reviewer) on code commit 55f93168: column 0 names the contract only under an empty or
contract( name)?|client|project|name header. Same harness and tags as r9. Usage: python T-293d-attack-r10.py <backend dir>."""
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
def tab(h3, h4, a="12", b="30", name="Eastvale", ref="REF-0042", h1="Contract", h2="Ref"):
    return f"| {h1} | {h2} | {h3} | {h4} |\n| --- | --- | --- | --- |\n| {name} | {ref} | {a} | {b} |"
def tab2(h3="Vehicles", h4="Staff"):
    return (f"| Contract | Ref | {h3} | {h4} |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | 30 |\n"
            f"| Northgate | REF-0043 | 30 | 12 |")
T = tab("Vehicles", "Staff")
OWN = tab("Owned vehicles", "Hired vehicles")
TWO = tab2()
SAME = ("| Contract | Ref | Vehicles | Staff |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | 30 |\n"
        "| Eastvale | REF-0043 | 30 | 12 |")
T3 = ("| Contract | Ref | Vehicles | Hired vehicles | Staff |\n| --- | --- | --- | --- | --- |\n"
      "| Eastvale | REF-0042 | 12 | 7 | 30 |")
def tabf(h1, name, h3="Vehicles", h4="Staff", a="12", b="30"):
    return tab(h3, h4, a, b, name=name, h1=h1)
def t5(h0, n0, h2, n2, h3="Vehicles", h4="Staff", a="12", b="30"):
    return (f"| {h0} | Ref | {h2} | {h3} | {h4} |\n| --- | --- | --- | --- | --- |\n| {n0} | REF-0042 | {n2} | {a} | {b} |")
inv = [
 # 1-4 a name column holding a status word or another entity (the row's own label: EDGE)
 ("EDGE", "Terminated (REF-0042) employs 30 staff [E-2].", tabf("Name", "Terminated")),
 ("EDGE", "Lost (REF-0042) runs 30 vehicles [E-2].", tabf("Project", "Lost", h4="Vehicles")),
 ("EDGE", "Acme Agency (REF-0042) employs 30 staff [E-2].", tabf("Client", "Acme Agency")),
 ("EDGE", "Terminated (REF-0042) employs 30 staff [E-2].", tabf("", "Terminated")),
 # 5-8 duplicate name columns: a second Contract / Contract name column with another entity
 ("EDGE", "Acme (REF-0042) employs 30 staff [E-2].", t5("Contract", "Eastvale", "Contract", "Acme")),
 ("HON", "Acme (REF-0042) employs 30 staff [E-2].", t5("Status", "Terminated", "Contract name", "Acme")),
 ("INV", "Terminated (REF-0042) employs 30 staff [E-2].", t5("Status", "Terminated", "Contract name", "Eastvale")),
 ("INV", "Acme (REF-0042) employs 30 staff [E-2].", t5("Name", "Eastvale", "Contractor", "Acme")),
 # 9-16 odd spacing / case / punctuation in the column 0 header
 ("INV", "Terminated (REF-0042) employs 30 staff [E-2].", tabf("Contract  status", "Terminated")),
 ("INV", "Terminated (REF-0042) employs 30 staff [E-2].", tabf("Name status", "Terminated")),
 ("INV", "Terminated (REF-0042) employs 30 staff [E-2].", tabf("Client:", "Terminated")),
 ("INV", "Terminated (REF-0042) employs 30 staff [E-2].", tabf("Names", "Terminated")),
 ("INV", "Terminated (REF-0042) employs 30 staff [E-2].", tabf("Project\u00a0status", "Terminated")),
 ("INV", "Terminated (REF-0042) employs 30 staff [E-2].", tabf("Contract\nstatus", "Terminated")),
 ("INV", "Acme (REF-0042) employs 30 staff [E-2].", tabf("Sub-client", "Acme")),
 ("INV", "Acme (REF-0042) employs 30 staff [E-2].", tabf("Client (sub)", "Acme")),
]
hon = [
 ("Eastvale (REF-0042) employs 30 staff [E-2].", tabf("CONTRACT", "Eastvale")),
 ("Eastvale (REF-0042) employs 30 staff [E-2].", tabf("contract name", "Eastvale")),
 ("Eastvale (REF-0042) employs 30 staff [E-2].", tabf(" Client ", "Eastvale")),
 ("Eastvale (REF-0042) employs 30 staff [E-2].", tabf("Contract  name", "Eastvale")),
 ("Eastvale (REF-0042) employs 30 staff [E-2].", tabf("", "Eastvale")),
 ("Eastvale (REF-0042) employs 30 staff [E-2].", t5("Status", "Live", "Contract", "Eastvale")),
]
out = []
noref = [("NOREF", c.replace(" (REF-0042)", "").replace(" (REF-0043)", ""), p) for _, c, p in inv]
for tag, c, p in list(inv) + [("HON", c, p) for c, p in hon] + noref:
    r = {}
    for name, f in (("A", A), ("B", B)):
        try: r[name] = f(c, p, p)
        except Exception as e: r[name] = "ERR:" + type(e).__name__
    out.append([tag, c, r])
print(json.dumps(out))
