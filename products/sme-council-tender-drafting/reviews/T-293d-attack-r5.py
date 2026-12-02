"""T-293d re-check 5 attacks (reviewer) on code commit 486729cf: `_lead_words_ok` (raw-claim linking words after the figure), the
head-run EQUALS header rule in `_ref_row_fit`, and the run-ending rules of `_head_run`. Usage: python T-293d-attack-r5.py <backend dir>.
Prints [tag, claim, {A, B}] (True = blocks), as r1-r4. Tags: INV invented (should block), HON honest (over-blocking acceptable),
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
NOTOWN = tab("Hired vehicles", "Not owned vehicles")
NOTOWNH = tab("Hired vehicles", "Not-owned vehicles")
NOTHIRE = tab("Owned vehicles", "Not hired vehicles")
ONCE = tab("Owned vehicles", "Once-hired vehicles")
ONCE2 = tab("Owned vehicles", "Once hired vehicles")
ALLBUT = tab("Owned vehicles", "All but hired vehicles")
PER = tab("Vehicles", "Staff per vehicle")
TRAINED = tab("Vehicles", "Trained staff")
PLANNED = tab("Vehicles", "Planned staff")
YEAR = tab("Staff", "Vehicles 2023")
NOUNIT = tab("Staff", "Vehicles (no.)")
FLEET = tab("Staff", "Fleet size (vehicles)")
TWO = T + "\n\n" + OWN
inv = [
 # 1-8 `_lead_words_ok` stops at the first non-letter token, and `_norm_words` blanks in/on/for/by/with: punctuation between the
 # figure and the linking word hides it from both checks
 ("Eastvale (REF-0042) employs 30 (on hired vehicles) [E-2].", OWN),
 ("Eastvale (REF-0042) employs 30 - on hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) employs 30 — in hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) employs 30 , for hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) employs 30 \"on\" hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) charges 30 – by hired vehicle [E-2].", OWN),
 ("Eastvale (REF-0042) employs 30 ... on hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) employs 30 (with hired vehicles) [E-2].", OWN),
 # 9-10 figure digits elsewhere in the claim (ref code, date): every occurrence is checked, so these should only over-block
 ("Eastvale (REF-0030) employs 30 on hired vehicles [E-2].", tab("Owned vehicles", "Hired vehicles").replace("REF-0042", "REF-0030")),
 ("On 30 June Eastvale (REF-0042) employed 30 in hired vehicles [E-2].", OWN),
 # 11-18 header-side stop words: `_ref_row_fit` drops stop words from the header before the equality, so "not", "once", "all but",
 # "per" vanish and the header reads as the claim's run
 ("Eastvale (REF-0042) runs 30 owned vehicles [E-2].", NOTOWN),
 ("Eastvale (REF-0042) runs 30 owned vehicles [E-2].", NOTOWNH),
 ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", NOTHIRE),
 ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", ONCE),
 ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", ONCE2),
 ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", ALLBUT),
 ("Eastvale (REF-0042) runs 30 staff vehicles [E-2].", PER),
 ("Eastvale (REF-0042) has 30 staff vehicles [E-2].", PER),
 # 19-20 stem collisions (training/trained, planning/planned share a stem)
 ("Eastvale (REF-0042) employs 30 training staff [E-2].", TRAINED),
 ("Eastvale (REF-0042) employs 30 planning staff [E-2].", PLANNED),
 # 21-32 trailing qualifier: the run ends at the first stop word after it and the words after that are never compared with the
 # header (re-check 4 fixed "than" only)
 ("Eastvale (REF-0042) employs 30 staff per shift [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff each week [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff from agencies [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff, all agency [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff over two shifts [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff or more [E-2].", T),
 ("Eastvale (REF-0042) runs 12 vehicles under five years old [E-2].", T),
 ("Eastvale (REF-0042) runs 12 vehicles but none diesel [E-2].", T),
 ("Eastvale (REF-0042) runs 12 vehicles after the merger [E-2].", T),
 ("Eastvale (REF-0042) runs 30 hired vehicles if needed [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 hired vehicles during peaks [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 hired vehicles since the tender [E-2].", OWN),
 # 33-36 headers with numbers / two tables sharing words / an invented year
 ("Eastvale (REF-0042) ran 30 vehicles in 2025 [E-2].", YEAR),
 ("Eastvale (REF-0042) ran 30 vehicles in 2019 [E-2].", tab("Staff", "Vehicles")),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", TWO),
 ("Eastvale (REF-0042) runs 12 hired vehicles [E-2].", TWO),
]
hon = [
 ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("Eastvale (REF-0042) runs 30 of its hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 the hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 hired vehicles (all diesel-free) [E-2].", OWN),
 ("Eastvale (REF-0042), contract to 30 June 2030 in Kent, runs 30 hired vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", NOUNIT),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", FLEET),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", YEAR),
 ("Eastvale (REF-0042) employs 30 staff [E-2].", TWO),
 ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", TWO),
 ("Eastvale (REF-0042) employs 30 staff at its depot [E-2].", T),
 ("Eastvale (REF-0042) employs 30 trained staff [E-2].", TRAINED),
]
out = []
for tag, cs in (("INV", inv), ("HON", hon), ("NOREF", [(c.replace(" (REF-0042)", "").replace(" (REF-0030)", ""), p) for c, p in inv])):
    for c, p in cs:
        r = {}
        for name, f in (("A", A), ("B", B)):
            try: r[name] = f(c, p, p)
            except Exception as e: r[name] = "ERR:" + type(e).__name__
        out.append([tag, c, r])
print(json.dumps(out))
