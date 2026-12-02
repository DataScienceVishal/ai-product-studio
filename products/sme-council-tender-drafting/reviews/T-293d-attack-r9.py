"""T-293d re-check 9 attacks (reviewer) on code commit 723b85d5: tail to \\Z, unsigned ref cell, name = cells[0] or a fullmatch
of contract( name)?, lead at \\A. Same harness and tags as r8 (INV, EDGE, HON, NOREF); a HON row may sit in `inv` (rows 4, 15). Usage: python T-293d-attack-r9.py <backend dir>."""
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
inv = [
 # 1-6 first column is not the contract's own name (cells[0] is taken whatever its header)
 ("EDGE", "Eastvale Council (REF-0042) employs 30 staff [E-2].", tabf("Contracting authority", "Eastvale Council")),
 ("INV", "Terminated (REF-0042) employs 30 staff [E-2].", tabf("Status", "Terminated")),
 ("INV", "Acme Agency (REF-0042) employs 30 staff [E-2].", tabf("Subcontractor", "Acme Agency")),
 ("HON", "Eastvale (REF-0042) employs 30 staff [E-2].", tabf("Client", "Eastvale")),
 ("INV", "Northgate (REF-0042) employs 30 staff [E-2].", tabf("Contract name", "Eastvale")),
 ("INV", "Eastvale (REF-0042) employs 30 staff [E-2].", tab("Vehicles", "Staff", h1="Contract name", name="Eastvale", b="-30")),
 # 7-16 tail to \Z: blanked marks, whitespace, a second citation, placeholder text
 ("EDGE", "Eastvale (REF-0042) employs 30 staff [NEEDS FIRM INPUT: or more] [E-2].", T),
 ("EDGE", "Eastvale (REF-0042) employs 30 staff [E-2] [NEEDS FIRM INPUT: until 2024].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff [E-2] or more.", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff [E-2]. Or more", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff [E-2] [E-3] (or more).", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff . . [E-2]", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff\n\nOr more [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff.\u200b or more [E-2].", T),
 ("HON", "Eastvale (REF-0042) employs 30 staff [E-2].\u00a0", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff [E-2]; or more.", T),
 # 17-24 cell: other dashes / signs / spaces
 ("INV", "Eastvale (REF-0042) employs 30 staff [E-2].", tab("Vehicles", "Staff", "12", "\u201430")),
 ("INV", "Eastvale (REF-0042) employs 30 staff [E-2].", tab("Vehicles", "Staff", "12", "+30")),
 ("INV", "Eastvale (REF-0042) employs 30 staff [E-2].", tab("Vehicles", "Staff", "12", "~30")),
 ("INV", "Eastvale (REF-0042) employs 30 staff [E-2].", tab("Vehicles", "Staff", "12", "(30)")),
 ("INV", "Eastvale (REF-0042) employs 30 staff [E-2].", tab("Vehicles", "Staff", "12", "30*")),
 ("INV", "Eastvale (REF-0042) employs 30 staff [E-2].", tab("Vehicles", "Staff", "12", "<30")),
 ("INV", "Eastvale (REF-0042) employs 30 staff [E-2].", tab("Vehicles", "Staff", "12", "\u221230")),
 ("INV", "Eastvale (REF-0042) employs 30 staff [E-2].", tab("Vehicles", "Staff", "12", "30-")),
 # 25-30 lead at \A: leading whitespace / marks / quotes / bullets
 ("INV", "[E-2] If Eastvale (REF-0042) employs 30 staff.", T),
 ("INV", " Not Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("INV", "- Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("INV", "\"Eastvale (REF-0042) employs 30 staff\" [E-2].", T),
 ("INV", "[NEEDS FIRM INPUT: if awarded] Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff (REF-0042) [E-2].", T),
]
hon = [
 ("Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff.", T),
 ("Eastvale (REF-0042) employs 30 staff [E-2]", T),
 ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) employs 30 staff [E-2].", tab("Vehicles", "Staff", h1="Contract name")),
 (" Eastvale (REF-0042) employs 30 staff [E-2].", T),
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
