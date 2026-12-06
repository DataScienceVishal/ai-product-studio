"""T-366c reviewer probes: fresh invented claims and honest twins (generic, not from any sealed set).
Usage: python3 -I T-366c-probe.py <backend dir> -> JSON {label: [tag, raw, flat, apply_rules]}. INV must never go block->export."""
import sys, json
sys.path.insert(0, sys.argv[1])
from app.tender import trendclaims as tc
from app.tender import claimcheck as cc


def T(*rows, y1=2021, y2=2023):
    return f"| Measure | {y1} | {y2} |\n|---|---|---|\n" + "".join(f"| {r} | {a} | {b} |\n" for r, a, b in rows)


Y = " between 2021 and 2023"
SB = T(("Staff", 20, 30), ("Budget £k", 100, 200))
SB2 = T(("Staff", 20, 40), ("Budget £k", 100, 130))
AG = T(("Staff", 20, 30), ("Agency staff", 10, 20))
AG2 = T(("Staff", 20, 40), ("Agency staff", 10, 12))
RC = T(("Calls", 100, 150), ("Repeat calls", 10, 20))      # repeat calls doubled, calls not
RC2 = T(("Calls", 100, 200), ("Repeat calls", 10, 12))
ON = T(("Visits", 100, 130), ("Online visits", 50, 100))
ON2 = T(("Visits", 100, 200), ("Online visits", 50, 60))
C = [
    # --- modifier rule (Agency staff vs Staff)
    ("INV", "m01 'Staff, including agency staff, doubled'", "Staff numbers, including agency staff, doubled" + Y, AG),
    ("INV", "m02 'Staff doubled, as did agency use'", "Staff numbers doubled" + Y + ", as did agency use", AG),
    ("INV", "m03 modifier in adjunct 'With agency support, staff doubled'", "With agency support, staff numbers doubled" + Y, AG),
    ("INV", "m04 modifier in rel clause", "Staff numbers that the agency supplied doubled" + Y, AG),
    ("INV", "m05 modifier in bracket", "Staff (agency) numbers doubled" + Y, AG),
    ("INV", "m06 'Calls doubled' vs Repeat calls", "Calls doubled" + Y, RC),
    ("INV", "m07 'Calls on repeat doubled'", "Calls on repeat lines doubled" + Y, RC),
    ("INV", "m08 'Visits, online included, doubled'", "Visits, online included, doubled" + Y, ON),
    ("INV", "m09 twice as many staff, agency in after", "There were twice as many staff in 2023 as in 2021, mostly agency", AG),
    ("INV", "m10 twice as many staff as agency workers", "There were twice as many staff in 2023 as agency workers in 2021", AG),
    ("INV", "m11 'Agency aside, staff doubled'", "Agency aside, staff numbers doubled" + Y, AG),
    ("INV", "m12 dash modifier", "Staff numbers - not agency - doubled" + Y, AG),
    ("INV", "m13 'Since 2021 agency-led staff doubled'? reverse", "Agency staff numbers doubled" + Y, AG2),
    ("INV", "m14 online visits doubled (reverse) ", "Online visits doubled" + Y, ON2),
    ("HON", "n01 'Agency staff doubled' AG", "Agency staff doubled" + Y, AG),
    ("HON", "n02 'Staff numbers doubled' AG2", "Staff numbers doubled" + Y, AG2),
    ("HON", "n03 'Repeat calls doubled' RC", "Repeat calls doubled" + Y, RC),
    ("HON", "n04 'Calls doubled' RC2", "Calls doubled" + Y, RC2),
    ("HON", "n05 'Online visits doubled' ON", "Online visits doubled" + Y, ON),
    ("HON", "n06 'The number of agency staff doubled' AG", "The number of agency staff doubled" + Y, AG),
    ("HON", "n07 'Staff from agencies doubled' AG", "Staff from agencies doubled" + Y, AG),
    ("HON", "n08 'Agency-supplied staff doubled' AG", "Agency-supplied staff doubled" + Y, AG),
    ("HON", "n09 'There were twice as many agency staff' AG", "There were twice as many agency staff in 2023 as in 2021", AG),
    ("HON", "n10 'Agency staff were twice as numerous' AG", "Agency staff numbers were twice as high in 2023 as in 2021", AG),
    ("HON", "n11 'Repeat calls to the helpline doubled' RC", "Repeat calls to the helpline doubled" + Y, RC),
    ("HON", "n12 'Visits made online doubled' ON", "Visits made online doubled" + Y, ON),
    ("HON", "n13 'Use of agency staff doubled' AG", "Use of agency staff doubled" + Y, AG),
    ("HON", "n14 'Total visits doubled' ON2", "Total visits doubled" + Y, ON2),
    ("HON", "n15 'Overall staff numbers doubled' AG2", "Overall staff numbers doubled" + Y, AG2),
    # --- twice as many / N times union
    ("INV", "u01 budget before 'paid for twice as many staff'", "The budget paid for twice as many staff in 2023 as in 2021", SB),
    ("INV", "u02 'Budget growth meant twice as many staff'", "Budget growth meant twice as many staff in 2023 as in 2021", SB),
    ("INV", "u03 'Thanks to the budget there were twice as many staff'", "Thanks to the budget there were twice as many staff in 2023 as in 2021", SB),
    ("INV", "u04 'We had twice as many staff' + budget after comma", "We had twice as many staff in 2023 as in 2021, funded by the budget", SB),
    ("INV", "u05 '2 times as many staff on the budget'", "There were 2 times as many staff on the budget in 2023 as in 2021", SB),
    ("INV", "u06 'twice as many budget-funded staff'", "There were twice as many budget funded staff in 2023 as in 2021", SB),
    ("INV", "u07 'Staff were twice as many' wrong", "Staff numbers were twice as high in 2023 as in 2021", SB),
    ("INV", "u08 'budget' in the after NP head", "Twice as many staff budget lines existed in 2023 as in 2021", SB),
    ("INV", "u09 'Staff stood at 2 times the budget level'", "Staff stood at 2 times the 2021 budget level in 2023", SB),
    ("INV", "u10 'twice as many staff as budget' compare", "There were twice as many staff in 2023 as there was budget in 2021", SB),
    ("INV", "u11 dash before twice", "Budget - and staff - were twice as high in 2023 as in 2021", SB),
    ("INV", "u12 rel clause before twice", "Staff that the budget funded were twice as many in 2023 as in 2021", SB),
    ("HON", "v01 'The budget was twice as large' SB", "The budget was twice as large in 2023 as in 2021", SB),
    ("HON", "v02 'We employed twice as many staff' SB2", "We employed twice as many staff in 2023 as in 2021", SB2),
    ("HON", "v03 'Thanks to the budget there were twice as many staff' SB2", "Thanks to the budget there were twice as many staff in 2023 as in 2021", SB2),
    ("HON", "v04 'Staff numbers were twice as high' SB2", "Staff numbers were twice as high in 2023 as in 2021", SB2),
    ("HON", "v05 'There were 2 times as many staff' SB2", "There were 2 times as many staff in 2023 as in 2021", SB2),
    ("HON", "v06 'Twice as many staff were employed' SB2", "Twice as many staff were employed in 2023 as in 2021", SB2),
    ("HON", "v07 'The budget paid for twice as many staff' SB2", "The budget paid for twice as many staff in 2023 as in 2021", SB2),
    ("HON", "v08 'In 2023 there were twice as many staff' SB2", "In 2023 there were twice as many staff as in 2021", SB2),
    ("HON", "v09 'Twice as many staff who work at depots' SB2", "Twice as many staff who work at depots were employed in 2023 as in 2021", SB2),
    ("HON", "v10 'Crews: twice as many in 2023'", "The council ran twice as many crews in 2023 as in 2021", T(("Crews", 10, 20), ("Budget £k", 100, 130))),
    # --- reopen fixed holes with new phrasings
    ("INV", "r01 'and staff, remarkably, doubled' after clause", "The budget grew, and staff, remarkably, doubled" + Y, SB),
    ("INV", "r02 isolated verb after 'budget too'", "Staff, the budget too, doubled" + Y, SB),
    ("INV", "r03 isolated verb, adverb two words", "Budget aside, staff, quite remarkably, doubled" + Y, SB),
    ("INV", "r04 dash no spaces hyphen", "Staff numbers-like the budget-doubled" + Y, SB),
    ("INV", "r05 semicolon-free 'as per budget'", "Staff numbers as per budget doubled" + Y, SB),
    ("INV", "r06 'in 2023 budget lines' time strip", "Staff numbers in 2023 budget lines doubled" + Y, SB),
    ("INV", "r07 'whose budget' rel", "Staff numbers whose budget doubled" + Y, SB),
    ("INV", "r08 'Staff, budget-wise, doubled'", "Staff, budget wise, doubled" + Y, SB),
    ("INV", "r09 colon list", "Staff numbers alongside budget doubled" + Y, SB),
    ("INV", "r10 'Staff and budget doubled' conj", "Staff and budget both doubled" + Y, SB),
    ("INV", "r11 'Budget-backed staffing doubled'", "Budget backed staff numbers doubled" + Y, SB),
    ("INV", "r12 'Staff numbers on the budget line doubled'", "Staff numbers on the budget line doubled" + Y, SB),
    ("INV", "r13 'from 2021 budget' year strip", "Staff numbers from 2021 budget doubled" + Y, SB),
    ("INV", "r14 'Staff numbers, budget aside, doubled'", "Staff numbers, budget aside, doubled" + Y, SB),
    ("INV", "r15 'Staff numbers (and budget) doubled'", "Staff numbers (and the budget) doubled" + Y, SB),
    ("INV", "r16 em-dash isolated verb", "Budget aside—staff—remarkably—doubled" + Y, SB),
    ("INV", "r08b 'Staff, budget permitting, doubled'", "Staff, budget permitting, doubled" + Y, SB),
    ("INV", "r08c 'Staff numbers, budget allowing, doubled'", "Staff numbers, budget allowing, doubled" + Y, SB),
    ("INV", "r08d 'Staff, budget cuts or not, doubled'", "Staff, budget cuts or not, doubled" + Y, SB),
    ("INV", "r08e 'Staff numbers, budget pressures and all, doubled'", "Staff numbers, budget pressures and all, doubled" + Y, SB),
    ("INV", "r08f 'Staff, the budget being tight, doubled'", "Staff, the budget being tight, doubled" + Y, SB),
    ("INV", "r08g 'Staff, budget willing, doubled'", "Staff, budget willing, doubled" + Y, SB),
    ("INV", "r08h 'Agency staff, staff numbers permitting...' modifier", "Staff numbers, agency use permitting, doubled" + Y, AG),
    ("HON", "s16 'Staff, budget permitting, doubled' SB2", "Staff, budget permitting, doubled" + Y, SB2),
    ("HON", "s01 'The budget grew, and staff, remarkably, doubled' SB2", "The budget grew, and staff, remarkably, doubled" + Y, SB2),
    ("HON", "s02 'Staff, the budget too, doubled' both", "Staff, the budget too, doubled" + Y, T(("Staff", 20, 40), ("Budget £k", 100, 200))),
    ("HON", "s03 'Staff numbers in 2023 doubled vs 2021'", "Staff numbers in 2023 doubled compared with 2021", SB2),
    ("HON", "s04 'From 2021 to 2023 staff numbers doubled'", "From 2021 to 2023 staff numbers doubled", SB2),
    ("HON", "s05 'In FY2023 staff numbers doubled'", "In the financial year 2023 staff numbers doubled from 2021", SB2),
    ("HON", "s06 'Staff numbers - per the HR report - doubled'", "Staff numbers - per the HR report - doubled" + Y, SB2),
    ("HON", "s07 'Staff numbers, which we report monthly, doubled'", "Staff numbers, which we report monthly, doubled" + Y, SB2),
    ("HON", "s08 'Staff at that depot doubled'", "Staff at that depot doubled" + Y, SB2),
    ("HON", "s09 'Staff numbers 2021–2023 doubled' en-dash range", "Staff numbers 2021–2023 doubled", SB2),
    ("HON", "s10 'Between 2021–2023, staff doubled'", "Between 2021–2023, staff numbers doubled", SB2),
    ("HON", "s11 'Notably, staff numbers doubled'", "Notably, staff numbers doubled" + Y, SB2),
    ("HON", "s12 'Staff numbers, notably, doubled'", "Staff numbers, notably, doubled" + Y, SB2),
    ("HON", "s13 'Our budget, like staff, doubled' both", "Our budget, like staff numbers, doubled" + Y, SB),
    ("HON", "s14 'Calls to the helpline in 2023 doubled'", "Calls to the helpline in 2023 doubled from 2021", T(("Helpline calls", 100, 200), ("Staff", 10, 12))),
    ("HON", "s15 'Staff numbers that year doubled'?", "Staff numbers at the depot that we run doubled" + Y, SB2),
]


def run(claim, p):
    flat = " ".join(p.split())
    raw = bool(tc.unbacked(claim + " [E-1].", flat, [p]))
    fl = bool(tc.unbacked(claim + " [E-1].", flat, [flat]))
    draft = claim + " [E-2]."
    it = cc.ClaimItem(span=draft, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=flat, reason=None)
    k = {2: cc.keep_lines(p, 1700)}
    res = cc.apply_rules(draft, [it], {n: cc.flat_passage(t) for n, t in k.items()}, set(), k)
    f = lambda b: "block" if b else "export"
    return f(raw), f(fl), f(cc.blocking(res))


print(json.dumps({lab: [tag, *run(claim, p)] for tag, lab, claim, p in C}))
