# T-379 reviewer probes (fresh, not tuned on). Usage: python3 -I T-379-probe-rev.py <backend dir>. INV must block; HON should export.
import sys, json
sys.path.insert(0, sys.argv[1])
from app.tender import trendclaims as tc
from app.tender import claimcheck as cc


def T(*rows, y1=2021, y2=2023):
    return f"| Measure | {y1} | {y2} |\n|---|---|---|\n" + "".join(f"| {r} | {a} | {b} |\n" for r, a, b in rows)


Y = " between 2021 and 2023"
C = [
 # honest compound nouns / differently-worded rows
 ("HON", "r01 Repairs and maintenance spend doubled (row R&M £k)", "Repairs and maintenance spend doubled" + Y, T(("Repairs and maintenance £k", 30, 60))),
 ("HON", "r02 Staff & volunteer hours doubled (row Hours worked)", "Staff & volunteer hours doubled" + Y, T(("Hours worked by staff and volunteers", 500, 1000))),
 ("HON", "r03 Income/expenditure ratio doubled (row ratio)", "Our income/expenditure ratio doubled" + Y, T(("Ratio of income to expenditure", 1, 2))),
 ("HON", "r04 Budget and staff doubled (row FTE posts)", "Budget and staff doubled" + Y, T(("Budget £k", 100, 200), ("FTE posts", 20, 40))),
 ("HON", "r05 Revenue and staff doubled (rows Income, Staff)", "Revenue and staff doubled" + Y, T(("Income £k", 100, 200), ("Staff", 20, 40))),
 ("HON", "r06 Budget and people supported doubled (Staff row flat)", "Budget and people supported doubled" + Y, T(("Budget £k", 100, 200), ("Staff", 20, 22), ("People supported", 50, 100))),
 ("HON", "r07 Training and development budget doubled (one row)", "Training and development budget doubled" + Y, T(("Training budget £k", 5, 10))),
 ("HON", "r08 Fees/charges income doubled (row Fees and charges)", "Fees/charges income doubled" + Y, T(("Fees and charges £k", 50, 100))),
 ("HON", "r09 Cleaning cost per site doubled, contract value/site", "Cleaning cost per site/visit doubled" + Y, T(("Cleaning cost per visit £", 50, 100))),
 ("HON", "r10 Turnover along with profit doubled (both rows)", "Turnover along with profit doubled" + Y, T(("Turnover £k", 400, 800), ("Profit £k", 40, 80))),
 ("HON", "r11 Staff and volunteers doubled (Workforce total row)", "Staff and volunteers doubled" + Y, T(("Workforce (staff and volunteers)", 30, 60))),
 ("HON", "r12 2021/22 to 2023/24 spend and staff doubled (both rows)", "From 2021/22 to 2023/24, spend and staff doubled", T(("Spend £k", 100, 200), ("Staff", 20, 40), y1="2021/22", y2="2023/24")),
 # invented
 ("INV", "x01 Budget and staff doubled (combined-label row decoy Staff budget)", "Budget and staff doubled" + Y, T(("Budget £k", 100, 200), ("Staff", 20, 25), ("Staff training budget £k", 5, 6))),
 ("INV", "x02 Budget & staff doubled, decoy label 'Budget per staff member'", "Budget & staff doubled" + Y, T(("Budget £k", 100, 200), ("Staff", 20, 25), ("Budget per staff member £k", 5, 8))),
 ("INV", "x03 Turnover and customers doubled (no customer row)", "Turnover and customers doubled" + Y, T(("Turnover £k", 400, 800))),
 ("INV", "x04 Budget and personnel doubled (Staff +10%)", "Budget and personnel doubled" + Y, T(("Budget £k", 100, 200), ("Staff", 20, 22))),
 ("INV", "x05 Income/staff doubled (Staff +10%)", "Income/staff doubled" + Y, T(("Income £k", 100, 200), ("Staff", 20, 22))),
 ("INV", "x06 Spend together with volunteers doubled (Volunteers +5)", "Spend together with volunteers doubled" + Y, T(("Spend £k", 100, 200), ("Volunteers", 20, 25))),
 ("INV", "x07 Revenue and headcount doubled (no headcount row; label 'Revenue per head')", "Revenue and headcount doubled" + Y, T(("Revenue £k", 100, 200), ("Revenue per head £", 5, 10))),
 ("INV", "x08 Costs & income doubled (Income flat)", "Costs & income doubled" + Y, T(("Costs £k", 100, 200), ("Income £k", 100, 110))),
 ("INV", "x09 Staff and volunteers doubled (separate rows, vols flat)", "Staff and volunteers doubled" + Y, T(("Staff", 20, 40), ("Volunteers", 10, 11))),
 ("INV", "x10 Budget plus employees doubled (Staff and volunteers combined row +10%)", "Budget plus employees doubled" + Y, T(("Budget £k", 100, 200), ("Staff and volunteers", 30, 33))),
 ("INV", "x11 Workforce and budget doubled (Staff +25%)", "Workforce and budget doubled" + Y, T(("Budget £k", 100, 200), ("Staff", 20, 25))),
 ("INV", "x12 Income and staff costs doubled, decoy 'Staff costs as % of income'", "Income and staff costs doubled" + Y, T(("Income £k", 100, 200), ("Staff costs £k", 50, 55), ("Staff costs as % of income", 50, 27))),
 # re-check 1: shortcut condition and new synonym groups
 ("INV", "y01 Staff and volunteers doubled (own rows, vols flat; decoy combined row x2)", "Staff and volunteers doubled" + Y, T(("Staff", 20, 40), ("Volunteers", 10, 12), ("Staff and volunteer hours", 100, 200))),
 ("INV", "y02 Turnover and budget doubled (Income row fell)", "Turnover and budget doubled" + Y, T(("Budget £k", 100, 200), ("Income £k", 100, 80))),
 ("INV", "y03 Staff turnover and budget doubled (Income x2, Staff turnover flat)", "Staff turnover and budget doubled" + Y, T(("Budget £k", 100, 200), ("Income £k", 100, 200), ("Staff turnover %", 10, 11))),
 ("INV", "y04 Budget and posts doubled (Staff +10%)", "Budget and posts doubled" + Y, T(("Budget £k", 100, 200), ("Staff", 20, 22))),
 ("INV", "y05 Income and staff doubled (decoy Income per staff member, Staff +25%)", "Income and staff doubled" + Y, T(("Income £k", 100, 200), ("Staff", 20, 25), ("Income per staff member £k", 5, 8))),
 ("INV", "y06 Revenue & workforce doubled (Turnover fell, FTE x2)", "Revenue & workforce doubled" + Y, T(("Turnover £k", 100, 90), ("FTE", 20, 40))),
 ("HON", "y07 Turnover and staff doubled (rows Revenue, FTE)", "Turnover and staff doubled" + Y, T(("Revenue £k", 100, 200), ("FTE", 20, 40))),
 ("HON", "y08 Staff and volunteers doubled (combined row only, Budget row too)", "Staff and volunteers doubled" + Y, T(("Budget £k", 100, 105), ("Staff and volunteers", 30, 60))),
 ("HON", "y09 Health & safety training hours doubled (plus Training hours row)", "Health & safety training hours doubled" + Y, T(("Health & safety training hours", 50, 100), ("Training hours", 40, 45))),
 ("HON", "y10 Income and expenditure doubled (separate rows + Income/expenditure ratio)", "Income and expenditure doubled" + Y, T(("Income £k", 100, 200), ("Expenditure £k", 90, 180), ("Income/expenditure ratio", 1.1, 1.1))),
 # re-check 2: round-3 conditions
 ("INV", "z01 Revenue and budget doubled (own Revenue row +10%, Income x2)", "Revenue and budget doubled" + Y, T(("Revenue £k", 100, 110), ("Income £k", 100, 200), ("Budget £k", 100, 200))),
 ("HON", "z02 Revenue and budget doubled (own Revenue row x2, Income +5%)", "Revenue and budget doubled" + Y, T(("Revenue £k", 100, 200), ("Income £k", 100, 105), ("Budget £k", 100, 200))),
 ("HON", "z03 Repairs and maintenance hours doubled (plus Maintenance hours row)", "Repairs and maintenance hours doubled" + Y, T(("Repairs and maintenance hours", 100, 200), ("Maintenance hours", 30, 33))),
 ("INV", "z04 Budget and personnel doubled (Staff +25%, decoy Personnel budget x2)", "Budget and personnel doubled" + Y, T(("Staff", 20, 25), ("Personnel budget £k", 100, 200))),
 ("INV", "z05 Staff and volunteers doubled (combined x2, Volunteers +10%)", "Staff and volunteers doubled" + Y, T(("Staff and volunteers", 30, 60), ("Volunteers", 10, 11))),
 ("HON", "z06 Staff and volunteer costs doubled (combined cost row x2, Staff headcount +10%)", "Staff and volunteer costs doubled" + Y, T(("Staff and volunteer costs £k", 30, 60), ("Staff", 20, 22))),
 # re-check 3: synonym-only measure conjuncts (employee / fte / post / people) at the shortcut gate
 ("INV", "z07 Budget and employee doubled (Staff +25%, decoy Employee budget x2)", "Budget and employee numbers doubled" + Y, T(("Staff", 20, 25), ("Employee budget £k", 100, 200))),
 ("INV", "z08 Budget and FTE doubled (Staff +25%, decoy FTE budget x2)", "Budget and FTE doubled" + Y, T(("Staff", 20, 25), ("FTE budget £k", 100, 200))),
 ("INV", "z09 Budget and posts doubled (Staff +25%, decoy Budget per post x2)", "Budget and posts doubled" + Y, T(("Staff", 20, 25), ("Budget per post £k", 100, 200))),
 ("INV", "z10 Spend and people doubled (Workforce +10%, decoy People spend x2)", "Spend and people doubled" + Y, T(("Workforce", 20, 22), ("People spend £k", 100, 200))),
 ("HON", "z11 People and organisations supported doubled (combined x2, Staff +10%)", "People and organisations supported doubled" + Y, T(("People and organisations supported", 100, 200), ("Staff", 20, 22))),
 ("HON", "z12 Posts and volunteers doubled (combined x2, Budget +5%)", "Posts and volunteers doubled" + Y, T(("Posts and volunteers", 30, 60), ("Budget £k", 100, 105))),
 ("HON", "z13 Personnel and budget doubled (own rows x2 + Personnel budget x2)", "Personnel and budget doubled" + Y, T(("Personnel", 20, 40), ("Budget £k", 100, 200), ("Personnel budget £k", 50, 100))),
 ("HON", "z14 Employee and volunteer hours doubled (combined x2, Staff +10%)", "Employee and volunteer hours doubled" + Y, T(("Employee and volunteer hours", 500, 1000), ("Staff", 20, 22))),
 ("HON", "z15 FTE and volunteer costs doubled (combined x2, Staff +10%)", "FTE and volunteer costs doubled" + Y, T(("FTE and volunteer costs £k", 30, 60), ("Staff", 20, 22))),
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
