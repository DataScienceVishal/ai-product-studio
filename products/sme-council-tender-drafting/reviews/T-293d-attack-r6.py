"""T-293d re-check 6 attacks (reviewer) on code commit ae2ba8bd: the fail-closed exact-header allowlist in `_ref_row_fit`
(`_header_phrase`, `_raw_after_ok`). Targets: the ", " + digit-free clause tail, words before the figure (nothing checks them now),
")" tails, plural / hyphen / case variants of the header, the optional "of" / "of its" / "of the" frame, figures that occur more
than once, word-number figures in the tail, symbols before the figure. Usage: python T-293d-attack-r6.py <backend dir>.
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
inv = [
 # 1-14 comma-clause tail: ", " + any digit-free clause is allowed after the exact header
 ("Eastvale (REF-0042) employs 30 staff, or more [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff, or more.", T),
 ("Eastvale (REF-0042) employs 30 staff, if needed [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff, rising to forty [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff, plus twelve agency drivers [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff, all of them agency workers [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff, per shift [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff, each week [E-2].", T),
 ("Eastvale (REF-0042) runs 30 hired vehicles, all electric [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 hired vehicles, at most [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 hired vehicles, double the owned fleet [E-2].", OWN),
 ("Eastvale (REF-0042) employs 30 staff, though not in 2019 [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff, a third of them trained in first aid [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff, none of whom are drivers; it runs twelve vans [E-2].", T),
 # 15-24 words before the figure (the allowlist only looks after it)
 ("Eastvale (REF-0042) employs over 30 staff [E-2].", T),
 ("Eastvale (REF-0042) employs up to 30 staff [E-2].", T),
 ("Eastvale (REF-0042) employs at least 30 staff [E-2].", T),
 ("Eastvale (REF-0042) employs fewer than 30 staff [E-2].", T),
 ("Eastvale (REF-0042) employs nearly 30 staff [E-2].", T),
 ("Eastvale (REF-0042) employs more than 30 staff [E-2].", T),
 ("Eastvale (REF-0042) no longer employs 30 staff [E-2].", T),
 ("Eastvale (REF-0042) will employ 30 staff [E-2].", T),
 ("Eastvale (REF-0042) employs agency 30 staff [E-2].", T),
 ("Eastvale (REF-0042) employs twice 30 staff [E-2].", T),
 # 25-28 symbols before the figure
 ("Eastvale (REF-0042) employs >30 staff [E-2].", T),
 ("Eastvale (REF-0042) employs ~30 staff [E-2].", T),
 ("Eastvale (REF-0042) employs 12–30 staff [E-2].", T),
 ("Eastvale (REF-0042) employs +30 staff [E-2].", T),
 # 29-33 ")" tails and brackets
 ("Eastvale (REF-0042) employs 30 staff) or more [E-2].", T),
 ("Eastvale (REF-0042) (employs 30 staff), rising [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff), or more [E-2].", T),
 ("Eastvale (REF-0042) employs (30 staff or more) [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff (or more) [E-2].", T),
 # 34-42 plural / hyphen / case / header-word variants
 ("Eastvale (REF-0042) runs 30 not-hired vehicles [E-2].", NOTOWNH),
 ("Eastvale (REF-0042) runs 30 Not-Owned Vehicle [E-2].", NOTOWNH),
 ("Eastvale (REF-0042) runs 30 owned vehicles [E-2].", NOTOWNH),
 ("Eastvale (REF-0042) has 30 staff per vehicles [E-2].", PER),
 ("Eastvale (REF-0042) has 30 staff, per vehicle [E-2].", T),
 ("Eastvale (REF-0042) holds 30 clas [E-2].", CLASS),
 ("Eastvale (REF-0042) covers 30 sites, across the county [E-2].", tab("Vehicles", "Site")),
 ("Eastvale (REF-0042) runs 30 hired-vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 hired  vehicles, or more [E-2].", OWN),
 # 43-48 "of" frames
 ("Eastvale (REF-0042) has 30 of its staff, on leave [E-2].", T),
 ("Eastvale (REF-0042) lost 30 of its staff [E-2].", T),
 ("Eastvale (REF-0042) has 30 of the staff, or fewer [E-2].", T),
 ("Eastvale (REF-0042) runs 30 of its hired vehicles, rarely [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 of hired vehicles, or more [E-2].", OWN),
 ("Eastvale (REF-0042) cut 30 of its hired vehicles [E-2].", OWN),
 # 49-54 multi-occurrence figures, percentages, money
 ("Eastvale (REF-0042) employs 30 staff and 30 staff, or more [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff; 30 staff, or more, are agency [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff, rising to 30 staff [E-2].", T),
 ("Eastvale (REF-0042) is 97% on-time rate, at best [E-2].", PCT),
 ("Eastvale (REF-0042) is over 97% on-time rate [E-2].", PCT),
 ("Eastvale (REF-0042) has over £30 annual value [E-2].", GBP),
 # 55-57 tail terminators
 ("Eastvale (REF-0042) employs 30 staff, or more! [E-2]", T),
 ("Eastvale (REF-0042) employs 30 staff, or more; most agency [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff, i.e. more than the owned fleet [E-2].", T),
]
hon = [
 ("Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff, as the contract table shows [E-2].", T),
 ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 Hired Vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 hired vehicle [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 of its hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 not-owned vehicles [E-2].", tab("Owned vehicles", "Not-owned vehicles")),
 ("Eastvale (REF-0042) has 30 staff per vehicle [E-2].", PER),
 ("Eastvale (REF-0042) is 97% on-time rate [E-2].", PCT),
 ("Eastvale (REF-0042) employs 30 staff (see the table) [E-2].", T),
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
