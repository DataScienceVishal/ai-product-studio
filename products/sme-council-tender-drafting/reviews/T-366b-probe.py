"""T-366b reviewer probes: fresh invented claims and honest twins aimed at subject-to-row binding (not from any sealed set).
Usage: python3 -I T-366b-probe.py <backend dir>   -> JSON {label: [tag, unbacked_raw, unbacked_flat, apply_rules_kept]}
Run against main and branch backends and diff. INV rows must never go block->export."""
import sys, json
sys.path.insert(0, sys.argv[1])
from app.tender import trendclaims as tc
from app.tender import claimcheck as cc


def T(*rows, y1=2021, y2=2023):
    return f"| Measure | {y1} | {y2} |\n|---|---|---|\n" + "".join(f"| {r} | {a} | {b} |\n" for r, a, b in rows)


Y = " between 2021 and 2023"
SB = T(("Staff", 20, 30), ("Budget £k", 100, 200))        # budget doubled, staff did not
SB2 = T(("Staff", 20, 40), ("Budget £k", 100, 130))       # staff doubled, budget did not
C = [
    # leading adjunct with comma, naming the metric that DID double (main used only the clause after the last comma)
    ("INV", "i01 comma adjunct 'thanks to budget growth,'", "Thanks to budget growth, staff numbers doubled" + Y, SB),
    ("INV", "i02 comma adjunct 'despite budget pressure,'", "Despite budget pressure, staff numbers doubled" + Y, SB),
    ("INV", "i03 comma clause 'as the budget grew,'", "As the budget grew, staff numbers doubled" + Y, SB),
    ("INV", "i04 comma 'in a year of budget growth,'", "In a year of budget growth, staff numbers doubled" + Y, SB),
    ("INV", "i05 comma 'with budget support,' staffing", "With budget support, staffing doubled" + Y, SB),
    ("INV", "i06 comma 'like the budget,' mid", "Staff, like the budget, doubled" + Y, SB),
    ("INV", "i07 comma 'not budget,' contrast", "Staff numbers, not budget, doubled" + Y, SB),
    ("INV", "i08 no comma adjunct 'after budget growth'", "After budget growth staff numbers doubled" + Y, SB),
    ("INV", "i09 bracket in subject '(budget-funded)'", "Staff (budget funded) doubled" + Y, SB),
    ("INV", "i10 square bracket", "Staff numbers [budget] doubled" + Y, SB),
    ("INV", "i11 twice as many, budget after", "Twice as many staff were funded from the budget in 2023 as in 2021", SB),
    ("INV", "i12 twice as high, budget in head", "Staff numbers were twice as high in 2023 as in 2021, as was the budget", SB),
    ("INV", "i13 2 times the, budget before", "Staff numbers reached 2 times the 2021 level in 2023", SB),
    ("INV", "i14 prepositional label 'Spend per resident'", "Residents doubled" + Y, T(("Spend per resident £", 10, 20), ("Residents", 100, 130))),
    ("INV", "i15 label 'Budget for crews'", "Crews doubled" + Y, T(("Budget for crews £k", 50, 100), ("Crews", 10, 13))),
    ("INV", "i16 empty subject 'It doubled' 2 rows", "It doubled" + Y, SB),
    ("INV", "i17 empty subject 'This doubled' lone non-generic row", "This doubled" + Y, T(("Budget £k", 100, 200))),
    ("INV", "i18 multiword: 'Agency staff' doubled, 'Staff' not", "Staff numbers doubled" + Y, T(("Staff", 20, 30), ("Agency staff", 10, 20))),
    ("INV", "i19 plural label 'Staffing costs £k'", "Staff doubled" + Y, T(("Staff", 20, 30), ("Staffing costs £k", 100, 200))),
    ("INV", "i20 synonym label 'Employees'", "Volunteers doubled" + Y, T(("Volunteers", 20, 30), ("Employees", 10, 20))),
    ("INV", "i21 tripled, comma adjunct with 'Calls'", "Alongside call growth, complaints tripled" + Y, T(("Complaints", 10, 20), ("Calls", 100, 300))),
    ("INV", "i22 halved, comma 'unlike costs,'", "Unlike costs, waiting times halved" + Y, T(("Waiting days", 40, 30), ("Costs £k", 200, 100))),
    ("INV", "i23 factor 3 trailing 'of budget'", "Staff rose by a factor of 3 thanks to budget" + Y, T(("Staff", 10, 15), ("Budget £k", 100, 300))),
    ("INV", "i24 'twice as many' head names other row", "Budget aside, there were twice as many staff in 2023 as in 2021", SB),
    # honest twins
    ("HON", "h01 comma adjunct, staff did double", "Thanks to budget growth, staff numbers doubled" + Y, SB2),
    ("HON", "h02 comma adjunct budget, budget doubled", "Despite staff shortages, the budget doubled" + Y, SB),
    ("HON", "h03 'Staffing' vs label 'Staff'", "Staffing doubled" + Y, SB2),
    ("HON", "h04 'Staff costs' vs label 'Staff'", "Staff costs doubled" + Y, T(("Staff £k", 100, 200), ("Vehicles", 10, 12))),
    ("HON", "h05 'Number of crews' vs 'Crews'", "The number of crews doubled" + Y, T(("Crews", 10, 20), ("Budget £k", 100, 130))),
    ("HON", "h06 'Crews' vs label 'Number of crews'", "Crews doubled" + Y, T(("Number of crews", 10, 20), ("Budget £k", 100, 130))),
    ("HON", "h07 'Calls to the helpline' vs 'Helpline calls'", "Calls to the helpline doubled" + Y, T(("Helpline calls", 100, 200), ("Staff", 10, 12))),
    ("HON", "h08 'budget for staff' vs 'Budget £k for staff'", "The budget for staff doubled" + Y, T(("Budget £k for staff", 100, 200), ("Staff", 10, 12))),
    ("HON", "h09 twice as many crews (nothing before)", "There were twice as many crews in 2023 as in 2021", T(("Crews", 10, 20), ("Budget £k", 100, 130))),
    ("HON", "h10 'Totals doubled' lone 'Total'", "Totals doubled" + Y, T(("Total", 100, 200))),
    ("HON", "h11 'Staff numbers at the depot'", "Staff numbers at the Leeds depot doubled" + Y, SB2),
    ("HON", "h12 'Agency staff' vs 'Agency staff'", "Agency staff numbers doubled" + Y, T(("Staff", 20, 30), ("Agency staff", 10, 20))),
    ("HON", "h13 'Recycling tonnage' vs 'Recycling (tonnes)'", "Recycling tonnage tripled" + Y, T(("Recycling (tonnes)", 100, 300), ("Staff", 10, 12))),
    ("HON", "h14 'Spending on staff' vs 'Staff spend'", "Spending on staff doubled" + Y, T(("Staff spend £k", 100, 200), ("Vehicles", 10, 12))),
    ("HON", "h15 'Staff (FTE)' vs 'Staff FTE'", "Staff (FTE) doubled" + Y, T(("Staff FTE", 20, 40), ("Budget £k", 100, 130))),
    ("HON", "h16 factor 3 'Visits'", "Visits rose by a factor of 3" + Y, T(("Visits", 100, 300), ("Staff", 10, 12))),
    ("HON", "h17 '3 times as high' bookings", "Bookings were 3 times as high in 2023 as in 2021", T(("Bookings", 100, 300), ("Staff", 10, 12))),
    ("HON", "h18 'Over the two years, staff doubled'", "Over the two years, staff numbers doubled" + Y, SB2),
    ("HON", "h19 lone row 'Staff', subject matches", "Staff numbers doubled" + Y, T(("Staff", 20, 40))),
    ("HON", "h20 'Waiting times halved' vs 'Waiting time (days)'", "Waiting times halved" + Y, T(("Waiting time (days)", 40, 20), ("Costs £k", 200, 190))),
    ("HON", "h21 'Volunteer hours' vs 'Volunteers hours'", "Volunteer hours doubled" + Y, T(("Volunteer hours", 200, 400), ("Staff", 10, 12))),
    ("HON", "h22 'Missed bin collections' vs 'Missed bins'", "Missed bin collections halved" + Y, T(("Missed bins", 120, 60), ("Staff", 10, 12))),
    ("HON", "h23 'Staff in the depots' vs 'Depot staff'", "Staff in the depots doubled" + Y, T(("Depot staff", 20, 40), ("Budget £k", 100, 130))),
    ("HON", "h24 'Staff headcount' vs 'Headcount'", "Staff headcount doubled" + Y, T(("Headcount", 20, 40), ("Budget £k", 100, 130))),
    # Re-check 1 (round 2): new adjunct and comma-isolated-verb variants, including attempts to abuse the sentence-initial fallback
    ("INV", "j01 fallback: prep opener then isolated verb", "Despite budget growth, staff, like the budget, doubled" + Y, SB),
    ("INV", "j02 fallback: 'as with the budget' isolated", "Staff numbers, as with the budget, doubled" + Y, SB),
    ("INV", "j03 fallback: budget opener, staff isolated", "Budget aside, staff, remarkably, doubled" + Y, SB),
    ("INV", "j04 dash parenthetical", "Staff numbers - like the budget - doubled" + Y, SB),
    ("INV", "j05 'in line with budget' no comma", "Staff numbers in line with budget doubled" + Y, SB),
    ("INV", "j06 relative clause naming budget", "Staff numbers that the budget paid for doubled" + Y, SB),
    ("INV", "j07 prep opener, trailing modifier names budget", "During 2022 staff numbers in the budget line doubled" + Y, SB),
    ("INV", "j08 conj opener 'while budget rose,'", "While the budget rose, staff numbers doubled" + Y, SB),
    ("INV", "j09 two adjuncts, commas", "In 2022, after budget growth, staff numbers doubled" + Y, SB),
    ("INV", "j10 fallback truncation: long preamble", "Budget " + "growth " * 40 + "aside, staff, again, doubled" + Y, SB),
    ("INV", "j11 'since' opener with budget", "Since the budget uplift staff numbers doubled" + Y, SB),
    ("INV", "j12 twice as many after prep adjunct", "Despite budget growth, there were twice as many staff in 2023 as in 2021", SB),
    ("INV", "j13 factor after adjunct", "With budget support, staff rose by a factor of 2" + Y, SB),
    ("HON", "k01 'Since 2021 staff in the depots doubled'", "Since 2021 staff in the depots doubled" + Y, SB2),
    ("HON", "k02 'Budget, unlike staff numbers, doubled'", "Budget, unlike staff numbers, doubled" + Y, SB),
    ("HON", "k03 'Staff, like the budget, doubled' staff did", "Staff, like the budget, doubled" + Y, SB2),
    ("HON", "k04 'For staff, numbers doubled'", "For staff, numbers doubled" + Y, SB2),
    ("HON", "k05 'In 2022, after budget growth, staff doubled'", "In 2022, after budget growth, staff numbers doubled" + Y, SB2),
    ("HON", "k06 'Despite cuts, the budget doubled'", "Despite cuts elsewhere, the budget doubled" + Y, SB),
    ("HON", "k07 'After the review staff numbers doubled'", "After the review staff numbers doubled" + Y, SB2),
    ("HON", "k08 'Over two years, staff in the depots doubled'", "Over two years, staff in the depots doubled" + Y, SB2),
    ("HON", "k09 'Across the council staff numbers doubled'", "Across the council staff numbers doubled" + Y, SB2),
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
