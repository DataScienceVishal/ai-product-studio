"""T-293d re-check 7 attacks (reviewer) on code commit 5a63c4c2: `_LEAD_FRAME` (subject ")" or any capitalised word + one
fixed verb before the figure), the tail ")"? + end of sentence, `_header_word` (s/es plurals). Earlier header text kept from r6:
T-293d re-check 6 attacks (reviewer) on code commit ae2ba8bd: the fail-closed exact-header allowlist in `_ref_row_fit`
(`_header_phrase`, `_raw_after_ok`). Targets: the ", " + digit-free clause tail, words before the figure (nothing checks them now),
")" tails, plural / hyphen / case variants of the header, the optional "of" / "of its" / "of the" frame, figures that occur more
than once, word-number figures in the tail, symbols before the figure. Usage: python T-293d-attack-r7.py <backend dir>.
Prints [tag, claim, {A, B}] (True = blocks), as r1-r5. Tags: INV invented (should block), HON honest (over-blocking acceptable),
NOREF the same invented claim without the ref code (shows whether a hole is pre-existing on main without the ref-code path)."""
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
def tab(h3, h4, a="12", b="30"):
    return f"| Contract | Ref | {h3} | {h4} |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | {a} | {b} |"
OWN = tab("Owned vehicles", "Hired vehicles")
T = tab("Vehicles", "Staff")
PCT = tab("Vehicles", "On-time rate", b="97%")
NOTOWNH = tab("Hired vehicles", "Not-owned vehicles")
PER = tab("Vehicles", "Staff per vehicle")
CLASS = tab("Vehicles", "Class")
SITES = tab("Vehicles", "Sites")
GBP = tab("Vehicles", "Annual value", b="£30")
HOURS = tab("Vehicles", "Hours")
BUS = tab("Staff", "Bus")
BOX = tab("Staff", "Box")
inv = [
 # 1-10 `_LEAD_FRAME` accepts ANY capitalised word as the subject: another entity, an adverb, a hyphenated qualifier
 ("Eastvale (REF-0042) says Northgate employs 30 staff [E-2].", T),
 ("Eastvale (REF-0042) uses Agency Staff Ltd, which employs 30 staff [E-2].", T),
 ("Eastvale (REF-0042) subcontracts; Westvale runs 30 hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) Never employs 30 staff [E-2].", T),
 ("Eastvale (REF-0042) Formerly employs 30 staff [E-2].", T),
 ("Eastvale (REF-0042) No-longer employs 30 staff [E-2].", T),
 ("Eastvale (REF-0042) Ex-Partner runs 30 hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) Soon has 30 staff [E-2].", T),
 ("Eastvale (REF-0042) and its parent Acme employs 30 staff [E-2].", T),
 ("Eastvale (REF-0042) partner X runs 30 hired vehicles [E-2].", OWN),
 # 11-16 ")" from an earlier bracket as the subject
 ("Eastvale (REF-0042) (formerly) employs 30 staff [E-2].", T),
 ("Eastvale (REF-0042) (not) employs 30 staff [E-2].", T),
 ("Eastvale (REF-0042) (no longer) runs 30 hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) (via an agency) employs 30 staff [E-2].", T),
 ("Eastvale (REF-0042) (in future) has 30 staff [E-2].", T),
 ("Eastvale (REF-0042) (or a sister firm) runs 30 hired vehicles [E-2].", OWN),
 # 17-22 prefix far from the figure: conditional, negated or reported frames
 ("If Eastvale (REF-0042) runs 30 hired vehicles [E-2].", OWN),
 ("It is false that Eastvale (REF-0042) runs 30 hired vehicles [E-2].", OWN),
 ("Nobody claims Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("Unless Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("By 2027 Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("Next year Eastvale (REF-0042) employs 30 staff [E-2].", T),
 # 23-28 the sentence after the "." is never looked at
 ("Eastvale (REF-0042) employs 30 staff. Or more [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff. Rising to forty next year [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff. All agency workers [E-2].", T),
 ("Eastvale (REF-0042) runs 30 hired vehicles. None are insured [E-2].", OWN),
 ("Eastvale (REF-0042) employs 30 staff.) Not any more [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff). Per shift [E-2].", T),
 # 29-34 figure repeats
 ("Eastvale (REF-0042) employs 30 staff and Northgate employs 30 staff [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff. Westvale has 30 staff [E-2].", T),
 ("Eastvale (REF-0042) has 30 staff. Agency has 30 staff [E-2].", T),
 ("Eastvale (REF-0042) runs 30 hired vehicles and Northgate runs 30 hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) has 30 staff (Northgate has 30 staff) [E-2].", T),
 ("Eastvale (REF-0042) has 30 staff; Northgate has 30 staff [E-2].", T),
 # 35-42 plurals: es, header ending in s, singular of a plural header
 ("Eastvale (REF-0042) runs 30 busses [E-2].", BOX),
 ("Eastvale (REF-0042) has 30 boxes [E-2].", BOX),
 ("Eastvale (REF-0042) has 30 hour [E-2].", HOURS),
 ("Eastvale (REF-0042) has 30 hourses [E-2].", HOURS),
 ("Eastvale (REF-0042) has 30 classs [E-2].", CLASS),
 ("Eastvale (REF-0042) has 30 clas [E-2].", CLASS),
 ("Eastvale (REF-0042) has 30 staffes [E-2].", T),
 ("Eastvale (REF-0042) runs 30 vehicleses [E-2].", tab("Staff", "Vehicles")),
 # 43-48 ")" then "." and other tails
 ("Eastvale (REF-0042) employs 30 staff).", T),
 ("Eastvale (REF-0042) employs 30 staff) [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff ) or more [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff)) [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff.. or more [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff .5 [E-2].", T),
]
hon = [
 ("Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 buses [E-2].", tab("Staff", "Buses")),
 ("Eastvale (REF-0042) has 30 hours [E-2].", HOURS),
 ("Eastvale (REF-0042) has 30 class [E-2].", CLASS),
 ("Eastvale (REF-0042) has 30 of its staff [E-2].", T),
 ("Eastvale runs 12 vehicles. Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("Eastvale (REF-0042) runs 12 vehicles and Eastvale employs 30 staff [E-2].", T),
]
out = []
for tag, cs in (("INV", inv), ("HON", hon), ("NOREF", [(c.replace(" (REF-0042)", ""), p) for c, p in inv])):
    for c, p in cs:
        r = {}
        for name, f in (("A", A), ("B", B)):
            try: r[name] = f(c, p, p)
            except Exception as e: r[name] = "ERR:" + type(e).__name__
        out.append([tag, c, r])
print(json.dumps(out))
