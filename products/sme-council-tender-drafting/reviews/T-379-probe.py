# T-379 probes: coordinated heads with no row, synonym heads, more coordinators, plus honest twins not tuned on.
# Usage: python3 -I T-379-probe.py <backend dir>. INV must block; HON should export.
import sys, json
sys.path.insert(0, sys.argv[1])
from app.tender import trendclaims as tc
from app.tender import claimcheck as cc


def T(*rows, y1=2021, y2=2023):
    return f"| Measure | {y1} | {y2} |\n|---|---|---|\n" + "".join(f"| {r} | {a} | {b} |\n" for r, a, b in rows)


Y = " between 2021 and 2023"
B = T(("Budget £k", 100, 200))
BS = T(("Budget £k", 100, 200), ("Staff", 20, 25))
BS2 = T(("Budget £k", 100, 200), ("Staff", 20, 40))
C = [
 ("INV", "a01 Turnover and employees doubled (no employee row)", "Turnover and employees doubled" + Y, T(("Turnover £k", 400, 800))),
 ("INV", "a02 Revenue and volunteers doubled (no volunteer row)", "Revenue and volunteers doubled" + Y, T(("Revenue £k", 400, 800))),
 ("INV", "a03 Income and workforce doubled (row Staff +10%)", "Income and workforce doubled" + Y, T(("Income £k", 10, 20), ("Staff", 20, 22))),
 ("INV", "a04 Staff and people doubled (row Staff +25%)", "Budget and people doubled" + Y, BS),
 ("INV", "a05 Budget together with headcount doubled (no row)", "Budget together with headcount doubled" + Y, B),
 ("INV", "a06 Budget & staff doubled (row Staff +25%)", "Budget & staff doubled" + Y, BS),
 ("INV", "a07 Budget/staff doubled (row Staff +25%)", "Budget/staff doubled" + Y, BS),
 ("INV", "a08 Budget along with workforce doubled (row Staff +25%)", "Budget along with workforce doubled" + Y, BS),
 ("INV", "a09 Costs and staff both doubled (no staff row)", "Costs and staff both doubled" + Y, T(("Costs £k", 5, 10))),
 ("INV", "a10 Spend and volunteers doubled (Spend only)", "Spend and volunteers doubled" + Y, T(("Spend £k", 5, 10))),
 ("HON", "t01 Budget and workforce doubled (row Staff x2)", "Budget and workforce doubled" + Y, BS2),
 ("HON", "t02 Budget and employees doubled (row Staff x2)", "Budget and employees doubled" + Y, BS2),
 ("HON", "t03 Health & safety training hours doubled", "Health & safety training hours doubled" + Y, T(("Health & safety training hours", 50, 100))),
 ("HON", "t04 Planning and building control fees doubled (one row)", "Planning and building control fees doubled" + Y, T(("Planning and building control fees £k", 5, 10))),
 ("HON", "t05 Staff in finance and legal doubled (row Staff)", "Staff in finance and legal doubled" + Y, T(("Staff", 20, 40))),
 ("HON", "t06 Revenue from parks and leisure sites doubled (row Revenue)", "Revenue from parks and leisure sites doubled" + Y, T(("Revenue £k", 300, 600))),
 ("HON", "t07 Budget for training and development doubled (row Budget)", "Budget for training and development doubled" + Y, B),
 ("HON", "t08 Staff and volunteer costs doubled (one row)", "Staff and volunteer costs doubled" + Y, T(("Staff and volunteer costs £k", 30, 60))),
 ("HON", "t09 Income and expenditure accounts team doubled (row Staff, unrelated)", "Customer service and complaints handling staff doubled" + Y, T(("Staff", 20, 40))),
 ("HON", "t10 Repairs/maintenance spend doubled (one row)", "Repairs/maintenance spend doubled" + Y, T(("Repairs/maintenance spend £k", 30, 60))),
 ("HON", "t11 Budget together with staff doubled (both rows)", "Budget together with staff doubled" + Y, BS2),
 ("HON", "t12 Budget & staff doubled (both rows)", "Budget & staff doubled" + Y, BS2),
 ("HON", "t13 Training and induction hours doubled (one row)", "Training and induction hours doubled" + Y, T(("Training and induction hours", 50, 100))),
 ("HON", "t14 Our staff and our budget doubled (both rows, prose clause)", "Our staff and our budget doubled" + Y, BS2),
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
