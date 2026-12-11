# T-375 re-check 1: invented claims aimed at the row-match filter (a conjunct with no matching row is not enforced).
# Usage: python3 -I T-375-probe-r1.py <backend dir>. INV must block; HON should export.
import sys, json
sys.path.insert(0, sys.argv[1])
from app.tender import trendclaims as tc
from app.tender import claimcheck as cc


def T(*rows, y1=2021, y2=2023):
    return f"| Measure | {y1} | {y2} |\n|---|---|---|\n" + "".join(f"| {r} | {a} | {b} |\n" for r, a, b in rows)


Y = " between 2021 and 2023"
B = T(("Budget £k", 100, 200))
BS = T(("Budget £k", 100, 200), ("Staff", 20, 25))
C = [
 ("INV", "n01 Budget and headcount doubled (no headcount row)", "Budget and headcount doubled" + Y, B),
 ("INV", "n02 Budget and staff doubled (no staff row)", "Budget and staff doubled" + Y, B),
 ("INV", "n03 Staff and budget doubled (no staff row, head second)", "Staff and budget doubled" + Y, B),
 ("INV", "n04 Budget, staff and volunteers doubled (only budget row)", "Budget, staff and volunteers doubled" + Y, B),
 ("INV", "n05 Budget and workforce doubled (row Staff +25%, synonym)", "Budget and workforce doubled" + Y, BS),
 ("INV", "n06 Budget and employees doubled (row Staff +25%, synonym)", "Budget and employees doubled" + Y, BS),
 ("INV", "n07 Budget and staff numbers doubled (row Staff +25%)", "Budget and staff numbers doubled" + Y, BS),
 ("INV", "n08 Budget and headcount have both doubled (no row)", "Budget and headcount have both doubled" + Y, B),
 ("HON", "n09 Budget and staff doubled (both rows)", "Budget and staff doubled" + Y, T(("Budget £k", 100, 200), ("Staff", 20, 40))),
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
