"""T-338 (tightening only): the T-333 prior-year comparison rule reads FY-style years (FY2024, FY 2024, FY24, 2024/25, 2024-25) like calendar
years, and a year list after "from X" ("in 2025 and 2024 to Y", "in 2024 to 2025 to Y") fails closed. Full apply_rules route; every example
invented; offline."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import claimcheck as cc  # noqa: E402

STYLES = [("FY2024", "FY2025"), ("FY 2024", "FY 2025"), ("FY24", "FY25"), ("2024/25", "2025/26"), ("2024-25", "2025-26"), ("FY2024/25", "FY2025/26"),
          ("2024", "2025"), ("FY24/25", "FY25/26"), ("FY-2024", "FY-2025"), ("FY24-25", "FY25-26"), ("F.Y.24", "F.Y.25"), ("FY-24", "FY-25"),
          ("2024-2025", "2025-2026"), ("2024\u20132025", "2025\u20132026")]


def table(a, c):
    return f"| {a} | £3.41m | | {c} | £3.82m |"


def blocks(claim, quote):
    it = cc.ClaimItem(span=claim, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=quote, reason=None)
    return bool(cc.blocking(cc.apply_rules(claim, [it], {2: quote}, set())))


def both(fmt):
    """The claim for every label style, with its table quote."""
    return [(fmt.format(a=a, c=c) + " [E-2].", table(a, c)) for a, c in STYLES]


ATTACKS = [
    "Turnover rose from £3.82m in {a} to £3.41m in {c}",        # wrong direction (the review's FY example)
    "Turnover fell from £3.41m in {a} to £3.82m in {c}",
    "Turnover rose from £3.41m in {c} to £3.82m in {a}",        # years swapped
    "Turnover in {c} was £3.41m, down from £3.82m in {a}",
    "Turnover in {c} was £3.82m, down from £3.41m in {a}",
    "Turnover in {c} was £3.82m, up from £3.41m in {c}",        # X bound to the wrong year
    "Turnover rose from £3.41m in {c} and {a} to £3.82m",       # ambiguous year lists fail closed
    "Turnover rose from £3.41m in {a} and {c} to £3.82m",
    "Turnover rose from £3.41m in {a} to {c} to £3.82m",
    "Turnover rose from £3.41m in {a} to {c}, to £3.82m",
    "Turnover in {c} was £3.82m, up from £3.41m in {a} and {c}",
    "Turnover in {c} was £3.82m, up from £3.41m in {a} to {c}",
]


@pytest.mark.parametrize("claim,quote", [x for f in ATTACKS for x in both(f)])
def test_fy_attack_rows_block(claim, quote):
    assert blocks(claim, quote)


HONEST = [
    "Turnover in {c} was £3.82m",
    "Turnover in {a} was £3.41m",
]


@pytest.mark.parametrize("claim,quote", [x for f in HONEST for x in both(f)])
def test_fy_honest_plain_rows_export(claim, quote):
    assert not blocks(claim, quote)


@pytest.mark.parametrize("a,c", STYLES)
def test_honest_rose_from_to_exports_against_table(a, c):
    assert not blocks(f"Turnover rose from £3.41m in {a} to £3.82m in {c} [E-2].", table(a, c))
    assert not blocks(f"Turnover in {c} was £3.82m, up from £3.41m in {a} [E-2].", table(a, c))


def test_review_examples_block():
    q = "| FY2024 | £3.41m | | FY2025 | £3.82m |"
    assert blocks("Turnover rose from £3.82m in FY2024 to £3.41m in FY2025 [E-2].", q)
    assert blocks("Turnover rose from £3.82m in FY 2024 to £3.41m in FY 2025 [E-2].", q.replace("FY2", "FY 2"))
    assert blocks("Turnover fell from £3.41m in FY2024 to £3.82m in FY2025 [E-2].", q)


@pytest.mark.parametrize("claim", [
    "Turnover rose from £3.41m in 2025 and 2024 to £3.82m [E-2].",
    "Turnover rose from £3.41m in 2024 to 2025 to £3.82m [E-2].",
    "Turnover rose from £3.41m in 2024 and 2025 to £3.82m [E-2].",
    "Turnover rose from £3.41m in FY2025 and FY2024 to £3.82m [E-2].",
    "Turnover rose from £3.41m in 2025 and 2024 to £3.82m in 2026 [E-2].",
])
def test_year_lists_fail_closed(claim):
    for q in ("| 2024 | £3.41m | | 2025 | £3.82m |", "Turnover in 2025 was £3.82m, up from £3.41m in 2024.", "| FY2024 | £3.41m | | FY2025 | £3.82m |"):
        assert blocks(claim, q)


def test_two_digit_fy_honest_undated_keeps_main_behaviour():
    # main blocks "up from X the year before" against a FY24/FY25 table (the FY label is not read); this change must not export it
    claim = "Turnover in FY25 was £3.82m, up from £3.41m the year before [E-2]."
    assert blocks(claim, "| FY24 | £3.41m | | FY25 | £3.82m |")


def test_fy_short_only_adds_a_block():
    # the raw reading stays first: whatever it blocks stays blocked
    assert cc._prior_cmp_conflict("Turnover in FY25 was £3.82m, up from £3.41m the year before.", "| FY24 | £3.41m | | FY25 | £3.82m |")
    assert not cc._prior_cmp_conflict("Turnover in FY25 was £3.82m.", "| FY24 | £3.41m | | FY25 | £3.82m |")


def test_norm_odd_fy2():
    assert cc._norm_odd("FY24 and FY 25 and FY24/25 and FY2024", True) == "FY2024 and FY2025 and FY2024/25 and FY2024"
    assert cc._norm_odd("FY-24 F.Y.24 FY-2024 FY24-25 FY24/26 FY50", True) == "FY2024 FY2024 FY2024 FY2024/25 FY24/26 FY50"
    assert cc._norm_odd("FY24", False) == "FY24"


def test_year_list_timing_linear():
    claim = "Turnover rose from £3.41m in " + "and " * 5000 + "2024 to " + "to " * 5000 + "£3.82m [E-2]."
    t = time.perf_counter()
    cc._prior_cmp_conflict(claim, "| 2024 | £3.41m | | 2025 | £3.82m |")
    cc._prior_cmp_conflict("Turnover rose from £3.41m in " + " " * 40000 + "FY2024" + " to" * 5000 + " £3.82m", "| FY2024 | £3.41m | | FY2025 | £3.82m |")
    assert time.perf_counter() - t < 1.0


def test_c1_fy_slash_wrong_direction_blocks():
    # review C1: FY24/25 was skipped by the fy2 pass; against a table and a prose quote
    assert blocks("Turnover rose from £3.82m in FY24/25 to £3.41m in FY25/26 [E-2].", "| FY24/25 | £3.41m | | FY25/26 | £3.82m |")
    assert blocks("Turnover rose from £3.82m in FY24/25 to £3.41m in FY25/26 [E-2].", "Turnover was £3.41m in FY24/25 and £3.82m in FY25/26.")


@pytest.mark.parametrize("a,c", [("2024-2025", "2025-2026"), ("2024\u20132025", "2025\u20132026"), ("2024/2025", "2025/2026")])
def test_c2_tight_four_digit_year_pairs_are_not_a_list(a, c):
    assert not blocks(f"Turnover rose from £3.41m in {a} to £3.82m in {c} [E-2].", table(a, c))


@pytest.mark.parametrize("claim", [
    "Turnover rose from £3.41m in 2024 - 2025 to £3.82m [E-2].",
    "Turnover rose from £3.41m in 2024 \u2013 2025 to £3.82m [E-2].",
    "Turnover rose from £3.41m in 2025 and 2024 to £3.82m [E-2].",
])
def test_c2_spaced_dash_and_and_lists_still_block(claim):
    assert blocks(claim, "| 2024 | £3.41m | | 2025 | £3.82m |")


@pytest.mark.xfail(strict=True, reason="parity over-block, S1: a one-sentence quote stating both years (calendar twin blocks on main too)")
@pytest.mark.parametrize("a,c", [("FY2024", "FY2025"), ("2024", "2025")])
def test_s1_one_sentence_pair_over_block_recorded(a, c):
    assert not blocks(f"Turnover rose from £3.41m in {a} to £3.82m in {c} [E-2].", f"Turnover in {c} was £3.82m, up from £3.41m in {a}.")
