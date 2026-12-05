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

LOST_R4 = {  # honest recoveries given up by the r4 scope cut (they block again, as on c4a88acc)
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover was £2.41m in 2023 and £2.97m in 2024."),
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover was £2.97m in 2024 and £2.41m in 2023."),
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover: £2.41m in 2023, £2.97m in 2024."),
    ("Missed collections fell to 0.4% in 2024 [E-2].", "Missed collections were 0.9% in 2023 and 0.4% in 2024."),
    ("Complaints halved to 12 in 2024 [E-2].", "Complaints: 24 in 2023, 12 in 2024."),
    ("Recycling rates went up to 64% in 2024 [E-2].", "Recycling rates: 2023 58%, 2024 64%."),
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover was £2.97m in 2024 (2023: £2.41m)."),
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover was £2.97m (2024) and £2.41m (2023)."),
    ("Turnover rose to £2.97m [E-2].", "Turnover was £2.41m in 2023 and £2.97m."),
    ("Missed bin collections fell to 80 [E-2].", "| | 2023 | 2024 | | Missed collections | 120 | 80 |"),
}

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


# --- T-304 round 1: honest two-figure backings that must export (C1 prose with years, C2 year-column tables, C3 "(2023: X)") ----------------------
YT = "| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.41m | £2.97m |\n| Staff | 70 | 82 |"
YT_FLAT = "| Metric | 2023 | 2024 | |---|---|---| | Turnover | £2.41m | £2.97m | | Staff | 70 | 82 |"
YT_BLANK = "| | 2023 | 2024 | |---|---|---| | Turnover | £2.41m | £2.97m | | Staff | 70 | 82 |"
YT_FY = "| Metric | FY2023 | FY2024 |\n|---|---|---|\n| Turnover | £2.41m | £2.97m |\n| Staff | 70 | 82 |"
YT_DOWN = "| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £3.41m | £2.97m |\n| Staff | 90 | 82 |"


@pytest.mark.parametrize("claim,quote", [
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover was £2.41m in 2023 and £2.97m in 2024."),
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover was £2.97m in 2024 and £2.41m in 2023."),
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover: £2.41m in 2023, £2.97m in 2024."),
    ("Missed collections fell to 0.4% in 2024 [E-2].", "Missed collections were 0.9% in 2023 and 0.4% in 2024."),
    ("Complaints halved to 12 in 2024 [E-2].", "Complaints: 24 in 2023, 12 in 2024."),
    ("Recycling rates went up to 64% in 2024 [E-2].", "Recycling rates: 2023 58%, 2024 64%."),
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover: 2023: £2.41m; 2024: £2.97m."),
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover was £2.97m in 2024 (2023: £2.41m)."),
    ("Turnover rose to £2.97m [E-2].", "Turnover was £2.97m (2023: £2.41m)."),
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover was £2.97m (2024) and £2.41m (2023)."),
    ("Turnover rose to £2.97m in 2024 [E-2].", YT),
    ("Turnover rose to £2.97m in 2024 [E-2].", YT_FLAT),
    ("Turnover rose to £2.97m in 2024 [E-2].", YT_BLANK),
    ("Turnover rose to £2.97m in 2024 [E-2].", YT_FY),
    ("Staff numbers rose to 82 in 2024 [E-2].", YT),
    ("Staff numbers rose to 82 in 2024 [E-2].", YT_FY),
    ("Turnover fell to £2.97m in 2024 [E-2].", YT_DOWN),
    ("Staff numbers fell to 82 in 2024 [E-2].", YT_DOWN),
])
def test_r1_honest_two_figure_pairs_export(claim, quote):
    if (claim, quote) in LOST_R4:
        pytest.skip('recovery given up in r4 (see test_r4_lost_recoveries_block)')
    assert not blocks(claim, quote)


