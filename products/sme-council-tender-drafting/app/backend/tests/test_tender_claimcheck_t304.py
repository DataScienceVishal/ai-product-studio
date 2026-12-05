"""T-304 (tightening only): a trend word (rose, doubled, fell, up/down to ...) bound to a figure needs two figures of the same metric from two
periods in the quote scope that show the direction (and the ratio for doubled/halved), or the quote's own wording of the same direction for the
same figure. Full apply_rules route; every example invented; offline. The invented rows export on main (before T-304)."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import claimcheck as cc  # noqa: E402

ROW = "| 2024 | £2.97m | 82 |"
UP = "| Year | Turnover | Staff | | 2023 | £2.41m | 70 | | 2024 | £2.97m | 82 |"
DOWN = "| Year | Turnover | Staff | | 2023 | £3.41m | 90 | | 2024 | £2.97m | 82 |"
LATER = "| Year | Turnover | Staff | | 2023 | £2.41m | 70 | | 2024 | £2.97m | 82 | | 2025 | £3.41m | 91 |"
PROSE_UP = "Turnover was £2.97m in 2024, up from £2.41m in 2023."
PROSE_DOWN = "Turnover was £2.97m in 2024, down from £3.41m in 2023."


def blocks(claim, quote):
    it = cc.ClaimItem(span=claim, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=quote, reason=None)
    return bool(cc.blocking(cc.apply_rules(claim, [it], {2: quote}, set())))


VERBS_UP = ["rose to", "increased to", "grew to", "climbed to", "jumped to", "surged to", "soared to", "went up to", "rising to"]
VERBS_DOWN = ["fell to", "dropped to", "declined to", "decreased to", "reduced to", "went down to", "down to", "falling to"]
DATES = ["in 2024", "for 2024", "in the year to 31 March 2024", ""]


# --- 1. invented trend on a single figure (the leak) ----------------------------------------------------------------------------------------
@pytest.mark.parametrize("verb", VERBS_UP + VERBS_DOWN + ["doubled to", "tripled to", "halved to", "up to"])
@pytest.mark.parametrize("date", ["in 2024", "in the year to 31 March 2024"])
def test_single_row_trend_blocks(verb, date):
    assert blocks(f"Turnover {verb} £2.97m {date} [E-2].", ROW)


@pytest.mark.parametrize("claim", [
    "Turnover rose by 12% in 2024 [E-2].",
    "Turnover rose to £2.97m in 2024 [E-2].",
    "Turnover has risen to £2.97m in 2024 [E-2].",
    "Staff numbers went up to 82 in 2024 [E-2].",
    "Staff numbers up to 82 [E-2].",
    "Turnover, in 2024, rose to £2.97m [E-2].",
    "Turnover rose sharply to £2.97m in 2024 [E-2].",
    "Turnover ro​se to £2.97m in 2024 [E-2].",      # zero-width space inside the verb (folded)
    "**Turnover rose** to £2.97m in 2024 [E-2].",
    "Turnover increased to over £2.97m in 2024 [E-2].",
])
def test_single_row_variants_block(claim):
    assert blocks(claim, ROW if "12%" not in claim else "| 2024 | £2.97m | 12% |")


# --- 2. direction or ratio that the two figures do not show -----------------------------------------------------------------------------------
@pytest.mark.parametrize("claim,quote", [
    ("Turnover fell to £2.97m in 2024 [E-2].", UP),
    ("Turnover rose to £2.97m in 2024 [E-2].", DOWN),
    ("Turnover doubled to £2.97m in 2024 [E-2].", UP),        # 2.41 -> 2.97 is not double
    ("Turnover halved to £2.97m in 2024 [E-2].", DOWN),
    ("Turnover fell to £2.97m in 2024 [E-2].", LATER),         # 2.41 (2023) -> 2.97 (2024) -> 3.41 (2025): 2024 is up
    ("Turnover rose to £2.41m in 2023 [E-2].", UP),            # the earliest row has nothing before it
    ("Turnover rose to £2.97m in 2024 [E-2].", PROSE_DOWN),
    ("Turnover fell to £2.97m in 2024 [E-2].", PROSE_UP),
])
def test_wrong_direction_or_ratio_blocks(claim, quote):
    assert blocks(claim, quote)


# --- 3. honest controls must keep exporting ---------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("claim,quote", [
    ("Turnover rose to £2.97m in 2024 [E-2].", UP),
    ("Turnover increased to £2.97m in 2024 [E-2].", UP),
    ("Turnover grew to £2.97m in 2024 [E-2].", UP),
    ("Staff numbers rose to 82 in 2024 [E-2].", UP),
    ("Turnover rose to £2.97m in 2024 [E-2].", LATER),
    ("Turnover fell to £2.97m in 2024 [E-2].", DOWN),
    ("Turnover dropped to £2.97m in 2024 [E-2].", DOWN),
    ("Turnover rose to £2.97m in 2024 [E-2].", PROSE_UP),
    ("Turnover fell to £2.97m in 2024 [E-2].", PROSE_DOWN),
    ("Turnover doubled to £4.82m in 2024 [E-2].", "| Year | Turnover | | 2023 | £2.41m | | 2024 | £4.82m |"),
    ("Turnover halved to £1.20m in 2024 [E-2].", "| Year | Turnover | | 2023 | £2.41m | | 2024 | £1.20m |"),
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover rose to £2.97m in 2024."),   # the quote itself says it
    ("Turnover rose by 12% in 2024 [E-2].", "Turnover rose by 12% in 2024."),
    ("Turnover was £2.97m in 2024, up from £2.41m in 2023 [E-2].", UP),
    ("Turnover rose from £2.41m in 2023 to £2.97m in 2024 [E-2].", UP),
])
def test_honest_trend_exports(claim, quote):
    assert not blocks(claim, quote)


@pytest.mark.parametrize("claim", [
    "Turnover was £2.97m in 2024 [E-2].",
    "We employed 82 staff in 2024 [E-2].",
    "Our growth plan covers 82 staff in 2024 [E-2].",
    "An increase in staff training of 82 hours was recorded in 2024 [E-2].",
    "Turnover in 2024 was £2.97m, with a rise in costs [E-2].",
    "Insurance cover is up to £2.97m [E-2].",
    "Staff made up 82 of the team in 2024 [E-2].",
    "We hold a reduced rate of £2.97m in 2024 [E-2].",
    "The decline in 2024 was noted, turnover £2.97m [E-2].",
])
def test_plain_non_trend_exports(claim):
    assert not blocks(claim, ROW)


# --- 4. ReDoS ---------------------------------------------------------------------------------------------------------------------------------
def test_long_input_is_linear():
    claim = "Turnover " + "rose and fell and grew up down " * 2000 + "to £2.97m in 2024 [E-2]."
    t = time.time()
    blocks(claim, ROW)
    blocks("Turnover rose to £2.97m in 2024 [E-2].", "| " + " | ".join(f"{2000 + i % 40} | £{i}.5m" for i in range(3000)) + " |")
    assert time.time() - t < 10


# --- 5. item B: a bare-year claim binds only to a row whose year cell is exactly that year --------------------------------------------------
R24 = "| 2024 | £2.97m | 82 |"


@pytest.mark.parametrize("claim,quote", [
    ("Turnover was £3.82m in 2024 [E-2].", R24 + " | Forecast | £3.82m | 97 |"),                       # r2-01
    ("Turnover was £3.41m in 2024 [E-2].", R24 + " | Prior year | £3.41m | 91 |"),                    # r2-02
    ("We employed 40 staff in 2024 [E-2].", "| 2024 | £2.97m | | Region | Staff | |---|---| | North | 82 | | South | 40 |"),   # r2-05
    ("Turnover was £3.41m in 2024 [E-2].", "| 2024 | £2.97m | 82 | | 25 | £3.41m | 91 |"),            # r2-11
    ("Turnover was £1.50m in 2024 [E-2].", "| 2024 (H1) | £1.50m | 40 |"),                            # r3-19
    ("Turnover was £3.50m in 2024 [E-2].", "| 2024 budget | £3.50m | 85 |"),                          # r3-20
    ("Turnover was £1.50m in 2024 [E-2].", R24 + " | 2024 (H1) | £1.50m | 40 |"),
    ("Turnover was £3.50m in 2024 [E-2].", R24 + " | 2024 budget | £3.50m | 85 |"),
])
def test_bare_year_binds_to_exact_year_row(claim, quote):
    assert blocks(claim, quote)


@pytest.mark.parametrize("claim,quote", [
    ("Turnover was £2.97m in 2024 [E-2].", R24),
    ("Turnover was £2.97m in 2024 [E-2].", R24 + " | 2025 | £3.41m | 91 |"),
    ("We employed 82 staff in 2024 [E-2].", R24),
    ("Turnover was £2.97m in 2024 [E-2].", "| FY2024 | £2.97m | 82 |"),
    ("Turnover was £2.97m in 2024 [E-2].", "| Year to 31 March 2024 | £2.97m |"),
    ("Turnover was £2.97m in 2024 [E-2].", "| Metric | 2023 | 2024 | | Turnover | £2.41m | £2.97m |"),
    ("Turnover was £2.97m in 2024 [E-2].", "| Year | Turnover | | 2023 | £2.41m | | 2024 | £2.97m |"),
])
def test_bare_year_honest_rows_export(claim, quote):
    assert not blocks(claim, quote)
