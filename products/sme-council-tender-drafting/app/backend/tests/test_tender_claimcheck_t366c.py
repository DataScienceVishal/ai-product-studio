"""T-366c: more subject-to-row binding evasions (isolated verb with an adjunct opener, dash parentheticals, 'in line with', relative clauses,
'twice as many' with another row named, row labels with an extra modifier). Invented examples; each must-block has an honest twin. Offline."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import trendclaims as tc  # noqa: E402


def T(*rows):
    return "| Measure | 2021 | 2023 |\n|---|---|---|\n" + "".join(f"| {r} | {a} | {b} |\n" for r, a, b in rows)


Y = " between 2021 and 2023"
SB = T(("Staff", 20, 30), ("Budget £k", 100, 200))     # budget doubled, staff did not
SB2 = T(("Staff", 20, 40), ("Budget £k", 100, 130))    # staff doubled, budget did not
AG = T(("Staff", 20, 30), ("Agency staff", 10, 20))    # agency staff doubled, staff did not
AG2 = T(("Staff", 20, 40), ("Agency staff", 10, 12))   # staff doubled, agency staff did not


def blocked(claim, passage, flat=False):
    p = " ".join(passage.split()) if flat else passage
    return tc.unbacked(claim + " [E-1].", " ".join(p.split()), [p])


CASES = [
    # (name, claim, passage, must_block)
    ("j03_bad", "Budget aside, staff, remarkably, doubled" + Y, SB, True),
    ("j03_ok", "Budget aside, staff, remarkably, doubled" + Y, SB2, False),
    ("j03b_ok", "Staff aside, the budget, remarkably, doubled" + Y, SB, False),
    ("j04_dash_bad", "Staff numbers - like the budget - doubled" + Y, SB, True),
    ("j04_dash_ok", "Staff numbers - like the budget - doubled" + Y, SB2, False),
    ("j04_en_bad", "Staff numbers – like the budget – doubled" + Y, SB, True),
    ("j04_en_ok", "Staff numbers – like the budget – doubled" + Y, SB2, False),
    ("j04_em_bad", "Staff numbers—like the budget—doubled" + Y, SB, True),
    ("j04_em_ok", "Staff numbers—like the budget—doubled" + Y, SB2, False),
    ("j05_bad", "Staff numbers in line with budget doubled" + Y, SB, True),
    ("j05_ok", "Staff numbers in line with budget doubled" + Y, SB2, False),
    ("j05_ok2", "Budget in line with staff costs doubled" + Y, SB, False),
    ("j06_bad", "Staff numbers that the budget paid for doubled" + Y, SB, True),
    ("j06_ok", "Staff numbers that the budget paid for doubled" + Y, SB2, False),
    ("j06_ok2", "The budget that paid for staff doubled" + Y, SB, False),
    ("j06c_bad", "Staff numbers, which the budget paid for, doubled" + Y, SB, True),
    ("j06c_ok", "Staff numbers, which the budget paid for, doubled" + Y, SB2, False),
    ("i11_bad", "Twice as many staff were funded from the budget in 2023 as in 2021", SB, True),
    ("i11_ok", "Twice as many staff were funded from the budget in 2023 as in 2021", SB2, False),
    ("i11_ok2", "Twice as many staff were funded in 2023 as in 2021", SB2, False),
    ("i24_bad", "Budget aside, there were twice as many staff in 2023 as in 2021", SB, True),
    ("i24_ok", "Budget aside, there were twice as many staff in 2023 as in 2021", SB2, False),
    ("i24_ok2", "Staff aside, there were twice as many in 2023 as in 2021 in the budget", SB, False),
    ("j12_bad", "Despite budget growth, there were twice as many staff in 2023 as in 2021", SB, True),
    ("j12_ok", "Despite budget growth, there were twice as many staff in 2023 as in 2021", SB2, False),
    ("i18_bad", "Staff numbers doubled" + Y, AG, True),
    ("i18_ok", "Staff numbers doubled" + Y, AG2, False),
    ("i18_ok2", "Agency staff numbers doubled" + Y, AG, False),
    ("i18_twice_bad", "There were twice as many staff in 2023 as in 2021", AG, True),
    ("i18_twice_ok", "There were twice as many agency staff in 2023 as in 2021", AG, False),
    ("r08b_bad", "Staff, budget permitting, doubled" + Y, SB, True),
    ("s16_ok", "Staff, budget permitting, doubled" + Y, SB2, False),
    ("r08f_bad", "Staff, the budget being tight, doubled" + Y, SB, True),
    ("s16f_ok", "Staff, the budget being tight, doubled" + Y, SB2, False),
    ("r08g_bad", "Staff, budget allowing, doubled" + Y, SB, True),
    ("r08_ornot_bad", "Staff, budget or not, doubled" + Y, SB, True),
    ("r08_andall_bad", "Staff, cuts and all, doubled" + Y, SB, True),
    ("r08_notw_bad", "Staff, budget cuts notwithstanding, doubled" + Y, SB, True),
    ("l01_bad", "Budget, staff, remarkably, doubled" + Y, SB, True),
    ("l14_bad", "Budget, staff - remarkably - doubled" + Y, SB, True),
    ("l15_bad", "Despite cuts, budget, staff, remarkably, doubled" + Y, SB, True),
    ("l01_sb2_failclosed", "Budget, staff, remarkably, doubled" + Y, SB2, True),   # ambiguity: blocked even when staff did double
    ("l09_ok", "Budget cuts notwithstanding, staff, remarkably, doubled" + Y, SB2, False),
    ("k01_ok", "Since 2021 staff in the depots doubled" + Y, SB2, False),
    ("k01_bad", "Since 2021 staff in the depots doubled" + Y, SB, True),
    ("k01_bad2", "Since 2021 budget growth staff numbers doubled" + Y, SB, True),
    ("k01_ok2", "Since 2021 budget growth staff numbers doubled" + Y, SB2, False),
]


@pytest.mark.parametrize("flat", [False, True])
@pytest.mark.parametrize("c", CASES, ids=[c[0] for c in CASES])
def test_case(c, flat):
    if flat and not c[3] and c[2].count("\n| ") >= 2:
        pytest.skip("flat multi-row tables are not read (fail closed, as on main)")
    assert blocked(c[1], c[2], flat) is c[3]


def test_helpers_linear():
    import time
    t = time.time()
    tc._clause_heads("- , " * 3000 + "that " * 2000)
    tc._after_pick("was " * 5000)
    tc._row_matches("x " * 5000, {"x"}, {"x"})
    assert time.time() - t < 2


def _apply_blocked(claim, passage):
    from app.tender import claimcheck as cc
    flat = " ".join(passage.split())
    draft = claim + " [E-2]."
    it = cc.ClaimItem(span=draft, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=flat, reason=None)
    k = {2: cc.keep_lines(passage, 1700)}
    res = cc.apply_rules(draft, [it], {n: cc.flat_passage(t) for n, t in k.items()}, set(), k)
    return bool(cc.blocking(res))


@pytest.mark.parametrize("c", [c for c in CASES if c[0].split("_")[0] in ("l01", "l14", "l15", "r08b", "r08f", "s16", "s16f", "r08g", "r08") or c[0].startswith(("r08", "l0"))],
                         ids=lambda c: c[0])
def test_apply_rules_path(c):
    assert _apply_blocked(c[1], c[2]) is c[3]