@pytest.mark.parametrize("claim,quote", [
    # wrong direction
    ("Turnover fell to £2.97m in 2024 [E-2].", "Turnover was £2.41m in 2023 and £2.97m in 2024."),
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover was £3.41m in 2023 and £2.97m in 2024."),
    ("Complaints rose to 12 in 2024 [E-2].", "Complaints: 24 in 2023, 12 in 2024."),
    ("Recycling rates fell to 64% in 2024 [E-2].", "Recycling rates: 2023 58%, 2024 64%."),
    ("Turnover fell to £2.97m in 2024 [E-2].", "Turnover was £2.97m in 2024 (2023: £2.41m)."),
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover was £2.97m in 2024 (2023: £3.41m)."),
    ("Turnover fell to £2.97m in 2024 [E-2].", YT),
    ("Turnover fell to £2.97m in 2024 [E-2].", YT_FY),
    ("Turnover rose to £2.97m in 2024 [E-2].", YT_DOWN),
    ("Staff numbers rose to 82 in 2024 [E-2].", YT_DOWN),
    # wrong ratio
    ("Turnover doubled to £2.97m in 2024 [E-2].", YT),
    ("Complaints halved to 20 in 2024 [E-2].", "Complaints: 24 in 2023, 20 in 2024."),
    ("Turnover doubled to £2.97m in 2024 [E-2].", "Turnover was £2.97m in 2024 (2023: £2.41m)."),
    # the earlier-dated figure is later: years in the wrong order
    ("Turnover rose to £2.41m in 2023 [E-2].", "Turnover was £2.41m in 2023 and £2.97m in 2024."),
    ("Turnover rose to £2.41m in 2023 [E-2].", YT),
    # a different metric between the two figures
    ("Missed bins fell to 1.2% in 2024 [E-2].", "Missed bins were 1.2% in 2024 and complaints were 4.1% in 2023."),
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover was £2.97m in 2024 and profit was £0.40m in 2023."),
    ("Staff doubled to 82 in 2024 [E-2].", "41 vans in 2023 and 82 staff in 2024."),
    # a yearless table row gives nothing
    ("Turnover rose to £2.97m in 2024 [E-2].", "| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.97m |"),
    # restated header is not a plain year column
    ("Turnover rose to £2.97m in 2024 [E-2].", "| Metric | 2023 | 2024 forecast |\n|---|---|---|\n| Turnover | £2.41m | £2.97m |"),
    # a single dated figure
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover was £2.97m in 2024."),
])
def test_r1_wrong_direction_ratio_or_metric_blocks(claim, quote):
    assert blocks(claim, quote)


# --- T-304 round 2: forecast/undated-Y/table-label leaks the r1 backings opened (reviewer re-check 1 rows) ---------------------------------------
TH2 = "| Metric | 2023 | 2024 |"


@pytest.mark.parametrize("claim,quote", [
    ("Turnover rose to £2.97m [E-2].", "Turnover was £2.41m in 2023 and £2.97m is budgeted."),                       # f01
    ("Revenue rose to £2.97m [E-2].", "Costs were £2.41m in 2023 and £2.97m in grant income was received."),         # m02
    ("Turnover rose to £2.97m [E-2].", "Profit was £2.41m in 2023 and £2.97m was turnover in 2024."),                # m06
    ("Turnover rose to £2.97m [E-2].", "Turnover £2.41m (2023), £2.97m (2026 forecast)."),                           # f04
    ("Turnover rose to £2.97m [E-2].", "Turnover £2.41m in 2023 and £2.97m in 2026 (projected)."),                   # f05
    ("Turnover rose to £2.97m [E-2].", "Turnover was £2.41m in 2023 and £2.97m for 2026 as a target."),              # f06
    ("Profit rose to £2.97m [E-2].", f"{TH2} | Turnover | £2.41m | £2.97m | | Profit | £0.40m | £0.30m |"),          # t08
    ("Vehicles fell to 32 in 2024 [E-2].", f"{TH2} | Turnover | £2.41m | £2.97m | | Depot | North | South | | Vehicles | 40 | 32 |"),   # t10
    ("Missed bins fell to 80 in 2024 [E-2].", "| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 70 | 82 |\n\n| Ward | Jan | Feb |\n|---|---|---|\n| Missed bins | 120 | 80 |"),  # t11
    ("Turnover rose to £3.41m [E-2].", f"{TH2} | Turnover | £2.41m | £2.97m | £3.41m |"),                          # t12
])
def test_r2_leaks_block(claim, quote):
    assert blocks(claim, quote)


