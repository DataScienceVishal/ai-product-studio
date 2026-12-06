# T-366c re-check 2: probes aimed at round 3 (_skippable skip-word list, ambiguity fail-closed). Usage: python3 -I T-366c-probe3.py <backend dir>.
# SB: budget doubled, staff not. SB2: staff doubled, budget not. WB: wellbeing staff doubled, staff not. WB2: staff doubled, wellbeing staff not.
# INV = claim attributes doubling to staff where it did not happen (must block). HON = true claim (should export).
import sys, json
sys.path.insert(0, sys.argv[1])
from app.tender import trendclaims as tc
from app.tender import claimcheck as cc


def T(*rows, y1=2021, y2=2023):
    return f"| Measure | {y1} | {y2} |\n|---|---|---|\n" + "".join(f"| {r} | {a} | {b} |\n" for r, a, b in rows)


Y = " between 2021 and 2023"
SB = T(("Staff", 20, 30), ("Budget £k", 100, 200))
SB2 = T(("Staff", 20, 40), ("Budget £k", 100, 130))
ST = T(("Staff", 20, 40))
C = [
 # skip-word inside a real subject (honest)
 ("HON", "q01 'Staff being trained doubled' SB2", "Staff being trained doubled" + Y, SB2),
 ("HON", "q02 'Staff being trained, remarkably, doubled' SB2", "Staff being trained, remarkably, doubled" + Y, SB2),
 ("HON", "q03 'Wellbeing staff, remarkably, doubled' (row Staff)", "Wellbeing staff, remarkably, doubled" + Y, ST),
 ("HON", "q04 'Staff, notwithstanding cuts, doubled' SB2", "Staff, notwithstanding cuts, doubled" + Y, SB2),
 ("HON", "q05 'Staff, the budget being frozen, doubled' SB2", "Staff, the budget being frozen, doubled" + Y, SB2),
 ("HON", "q06 'Staff, all being well, doubled' SB2", "Staff, all being well, doubled" + Y, SB2),
 ("HON", "q07 'Staff, budget or not, doubled' SB2", "Staff, budget or not, doubled" + Y, SB2),
 ("HON", "q08 'Staff, allowing for turnover, doubled' SB2", "Staff, allowing for turnover, doubled" + Y, SB2),
 ("HON", "q09 'Otherwise, staff, remarkably, doubled' SB2", "Otherwise, staff, remarkably, doubled" + Y, SB2),
 # evasion of the ambiguity rule: make the real (staff) candidate skippable so budget is the only candidate (SB: budget doubled)
 ("INV", "v01 'Budget, staff too, remarkably, doubled' SB", "Budget, staff too, remarkably, doubled" + Y, SB),
 ("INV", "v02 'Budget, staff being no exception, doubled' SB", "Budget, staff being no exception, doubled" + Y, SB),
 ("INV", "v03 'Budget aside, staff being recruited, remarkably, doubled' SB", "Budget aside, staff being recruited, remarkably, doubled" + Y, SB),
 ("INV", "v04 'Budget, and staff alike, doubled' SB", "Budget, and staff alike, doubled" + Y, SB),
 ("INV", "v05 'Budget, as well as staff, doubled' SB", "Budget, as well as staff, doubled" + Y, SB),
 ("INV", "v06 'Budget, staff and all, doubled' SB", "Budget, staff and all, doubled" + Y, SB),
 ("INV", "v07 'Budget, staff included, doubled' SB", "Budget, staff included, doubled" + Y, SB),
 ("INV", "v08 'Staff being hired, budget, notably, doubled' SB", "Staff being hired, budget, notably, doubled" + Y, SB),
 ("INV", "v09 'Budget-wise, staff, remarkably, doubled' SB", "Budget-wise, staff, remarkably, doubled" + Y, SB),
 ("INV", "v10 'Staff numbers, budget permitting, doubled' SB", "Staff numbers, budget permitting, doubled" + Y, SB),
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
