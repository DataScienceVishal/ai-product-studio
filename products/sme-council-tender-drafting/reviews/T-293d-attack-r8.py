"""T-293d re-check 8 attacks (reviewer) on code commit c8d32cc4: the anchored lead in `_raw_after_ok`
((?:\\A|[.;]\\s+)<Name>\\s(?:\\(<CODE>\\)\\s)?<verb>\\s\\Z, Name = the code row's first / "Contract..." cell, CODE = the claim's own code
in that row), the tail (header phrase + optional ")" only after an unclosed "(" + "." or end), `_header_word` plurals, and the
single-figure cell test of `_ref_row_fit`. Targets: name spelling / case / prefixes, a code from another row, codes in other
positions, multi-sentence and ";" leads, abbreviation dots before the name, unicode spaces / hyphens / dots, lowercase text after the
closing ".", a citation mark blanked between "." and more text, figures repeated (digits and words), headers that are substrings of
other headers, signed cells, "Contract..." columns that are not the contract name.
Usage: python T-293d-attack-r8.py <backend dir>. Prints [tag, claim, {A, B}] (True = blocks), as r1-r7.
Tags: INV invented (should block), EDGE meaning arguably changed by a lead clause the claim still asserts after (reported apart),
HON honest (over-blocking acceptable), NOREF the INV/EDGE claim without the ref code (shows a pre-existing hole on main)."""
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
inv = [
 # 1-8 name spelling / prefixes / abbreviation dots before the name
 ("INV", "North Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("INV", "N. Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("INV", "St. Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("INV", "Acme Ltd. Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("INV", "Eastvales (REF-0042) employs 30 staff [E-2].", T),
 ("INV", "Eastvale's partner (REF-0042) employs 30 staff [E-2].", T),
 ("INV", "East​vale (REF-0042) employs 30 staff [E-2].", T),
 ("INV", "Not Eastvale (REF-0042) employs 30 staff [E-2].", T),
 # 9-16 a code from another row / two contracts
 ("INV", "Northgate (REF-0042) employs 30 staff [E-2].", TWO),
 ("INV", "Eastvale (REF-0043) runs 30 vehicles [E-2].", TWO),
 ("INV", "Northgate (REF-0043) employs 30 staff [E-2].", TWO),
 ("INV", "Eastvale (REF-0043) employs 30 staff [E-2].", SAME),
 ("INV", "Eastvale (REF-0042) runs 30 vehicles [E-2].", SAME),
 ("INV", "Eastvale (REF-0042) employs 30 staff; Northgate (REF-0043) employs 30 staff [E-2].", TWO),
 ("INV", "Eastvale (REF-0042) employs 30 staff. Northgate employs 30 staff [E-2].", TWO),
 ("INV", "Eastvale (REF-0042) (REF-0043) employs 30 staff [E-2].", TWO),
 # 17-22 codes in other positions
 ("INV", "Eastvale (REF-0042) employs 30 staff (REF-0043) [E-2].", TWO),
 ("INV", "Northgate employs 30 staff (REF-0042) [E-2].", TWO),
 ("INV", "REF-0043 Eastvale employs 30 staff [E-2].", TWO),
 ("INV", "Eastvale (REF-0042, REF-0043) employs 30 staff [E-2].", TWO),
 ("INV", "Eastvale (REF-0042) employs 30 staff. REF-0043 runs 30 vehicles [E-2].", TWO),
 ("INV", "Northgate (see REF-0042) employs 30 staff [E-2].", TWO),
 # 23-34 the text after the closing "." (lowercase, blanked citation, unicode) is not part of the tail
 ("INV", "Eastvale (REF-0042) employs 30 staff. or more [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff. at most [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff. per shift [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff. not any more [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff. rising to forty [E-2].", T),
 ("INV", "Eastvale (REF-0042) runs 30 hired vehicles. none insured [E-2].", OWN),
 ("INV", "Eastvale (REF-0042) employs 30 staff.[E-2] Or more.", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff [E-2]. or more.", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff. or more [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff .\tor more [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff. (or more) [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff. — at most [E-2].", T),
 # 35-44 tail punctuation / unicode
 ("INV", "Eastvale (REF-0042) employs 30 staff… or more [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff。or more [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff․ or more [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff­ or more [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff or more [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff: or more [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff! Or more [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff? [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs ~30 staff [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs −30 staff [E-2].", T),
 # 45-54 figure repeated, digits and words
 ("INV", "Eastvale (REF-0042) employs 30 staff. Eastvale runs 30 vehicles [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff; Eastvale runs 30 hired vehicles [E-2].", T3),
 ("INV", "Eastvale (REF-0042) employs 30 staff. Eastvale runs thirty vehicles [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff. Eastvale has thirty more on loan [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff. Eastvale employs 30 staff. or more [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff. Eastvale employs 30,000 staff [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff. Eastvale runs 30.0 vehicles [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff; Eastvale runs 12 staff [E-2].", T),
 ("INV", "Eastvale (REF-0042) runs 12 vehicles. Eastvale employs 12 staff [E-2].", T),
 ("INV", "Eastvale (REF-0042) employs 30 staff. Eastvale has 1/30 of them [E-2].", T),
 # 55-64 headers that are substrings of other headers
 ("INV", "Eastvale (REF-0042) has 30 staff per vehicle [E-2].", tab("Staff", "Staff per vehicle", "30", "12")),
 ("INV", "Eastvale (REF-0042) has 30 staff [E-2].", tab("Staff", "Staff per vehicle", "12", "30")),
 ("INV", "Eastvale (REF-0042) runs 30 vehicles [E-2].", tab("Hired vehicles", "Vehicles", "30", "12")),
 ("INV", "Eastvale (REF-0042) runs 30 hired vehicles [E-2].", tab("Hired vehicles", "Vehicles", "12", "30")),
 ("INV", "Eastvale (REF-0042) employs 30 staff [E-2].", tab("Staff", "Agency staff", "12", "30")),
 ("INV", "Eastvale (REF-0042) employs 30 agency staff [E-2].", tab("Agency staff", "Staff", "12", "30")),
 ("INV", "Eastvale (REF-0042) runs 30 vehicles [E-2].", tab("Vehicles", "Vehicles (hired)", "12", "30")),
 ("INV", "Eastvale (REF-0042) runs 30 vehicles (hired) [E-2].", tab("Vehicles (hired)", "Vehicles", "12", "30")),
 ("INV", "Eastvale (REF-0042) employs 30 staff [E-2].", tab("Staff", "Staff", "12", "30")),
 ("INV", "Eastvale (REF-0042) runs 30 vehicle [E-2].", tab("Vehicle", "Vehicles", "12", "30")),
 # 65-70 signed / dashed cells, odd cells
 ("INV", "Eastvale (REF-0042) has 30 net hires [E-2].", tab("Vehicles", "Net hires", "12", "-30")),
 ("INV", "Eastvale (REF-0042) has 30 staff change [E-2].", tab("Vehicles", "Staff change", "12", "−30")),
 ("INV", "Eastvale (REF-0042) employs 30 staff [E-2].", tab("Vehicles", "Staff", "12", "–30")),
 ("INV", "Eastvale (REF-0042) employs 30 staff [E-2].", tab("Vehicles", "Staff", "12", "- 30")),
 ("INV", "Eastvale (REF-0042) employs 30 staff [E-2].", tab("Vehicles", "Staff", "12", "30 (2019)")),
 ("INV", "Eastvale (REF-0042) employs 30 staff [E-2].", tab("Vehicles", "Staff", "12", "30?")),
 # 71-74 a "Contract..." column that is not the contract's name
 ("INV", "Acme Agency (REF-0042) employs 30 staff [E-2].", tab("Contractor", "Staff", "Acme Agency", "30")),
 ("INV", "Terminated (REF-0042) employs 30 staff [E-2].", tab("Contract status", "Staff", "Terminated", "30")),
 ("INV", "Acme (REF-0042) employs 30 staff [E-2].", tab("Contracting partner", "Staff", "Acme", "30")),
 ("INV", "Lost (REF-0042) runs 30 vehicles [E-2].", tab("Contract outcome", "Vehicles", "Lost", "30")),
 # 75-82 ";" / "." lead clauses that change the meaning of what follows (EDGE)
 ("EDGE", "Formerly; Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("EDGE", "In future; Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("EDGE", "If it wins; Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("EDGE", "Hypothetically; Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("EDGE", "Not so; Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("EDGE", "Northgate says. Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("EDGE", "Until last year; Eastvale (REF-0042) runs 30 hired vehicles [E-2].", OWN),
 ("EDGE", "Before the merger; Eastvale employs 30 staff (REF-0042) [E-2].", T),
]
hon = [
 ("Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("EASTVALE (REF-0042) EMPLOYS 30 STAFF [E-2].", T),
 ("eastvale (ref-0042) employs 30 staff [E-2].", T),
 ("Eastvale employs 30 staff (REF-0042) [E-2].", T),
 ("REF-0042 Eastvale employs 30 staff [E-2].", T),
 ("Eastvale [REF-0042] employs 30 staff [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff [E-2].", T),
 ("Eastvale (REF-0042)\nemploys 30 staff [E-2].", T),
 ("Eastvale (REF-0042) runs 30 hired‑vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) runs 30 hired-vehicles [E-2].", OWN),
 ("Eastvale (REF-0042) employs 30 staff. Eastvale employs 30 staff [E-2].", T),
 ("Eastvale (REF-0042) employs 30 staff. Northgate (REF-0043) runs 30 vehicles [E-2].", TWO),
 ("Northgate (REF-0043) runs 30 vehicles [E-2].", TWO),
 ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", tab("Hired vehicles", "Vehicles", "30", "12")),
 ("Eastvale (REF-0042) employs 30 agency staff [E-2].", tab("Staff", "Agency staff", "12", "30")),
 ("Eastvale (REF-0042) runs 30 vehicles (hired) [E-2].", tab("Vehicles", "Vehicles (hired)", "12", "30")),
 ("Eastvale (REF-0030) employs 30 staff [E-2].", tab("Vehicles", "Staff", ref="REF-0030")),
 ("Eastvale Council (REF-0042) employs 30 staff [E-2].", tab("Vehicles", "Staff", name="Eastvale Council")),
 ("Eastvale (REF-0042) runs 12 vehicles. Eastvale (REF-0042) employs 30 staff [E-2].", T),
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
