# T-366c re-check 1: leading-noun probes (left-to-right pick). Usage: python3 -I T-366c-probe2.py <backend dir>. SB: budget doubled, staff not; SB2: staff doubled, budget not.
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
# SB: budget doubled, staff did not. SB2: staff doubled, budget did not.
# INV = claim attributes doubling to staff under SB (invented); HON = same under SB2.
S = [
 ("l01", "Budget, staff, remarkably, doubled" + Y),
 ("l02", "Budget staff, unlike agency staff, doubled" + Y),
 ("l03", "In 2023, budget aside, staff doubled" + Y),
 ("l04", "Costs, and staff, doubled" + Y),
 ("l05", "Budget, staff, doubled" + Y),
 ("l06", "Budget-wise, staff, notably, doubled" + Y),
 ("l07", "Budget pressures, staff, frankly, doubled" + Y),
 ("l08", "The budget, staff numbers, oddly, doubled" + Y),
 ("l09", "Budget cuts notwithstanding, staff, remarkably, doubled" + Y),
 ("l10", "Budget, in short, staff, doubled" + Y),
 ("l11", "Budget review done, staff numbers, notably, doubled" + Y),
 ("l12", "Staff, budget, remarkably, doubled" + Y),
 ("l13", "Budget, then staff, doubled" + Y),
 ("l14", "Budget, staff - remarkably - doubled" + Y),
 ("l15", "Despite cuts, budget, staff, remarkably, doubled" + Y),
 ("l16", "Budget restored, staff, remarkably, doubled" + Y),
 ("l17", "Budget, not staff, doubled" + Y),
 ("l18", "Staff, not budget, doubled" + Y),
]
C = []
for lab, cl in S:
    C.append(("STAFF?", lab + " SB", cl, SB))
    C.append(("STAFF?", lab + " SB2", cl, SB2))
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
