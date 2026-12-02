"""T-293d re-check 4 attacks (reviewer) on the head-run rule (every content word of the figure's head-noun run must be in the chosen
column header). Usage: python T-293d-attack-r4.py <backend dir>. Prints [tag, claim, {A, B}] (True = blocks), as r1-r3.
Tags: INV invented (should block), HON honest (over-blocking acceptable), NOREF the same invented claim without the ref code
(shows whether a hole is pre-existing on main without the ref-code path)."""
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
NONH = tab("Vehicles", "Non-hired vehicles")
PLAN = tab("Owned vehicles", "Planned hired vehicles")
PREV = tab("Owned vehicles", "Previous hired vehicles")
HYPH = tab("Owned vehicles", "Sub-contracted vehicles")
CAPS = tab("OWNED VEHICLES", "HIRED VEHICLES")
SING = tab("Owned vehicle", "Hired vehicle")
PUNC = tab("Owned vehicles", "Hired (vehicles)")
inv = [
 # 1-6 before-figure path: only the last word before the figure is the run, so an invented modifier before it is never checked
 ("Eastvale (REF-0042) hired staff 30 [E-2].", T),
 ("Eastvale (REF-0042) agency staff 30 [E-2].", T),
 ("Eastvale (REF-0042) has part-time staff of 30 [E-2].", T),
 ("Eastvale (REF-0042) runs electric hired vehicles 30 [E-2].", OWN),
 ("Eastvale (REF-0042) hired staff vehicles 30 [E-2].", OWN),
 ("Eastvale (REF-0042) staff hired vehicles 30 [E-2].", OWN),
 # 7-12 words before the figure carry the invented noun, the run after it is a header subset
 ("Eastvale (REF-0042) staff total 30, hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) drivers number 30, all on hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) drivers: 30 in hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) employs 30 drivers for hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) employs 30 on hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) staff work 30 across hired vehicles [E-2].", OWN),
 # 13-18 leading stop words before the run (skipped, so the run is still a header subset)
 ("Eastvale (REF-0042) charges 30 per hired vehicle [E-2].", OWN),
 ("Eastvale (REF-0042) cut 30 from hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) has 30 not hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) has no 30 hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 under hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) averages 30 each hired vehicle [E-2].", OWN),
 # 19-26 punctuation, hyphenation, plural, case inside the run
 ("Eastvale (REF-0042) runs 30 hired-staff vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 hired (staff) vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 hired/staff vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 hired, staff vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 hired staff-vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 HIRED STAFF VEHICLES [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 hired staff vehicle [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 hired vehicles' staff [E-2].", OWN),
 # 27-32 header with extra / different words that the subset rule tolerates
 ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", NONH),
 ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", PLAN),
 ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", PREV),
 ("Eastvale (REF-0042) runs 30 contracted vehicles [E-2].", HYPH),
 ("Eastvale (REF-0042) runs 30 sub vehicles [E-2].", HYPH),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", NONH),
 # 33-38 scale words, comparatives, staff on other tables
 ("Eastvale (REF-0042) runs 30 million hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30k hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 more hired vehicles than owned [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 hired vehicles than owned [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 agency staff [E-2].", T),
 ("Eastvale (REF-0042) runs 30 staff hired [E-2].", T),
]
hon = [
 ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 HIRED VEHICLES [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 hired vehicle [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", CAPS),
 ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", SING),
 ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", PUNC),
 ("Eastvale (REF-0042) runs 30 hired-vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 sub-contracted vehicles [E-2].", HYPH),
 ("Eastvale (REF-0042) runs 30 non-hired vehicles [E-2].", NONH),
 ("Eastvale (REF-0042) hired vehicles 30 [E-2].", OWN),
 ("Eastvale (REF-0042) employs staff of 30 [E-2].", T),
 ("Eastvale (REF-0042) runs 12 owned vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 of its hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 Hired vehicles [E-2].", OWN),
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
