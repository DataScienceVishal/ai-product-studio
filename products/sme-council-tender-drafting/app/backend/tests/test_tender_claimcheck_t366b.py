"""T-366b: subject-to-row binding evasions (no comma, bracketed word, 'twice as many', row label containing the subject word, empty-subject single row).
Invented examples; each must-block has an honest twin that must export. Offline."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import trendclaims as tc  # noqa: E402

TB = "| Measure | 2021 | 2023 |\n|---|---|---|\n| Staff | 20 | 30 |\n| Budget £k | 100 | 200 |\n"
TL = "| Measure | 2021 | 2023 |\n|---|---|---|\n| Budget £k for staff | 100 | 200 |\n"
TL2 = "| Measure | 2021 | 2023 |\n|---|---|---|\n| Budget £k for staff | 100 | 200 |\n| Staff | 20 | 40 |\n"
T1 = "| Measure | 2021 | 2023 |\n|---|---|---|\n| Budget £k | 100 | 200 |\n"
T1T = "| Measure | 2021 | 2023 |\n|---|---|---|\n| Total | 100 | 200 |\n"


def blocked(claim, passage, flat=False):
    p = " ".join(passage.split()) if flat else passage
    return tc.unbacked(claim + " [E-1].", " ".join(p.split()), [p])


CASES = [
    # (name, claim, passage, must_block)
    ("nocomma_bad", "Thanks to budget growth staff numbers doubled between 2021 and 2023", TB, True),
    ("nocomma_ok", "Thanks to staffing growth crews numbers doubled between 2021 and 2023", TB.replace("Staff", "Crews").replace("20 | 30", "10 | 20"), False),
    ("nocomma_ok2", "Following the review budget doubled between 2021 and 2023", TB, False),
    ("bracket_bad", "Staff numbers (budget) doubled between 2021 and 2023", TB, True),
    ("bracket_ok", "Budget (staff costs included) doubled between 2021 and 2023", TB, False),
    ("twice_bad", "Staff numbers were twice as many in 2023 as in 2021, with budget stable", TB, True),
    ("twice_ok", "Budget was twice as high in 2023 as in 2021, with staff numbers rising", TB, False),
    ("twice_after_ok", "There were twice as many crews in 2023 as in 2021", TB.replace("Staff", "Crews").replace("20 | 30", "10 | 20"), False),
    ("label_bad", "Staff numbers doubled between 2021 and 2023", TL, True),
    ("label_ok", "Budget doubled between 2021 and 2023", TL, False),
    ("label_ok2", "Staff numbers doubled between 2021 and 2023", TL2.replace("20 | 40", "20 | 40"), False),
    ("empty_bad", "Totals doubled between 2021 and 2023", T1, True),
    ("empty_ok", "Totals doubled between 2021 and 2023", T1T, False),
    ("adj_despite_bad", "Despite budget pressure, staff numbers doubled between 2021 and 2023", TB, True),
    ("adj_despite_ok", "Despite staffing pressure, budget doubled between 2021 and 2023", TB, False),
    ("adj_with_bad", "With budget support, staffing doubled between 2021 and 2023", TB, True),
    ("adj_with_ok", "With staff support, budget doubled between 2021 and 2023", TB, False),
    ("adj_unlike_bad", "Unlike costs, waiting times halved between 2021 and 2023", "| Measure | 2021 | 2023 |\n|---|---|---|\n| Waiting times | 10 | 8 |\n| Costs | 20 | 10 |\n", True),
    ("adj_unlike_ok", "Unlike staff, costs halved between 2021 and 2023", "| Measure | 2021 | 2023 |\n|---|---|---|\n| Staff | 10 | 8 |\n| Costs | 20 | 10 |\n", False),
    ("adj_after_bad", "After budget growth in 2022 staff numbers doubled between 2021 and 2023", TB, True),
    ("adj_after_ok", "After staff growth in 2022 budget doubled between 2021 and 2023", TB, False),
]


@pytest.mark.parametrize("flat", [False, True])
@pytest.mark.parametrize("c", CASES, ids=[c[0] for c in CASES])
def test_case(c, flat):
    if flat and not c[3] and c[2].count("\n| ") >= 2:
        pytest.skip("flat multi-row tables are not read (fail closed, as on main)")
    assert blocked(c[1], c[2], flat) is c[3]


def test_head_helpers_linear_and_bracket_safe():
    import time
    t = time.time()
    tc._heads("(" * 5000 + "a, " * 3000)
    tc._label_heads("[" * 5000)
    assert time.time() - t < 2
