"""T-333 (tightening only): a year-on-year comparison claim ("up from X the year before") is blocked unless X sits in the row immediately
before the current figure's row, in the same column, with a matching, un-negated direction word. Closes the T-317d prior-year leaks that
export on main. Full apply_rules route; every example invented; offline."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import claimcheck as cc  # noqa: E402

E2 = ("| Financial year to 31 March | Turnover | Band | Employees (average) | |---|---|---|---| "
      "| 2025 | £3.41m | £3m to £5m | 91 | | 2026 | £3.82m | £3m to £5m | 100 |")
Q2 = "| 2025 | £3.41m | £3m to £5m | 91 | | 2026 | £3.82m | £3m to £5m | 100 |"
Q3 = "| 2024 | £2.97m | £2m to £3m | 82 | | 2025 | £3.41m | £3m to £5m | 91 | | 2026 | £3.82m | £3m to £5m | 100 |"
S = "Our turnover in 2026 was "


def blocks(claim, quote=Q2, passage=E2):
    c = cc.ClaimItem(span=claim, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=quote, reason=None)
    return bool(cc.blocking(cc.apply_rules(claim, [c], {2: passage}, set())))


@pytest.mark.parametrize("claim,quote", [
    (S + "£3.82m, up from £2.97m the year before [E-2].", Q3),                       # 2024 row, not 2025
    (S + "£3.82m, up from £3m the year before [E-2].", Q2),                          # band cell, wrong column
    (S + "£3.82m, up from £5m the year before [E-2].", Q2),
    (S + "£3.82m, not up from £3.41m the year before [E-2].", Q2),                   # negated
    (S + "£3.82m, no increase from £3.41m the year before [E-2].", Q2),
    (S + "£3.82m, down from £3.41m the year before [E-2].", Q2),                     # wrong direction
    ("£3.82m in 2026, down from £3.41m in 2025 [E-2].", Q2),
    (S + "£3.41m, up from £3.82m the year before [E-2].", Q2),                       # swapped
    (S + "£3.41m, up from £3.41m the year before [E-2].", Q2),                       # equal values
    (S + "£3.82m, up from £3.41m the year before, up from £3.41m the year before [E-2].", Q2),   # written twice
    (S + "£3.82m, up from £3.41m the year before and up from £2.97m the year before [E-2].", Q3),
    (S + "£3.82m, up from £3.41m two years before [E-2].", Q2),
    (S + "£3.82m, up from £3.41m the year before last [E-2].", Q2),
    ("Turnover in the year before 2026 was £3.82m, up from £3.41m [E-2].", Q2),
    (S + "£3.82 m, up from £3.41m the year before, down from £2.97m the year before [E-2].", Q3),
    (S + "£3.82m, up from £2.97 m the year before [E-2].", Q3),                 # NBSP before the scale letter
])
def test_leak_shapes_block(claim, quote):
    assert blocks(claim, quote)


def test_empty_cell_does_not_shift_columns():
    # a 2025 grant column left blank in 2026: "£3.41m" is col 1 of 2025 but the 2026 row lists £0.50m in col 1; a blank cell kept as a column
    q = "| 2025 | £0.50m | £3.41m | | 2026 | £3.82m | |"
    p = "| Year | Grant | Turnover | |---|---|---| | 2025 | £0.50m | £3.41m | | 2026 | | £3.82m |"
    assert blocks("Our turnover in 2026 was £3.82m, up from £0.50m the year before [E-2].", q, p)


def test_row_cells_keep_empty_cells():
    assert cc._row_cell_texts("| 2026 | | £3.82m |") == ["2026", "", "£3.82m"]


@pytest.mark.parametrize("claim", [
    "£3.82m in 2026, up from £3.41m in 2025 [E-2].",
    "Our turnover in 2026 was £3.82m, up from £3.41m in 2025 [E-2].",
    "In 2026 we had 100 employees, up from 91 in 2025 [E-2].",
    "Turnover in 2026 was £3.82m [E-2].",
])
def test_honest_controls_still_export(claim):
    assert not blocks(claim)


def test_no_comparison_claim_unaffected():
    assert not cc._prior_cmp_conflict("Our turnover in 2026 was £3.82m.", Q2)
    assert not cc._prior_cmp_conflict("Turnover rose from £3.41m in 2025 to £3.82m in 2026.", Q2)


def test_rule_only_blocks_never_exports():
    # the helper returns True (block) or False (no opinion); a plain claim with a cue and no year-structured quote stays with main's rules
    assert cc._prior_cmp_conflict("Turnover was £3.82m, down from £3.41m the year before.", Q2)


def test_30kb_many_figures_is_fast():
    claim = "Turnover was " + ", ".join(f"£{i}.5m, up from £{i + 1}.5m the year before" for i in range(400)) + " [E-2]."
    quote = " | ".join(f"| {2000 + i % 90} | £{i}.5m | £{i}m to £{i + 2}m |" for i in range(900))
    t0 = time.perf_counter()
    assert blocks(claim[:30000], quote[:30000], quote[:30000])
    assert time.perf_counter() - t0 < 1.0


def test_30kb_near_cap_cells_is_fast_and_over_cap_blocks():
    rows = " ".join(f"| {2000 + i % 90} | £{i % 7}.5m | 5 |" for i in range(600))
    claim = "".join(f"Turnover £{i % 7 + 1}.5m, up from £{i % 7}.5m the year before. " for i in range(30))
    t0 = time.perf_counter()
    cc._prior_cmp_conflict(claim, rows)
    assert time.perf_counter() - t0 < 1.0
    big = " ".join(f"| {2000 + i % 90} | £{i}.5m | £{i}m | 5 |" for i in range(900))[:30000]
    t0 = time.perf_counter()
    assert cc._prior_cmp_conflict("Turnover £3.5m, up from £2.5m the year before.", big)   # over the cell cap: fail closed
    assert time.perf_counter() - t0 < 1.0


def test_undated_from_comparison_gets_direction_check_only():
    q = "We reduced missed collections from 4.1% to 1.2%"
    assert not blocks("We reduced missed collections from 4.1% to 1.2% [E-2].", q, q)
    assert cc._prior_cmp_conflict("We increased missed collections from 4.1% to 1.2%.", q)   # wrong direction still blocks


@pytest.mark.parametrize("claim,quote", [
    ("Turnover was £3.82m, up from £3.41m the previous year [E-2].", "Turnover was £3.82m, up from £3.41m in 2021."),      # C02 (round 2: one-year unit dating X)
    ("Turnover was £3.82m, up from £3.41m the previous year [E-2].", "Over five years turnover grew to £3.82m from £3.41m."),       # C03
    ("In 2026 turnover was £3.82m, up from £3.41m the year before [E-2].", "2021 turnover was £3.41m and 2026 turnover was £3.82m."),  # C04
    ("Turnover rose from £3.82m in 2025 to £3.41m in 2026 [E-2].", Q2),                                                           # B01
    ("Turnover fell from £3.41m in 2025 to £3.82m in 2026 [E-2].", Q2),                                                           # B02
])
def test_review_round1_blocks(claim, quote):
    assert blocks(claim, quote, quote)


@pytest.mark.parametrize("claim,quote", [
    ("Turnover rose from £3.41m in 2025 to £3.82m in 2026 [E-2].", Q2),                                                           # H03
    ("In 2026 turnover was £3.82m, up from £3.41m in 2025 [E-2].", "In 2025 turnover was £3.41m. In 2026 turnover was £3.82m."),  # H07
])
def test_review_round1_exports(claim, quote):
    assert not blocks(claim, quote, quote)


@pytest.mark.parametrize("claim,quote", [
    ("Turnover was £3.82m, up from £3.41m the previous year [E-2].", "Turnover was £3.82m, up from £3.41m in 2025."),   # no claim year: cannot verify
    ("Turnover was £3.82m in 2026, up from £3.41m the previous year [E-2].", "Turnover was £3.82m, up from £3.41m in 2021."),
    ("Turnover was £3.82m in 2022, up from £3.41m the previous year [E-2].", "Turnover was £3.82m in 2022, up from £3.41m in 2020."),
    ("Turnover was £3.82m, up from £3.41m in 2025 [E-2].", "Turnover was £3.82m, up from £3.41m in 2021."),
])
def test_round2_one_year_unit_dating_x_blocks(claim, quote):
    assert blocks(claim, quote, quote)


@pytest.mark.parametrize("claim,quote", [
    ("Turnover was £3.82m, up from £3.41m in 2025 [E-2].", "Turnover was £3.82m, up from £3.41m in 2025."),
    ("Turnover was £3.82m, up from £3.41m the previous year [E-2].", "Turnover was £3.82m in 2026, up from £3.41m."),
])
def test_round2_honest_neighbours_export(claim, quote):
    assert not blocks(claim, quote, quote)


_PROSE = "In 2024 turnover was £3.41m. In 2025 turnover was £3.82m."
_NL = "2024 turnover £3.41m\n2025 turnover £3.82m"


@pytest.mark.parametrize("tail", ["in 2025", "during 2025", "in FY2025", "in 2025 and 2024", "in 2024 to 2025"])
@pytest.mark.parametrize("quote", [_PROSE, _NL])
def test_round3_cross_row_wrong_x_year_blocks(tail, quote):
    assert blocks(f"Turnover was £3.82m, up from £3.41m {tail} [E-2].", quote, quote)


@pytest.mark.parametrize("claim,quote", [
    ("Turnover was £3.82m, up from £3.41m in 2025 [E-2].", "Founded 2024, turnover £3.41m. Since 2025, turnover £3.82m."),
    ("Turnover was £3.82m, up from £3.41m in 2020 [E-2].", "Ref 2019: turnover £3.41m. Ref 2020: turnover £3.82m."),
    ("In 2026 turnover was £3.82m, up from £3.41m the year before [E-2].", _PROSE),   # claim year is not the Y row's year
    ("Turnover rose from £3.41m in 2025 to £3.82m in 2026 [E-2].", _PROSE),
])
def test_round3_more_wrong_year_blocks(claim, quote):
    assert blocks(claim, quote, quote)


@pytest.mark.parametrize("claim", [
    "Turnover was £3.82m, up from £3.41m in 2024 [E-2].",
    "In 2025 turnover was £3.82m, up from £3.41m in 2024 [E-2].",
    "Turnover rose from £3.41m in 2024 to £3.82m in 2025 [E-2].",
    "In 2025 turnover was £3.82m, up from £3.41m the year before [E-2].",
])
def test_round3_honest_cross_row_exports(claim):
    assert not blocks(claim, _PROSE, _PROSE)


def test_round3_long_whitespace_after_x_is_linear():
    claim = "Turnover was up from £3.41m" + " " * 30000 + "and £3.82m [E-2]."
    t0 = time.perf_counter()
    cc._prior_cmp_conflict(claim, _PROSE)
    assert time.perf_counter() - t0 < 0.5


@pytest.mark.parametrize("claim", [
    "Turnover was £3.82m, up from £3.41m the year before [E-2].",
    "Turnover was £3.82m, up from £3.41m the previous year [E-2].",
    "Turnover was £3.82m, up from £3.41m last year [E-2].",
])
@pytest.mark.parametrize("quote", [
    "Founded 2024, turnover £3.41m. Since 2025, turnover £3.82m.",
    "Ref 2019: turnover £3.41m. Ref 2020: turnover £3.82m.",
    "Call 2025 3410 about £3.41m. Call 2026 3820 about £3.82m.",
])
def test_round4_undated_claim_needs_strict_years_blocks(claim, quote):
    assert blocks(claim, quote, quote)