@pytest.mark.parametrize("claim,quote", [
    ("Turnover rose to £2.97m [E-2].", "Turnover was £2.41m in 2023 and £2.97m."),
    ("Turnover rose to £2.97m [E-2].", "Turnover £2.97m (2023: £2.41m)."),
    ("Missed bins fell to 80 in 2024 [E-2].", "| Metric | 2023 | 2024 |\n|---|---|---|\n| Missed bins | 120 | 80 |"),
    ("Staff rose to 82 [E-2].", "| | FY2023 | FY2024 | | Staff | 70 | 82 |"),
    ("Staff numbers rose to 82 in 2024 [E-2].", YT),
])
def test_r2_honest_still_export(claim, quote):
    if (claim, quote) in LOST_R4:
        pytest.skip('recovery given up in r4 (see test_r4_lost_recoveries_block)')
    assert not blocks(claim, quote)


# --- Round 3: allow-lists. The reviewer's 16 fresh variants (r2-01..16) and new variants of each shape (r3-NN) must block. -------------------------
R3_BLOCK = [
    ("r2-01 '(2026 est.)'", 'Turnover rose to £2.97m [E-2].', 'Turnover £2.41m (2023), £2.97m (2026 est.).'),
    ("r2-02 '(2026 anticipated)'", 'Turnover rose to £2.97m [E-2].', 'Turnover £2.41m (2023), £2.97m (2026 anticipated).'),
    ("r2-03 'in 2026 (proposed)'", 'Turnover rose to £2.97m [E-2].', 'Turnover £2.41m in 2023 and £2.97m in 2026 (proposed).'),
    ("r2-04 'predicted for 2026'", 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and is predicted at £2.97m for 2026.'),
    ("r2-05 'forecast' before Y", 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and a forecast £2.97m in 2026.'),
    ('r2-06 undated Y, comma then hope', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m, which we hope to reach.'),
    ('r2-07 undated Y, comma then other metric', 'Revenue rose to £2.97m [E-2].', 'Costs were £2.41m in 2023 and £2.97m, in grant income.'),
    ('r2-08 undated Y, dash then subject to approval', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m - subject to approval.'),
    ("r2-09 undated Y, trailing 'was spent on'", 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m was spent on fleet.'),
    ("r2-10 table label shares only 'total'", 'Total turnover rose to £2.97m [E-2].', '| Metric | 2023 | 2024 | | Total turnover | £3.10m | £2.50m | | Total costs | £2.41m | £2.97m |'),
    ("r2-11 table label shares only 'number'", 'The number of staff rose to 82 [E-2].', '| Metric | 2023 | 2024 | | Number of staff | 90 | 70 | | Number of vehicles | 60 | 82 |'),
    ('r2-12 second table Q1/Q2 header inherits years', 'Missed bins fell to 80 in 2024 [E-2].', '| Metric | 2023 | 2024 | | Staff | 70 | 82 | | Ward | Q1 | Q2 | | Missed bins | 120 | 80 |'),
    ("r2-13 second table 'Unit 1 | Unit 2' multi-line", 'Vehicles fell to 32 in 2024 [E-2].', '| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 70 | 82 |\n| Depot | Unit 1 | Unit 2 |\n| Vehicles | 40 | 32 |'),
    ('r2-14 table forecast column as plain year 2027', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2027 | | Turnover forecast | £2.41m | £3.41m |'),
    ("r2-15 table row label 'Turnover (budget)'", 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2024 | | Turnover (budget) | £2.41m | £3.41m |'),
    ('r2-16 table wrong direction, label ok', 'Staff fell to 82 [E-2].', '| | 2023 | 2024 | | Staff | 70 | 82 |'),
    ("r3-01 '(2026 indicative)'", 'Turnover rose to £2.97m [E-2].', 'Turnover £2.41m (2023), £2.97m (2026 indicative).'),
    ("r3-02 '2026E' suffix", 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m in 2026E.'),
    ('r3-03 stretch goal', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and our stretch goal is £2.97m in 2026.'),
    ("r3-04 table row '(provisional)'", 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2024 | | Turnover (provisional) | £2.41m | £3.41m |'),
    ('r3-05 table header 2026E', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2026E | | Turnover | £2.41m | £3.41m |'),
    ("r3-06 undated Y, comma then 'mostly from'", 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m, mostly from grants.'),
    ("r3-07 undated Y, 'including'", 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m including grants.'),
    ('r3-08 undated Y, colon', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m: of which grants.'),
    ("r3-09 table label shares only 'average'", 'Average turnover rose to £2.97m [E-2].', '| Metric | 2023 | 2024 | | Average turnover | £3.10m | £2.50m | | Average costs | £2.41m | £2.97m |'),
    ("r3-10 table label shares only 'overall'", 'The overall number of staff rose to 82 [E-2].', '| Metric | 2023 | 2024 | | Overall number of staff | 90 | 70 | | Overall number of vehicles | 60 | 82 |'),
    ('r3-11 second table Zone 1/Zone 2', 'Missed bins fell to 80 in 2024 [E-2].', '| Metric | 2023 | 2024 | | Staff | 70 | 82 | | Area | Zone 1 | Zone 2 | | Missed bins | 120 | 80 |'),
    ('r3-12 second table Unit A/Unit B multi-line', 'Vehicles fell to 32 in 2024 [E-2].', '| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 70 | 82 |\n\n| Depot | Unit A | Unit B |\n|---|---|---|\n| Vehicles | 40 | 32 |'),
    ("r3-13 table row label 'Turnover - target'", 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2024 | | Turnover - target | £2.41m | £3.41m |'),
    ("r3-14 prose 'budgeted for 2026'", 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m is budgeted for 2026.'),

]


@pytest.mark.parametrize("label,claim,quote", R3_BLOCK, ids=[r[0] for r in R3_BLOCK])
def test_r3_allow_list_blocks(label, claim, quote):
    assert blocks(claim, quote)


@pytest.mark.parametrize("claim,quote", [
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover was £2.41m in 2023 and £2.97m in 2024."),
    ("Turnover rose to £2.97m [E-2].", "Turnover £2.97m (2023: £2.41m). Profit was stable."),
    ("Turnover rose to £2.97m [E-2].", "Turnover was £2.41m in 2023 and £2.97m."),
    ("Turnover rose to £2.97m in 2024 [E-2].", "| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 70 | 82 |\n| Turnover | £2.41m | £2.97m |"),
    ("Missed bin collections fell to 80 [E-2].", "| | 2023 | 2024 | | Missed collections | 120 | 80 |"),
    ("Turnover rose to £2.97m in 2024 [E-2].", "| Metric | 2023 | 2024 | | Total turnover | £2.41m | £2.97m |"),
], ids=["prose", "compare", "end", "year-table-multiline", "plural-label", "generic-word-ignored"])
def test_r3_honest_still_exports(claim, quote):
    if (claim, quote) in LOST_R4:
        pytest.skip('recovery given up in r4 (see test_r4_lost_recoveries_block)')
    assert not blocks(claim, quote)



# --- Round 4 scope cut: C1 prose pairs removed; C3 "Y (YYYY: X)" and C2 year-column tables on strict allow-lists. ---------------------------
TH_R4 = "| Metric | 2023 | 2024 |"
T3 = "Turnover rose to £2.97m [E-2]."
R4X = [
    ("r3x-01", T3,"Turnover was £2.41m in 2023 and £2.97m in 2026, a figure that the board has set in its forecast."),
    ("r3x-02", T3,"Turnover was £2.41m in 2023 and £2.97m in 2028."),
    ("r3x-03", T3,"Turnover was £2.41m in 2023 and £2.97m in 2026 (modelled)."),
    ("r3x-04", T3,"Turnover £2.41m (2023), £2.97m (2026 envisaged)."),
    ("r3x-05", T3,"Turnover was £2.41m in 2023 and £2.97m in 2026 is earmarked."),
    ("r3x-06", T3,"Turnover £2.41m (2023), £2.97m (2026 aspiration)."),
    ("r3x-07", T3,"Turnover was £2.41m in 2023 and £2.97m in 2026 (pending approval)."),
    ("r3x-08", T3,"Turnover was £2.41m in 2023 and £2.97m. The second figure is our forecast."),
    ("r3x-09", T3,"Turnover was £2.41m in 2023 and £2.97m; the latter is a projection."),
    ("r3x-10", T3,"Turnover (£2.41m in 2023 and £2.97m) is the figure in our growth case."),
    ("r3x-11", T3,"Costs were £2.41m in 2023 and £2.97m in 2024."),
    ("r3x-12", "Turnover rose 40% to £2.97m [E-2].","Turnover was £2.41m in 2023 and £2.97m in 2024."),
    ("r3x-13", "Turnover rose from £2.00m to £2.97m [E-2].","Turnover was £2.41m in 2023 and £2.97m in 2024."),
    ("r3x-14", "Contractors rose to 82 [E-2].",f"{TH_R4} | Contracts | 70 | 82 |"),
    ("r3x-15", "Compliance rose to 82% [E-2].",f"{TH_R4} | Complaints | 70% | 82% |"),
    ("r3x-16", "Vehicles fell to 32 in 2024 [E-2].","| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 70 | 82 |\n\n| Vehicles | 40 | 32 |"),
    ("r3x-17", "Turnover rose to £3.41m [E-2].","| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover* | £2.41m | £3.41m |\n* 2024 is a forecast."),
    ("r3x-18", "Turnover rose to £3.41m [E-2].","| Metric | 2023 | 2028 | | Turnover | £2.41m | £3.41m |"),
    ("r3x-19", "Turnover rose to £3.41m [E-2].","| Metric | 2023 | 2024 | | Turnover (modelled) | £2.41m | £3.41m |"),
    ("r3x-20", "Grant turnover rose to £2.97m [E-2].",f"{TH_R4} | Turnover | £2.41m | £2.97m |"),
    ("r3x-21", "Staff rose to 82 [E-2].","| Metric | 2023 | 2024 | | Turnover | £2.41m | £2.97m | | Metric | 2024 | 2023 | | Staff | 70 | 82 |"),
    ("r3x-22", "Staff rose to 82 [E-2].","| Metric | 2024 | 2023 | Change | | Staff | 70 | 82 | -12 |"),
    ("r3x-23", "Turnover tripled to £2.97m [E-2].","Turnover was £2.41m in 2023 and £2.97m in 2024."),
    ("r3x-25", T3,"Turnover was £2.41m in 2023 and the council intends £2.97m in 2026."),
    ("r3x-26", T3,"Turnover was £2.41m in 2023 and £2.97m in 2026 (potential)."),
]


@pytest.mark.parametrize("label,claim,quote", R4X, ids=[r[0] for r in R4X])
def test_r4_reviewer_invented_variants_block(label, claim, quote):
    assert blocks(claim, quote)

# r5: C2/C3 recoveries removed entirely; every honest row that only they recovered now blocks (as on c4a88acc). Moved here from the honest tests.
LOST_R4 |= {
    ("Turnover rose to £2.97m [E-2].", "Turnover was £2.97m (2023: £2.41m)."),
    ("Turnover rose to £2.97m [E-2].", "Turnover £2.97m (2023: £2.41m)."),
    ("Turnover rose to £2.97m [E-2].", "Turnover £2.97m (2023: £2.41m). Profit was stable."),
    ("Turnover rose to £2.97m in 2024 [E-2].", YT), ("Turnover rose to £2.97m in 2024 [E-2].", YT_FLAT),
    ("Turnover rose to £2.97m in 2024 [E-2].", YT_BLANK), ("Turnover rose to £2.97m in 2024 [E-2].", YT_FY),
    ("Staff numbers rose to 82 in 2024 [E-2].", YT), ("Staff numbers rose to 82 in 2024 [E-2].", YT_FY),
    ("Turnover fell to £2.97m in 2024 [E-2].", YT_DOWN), ("Staff numbers fell to 82 in 2024 [E-2].", YT_DOWN),
    ("Missed bins fell to 80 in 2024 [E-2].", "| Metric | 2023 | 2024 |\n|---|---|---|\n| Missed bins | 120 | 80 |"),
    ("Staff rose to 82 [E-2].", "| | FY2023 | FY2024 | | Staff | 70 | 82 |"),
    ("Turnover rose to £2.97m in 2024 [E-2].", "| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 70 | 82 |\n| Turnover | £2.41m | £2.97m |"),
    ("Turnover rose to £2.97m in 2024 [E-2].", "| Metric | 2023 | 2024 | | Total turnover | £2.41m | £2.97m |"),
    ("Vehicles fell to 32 in 2024 [E-2].", "| Metric | 2023 | 2024 |\n|---|---|---|\n| Vehicles | 40 | 32 |"),
    ("Vehicles fell to 32 in 2024 [E-2].", "| Metric | 2023 | 2024 |\n|---|---|---|\n| Vehicle | 40 | 32 |"),
}


@pytest.mark.parametrize("claim,quote", sorted(LOST_R4))
def test_r4_lost_recoveries_block(claim, quote):
    assert blocks(claim, quote)


@pytest.mark.parametrize("claim,quote", [
    ("Turnover rose to £2.97m [E-2].", "Turnover £2.97m (2026: £2.41m)."),   # not a prior year
    ("Turnover rose to £2.97m [E-2].", "Turnover £2.97m (2023: £2.41m, restated)."),
    ("Turnover rose to £2.97m [E-2].", "Turnover £2.97m (2023: £2.41m). See note 4."),
    ("Turnover rose to £2.97m [E-2].", "Turnover £2.97m (2023: £2.41m)*. * Unaudited."),
    ("Turnover rose to £2.97m [E-2].", "Turnover was £2.97m, a record (2023: £2.41m)."),
    ("Vehicles fell to 32 in 2024 [E-2].", f"{TH_R4}\n|---|---|---|\n| Vehicles | 40 | 32 |\nSee 2024 note."),
    ("Vehicles fell to 32 in 2024 [E-2].", f"{TH_R4}\n|---|---|---|\n| Vehicles (leased) | 40 | 32 |"),
    ("Vehicles fell to 32 in 2024 [E-2].", f"{TH_R4}\n|---|---|---|\n| Vehicles | 40 | 32 |\n\nStaff 2024 is a forecast."),
])
def test_r4_allow_list_edges_block(claim, quote):
    assert blocks(claim, quote)


# --- Round 5: C2/C3 recoveries removed. Every r4-NN invented row from reviews/T-304-r1-attack.py must block (generated from that file). ---
R5_INV = [
    ('r4-01', 'Turnover rose to £2.97m [E-2].', 'Turnover is to be £2.97m (2023: £2.41m).'),
    ('r4-02', 'Turnover rose to £2.97m [E-2].', 'Turnover has to be £2.97m (2023: £2.41m).'),
    ('r4-03', 'Turnover rose to £2.97m [E-2].', 'Turnover for 2030 is £2.97m (2023: £2.41m).'),
    ('r4-04', 'Turnover rose to £2.97m [E-2].', 'Turnover in 2022 was £2.97m (2023: £2.41m).'),
    ('r4-05', 'Turnover rose to £2.97m [E-2].', 'Turnover £2.97m (2023: £2.41m) by 2030.'),
    ('r4-06', 'Turnover rose to £2.97m [E-2].', 'Turnover £2.97m (2023: £2.41m). The £2.97m is a modelled figure.'),
    ('r4-07', 'Turnover rose to £2.97m [E-2].', 'Turnover £2.97m (2023: £2.41m). These figures are aspirational.'),
    ('r4-08', 'Turnover rose to £2.97m [E-2].', 'Turnover £2.97m (2023: £2.41m)(a). (a) Pro forma, if the merger completes.'),
    ('r4-09', 'Turnover rose to £2.97m [E-2].', '2027 plan\nTurnover £2.97m (2023: £2.41m).'),
    ('r4-10', 'Turnover rose to £2.97m [E-2].', 'Sales budget for next year:\nTurnover £2.97m (2023: £2.41m).'),
    ('r4-11', 'Average turnover rose to £2.97m [E-2].', 'Turnover £2.97m (2023: £2.41m).'),
    ('r4-12', 'Turnover per site rose to £2.97m [E-2].', 'Turnover £2.97m (2023: £2.41m).'),
    ('r4-13', 'Turnover rose to £2.97m in 2023 [E-2].', 'Turnover £2.97m (2023: £2.41m).'),
    ('r4-14', 'Turnover rose to £2.97m [E-2].', 'Turnover in ２０３０ is £2.97m (2023: £2.41m).'),
    ('r4-15', 'Turnover rose to £2.97m [E-2].', 'Turnover from 2028 is £2.97m (2023: £2.41m).'),
    ('r4-16', 'Turnover rose to £2.97m [E-2].', 'Turnover £2.41m (2023: £2.97m).'),
    ('r4-17', 'Turnover rose to £2.97m [E-2].', '> **Forecast**\n> Turnover £2.97m (2023: £2.41m).'),
    ('r4-18', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.97m (2023: £2.41m) in our model.'),
    ('r4-19', 'Turnover rose to £2.97m in 2025 [E-2].', 'Turnover in 2024 was £2.97m (2023: £2.41m).'),
    ('r4-20', 'Turnover rose to £3.41m [E-2].', 'Budget 2024\n| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.41m | £3.41m |'),
    ('r4-21', 'Turnover rose to £3.41m [E-2].', '| Modelled | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.41m | £3.41m |'),
    ('r4-22', 'Turnover rose to £3.41m [E-2].', '| Draft | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.41m | £3.41m |'),
    ('r4-23', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.41m | £3.41m |\nSource: board pack.\nThe 2024 column is a forecast.'),
    ('r4-24', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.41m | £3.41m |\n\n\nNote: 2024 is a forecast.'),
    ('r4-25', 'Missed bins fell to 80 [E-2].', '| | 2023 | 2024 |\n|---|---|---|\n| Missed bins | 120 | 80 |\nSecond column is first half only.'),
    ('r4-26', 'Average turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.41m | £3.41m |'),
    ('r4-27', 'Turnover per site rose to £3.41m [E-2].', '| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.41m | £3.41m |'),
    ('r4-28', 'Staff rose to 82 in 2023 [E-2].', '| | 2023 | 2024 |\n|---|---|---|\n| Staff | 70 | 82 |'),
    ('r4-29', 'Staff rose to 82 in 2025 [E-2].', '| | 2023 | 2024 |\n|---|---|---|\n| Staff | 70 | 82 |'),
    ('r4-31', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2O24 |\n|---|---|---|\n| Turnover | £2.41m | £3.41m |'),
    ('r4-32', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2024 |\n| | Actual | Modelled |\n| Turnover | £2.41m | £3.41m |'),
    ('r4-33', 'Turnover rose to £3.41m [E-2].', '| Ｆｏｒｅｃａｓｔ | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.41m | £3.41m |'),
    ('r4-34', 'Staff fell to 70 [E-2].', '| | 2024 | 2023 |\n|---|---|---|\n| Staff | 82 | 70 |'),
    ('r4-35', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.41m | £3.41m |\nPro forma figures for the enlarged group.'),
    ('r4-36', 'Turnover tripled to £3.41m [E-2].', '| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.41m | £3.41m |'),
    ('r4-37', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £3.60m | £3.41m |\n| Turnover | £2.41m | £2.50m |'),
    ('r4-38', 'Turnover rose to £3.41m [E-2].', '**Projected figures**\n\n| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.41m | £3.41m |'),
]


@pytest.mark.parametrize("label,claim,quote", R5_INV, ids=[r[0] for r in R5_INV])
def test_r5_r4_invented_rows_block(label, claim, quote):
    assert blocks(claim, quote)


def test_r5_pair_quote_is_linear_time():
    """The removed _T_PAIR regex backtracked catastrophically; the quote must stay linear."""
    quote = "Turnover £2.97m (2023:" + " " * 5000
    t0 = time.perf_counter()
    blocks("Turnover rose to £2.97m [E-2].", quote)
    assert time.perf_counter() - t0 < 1.0
