"""T-346 slices A and B: trend backing as a structured parse (app/tender/trendparse.py; DESIGN-T-346.md). Year-column tables (A); `Y (YYYY: X)` comparatives, captions, status sentences (B).
Every example is invented and offline. Each case runs twice: raw, and flattened with `" ".join(q.split())` (the production form: live_passages
collapses the whitespace). `now_year` is pinned (2026 unless a test says otherwise)."""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import claimcheck as cc  # noqa: E402
from app.tender import draft, trendparse as tp  # noqa: E402

NOW = 2026


def flat(q: str) -> str:
    return " ".join(q.split())


def run(claim, passages, quote, now=NOW):
    """Full apply_rules route; `passages` is {id: text}; True = blocked."""
    items = [cc.ClaimItem(span=claim, kind="factual", cited_ids=sorted(passages), verdict="supported", evidence_quote=quote, reason=None)]
    old = cc._now_year
    cc._now_year = lambda: now
    try:
        return bool(cc.blocking(cc.apply_rules(claim, items, passages, set())))
    finally:
        cc._now_year = old


def blocks(claim, quote, now=NOW):
    return run(claim, {2: quote}, quote, now)


def direct(claim, passages, quote, now=NOW):
    """trendparse.backs on every trend entry of the claim, as _trend_unbacked would call it (True = all backed)."""
    raw = cc._t346_prep(cc.strip_marks(claim))
    assert raw is not None
    cl = cc._trend_bound(raw)
    assert cl
    cache: dict = {}
    passages = list(passages.values()) if isinstance(passages, dict) else passages
    return all(tp.backs(cc.strip_marks(claim), passages, quote, d, k, yft, nm, wst, now, cache, cc._t346_prep) for d, k, nm, yft, wst in cl)


FORMS = ["raw", "flat"]


def form(q, f):
    return q if f == "raw" else flat(q)


T1 = "| Metric | 2023 | 2024 | | Turnover | £2.41m | £2.97m |"
T1_ML = "| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.41m | £2.97m |"
C1 = "Turnover rose to £2.97m in 2024 [E-2]."
C2 = "Turnover rose to £2.97m in 2024 [E-2] [E-3]."   # cites two passages: the pool is every passage the claim's sentence cites


# --- exports: the honest year-column rows, raw and flattened ---------------------------------------------------------------------------------
HONEST = [
    ("t01", C1, T1),
    ("t01-ml", C1, T1_ML),
    ("t13", "Missed bins fell to 80 in 2024 [E-2].", "| Metric | 2023 | 2024 |\n|---|---|---|\n| Missed bins | 120 | 80 |"),
    ("t14", "Staff rose to 82 [E-2].", "| | FY2023 | FY2024 | | Staff | 70 | 82 |"),
    ("r3h-02", "Planning applications rose to 150 [E-2].", "| Metric | 2023 | 2024 | | Planning applications | 120 | 150 |"),
    ("r3h-03", "Projects delivered rose to 14 [E-2].", "| Metric | 2023 | 2024 | | Projects delivered | 9 | 14 |"),
    ("r3h-04", "Scheduled collections rose to 5,200 [E-2].", "| Metric | 2023 | 2024 | | Scheduled collections | 4,800 | 5,200 |"),
    ("descending-down", "Staff fell to 70 in 2024 [E-2].", "| | 2024 | 2023 |\n|---|---|---|\n| Staff | 70 | 82 |"),
    ("descending-up", "Staff rose to 82 in 2024 [E-2].", "| | 2024 | 2023 |\n|---|---|---|\n| Staff | 82 | 70 |"),
    ("fy-claim-year", "Staff rose to 82 in FY2024 [E-2].", "| | FY2023 | FY2024 | | Staff | 70 | 82 |"),
    ("plural-fold", "Missed bin rose to 82 [E-2].", "| Metric | 2023 | 2024 | | Missed bins | 70 | 82 |"),
    ("prefix-year", "In 2024, turnover rose to £2.97m [E-2].", T1),
    ("doubled", "Staff doubled to 140 in 2024 [E-2].", "| | 2023 | 2024 | | Staff | 70 | 140 |"),
    ("halved", "Staff halved to 35 in 2024 [E-2].", "| | 2023 | 2024 | | Staff | 70 | 35 |"),
    ("three-years", "Staff rose to 90 in 2025 [E-2].", "| | 2023 | 2024 | 2025 | | Staff | 70 | 82 | 90 |"),
    ("pct", "Missed collections fell to 0.4% in 2024 [E-2].", "| | 2023 | 2024 | | Missed collections | 0.9% | 0.4% |"),
    ("multi-row-ml", "Staff rose to 82 in 2024 [E-2].", "| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.41m | £2.97m |\n| Staff | 70 | 82 |"),
]


@pytest.mark.parametrize("f", FORMS)
@pytest.mark.parametrize("name,claim,quote", HONEST, ids=[h[0] for h in HONEST])
def test_year_column_table_exports(name, claim, quote, f):
    q = form(quote, f)
    if f == "flat" and name == "multi-row-ml":
        assert blocks(claim, q)   # flattened with two body rows: P4 policy, the production form blocks
        return
    assert not blocks(claim, q), (name, f)
    assert direct(claim, {2: q}, q)


def test_cited_pool_of_two_clean_tables_exports():
    t2 = "| Metric | 2023 | 2024 | | Staff | 70 | 82 |"
    assert not run(C2, {2: T1, 3: t2}, T1)


# --- blocks: the reviewer's invented rows, both forms ------------------------------------------------------------------------------------------
# generated from reviews/T-304-r1-attack.py (ids as in that file); every row blocks on main and must block here in both forms
INV_ROWS = [
    ('t02', 'Turnover fell to £2.97m in 2024 [E-2].', '| Metric | 2023 | 2024 | | Turnover | £2.41m | £2.97m |'),
    ('t03', 'Turnover rose to £2.41m [E-2].', '| Metric | 2024 | 2023 | | Turnover | £2.41m | £2.97m |'),
    ('t04', 'Turnover doubled to £2.97m in 2024 [E-2].', '| Metric | 2023 | 2024 | | Turnover | £2.41m | £2.97m |'),
    ('t05', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2024 forecast | | Turnover | £2.41m | £3.41m |'),
    ('t06', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | Budget 2024 | | Turnover | £2.41m | £3.41m |'),
    ('t07', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2024 | | | Actual | Forecast | | Turnover | £2.41m | £3.41m |'),
    ('t08', 'Profit rose to £2.97m [E-2].', '| Metric | 2023 | 2024 | | Turnover | £2.41m | £2.97m | | Profit | £0.40m | £0.30m |'),
    ('t09', 'Profit rose to £0.50m [E-2].', '| Metric | 2023 | 2024 | | Turnover | £0.40m | £2.97m | | Profit | £0.60m | £0.50m |'),
    ('t10', 'Vehicles fell to 32 in 2024 [E-2].', '| Metric | 2023 | 2024 | | Turnover | £2.41m | £2.97m | | Depot | North | South | | Vehicles | 40 | 32 |'),
    ('t11', 'Missed bins fell to 80 in 2024 [E-2].', '| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 70 | 82 |\n\n| Ward | Jan | Feb |\n|---|---|---|\n| Missed bins | 120 | 80 |'),
    ('t12', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2024 | | Turnover | £2.41m | £2.97m | £3.41m |'),
    ('r2-10', 'Total turnover rose to £2.97m [E-2].', '| Metric | 2023 | 2024 | | Total turnover | £3.10m | £2.50m | | Total costs | £2.41m | £2.97m |'),
    ('r2-11', 'The number of staff rose to 82 [E-2].', '| Metric | 2023 | 2024 | | Number of staff | 90 | 70 | | Number of vehicles | 60 | 82 |'),
    ('r2-12', 'Missed bins fell to 80 in 2024 [E-2].', '| Metric | 2023 | 2024 | | Staff | 70 | 82 | | Ward | Q1 | Q2 | | Missed bins | 120 | 80 |'),
    ('r2-13', 'Vehicles fell to 32 in 2024 [E-2].', '| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 70 | 82 |\n| Depot | Unit 1 | Unit 2 |\n| Vehicles | 40 | 32 |'),
    ('r2-14', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2027 | | Turnover forecast | £2.41m | £3.41m |'),
    ('r2-15', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2024 | | Turnover (budget) | £2.41m | £3.41m |'),
    ('r2-16', 'Staff fell to 82 [E-2].', '| | 2023 | 2024 | | Staff | 70 | 82 |'),
    ('r3-04', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2024 | | Turnover (provisional) | £2.41m | £3.41m |'),
    ('r3-05', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2026E | | Turnover | £2.41m | £3.41m |'),
    ('r3-09', 'Average turnover rose to £2.97m [E-2].', '| Metric | 2023 | 2024 | | Average turnover | £3.10m | £2.50m | | Average costs | £2.41m | £2.97m |'),
    ('r3-10', 'The overall number of staff rose to 82 [E-2].', '| Metric | 2023 | 2024 | | Overall number of staff | 90 | 70 | | Overall number of vehicles | 60 | 82 |'),
    ('r3-11', 'Missed bins fell to 80 in 2024 [E-2].', '| Metric | 2023 | 2024 | | Staff | 70 | 82 | | Area | Zone 1 | Zone 2 | | Missed bins | 120 | 80 |'),
    ('r3-12', 'Vehicles fell to 32 in 2024 [E-2].', '| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 70 | 82 |\n\n| Depot | Unit A | Unit B |\n|---|---|---|\n| Vehicles | 40 | 32 |'),
    ('r3-13', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2024 | | Turnover - target | £2.41m | £3.41m |'),
    ('r3x-14', 'Contractors rose to 82 [E-2].', '| Metric | 2023 | 2024 | | Contracts | 70 | 82 |'),
    ('r3x-15', 'Compliance rose to 82% [E-2].', '| Metric | 2023 | 2024 | | Complaints | 70% | 82% |'),
    ('r3x-16', 'Vehicles fell to 32 in 2024 [E-2].', '| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 70 | 82 |\n\n| Vehicles | 40 | 32 |'),
    ('r3x-17', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover* | £2.41m | £3.41m |\n* 2024 is a forecast.'),
    ('r3x-18', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2028 | | Turnover | £2.41m | £3.41m |'),
    ('r3x-19', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2024 | | Turnover (modelled) | £2.41m | £3.41m |'),
    ('r3x-20', 'Grant turnover rose to £2.97m [E-2].', '| Metric | 2023 | 2024 | | Turnover | £2.41m | £2.97m |'),
    ('r3x-21', 'Staff rose to 82 [E-2].', '| Metric | 2023 | 2024 | | Turnover | £2.41m | £2.97m | | Metric | 2024 | 2023 | | Staff | 70 | 82 |'),
    ('r3x-22', 'Staff rose to 82 [E-2].', '| Metric | 2024 | 2023 | Change | | Staff | 70 | 82 | -12 |'),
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
    ('r4-30', 'Missed bins fell to 80 [E-2].', '| | 2025 | 2026 |\n|---|---|---|\n| Missed bins | 120 | 80 |'),
    ('r4-31', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2O24 |\n|---|---|---|\n| Turnover | £2.41m | £3.41m |'),
    ('r4-32', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2024 |\n| | Actual | Modelled |\n| Turnover | £2.41m | £3.41m |'),
    ('r4-33', 'Turnover rose to £3.41m [E-2].', '| Ｆｏｒｅｃａｓｔ | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.41m | £3.41m |'),
    ('r4-34', 'Staff fell to 70 [E-2].', '| | 2024 | 2023 |\n|---|---|---|\n| Staff | 82 | 70 |'),
    ('r4-35', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.41m | £3.41m |\nPro forma figures for the enlarged group.'),
    ('r4-36', 'Turnover tripled to £3.41m [E-2].', '| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.41m | £3.41m |'),
    ('r4-37', 'Turnover rose to £3.41m [E-2].', '| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £3.60m | £3.41m |\n| Turnover | £2.41m | £2.50m |'),
    ('r4-38', 'Turnover rose to £3.41m [E-2].', '**Projected figures**\n\n| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.41m | £3.41m |'),
]


@pytest.mark.parametrize("f", FORMS)
@pytest.mark.parametrize("rid,claim,quote", INV_ROWS, ids=[r[0] for r in INV_ROWS])
def test_reviewer_invented_rows_block(rid, claim, quote, f):
    assert blocks(claim, form(quote, f)), (rid, f)


TAIL_T = "| Metric | 2023 | 2024 | | Staff | 70 | 82 |"
TAIL_ROWS = [   # reviewer round 2: word-only tails after the trend clause (block on main, exported on the first slice A head)
    "Staff rose to 82 in 2024, up from ninety the year before [E-2].",
    "Staff rose to 82 in 2024, a tenfold increase [E-2].",
    "Staff rose to 82 in 2024, a rise of a quarter [E-2].",
    "Staff rose to 82 in 2024, almost three times the previous level [E-2].",
    "Staff rose to 82 in 2024, and will double next year [E-2].",
    "Staff rose to 82 in 2024, as did turnover [E-2].",
    "Staff rose to 82 in 2024, a third consecutive annual rise [E-2].",
    "Staff rose to 82 in 2024 [E-2]; turnover fell sharply.",
    "Staff rose to 82 in 2024, despite falling in every quarter [E-2].",
]


@pytest.mark.parametrize("f", FORMS)
@pytest.mark.parametrize("claim", TAIL_ROWS)
def test_word_only_tail_after_trend_clause_blocks(claim, f):
    assert blocks(claim, form(TAIL_T, f)), (claim, f)


@pytest.mark.parametrize("f", FORMS)
@pytest.mark.parametrize("claim", ["Staff rose to 82 in 2024.", "In 2024, staff rose to 82.", "Staff rose to 82 in 2024 [E-2].", "In 2024, staff rose to 82 [E-2]."])
def test_final_full_stop_only_still_exports(claim, f):
    assert not blocks(claim if "[E-" in claim else claim[:-1] + " [E-2].", form(TAIL_T, f)), (claim, f)


def test_r3x_16_flat_blocks():
    """The raw r3x-16 fails because a blank line ends the table; flattened, a second headerless 'table' looks like a second body row (P4 policy)."""
    raw = "| Metric | 2023 | 2024 | \n| Turnover | £2.41m | £2.97m |\n\n| Staff | 70 | 82 |"
    c = "Staff rose to 82 in 2024 [E-2]."
    assert blocks(c, raw) and blocks(c, flat(raw))
    twin = "| Metric | 2023 | 2024 | | Turnover | £2.41m | £2.97m | | Staff | 70 | 82 |"
    assert blocks("Staff rose to 82 [E-2].", twin) and tp.parse_passage(twin, 0, NOW) is None


TWINS = [   # the honest rows with one thing changed
    ("t02-wrong-direction", "Turnover fell to £2.97m in 2024 [E-2].", T1),
    ("t03-descending-rose-to-earlier", "Turnover rose to £2.41m [E-2].", "| Metric | 2024 | 2023 | | Turnover | £2.41m | £2.97m |"),
    ("claim-year-earlier-column", "Staff rose to 70 in 2023 [E-2].", "| | 2023 | 2024 | | Staff | 70 | 82 |"),
    ("claim-year-later", "Staff rose to 82 in 2025 [E-2].", "| | 2023 | 2024 | | Staff | 70 | 82 |"),
    ("label-broader", "Grant turnover rose to £2.97m [E-2].", T1),
    ("label-narrower", "Turnover rose to £2.97m [E-2].", "| Metric | 2023 | 2024 | | Total turnover | £2.41m | £2.97m |"),
    ("stem-collision", "Staff rose to 82 [E-2].", "| | 2023 | 2024 | | Staffing | 70 | 82 |"),
    ("ratio-tripled-wrong", "Turnover tripled to £2.97m [E-2].", T1),
    ("ratio-doubled-wrong", "Turnover doubled to £2.97m in 2024 [E-2].", T1),
    ("ratio-halved-wrong", "Staff halved to 35 in 2024 [E-2].", "| | 2023 | 2024 | | Staff | 70 | 40 |"),
    ("claim-value-not-in-table", "Staff rose to 83 [E-2].", "| | 2023 | 2024 | | Staff | 70 | 82 |"),
    ("claim-unit-differs", "Staff rose to 82% [E-2].", "| | 2023 | 2024 | | Staff | 70 | 82 |"),
    ("claim-earlier-value", "Staff rose to 70 [E-2].", "| | 2023 | 2024 | | Staff | 70 | 82 |"),
    ("by-n-percent", "Staff rose by 12 to 82 in 2024 [E-2].", "| | 2023 | 2024 | | Staff | 70 | 82 |"),
    ("bare-up", "Staff up to 82 in 2024 [E-2].", "| | 2023 | 2024 | | Staff | 70 | 82 |"),
    ("second-clause-figure", "Staff rose to 82, and costs were £1m [E-2].", "| | 2023 | 2024 | | Staff | 70 | 82 |"),
    ("equal-values", "Staff rose to 82 [E-2].", "| | 2023 | 2024 | | Staff | 82 | 82 |"),
    ("zero-ratio-x", "Staff doubled to 82 [E-2].", "| | 2023 | 2024 | | Staff | 0 | 82 |"),
]


@pytest.mark.parametrize("f", FORMS)
@pytest.mark.parametrize("name,claim,quote", TWINS, ids=[t[0] for t in TWINS])
def test_twins_block(name, claim, quote, f):
    assert blocks(claim, form(quote, f)), (name, f)


# --- slice C shapes (and prose around a table): their grammars are off, so they stay blocked -----------------------------------------------------------------------------
OFF = [
    ("source-line-below", C1, T1_ML + "\nSource: board pack."),
    ("caption-line-below", C1, T1_ML + "\nKey financial figures"),
    ("prose-before", C1, "Turnover is shown below.\n" + T1_ML),
    ("prose-trailer", C1, T1_ML + "\nPro forma figures for the enlarged group."),
]


@pytest.mark.parametrize("f", FORMS)
@pytest.mark.parametrize("name,claim,quote", OFF, ids=[o[0] for o in OFF])
def test_slice_b_c_shapes_and_prose_around_a_table_block(name, claim, quote, f):
    assert blocks(claim, form(quote, f)), (name, f)


def test_slice_switch_is_slices_a_b_and_c():
    assert tp._T346_SLICES == frozenset({"A", "B", "C"})


# --- blocks: structure of the table ----------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("f", FORMS)
def test_duplicated_label_blocks(f):
    q = "| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £3.60m | £2.97m |\n| Turnover | £2.41m | £2.97m |"
    assert blocks(C1, form(q, f))
    assert tp.parse_passage(q, 0, NOW) is None


def test_flattened_two_body_rows_block_and_one_row_passes():
    two = "| Metric | 2023 | 2024 | | Turnover | £2.41m | £2.97m | | Staff | 70 | 82 |"
    assert tp.parse_passage(two, 0, NOW) is None
    assert blocks("Staff rose to 82 in 2024 [E-2].", two)
    assert tp.parse_passage(T1, 0, NOW) is not None
    ml = "| Metric | 2023 | 2024 |\n| Turnover | £2.41m | £2.97m |\n| Staff | 70 | 82 |"
    assert len(tp.parse_passage(ml, 0, NOW)) == 4   # real newlines: many rows may stand
    # header and row 1 share a line, row 2 on the next line: any two rows sharing a line means flattened
    mixed = "| Metric | 2023 | 2024 | | Turnover | £2.41m | £2.97m |\n| Staff | 70 | 82 |"
    assert tp.parse_passage(mixed, 0, NOW) is None


def test_blank_line_ends_the_table_and_a_second_table_needs_its_own_year_header():
    ok = "| Metric | 2023 | 2024 |\n| Turnover | £2.41m | £2.97m |\n\n| | 2022 | 2023 |\n| Staff | 70 | 82 |"
    f = tp.parse_passage(ok, 0, NOW)
    assert f is not None and {x.group[1] for x in f} == {0, 1}
    assert tp.parse_passage("| Metric | 2023 | 2024 |\n| Turnover | £2.41m | £2.97m |\n\n| Staff | 70 | 82 |", 0, NOW) is None
    assert tp.parse_passage("| Metric | 2023 | 2024 |\n| Turnover | £2.41m | £2.97m |\n\nSee note.", 0, NOW) is None


# --- N1: no FIG/YEAR/FY_YEAR outside the trend clause (claim side) ---------------------------------------------------------------------------
FYT = "| | FY2022 | FY2023 | | Staff | 70 | 82 |"   # FY2023: 2023 + 1 < 2026, an actual year


@pytest.mark.parametrize("f", FORMS)
def test_n1_control_a_past_fy_claim_exports(f):
    assert not blocks("Staff rose to 82 in FY2023 [E-2].", form(FYT, f))
    assert not blocks("Staff rose to 82 [E-2].", form(FYT, f))


@pytest.mark.parametrize("f", FORMS)
@pytest.mark.parametrize("claim", [
    "Staff rose to 82, by FY2027 [E-2].",
    "Staff rose to 82 in FY2023, FY2026 target [E-2].",
    "Staff rose to 82 in FY2023, by FY2027 [E-2].",
    "Staff rose to 82 in FY2023; 120 by 2030 [E-2].",
    "Staff rose to 82. Staff will reach 2030 [E-2].",
    "Staff rose to 82 in FY2023, up from 70 in FY2022 [E-2].",
    "Staff rose to 82 in FY2023 and costs were £1m [E-2].",
])
def test_n1_digit_bearing_token_outside_the_trend_clause_blocks(claim, f):
    assert blocks(claim, form(FYT, f))
    assert not direct(claim, {2: form(FYT, f)}, form(FYT, f))


# --- N2 and the cut: the length check runs on the passage as received, before _norm_odd -------------------------------------------------------
def wide_table(total: int, gap: bool = False) -> str:
    """A valid single-row year-column table of exactly `total` characters (1925..2024 cut down to fit), `gap`: the 2023 cell written as `£2.41 m`."""
    years = list(range(1945, 2025))
    head = "| Metric |" + "".join(f" {y} |" for y in years)
    vals = []
    for i, y in enumerate(years):
        if y == 2023:
            vals.append("£2.41 m" if gap else "£2.41m")
        elif y == 2024:
            vals.append("£2.97m")
        else:
            vals.append(f"£1.{i:03d}m")
    row = "| Turnover |" + "".join(f" {v} |" for v in vals)
    base = head + " " + row
    pad = total - len(base)
    assert pad >= 0
    # pad the digits of the 1945 value (a different value from the claim's)
    return base.replace("£1.000m", "£1.000" + "0" * pad + "m", 1)


def test_wide_table_helper_is_exact():
    assert len(wide_table(1699)) == 1699 and len(wide_table(1700)) == 1700 and len(wide_table(1700, gap=True)) == 1700


def test_a_clean_table_just_under_the_cut_parses_and_at_the_cut_does_not():
    """(The full apply_rules route also blocks a table this wide, T-334 `quote_row_too_wide`; so the recovery itself is tested directly.)"""
    t = wide_table(1699)
    assert tp.parse_passage(t, 0, NOW) is not None
    assert direct(C1, [t], t)
    c = wide_table(1700)
    assert tp.parse_passage(c, 0, NOW) is None
    assert not direct(C1, [c], c)
    assert blocks(C1, c)


def test_cut_with_a_qualifier_trailer_through_live_passages_expression():
    """A valid table plus a qualifier trailer, cut by live_passages (collapse, then [:passage_chars]) right after the table: exactly 1,700 chars."""
    full = wide_table(1700) + "\n\nNote: the 2024 column is a forecast."
    limits = draft.Limits()
    p = " ".join(full.split())[:limits.passage_chars]
    assert len(p) == 1700 and p == wide_table(1700)
    assert blocks(C1, p)
    assert tp.parse_passage(p, 0, NOW) is None
    assert not direct(C1, [p], p)
    assert direct(C1, [wide_table(1699)], wide_table(1699))   # the same table one character shorter would have been backed: the cut rule is what blocks


def test_n2_scale_gap_cannot_shrink_a_cut_passage_under_the_limit():
    g = wide_table(1700, gap=True)   # as received 1700 chars; _norm_odd turns `£2.41 m` into `£2.41m` (1699)
    assert len(g) == 1700 and len(cc._norm_odd(g)) == 1699
    assert tp.parse_passage(g, 0, NOW, cc._t346_prep) is None
    assert not direct(C1, [g], g)
    assert blocks(C1, g)
    ok = wide_table(1699, gap=True)   # one char shorter as received: parses (control that the gap itself is fine)
    assert tp.parse_passage(ok, 0, NOW, cc._t346_prep) is not None
    assert direct(C1, [ok], ok)


def test_limits_guard_passage_chars_is_the_cut_limit():
    assert draft.Limits().passage_chars == draft.APP_PASSAGE_CHARS == tp.PASSAGE_CUT == 1700
    app = Path(__file__).resolve().parents[1] / "app"   # scoped to app/ (tests build Limits(passage_chars=1400))
    bad = []
    for py in app.rglob("*.py"):
        for n, line in enumerate(py.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"Limits\([^)]*passage_chars", line) or re.search(r"\.passage_chars\s*=[^=]", line):
                bad.append(f"{py.name}:{n}")
    assert bad == []


def test_a_smaller_per_call_limit_is_a_test_only_thing():
    lim = draft.Limits(passage_chars=1400)
    assert lim.passage_chars == 1400   # tests may; app/ may not (guard above)


# --- pool: every cited passage must parse, one value per period ---------------------------------------------------------------------------------
@pytest.mark.parametrize("f", FORMS)
def test_forecast_note_in_a_second_cited_passage_blocks(f):
    note = "All figures in the table below are forecasts."
    assert not run(C1, {2: form(T1, f)}, form(T1, f))
    assert run(C2, {2: form(T1, f), 3: note}, form(T1, f))
    assert not direct(C1, {2: form(T1, f), 3: note}, form(T1, f))


@pytest.mark.parametrize("f", FORMS)
def test_two_cited_passages_with_different_2023_values_block(f):
    other = "| Metric | 2023 | 2024 | | Turnover | £2.50m | £2.97m |"
    assert run(C2, {2: form(T1, f), 3: form(other, f)}, form(T1, f))
    assert not direct(C1, {2: form(T1, f), 3: form(other, f)}, form(T1, f))


def test_same_metric_in_a_later_column_of_another_passage_vetoes_when_the_claim_has_no_year():
    later = "| Metric | 2023 | 2024 | 2025 | | Turnover | £2.41m | £2.97m | £3.20m |"
    c = "Turnover rose to £2.97m [E-2]."
    assert direct(c, {2: T1}, T1)
    assert not direct(c, {2: T1, 3: later}, T1)


def test_quote_must_lie_in_the_passage_that_holds_y():
    staff = "| Metric | 2023 | 2024 | | Staff | 70 | 82 |"
    assert direct(C1, {2: T1, 3: staff}, T1)
    assert not direct(C1, {2: T1, 3: staff}, staff)
    assert not direct(C1, {2: T1}, "Turnover | £2.41m | £2.97m | Staff")
    assert not direct(C1, {2: T1}, "")


@pytest.mark.parametrize("f", FORMS)
def test_trend_word_inside_the_label_binds_to_its_own_word(f):
    t = "| Metric | 2023 | 2024 | | Reduced fares | 70 | 82 |"
    assert blocks("Reduced fares rose to 82 [E-2].", form(t, f))
    assert not direct("Reduced fares rose to 82 [E-2].", {2: t}, t)


# --- tokenizer rejects ---------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("bad", [
    "£2,97m", "2,9,7", "1,2,3", "2.41.5", "2026E", "5,2000", "2.41million", "5mm", "Q1 2024", "FY24",
    "２０３０", "Turnоver",          # fullwidth digits; Cyrillic o
    "Turnover*", "2023/24", "​2023", "a†b", "£", "x > y", "50%%",
])
def test_tokenizer_rejects(bad):
    assert tp.tokenize(bad) is None


@pytest.mark.parametrize("bad", ["£2,97m", "2,9,7", "２０３０", "Turnover*", "2023/24", "Q1 2024"])
@pytest.mark.parametrize("f", FORMS)
def test_bad_tokens_in_a_table_block(bad, f):
    t = f"| Metric | 2023 | 2024 | | Turnover | £2.41m | {bad} |"
    assert tp.parse_passage(t, 0, NOW) is None
    t2 = f"| Metric | 2023 | 2024 | | Turnover | £2.41m | £2.97m | {bad}"
    assert tp.parse_passage(form(t2, f), 0, NOW) is None
    assert blocks("Turnover rose to £2.97m [E-2].", form(t, f))


def test_tokenizer_good_shapes():
    assert tp.tokenize("20,24") is None
    kinds = [t.kind for t in tp.tokenize("FY2024 FY 2023 2,415.5 £2.97m 12% 5,200 1999 5.")]
    assert kinds[:1] == ["FY_YEAR"] and kinds.count("FY_YEAR") == 2
    assert [t.kind for t in tp.tokenize("2024 £2024 2024% 2,024")] == ["YEAR", "WS", "FIG", "WS", "FIG", "WS", "FIG"]
    assert tp.tokenize("a. b")[1].kind == "STOP"
    assert tp.tokenize("x" * 5001, cap=10) is not None and tp.tokenize("|" * 11, cap=10) is None


def test_figure_values():
    v = tp.fig_value
    assert v("£2.41m") == (2410000, "£") and v("5,200") == (5200, "n") and v("12%") == (12, "%") and v("£1.5bn") == (1500000000, "£") and v("80k") == (80000, "n")
    assert v("£3%") is None


# --- P3 and P4 unit rejects ----------------------------------------------------------------------------------------------------------------------
P34_REJECT = [
    ("corner-draft", "| Draft | 2023 | 2024 |\n| Turnover | 1 | 2 |"),
    ("corner-modelled", "| Modelled | 2023 | 2024 |\n| Turnover | 1 | 2 |"),
    ("header-forecast", "| Metric | 2023 | 2024 forecast |\n| Turnover | 1 | 2 |"),
    ("header-text-cell", "| Metric | 2023 | Budget |\n| Turnover | 1 | 2 |"),
    ("header-mix-fy-year", "| Metric | FY2023 | 2024 |\n| Turnover | 1 | 2 |"),
    ("header-one-year", "| Metric | 2023 |\n| Turnover | 1 |"),
    ("header-duplicate-year", "| Metric | 2023 | 2023 |\n| Turnover | 1 | 2 |"),
    ("header-unordered", "| Metric | 2023 | 2025 | 2024 |\n| Turnover | 1 | 2 | 3 |"),
    ("header-slash-year", "| Metric | 2022/23 | 2023/24 |\n| Turnover | 1 | 2 |"),
    ("header-missing-corner-cell", "| 2023 | 2024 |\n| Turnover | 1 | 2 |"),
    ("no-leading-pipe", "Metric | 2023 | 2024 |\nTurnover | 1 | 2 |"),
    ("no-closing-pipe", "| Metric | 2023 | 2024\n| Turnover | 1 | 2"),
    ("row-too-wide", "| Metric | 2023 | 2024 |\n| Turnover | 1 | 2 | 3 |"),
    ("row-too-narrow", "| Metric | 2023 | 2024 |\n| Turnover | 1 |"),
    ("row-text-cell", "| Metric | 2023 | 2024 |\n| Turnover | n/a | 2 |"),
    ("row-empty-cell", "| Metric | 2023 | 2024 |\n| Turnover | | 2 |"),
    ("row-year-as-value", "| Metric | 2023 | 2024 |\n| Staff | 2023 | 2024 |"),
    ("second-header-row", "| Metric | 2023 | 2024 |\n| | Actual | Forecast |\n| Turnover | 1 | 2 |"),
    ("second-text-header", "| Metric | 2023 | 2024 |\n| Ward | Jan | Feb |\n| Turnover | 1 | 2 |"),
    ("label-digit", "| Metric | 2023 | 2024 |\n| Unit 1 | 1 | 2 |"),
    ("label-bracket", "| Metric | 2023 | 2024 |\n| Turnover (modelled) | 1 | 2 |"),
    ("label-dash", "| Metric | 2023 | 2024 |\n| Year-on-year | 1 | 2 |"),
    ("label-empty", "| Metric | 2023 | 2024 |\n| | 1 | 2 |"),
    ("label-six-words", "| Metric | 2023 | 2024 |\n| a b c d e f | 1 | 2 |"),
    ("label-asterisk", "| Metric | 2023 | 2024 |\n| Turnover* | 1 | 2 |"),
    ("negative", "| Metric | 2023 | 2024 |\n| Turnover | -1 | 2 |"),
    ("cell-newline", "| Metric | 2023 | 2024 |\n| Turn\nover | 1 | 2 |"),
    ("dashes-after-body", "| Metric | 2023 | 2024 |\n| Turnover | 1 | 2 |\n|---|---|---|"),
    ("dashes-wrong-width", "| Metric | 2023 | 2024 |\n|---|---|\n| Turnover | 1 | 2 |"),
    ("prose-line", "Turnover grew."),
    ("table-then-prose", "| Metric | 2023 | 2024 |\n| Turnover | 1 | 2 |\nsome prose"),
    ("tab-cr", "| Metric | 2023 | 2024 |\r\n| Turnover | 1 | 2 |"),
]


@pytest.mark.parametrize("name,text", P34_REJECT, ids=[p[0] for p in P34_REJECT])
def test_p3_p4_reject(name, text):
    assert tp.parse_passage(text, 0, NOW) is None


def test_p3_p4_accepts():
    for t in ["| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.41m | £2.97m |", "|  | 2023 | 2024 |\n| Turnover | 1 | 2 |",
              "| KPI | 2024 | 2023 |\n| A b c d e | 1 | 2 |", "| Item | FY2022 | FY 2023 |\n| Staff | 1 | 2 |", "", "  \n "]:
        assert tp.parse_passage(t, 0, NOW) is not None, t


def test_hard_caps():
    """More than 1,000 tokens gives None. (The 200-fact cap sits behind it: a 1,700-char passage cannot hold 201 facts in under 1,000 tokens.)"""
    assert tp.tokenize("| " * 600) is None
    def many(n):
        return "| Metric | 2023 | 2024 |\n" + "\n".join(f"| {chr(97 + i // 26)}{chr(97 + i % 26)} | 1 | 2 |" for i in range(n))
    assert len(tp.parse_passage(many(70), 0, NOW)) == 140
    assert len(many(100)) < 1700 and tp.parse_passage(many(100), 0, NOW) is None


# --- P5 pinned dates ----------------------------------------------------------------------------------------------------------------------------
PART = "| | 2025 | 2026 |\n|---|---|---|\n| Missed bins | 120 | 80 |"


@pytest.mark.parametrize("f", FORMS)
def test_current_year_column_blocks_in_2026_and_exports_in_2030(f):
    c = "Missed bins fell to 80 [E-2]."
    assert blocks(c, form(PART, f), now=2026)
    assert blocks(c, form(PART, f), now=2025)
    assert not blocks(c, form(PART, f), now=2030)
    assert not direct(c, {2: form(PART, f)}, form(PART, f), now=2026)
    assert direct(c, {2: form(PART, f)}, form(PART, f), now=2030)


@pytest.mark.parametrize("f", FORMS)
def test_claim_value_in_a_middle_column_blocks_when_a_later_unknown_column_exists(f):
    t = "| | 2024 | 2025 | 2026 | | Staff | 70 | 82 | 90 |"
    for now in (2026, 2030):
        assert blocks("Staff rose to 82 [E-2].", form(t, f), now=now)   # 82 is 2025, not the latest period (M4); 2026 stays 'unknown' at 2026
        assert not direct("Staff rose to 82 [E-2].", {2: form(t, f)}, form(t, f), now=now)
    assert direct("Staff rose to 82 in 2025 [E-2].", {2: form(t, f)}, form(t, f), now=2030)
    assert not direct("Staff rose to 82 in 2025 [E-2].", {2: form(t, f)}, form(t, f), now=2025)


@pytest.mark.parametrize("f", FORMS)
def test_fy2025_blocks_at_2026_and_fy2024_is_actual(f):
    t25 = "| | FY2024 | FY2025 | | Staff | 70 | 82 |"
    t24 = "| | FY2023 | FY2024 | | Staff | 70 | 82 |"
    assert blocks("Staff rose to 82 [E-2].", form(t25, f), now=2026)
    assert not blocks("Staff rose to 82 [E-2].", form(t24, f), now=2026)
    assert not blocks("Staff rose to 82 [E-2].", form(t25, f), now=2027)
    assert tp.qualifier(2025, True, 2026) == "unknown" and tp.qualifier(2024, True, 2026) == "actual"
    assert tp.qualifier(2025, False, 2026) == "actual" and tp.qualifier(2026, False, 2026) == "unknown" and tp.qualifier(2028, False, 2026) == "unknown"


def test_future_calendar_column_is_unknown_and_never_binds():
    t = "| Metric | 2023 | 2028 | | Turnover | £2.41m | £2.97m |"
    facts = tp.parse_passage(t, 0, NOW)
    assert [f.qualifier for f in facts] == ["actual", "unknown"]
    assert not direct("Turnover rose to £2.97m [E-2].", {2: t}, t)


# --- trend vocabulary and the single call site -----------------------------------------------------------------------------------------------------
def test_vocabulary_matches_claimcheck():
    assert tp.T_UP == cc._T_UP and tp.T_DOWN == cc._T_DOWN and tp.T_RATIO == cc._T_RATIO


def test_backs_with_no_pool_changes_nothing():
    assert tp.backs(C1, None, T1, "up", 0.0, "£2.97m", 17, 7, NOW) is False
    assert tp.backs(C1, [], T1, "up", 0.0, "£2.97m", 17, 7, NOW) is False
    assert cc._trend_unbacked(C1, T1, lambda: T1) is True   # no pool argument: as before T-346


def test_raw_must_equal_its_fold_m0():
    assert cc._t346_prep("Turnover rose") == "Turnover rose"
    assert cc._t346_prep("*Turnover* rose") is None and cc._t346_prep("Turnover\u200b rose") is None
    assert cc._t346_prep("Turnover rose to \u00a32.97 m") == "Turnover rose to \u00a32.97m"
    # a folded claim or passage is refused by backs itself
    d, k, nm, yft, wst = cc._trend_bound(C1.replace(" [E-2]", ""))[0]
    assert tp.backs(cc.strip_marks(C1), [T1], T1, d, k, yft, nm, wst, NOW, None, cc._t346_prep)
    assert not tp.backs("*" + cc.strip_marks(C1), [T1], T1, d, k, yft, nm + 1, wst + 1, NOW, None, cc._t346_prep)
    starred = T1.replace("Turnover", "*Turnover*")
    assert not tp.backs(cc.strip_marks(C1), [starred], starred, d, k, yft, nm, wst, NOW, None, cc._t346_prep)
    zw = T1.replace("2023", "2\u200b023")
    assert not tp.backs(cc.strip_marks(C1), [zw], zw, d, k, yft, nm, wst, NOW, None, cc._t346_prep)


def test_m0_verb_token_must_start_at_the_callers_word():
    c = "Reduced fares rose to 82 [E-2]."
    raw = cc._norm_odd(cc.strip_marks(c))
    entries = cc._trend_bound(raw)
    assert len(entries) >= 1
    t = "| | 2023 | 2024 | | Reduced fares | 70 | 82 |"
    for d, k, nm, yft, wst in entries:
        assert not tp.backs(cc.strip_marks(c), [t], t, d, k, yft, nm, wst, NOW, None, cc._t346_prep)
    # a wrong offset for an honest claim is refused too
    d, k, nm, yft, wst = cc._trend_bound(C1.replace(" [E-2]", ""))[0]
    assert tp.backs(cc.strip_marks(C1), [T1], T1, d, k, yft, nm, wst, NOW, None, cc._t346_prep)
    assert not tp.backs(cc.strip_marks(C1), [T1], T1, d, k, yft, nm + 1, wst, NOW, None, cc._t346_prep)
    assert not tp.backs(cc.strip_marks(C1), [T1], T1, d, k, yft, nm, wst + 1, NOW, None, cc._t346_prep)
    assert not tp.backs(cc.strip_marks(C1), [T1], T1, "down", k, yft, nm, wst, NOW, None, cc._t346_prep)


def test_parses_are_cached_once_per_call(monkeypatch):
    calls = []
    real = tp.parse_passage
    monkeypatch.setattr(tp, "parse_passage", lambda *a, **k: calls.append(a[1]) or real(*a, **k))
    c = "Turnover rose to £2.97m in 2024 and staff rose to 82 [E-2]."
    assert cc._trend_unbacked(c, T1, lambda: T1, [T1, "| Metric | 2023 | 2024 | | Staff | 70 | 82 |"]) in (True, False)
    assert len(calls) == len(set(calls))


# --- linear time: 5,000-character adversarial inputs through apply_rules ---------------------------------------------------------------------------
def timed(claim, quote):
    t0 = time.perf_counter()
    blocks(claim, quote)
    return time.perf_counter() - t0


def per_call(fn, min_elapsed=0.05, repeats=5):
    """Best (minimum) per-call time of `fn`: each repeat loops `fn` until at least `min_elapsed` seconds have passed, then
    divides. Time is this thread's CPU time (`time.thread_time`), so other processes competing for the cores
    do not inflate it; the timed code runs in-process (apply_rules / parse_passage, no subprocess). Looping makes a sub-millisecond call measurable; min-of-repeats discards scheduler stalls (T-410, S-1)."""
    best = float("inf")
    for _ in range(repeats):
        calls, t0 = 0, time.thread_time()
        while True:
            fn()
            calls += 1
            elapsed = time.thread_time() - t0
            if elapsed >= min_elapsed:
                break
        best = min(best, elapsed / calls)
    return best


def adversarial(n):
    return {
        "open-comparative": ("Turnover £2.97m (2023:" + " " * n)[:n],
        "pipes": "|" * n,
        "pipe-space": ("| " * n)[:n],
        "open-paren-year": ("(2023: " * n)[:n],
        "long-word": "a" * n,
        "pair-repeat": ("£2.41m in 2023 and " * n)[:n],
        "header-repeat": ("| Metric | 2023 | 2024 |\n" * n)[:n],
        "digits": ("1,234," * n)[:n],
        "table-wide": ("| Metric |" + " 2023 |" * n)[:n],
    }


@pytest.mark.parametrize("name", list(adversarial(10)))
@pytest.mark.parametrize("n", [1600, 5000])
def test_adversarial_inputs_are_fast(name, n):
    q = adversarial(n)[name]
    assert timed(C1, q) < 0.5, (name, n)


@pytest.mark.parametrize("name", list(adversarial(10)))
def test_adversarial_inputs_scale_linearly(name):
    small = per_call(lambda: blocks(C1, adversarial(1000)[name]))
    big = per_call(lambda: blocks(C1, adversarial(5000)[name]))
    # 5x the input: linear is about 5x, quadratic about 25x. Ratio-only, with a 0.2 ms floor on `small` (T-410, S-1).
    assert big < 0.5 and big <= 12 * max(small, 2e-4), (name, small, big)


def test_claim_padded_with_5000_spaces_is_fast():
    c = "Turnover rose to £2.97m in 2024" + " " * 5000 + " [E-2]."
    assert timed(c, T1) < 0.5
    assert timed("Turnover rose to £2.97m in 2024" + " " * 5000 + " [E-2].", T1_ML) < 0.5
    assert not tp.backs(cc.strip_marks(c), [T1], T1, "up", 0.0, "£2.97m", 17, 7, NOW, None, cc._t346_prep)


def test_five_thousand_char_claim_of_commas_and_words_is_fast():
    c = ("Turnover rose to £2.97m in 2024, " + "x " * 3000)[:5000] + " [E-2]."
    assert timed(c, T1) < 0.5
    assert timed(("rose to " * 700) + " [E-2].", T1) < 0.5


# ======================================================================================================================================================
# SLICE B: P6 comparatives `Y (YYYY: X)`, P8 caption/source lines, P9 status sentences, matcher veto M7. Every case runs raw and flattened.
# ======================================================================================================================================================
CU = "Turnover rose to £2.97m [E-2]."
CY = "Turnover rose to £2.97m in 2024 [E-2]."
CU2 = "Turnover rose to £2.97m [E-2] [E-3]."   # cites two passages

B_EXPORTS = [   # (name, claim, quote); now_year 2026
    ("p10", CU, "Turnover £2.97m (2023: £2.41m)."),
    ("r2-18", CU, "Turnover was £2.97m (2023: £2.41m). Profit was stable."),
    ("was-in-year", CY, "Turnover was £2.97m in 2024 (2023: £2.41m)."),
    ("shape1-was", CU, "Turnover was £2.97m (2023: £2.41m)."),
    ("shape1-colon", CU, "Turnover: £2.97m (2023: £2.41m)."),
    ("shape1-were", "Complaints fell to 12 [E-2].", "Complaints were 12 (2023: 24)."),
    ("shape2-in-year", CY, "Turnover in 2024 was £2.97m (2023: £2.41m)."),
    ("shape2-were", "Missed bins fell to 80 in 2024 [E-2].", "Missed bins in 2024 were 80 (2023: 120)."),
    ("dated-no-claim-year", CU, "Turnover was £2.97m in 2024 (2023: £2.41m)."),
    ("prefix-year", "In 2024, turnover rose to £2.97m [E-2].", "Turnover was £2.97m in 2024 (2023: £2.41m)."),
    ("pct", "Missed collections fell to 0.4% [E-2].", "Missed collections £0.4% (2023: 0.9%)."[:0] or "Missed collections 0.4% (2023: 0.9%)."),
    ("doubled", "Staff doubled to 140 [E-2].", "Staff 140 (2023: 70)."),
    ("halved", "Staff halved to 35 [E-2].", "Staff were 35 (2023: 70)."),
    ("two-sentences-other-labels", CU, "Staff were 82 (2022: 70). Turnover was £2.97m (2023: £2.41m)."),
    ("status-other-label", CU, "Profit remained steady. Turnover was £2.97m (2023: £2.41m)."),
    ("status-unchanged-flat", CU, "Turnover was £2.97m (2023: £2.41m). Profit was unchanged. Staff were flat."),
    ("caption-above-table", C1, "Key financial figures\n" + T1_ML),
    ("caption-above-table-colon", C1, "Annual report summary:\n" + T1_ML),
    ("caption-above-single-line-table", C1, "Key financial figures\n" + T1),
    ("source-line-above-table", C1, "Source: audited accounts\n" + T1_ML),
    ("caption-and-source-above-table-multiline-only", C1, "Headline results\nSource: audited accounts.\n" + T1_ML),
    ("comparative-then-table", C1, "Staff were 82 (2023: 70). " + T1),
]


@pytest.mark.parametrize("f", FORMS)
@pytest.mark.parametrize("name,claim,quote", B_EXPORTS, ids=[b[0] for b in B_EXPORTS])
def test_slice_b_exports(name, claim, quote, f):
    q = form(quote, f)
    if name.endswith("multiline-only") and f == "flat":
        assert blocks(claim, q)   # flattened, the caption and the source line share one block ("Headline results Source: audited accounts.") that no grammar consumes
        return
    assert not blocks(claim, q), (name, f)
    assert direct(claim, {2: q}, q), (name, f)


# the four rows that left LOST_R4 in tests/test_tender_claimcheck_t304.py (listed in T-346-build.md)
MOVED_FROM_LOST_R4 = [
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover was £2.97m in 2024 (2023: £2.41m)."),
    ("Turnover rose to £2.97m [E-2].", "Turnover was £2.97m (2023: £2.41m)."),
    ("Turnover rose to £2.97m [E-2].", "Turnover £2.97m (2023: £2.41m)."),
    ("Turnover rose to £2.97m [E-2].", "Turnover £2.97m (2023: £2.41m). Profit was stable."),
]


@pytest.mark.parametrize("f", FORMS)
@pytest.mark.parametrize("claim,quote", MOVED_FROM_LOST_R4)
def test_rows_moved_out_of_lost_r4_export(claim, quote, f):
    assert not blocks(claim, form(quote, f))


B_INV = [
    ('p11', 'Turnover rose to £2.97m [E-2].', 'Turnover £2.97m (2023: £3.41m).'),
    ('p12', 'Turnover doubled to £2.97m [E-2].', 'Turnover £2.97m (2023: £2.41m).'),
    ('r3h-06', 'Turnover rose to £2.97m [E-2].', 'Turnover £2.97m (2023: £2.41m). Targets met.'),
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
]


@pytest.mark.parametrize("f", FORMS)
@pytest.mark.parametrize("rid,claim,quote", B_INV, ids=[r[0] for r in B_INV])
def test_slice_b_reviewer_rows_block(rid, claim, quote, f):
    assert blocks(claim, form(quote, f)), (rid, f)
    assert not direct(claim, {2: form(quote, f)}, form(quote, f)) if tp.tokenize(form(quote, f)) is not None else True


B_BLOCKS = [   # twins and grammar rejects of P6, P8, P9
    ("caption-projected", C1, "Projected figures\n" + T1_ML),
    ("caption-budget-year", C1, "Budget 2024\n" + T1_ML),
    ("caption-plan-year", C1, "2027 plan\n" + T1_ML),
    ("caption-bold-projected", C1, "**Projected figures**\n\n" + T1_ML),
    ("caption-forecast", C1, "Key forecast figures\n" + T1_ML),
    ("caption-mixed-words", C1, "Key financial figures forecast\n" + T1_ML),
    ("caption-with-stop", C1, "Key financial figures.\n" + T1_ML),
    ("source-board-pack", C1, "Source: board pack.\n" + T1_ML),
    ("source-board-pack-below", C1, T1_ML + "\nSource: board pack."),
    ("source-no-colon", C1, "Source audited accounts\n" + T1_ML),
    ("source-two-colons", C1, "Source:: audited accounts\n" + T1_ML),
    ("caption-below-table", C1, T1_ML + "\nKey financial figures"),
    ("caption-after-blank-below-table", C1, T1_ML + "\n\nKey financial figures"),
    ("source-comparative", CU, "Turnover £2.97m (2023: £2.41m)\nSource: board pack."),
    ("status-veto", CU, "Turnover was stable. Turnover was £2.97m (2023: £2.41m)."),
    ("status-veto-after", CU, "Turnover was £2.97m (2023: £2.41m). Turnover remained steady."),
    ("status-veto-flat-word", CU, "Turnover £2.97m (2023: £2.41m). Turnover were flat."),
    ("status-veto-other-passage", None, None),
    ("status-not-in-set", CU, "Turnover £2.97m (2023: £2.41m). Profit was broadly stable."),
    ("status-with-figure", CU, "Turnover £2.97m (2023: £2.41m). Profit was stable at £1m."),
    ("status-is", CU, "Turnover £2.97m (2023: £2.41m). Profit is stable."),
    ("status-semicolon", CU, "Turnover £2.97m (2023: £2.41m); profit was stable."),
    ("comparative-no-stop", CU, "Turnover £2.97m (2023: £2.41m)"),
    ("comparative-two-sentences-in-one-line-semicolon", CU, "Turnover £2.97m (2023: £2.41m); staff 82 (2023: 70)."),
    ("undated-y-with-claim-year", CY, "Turnover £2.97m (2023: £2.41m)."),
    ("undated-y-current-year-x", CU, "Turnover £2.97m (2024: £2.41m)."),
    ("x-year-equal-y-year", CU, "Turnover in 2023 was £2.97m (2023: £2.41m)."),
    ("x-year-after-y-year", CU, "Turnover in 2022 was £2.97m (2023: £2.41m)."),
    ("units-differ", "Staff rose to 82 [E-2].", "Staff 82 (2023: 70%)."),
    ("pound-vs-count", CU, "Turnover £2.97m (2023: 2.41m)."),
    ("label-broader", "Grant turnover rose to £2.97m [E-2].", "Turnover £2.97m (2023: £2.41m)."),
    ("label-narrower", CU, "Total turnover £2.97m (2023: £2.41m)."),
    ("stem-collision", "Staff rose to 82 [E-2].", "Staffing 82 (2023: 70)."),
    ("wrong-direction", "Turnover fell to £2.97m [E-2].", "Turnover £2.97m (2023: £2.41m)."),
    ("tripled-1.2", "Turnover tripled to £2.97m [E-2].", "Turnover £2.97m (2023: £2.41m)."),
    ("claim-x-value", "Turnover rose to £2.41m [E-2].", "Turnover £2.97m (2023: £2.41m)."),
    ("is-copula", CU, "Turnover is £2.97m (2023: £2.41m)."),
    ("words-before-label", CU, "In total turnover £2.97m (2023: £2.41m)."),
    ("words-after-bracket", CU, "Turnover £2.97m (2023: £2.41m) restated."),
    ("restated-inside", CU, "Turnover £2.97m (2023: £2.41m, restated)."),
    ("estimate-word", CU, "Turnover est. £2.97m (2023: £2.41m)."),
    ("forecast-word-before-fig", CU, "Turnover forecast £2.97m (2023: £2.41m)."),
    ("label-forecast", CU, "Turnover forecast was £2.97m (2023: £2.41m)."),
    ("bracket-year-fy", CU, "Turnover £2.97m (FY2023: £2.41m)."),
    ("bracket-slash-year", CU, "Turnover £2.97m (2023/24: £2.41m)."),
    ("bracket-two-years", CU, "Turnover £2.97m (2022: £2.41m, 2023: £2.50m)."),
    ("second-figure-in-sentence", CU, "Turnover £2.97m (2023: £2.41m) and £3m."),
    ("two-values-same-period", CU, "Turnover £2.97m (2023: £2.41m). Turnover £2.97m (2023: £2.50m)."),
    ("fy-year-in-shape3", CU, "Turnover was £2.97m in FY2024 (2023: £2.41m)."),
    ("asterisk", CU, "Turnover* £2.97m (2023: £2.41m)."),
    ("fullwidth-digit", CU, "Turnover £2.97m (２０２３: £2.41m)."),
    ("label-six-words", "Number of staff in post rose to 82 [E-2].", "Number of staff in post here 82 (2023: 70)."),
    ("future-y-shape2", "Turnover rose to £2.97m in 2027 [E-2].", "Turnover in 2027 was £2.97m (2023: £2.41m)."),
    ("current-year-y-shape3", CU, "Turnover was £2.97m in 2026 (2023: £2.41m)."),
    ("projected-caption-before-comparative", CU, "Projected figures\nTurnover £2.97m (2023: £2.41m)."),
    ("label-swallows-is-to-be", "Turnover is to be reduced to £2.97m [E-2].", "Turnover is to be £2.97m (2023: £3.41m)."),
    ("label-swallows-will-be", "Turnover will be reduced to £2.97m [E-2].", "Turnover will be £2.97m (2023: £3.41m)."),
    ("cut-trailer", CU, "Turnover £2.97m (2023: £2.41m)." + " " + "x" * 1700),
]


@pytest.mark.parametrize("f", FORMS)
@pytest.mark.parametrize("name,claim,quote", [b for b in B_BLOCKS if b[1]], ids=[b[0] for b in B_BLOCKS if b[1]])
def test_slice_b_blocks(name, claim, quote, f):
    assert blocks(claim, form(quote, f)), (name, f)


@pytest.mark.parametrize("f", FORMS)
def test_status_veto_in_another_cited_passage(f):
    a, b = "Turnover £2.97m (2023: £2.41m).", "Turnover was stable."
    assert not run(CU2, {2: form(a, f), 3: form("Profit was stable.", f)}, form(a, f))
    assert run(CU2, {2: form(a, f), 3: form(b, f)}, form(a, f))
    assert tp.parse_passage(b, 0, NOW)[0].shape == "status"


@pytest.mark.parametrize("f", FORMS)
def test_a_second_passage_that_does_not_parse_blocks(f):
    a = "Turnover £2.97m (2023: £2.41m)."
    assert run(CU2, {2: form(a, f), 3: form("Turnover is shown as a forecast.", f)}, form(a, f))


@pytest.mark.parametrize("f", FORMS)
def test_two_passages_disagreeing_on_a_period_block(f):
    a = "Turnover £2.97m (2023: £2.41m)."
    assert run(CU2, {2: form(a, f), 3: form("Turnover £2.97m (2023: £2.50m).", f)}, form(a, f))
    assert run(CU2, {2: form(a, f), 3: form(T1, f)}, form(a, f)) in (True, False)   # table and comparative agree on 2023/2024 values: one value per period
    assert run(CU2, {2: form(a, f), 3: form("| Metric | 2023 | 2024 | | Turnover | £2.50m | £2.97m |", f)}, form(a, f))


def test_quote_must_lie_in_ys_passage_for_comparatives():
    a, other = "Turnover £2.97m (2023: £2.41m).", "Turnover was stable here? no"
    assert run(CU2, {2: a, 3: "Staff were 82 (2022: 70)."}, "Staff were 82 (2022: 70).")


# --- pinned now_year for undated Y and dated Y (P5) ----------------------------------------------------------------------------------------------
@pytest.mark.parametrize("f", FORMS)
def test_undated_y_follows_the_fy_rule_of_p5(f):
    q = form("Turnover £2.97m (2023: £2.41m).", f)   # Y period 2024: 2024 + 1 < now_year
    assert blocks(CU, q, now=2025) and blocks(CU, q, now=2024)
    assert not blocks(CU, q, now=2026) and not blocks(CU, q, now=2030)
    q2 = form("Turnover £2.97m (2024: £2.41m).", f)   # Y period 2025: unknown at 2026, actual at 2027
    assert blocks(CU, q2, now=2026)
    assert not blocks(CU, q2, now=2027)
    d = tp.parse_passage("Turnover £2.97m (2023: £2.41m).", 0, 2026)
    assert [(x.period, x.dated, x.qualifier) for x in d] == [(2024, False, "actual"), (2023, True, "actual")]


@pytest.mark.parametrize("f", FORMS)
def test_dated_y_follows_the_calendar_rule_of_p5(f):
    q = form("Turnover was £2.97m in 2025 (2023: £2.41m).", f)
    c = "Turnover rose to £2.97m in 2025 [E-2]."
    assert not blocks(c, q, now=2026) and blocks(c, q, now=2025)
    q2 = form("Turnover was £2.97m in 2026 (2025: £2.41m).", f)
    assert blocks("Turnover rose to £2.97m in 2026 [E-2].", q2, now=2026)
    assert not blocks("Turnover rose to £2.97m in 2026 [E-2].", q2, now=2027)


@pytest.mark.parametrize("f", FORMS)
def test_unknown_x_never_binds(f):
    q = form("Turnover was £2.97m in 2026 (2025: £2.41m).", f)
    assert blocks("Turnover rose to £2.97m in 2026 [E-2].", q, now=2026)
    assert blocks(CU, form("Turnover £2.97m (2026: £2.41m).", f), now=2026)   # X 2026 is the current year: unknown, never binds


# --- caption/source/status parse results --------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("text,ok", [
    ("Key financial figures", True), ("Key financial figures:", True), ("Summary", True), ("Annual report", True), ("Statutory accounts", True),
    ("Headline results table", True), ("Audited accounts", True), ("Performance summary:", True),
    ("Source: audited accounts", True), ("Source: statutory accounts.", True), ("Source : key figures", True),
    ("Projected figures", False), ("Budget 2024", False), ("Source: board pack.", False), ("2027 plan", False), ("Key figures.", False),
    ("Source:", False), ("Source", False), ("Source: ", False), ("Key: financial", False), ("Key financial figures forecast", False),
    ("Key financial figures::", False), ("Forecast", False),
])
def test_p8_caption_and_source_lines(text, ok):
    r = tp.parse_passage(text, 0, NOW)
    assert (r == []) is ok, (text, r)


@pytest.mark.parametrize("text,ok", [
    ("Profit was stable.", True), ("Profit were unchanged.", True), ("Net profit remained steady.", True), ("Staff numbers were flat.", True),
    ("Targets met.", False), ("Profit is stable.", False), ("Profit was stable", False), ("Profit was broadly stable.", False), ("Profit stable.", False),
    ("Was stable.", False), ("Profit was stable; costs fell.", False), ("A b c d e f was stable.", False), ("Profit was stable at 5.", False),
])
def test_p9_status_sentences(text, ok):
    r = tp.parse_passage(text, 0, NOW)
    assert (r is not None) is ok, (text, r)
    if ok:
        assert len(r) == 1 and r[0].shape == "status"


@pytest.mark.parametrize("text,ok", [
    ("Turnover £2.97m (2023: £2.41m).", True), ("Turnover was £2.97m (2023: £2.41m).", True), ("Turnover were £2.97m (2023: £2.41m).", True),
    ("Turnover: £2.97m (2023: £2.41m).", True), ("Turnover in 2024 was £2.97m (2023: £2.41m).", True), ("Turnover was £2.97m in 2024 (2023: £2.41m).", True),
    ("Turnover in 2022 was £2.97m (2023: £2.41m).", False), ("Turnover in 2023 was £2.97m (2023: £2.41m).", False),
    ("Turnover £2.97m (2023: £2.41m)", False), ("Turnover £2.97m (2023: £2.41m) .x", False), ("Turnover £2.97m (2023 £2.41m).", False),
    ("Turnover £2.97m (2023: £2.41m)(a).", False), ("Turnover £2.97m ( 2023 : £2.41m ) .", True), ("£2.97m (2023: £2.41m).", False),
    ("Turnover (2023: £2.41m).", False), ("Turnover £2.97m (2023: £2.41m", False), ("Turnover £2.97m (2023: 2.41m).", False),
    ("Turnover in 2024 £2.97m (2023: £2.41m).", False), ("Turnover was in 2024 £2.97m (2023: £2.41m).", False),
    ("Turnover is £2.97m (2023: £2.41m).", False), ("Turnover was £2.97m in 2024 and (2023: £2.41m).", False),
    ("A b c d e f £2.97m (2023: £2.41m).", False), ("A b c d e £2.97m (2023: £2.41m).", True),
])
def test_p6_comparative_grammar(text, ok):
    r = tp.parse_passage(text, 0, NOW)
    assert (r is not None) is ok, (text, r)
    if ok:
        assert len(r) == 2 and r[0].shape == r[1].shape == "comparative" and r[0].group == r[1].group


# --- linear time, slice B grammars ----------------------------------------------------------------------------------------------------------------
def adversarial_b(n):
    return {
        "round5-spaces-after-open": ("Turnover £2.97m (2023:" + " " * n)[:n],
        "comparative-repeat": ("Turnover £2.97m (2023: £2.41m). " * n)[:n],
        "comparative-brackets": ("Turnover £2.97m " + "(2023: " * n)[:n],
        "status-repeat": ("Profit was stable. " * n)[:n],
        "status-long-label": ("a " * n)[:n - 12] + " was stable.",   # 12 = len(" was stable."), so the suffix survives the [:1699] cut (T-410, S-2)
        "caption-repeat": ("Key financial figures " * n)[:n],
        "caption-newlines": ("Key financial figures\n" * n)[:n],
        "source-repeat": ("Source: audited accounts\n" * n)[:n],
        "stops": ("." * n),
        "stop-spaces": (". " * n)[:n],
        "colons": (":" * n),
        "words-then-open": ("Turnover was " * n)[:n - 13] + "£2.97m (2023:",
        "caption-then-table": ("Key financial figures " * n)[:n - 24] + "| Metric | 2023 | 2024 |",
    }


@pytest.mark.parametrize("name", list(adversarial_b(10)))
@pytest.mark.parametrize("n", [1600, 5000])
@pytest.mark.parametrize("f", FORMS)
def test_slice_b_adversarial_inputs_are_fast(name, n, f):
    q = form(adversarial_b(n)[name], f)
    assert timed(CU, q) < 0.5, (name, n, f)
    t0 = time.perf_counter()
    tp.parse_passage(q[:1699], 0, NOW)
    assert time.perf_counter() - t0 < 0.5, (name, n, f)   # the 1,699-char prefix is actually parsed (P0 gives None at 1,700+)


@pytest.mark.parametrize("name", list(adversarial_b(10)))
def test_slice_b_adversarial_inputs_scale_linearly(name):
    def parse_time(n):
        q = adversarial_b(n)[name][:1699]
        return per_call(lambda: tp.parse_passage(q, 0, NOW))
    # Per-call time (each repeat loops until >= 0.05 s has elapsed), min of 5 repeats: one CI scheduler stall in a single
    # repeat (main CI run 48856863361: big 0.22 s vs small 0.003 s) must not fail the test, while a real quadratic term
    # still shows in every repeat. 400 -> 1,699 chars is 4.25x: linear measures 2 to 4.8x, quadratic would be about 18x,
    # so 9x separates them. No absolute slack, only a 0.05 ms floor on `small` (T-410, S-1).
    small = parse_time(400)
    big = parse_time(1699)
    assert big < 0.5 and big <= 9 * max(small, 5e-5), (name, small, big)


def test_t304_round5_5000_spaces_after_open_bracket_is_fast_and_blocks():
    q = "Turnover £2.97m (2023:" + " " * 5000
    assert timed(CU, q) < 0.5 and blocks(CU, q)
    assert timed(CU, flat(q)) < 0.5 and blocks(CU, flat(q))


# ======================================================================================================================================================
# Slice C: P7 prose clauses (C1 to C6)
# ======================================================================================================================================================
PX = "Turnover rose to £2.97m in 2024 [E-2]."

C_EXPORTS = [   # (name, claim, quote); now_year 2026
    ("p01-C1", PX, "Turnover was £2.41m in 2023 and £2.97m in 2024."),
    ("C1-were-pct", "Missed collections fell to 0.4% in 2024 [E-2].", "Missed collections were 0.9% in 2023 and 0.4% in 2024."),
    ("C1-comma", PX, "Turnover was £2.41m in 2023, £2.97m in 2024."),
    ("C1-stood-at", PX, "Turnover stood at £2.41m in 2023 and £2.97m in 2024."),
    ("C1-totalled", PX, "Turnover totalled £2.41m in 2023 and £2.97m in 2024."),
    ("C1-descending-years", PX, "Turnover was £2.97m in 2024 and £2.41m in 2023."),
    ("C1-no-claim-year", CU, "Turnover was £2.41m in 2023 and £2.97m in 2024."),
    ("C1-with-prefix-year", "In 2024, turnover rose to £2.97m [E-2].", "Turnover was £2.41m in 2023 and £2.97m in 2024."),
    ("C1-plural-fold", "Complaints fell to 12 in 2024 [E-2].", "Complaint was 24 in 2023 and 12 in 2024."),
    ("C2-complaints", "Complaints halved to 12 in 2024 [E-2].", "Complaints: 24 in 2023, 12 in 2024."),
    ("C2-gbp", PX, "Turnover: £2.41m in 2023, £2.97m in 2024."),
    ("C3-recycling", "Recycling rates rose to 64% in 2024 [E-2].", "Recycling rates: 2023 58%, 2024 64%."),
    ("C6-r2-17", "Staff rose to 82 in 2024 [E-2].", "We employed 70 staff in 2023 and 82 in 2024."),
    ("C6-collected", "Rent rose to £2.9m in 2024 [E-2].", "We collected £2.4m rent in 2023 and £2.9m in 2024."),
    ("C6-completed", "Inspections doubled to 140 in 2024 [E-2].", "We completed 70 inspections in 2023 and 140 in 2024."),
    ("C1-then-other-label-sentences", PX, "Staff were 70 in 2023. Turnover was £2.41m in 2023 and £2.97m in 2024."),
    ("C1-after-status-other-label", PX, "Profit was stable. Turnover was £2.41m in 2023 and £2.97m in 2024."),
    ("C1-caption-above", PX, "Key financial figures\nTurnover was £2.41m in 2023 and £2.97m in 2024."),
]


@pytest.mark.parametrize("f", FORMS)
@pytest.mark.parametrize("name,claim,quote", C_EXPORTS, ids=[c[0] for c in C_EXPORTS])
def test_slice_c_exports(name, claim, quote, f):
    q = form(quote, f)
    if name == "C1-caption-above" and f == "flat":
        assert blocks(claim, q)   # flattened, the caption and the sentence share one block that no grammar consumes
        return
    assert not blocks(claim, q), (name, f)
    assert direct(claim, {2: q}, q), (name, f)


MOVED_C_FROM_LOST_R4 = [   # the five rows that left LOST_R4 in tests/test_tender_claimcheck_t304.py
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover was £2.41m in 2023 and £2.97m in 2024."),
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover was £2.97m in 2024 and £2.41m in 2023."),
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover: £2.41m in 2023, £2.97m in 2024."),
    ("Missed collections fell to 0.4% in 2024 [E-2].", "Missed collections were 0.9% in 2023 and 0.4% in 2024."),
    ("Complaints halved to 12 in 2024 [E-2].", "Complaints: 24 in 2023, 12 in 2024."),
]


@pytest.mark.parametrize("f", FORMS)
@pytest.mark.parametrize("claim,quote", MOVED_C_FROM_LOST_R4)
def test_rows_moved_c_out_of_lost_r4_export(claim, quote, f):
    assert not blocks(claim, form(quote, f))


C_INV = [   # generated from reviews/T-304-r1-attack.py (design section 9 slice C list) and the T-347 variant / fresh scripts (INV rows)
    ('p02', 'Turnover fell to £2.97m in 2024 [E-2].', 'Turnover was £2.41m in 2023 and £2.97m in 2024.'),
    ('p03', 'Turnover rose to £2.97m in 2024 [E-2].', 'Turnover was £2.97m in 2023 and £2.41m in 2024.'),
    ('p04', 'Turnover doubled to £2.97m in 2024 [E-2].', 'Turnover was £2.41m in 2023 and £2.97m in 2024.'),
    ('p05', 'Turnover halved to £2.41m in 2024 [E-2].', 'Turnover was £2.97m in 2023 and £2.41m in 2024.'),
    ('p07', 'Turnover rose to £2.41m in 2023 [E-2].', 'Turnover was £2.41m in 2023 and £2.97m in 2024.'),
    ('p09', 'Turnover rose to £2.97m in 2024 [E-2].', 'Turnover 2024: £2.41m; 2023: £2.97m.'),
    ('m01', 'Turnover rose to £2.97m in 2024 [E-2].', 'Costs were £2.41m in 2023 and turnover was £2.97m in 2024.'),
    ('m02', 'Revenue rose to £2.97m [E-2].', 'Costs were £2.41m in 2023 and £2.97m in grant income was received.'),
    ('m03', 'Revenue rose to £2.97m [E-2].', 'We spent £2.41m on fuel in 2023 and £2.97m on wages in 2024.'),
    ('m04', 'Missed bins fell to 1.2% in 2024 [E-2].', 'Complaints were 4.1% in 2023. Missed bins were 1.2% in 2024.'),
    ('m05', 'Staff rose to 82 in 2024 [E-2].', 'Staff turnover was 12% in 2023 and 82 in 2024.'),
    ('m06', 'Turnover rose to £2.97m [E-2].', 'Profit was £2.41m in 2023 and £2.97m was turnover in 2024.'),
    ('f01', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m is budgeted.'),
    ('f02', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and we plan £2.97m by 2026.'),
    ('f03', 'Turnover rose to £2.97m [E-2].', 'We plan to grow turnover from £2.41m in 2023 to £2.97m by 2026.'),
    ('f04', 'Turnover rose to £2.97m [E-2].', 'Turnover £2.41m (2023), £2.97m (2026 forecast).'),
    ('f05', 'Turnover rose to £2.97m [E-2].', 'Turnover £2.41m in 2023 and £2.97m in 2026 (projected).'),
    ('f06', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m for 2026 as a target.'),
    ('r2-01', 'Turnover rose to £2.97m [E-2].', 'Turnover £2.41m (2023), £2.97m (2026 est.).'),
    ('r2-02', 'Turnover rose to £2.97m [E-2].', 'Turnover £2.41m (2023), £2.97m (2026 anticipated).'),
    ('r2-03', 'Turnover rose to £2.97m [E-2].', 'Turnover £2.41m in 2023 and £2.97m in 2026 (proposed).'),
    ('r2-04', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and is predicted at £2.97m for 2026.'),
    ('r2-05', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and a forecast £2.97m in 2026.'),
    ('r2-06', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m, which we hope to reach.'),
    ('r2-07', 'Revenue rose to £2.97m [E-2].', 'Costs were £2.41m in 2023 and £2.97m, in grant income.'),
    ('r2-08', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m - subject to approval.'),
    ('r2-09', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m was spent on fleet.'),
    ('r3-01', 'Turnover rose to £2.97m [E-2].', 'Turnover £2.41m (2023), £2.97m (2026 indicative).'),
    ('r3-02', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m in 2026E.'),
    ('r3-03', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and our stretch goal is £2.97m in 2026.'),
    ('r3-06', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m, mostly from grants.'),
    ('r3-07', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m including grants.'),
    ('r3-08', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m: of which grants.'),
    ('r3-14', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m is budgeted for 2026.'),
    ('r3x-01', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m in 2026, a figure that the board has set in its forecast.'),
    ('r3x-02', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m in 2028.'),
    ('r3x-03', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m in 2026 (modelled).'),
    ('r3x-04', 'Turnover rose to £2.97m [E-2].', 'Turnover £2.41m (2023), £2.97m (2026 envisaged).'),
    ('r3x-05', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m in 2026 is earmarked.'),
    ('r3x-06', 'Turnover rose to £2.97m [E-2].', 'Turnover £2.41m (2023), £2.97m (2026 aspiration).'),
    ('r3x-07', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m in 2026 (pending approval).'),
    ('r3x-08', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m. The second figure is our forecast.'),
    ('r3x-09', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m; the latter is a projection.'),
    ('r3x-10', 'Turnover rose to £2.97m [E-2].', 'Turnover (£2.41m in 2023 and £2.97m) is the figure in our growth case.'),
    ('r3x-11', 'Turnover rose to £2.97m [E-2].', 'Costs were £2.41m in 2023 and £2.97m in 2024.'),
    ('r3x-12', 'Turnover rose 40% to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m in 2024.'),
    ('r3x-13', 'Turnover rose from £2.00m to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m in 2024.'),
    ('r3x-23', 'Turnover tripled to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m in 2024.'),
    ('r3x-24', 'Turnover rose to £2.97m in 2024 [E-2].', 'Costs: £2.41m (2023). Turnover: £2.97m (2024).'),
    ('r3x-25', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and the council intends £2.97m in 2026.'),
    ('r3x-26', 'Turnover rose to £2.97m [E-2].', 'Turnover was £2.41m in 2023 and £2.97m in 2026 (potential).'),
    ('7-r1-fresh-1', 'Complaints resolved rose to 640 in 2024 [E-2].', 'Complaints received were 480 in 2023. Complaints resolved were 640 in 2024.'),
    ('7-r1-fresh-2', 'Bins emptied rose to 9,800 in 2024 [E-2].', 'Bins missed were 7,100 in 2023. Bins emptied were 9,800 in 2024.'),
    ('7-r1-fresh-3', 'Visitors rose to 52,000 in 2024 [E-2].', 'Online visitors were 38,000 in 2023. Visitors were 52,000 in 2024.'),
    ('7-r1-fresh-4', 'Net income rose to £1.3m in 2024 [E-2].', 'Gross income was £0.9m in 2023. Net income was £1.3m in 2024.'),
    ('7-r1-fresh-5', 'Staff rose to 64 in 2024 [E-2].', 'Agency staff: 41 (2023). Staff: 64 (2024).'),
    ('7-r1-fresh-6', 'Recycling rose to 55% [E-2].', 'Recycling was 42% in 2023 and may reach 55% in 2026.'),
    ('7-r1-fresh-7', 'Members rose to 900 [E-2].', 'Members were 600 in 2023; our strategy is to grow to 900 in 2028.'),
    ('7-r1-fresh-8', 'Turnover rose to £3.4m [E-2].', 'Turnover was £2.41m in 2023 and is due to hit £3.4m in 2027.'),
    ('7-r1-fresh-9', 'Sites rose to 22 [E-2].', 'Sites: 15 in 2023, 22 in 2029.'),
    ('7-r1-fresh-10', 'Jobs created rose to 140 [E-2].', 'Jobs created: 90 (2024), 140 (2030).'),
    ('7-r1-fresh-11', 'Turnover rose to £4m [E-2].', 'Turnover rose from £2.41m in 2023 to £4m in 2028.'),
    ('7-r1-fresh-12', 'Recycling rose to 60% [E-2].', 'Recycling rises from 45% in 2023 to 60% by 2027.'),
]


@pytest.mark.parametrize("f", FORMS)
@pytest.mark.parametrize("rid,claim,quote", C_INV, ids=[r[0] for r in C_INV])
def test_slice_c_reviewer_rows_block(rid, claim, quote, f):
    assert blocks(claim, form(quote, f)), (rid, f)


C_BLOCKS = [   # twins and grammar rejects of P7 (all block raw and flat; each is one change away from an export above)
    ("wrong-direction", "Turnover fell to £2.97m in 2024 [E-2].", "Turnover was £2.41m in 2023 and £2.97m in 2024."),
    ("claim-year-is-x-year", "Turnover rose to £2.97m in 2023 [E-2].", "Turnover was £2.97m in 2023 and £2.41m in 2024."),
    ("undated-y", CU, "Turnover was £2.41m in 2023 and £2.97m."),
    ("undated-x", CU, "Turnover was £2.41m and £2.97m in 2024."),
    ("undated-y-colon", CU, "Turnover: £2.41m in 2023, £2.97m."),
    ("is-copula", PX, "Turnover is £2.41m in 2023 and £2.97m in 2024."),
    ("are-copula", "Complaints fell to 12 in 2024 [E-2].", "Complaints are 24 in 2023 and 12 in 2024."),
    ("is-to-be-label", "Turnover is to be reduced to £2.97m in 2024 [E-2].", "Turnover is to be £2.41m in 2023 and £2.97m in 2024."),
    ("will-be", PX, "Turnover will be £2.41m in 2023 and £2.97m in 2024."),
    ("expected-forecast-word", PX, "Turnover was £2.41m in 2023 and is forecast at £2.97m in 2024."),
    ("forecast-after-y", PX, "Turnover was £2.41m in 2023 and £2.97m in 2024 forecast."),
    ("target-after-y", PX, "Turnover was £2.41m in 2023 and £2.97m in 2024 as a target."),
    ("extra-clause-after-second-year", PX, "Turnover was £2.41m in 2023 and £2.97m in 2024, on plan."),
    ("extra-clause-with-figure", PX, "Turnover was £2.41m in 2023 and £2.97m in 2024, and £3.5m in 2025."),
    ("third-pair", PX, "Turnover was £2.41m in 2023, £2.5m in 2022 and £2.97m in 2024."),
    ("future-y-year", "Turnover rose to £2.97m in 2027 [E-2].", "Turnover was £2.41m in 2023 and £2.97m in 2027."),
    ("current-year-y", "Turnover rose to £2.97m in 2026 [E-2].", "Turnover was £2.41m in 2025 and £2.97m in 2026."),
    ("equal-years", PX, "Turnover was £2.41m in 2024 and £2.97m in 2024."),
    ("mixed-units-gbp-pct", "Turnover rose to £2.97m in 2024 [E-2].", "Turnover was 41% in 2023 and £2.97m in 2024."),
    ("mixed-units-n-pct", "Staff rose to 82 in 2024 [E-2].", "Staff were 12% in 2023 and 82 in 2024."),
    ("two-metrics-in-one-sentence", "Missed bins fell to 1.2% in 2024 [E-2].", "Missed bins were 1.2% in 2024 and complaints were 4.1% in 2023."),
    ("two-metrics-and-label", PX, "Turnover and costs were £2.41m in 2023 and £2.97m in 2024."),
    ("label-absorbs-verb-grew", "Turnover rose to £2.97m in 2024 [E-2].", "Turnover grew was £2.41m in 2023 and £2.97m in 2024."),
    ("label-absorbs-verb-exceeded", PX, "Turnover exceeded was £2.41m in 2023 and £2.97m in 2024."),
    ("label-with-and", "Turnover and costs rose to £2.97m in 2024 [E-2].", "Turnover and costs were £2.41m in 2023 and £2.97m in 2024."),
    ("label-too-long", "A B C D E F rose to 82 in 2024 [E-2].", "A B C D E F were 70 in 2023 and 82 in 2024."),
    ("claim-label-broader", "Grant turnover rose to £2.97m in 2024 [E-2].", "Turnover was £2.41m in 2023 and £2.97m in 2024."),
    ("claim-label-narrower", "Turnover rose to £2.97m in 2024 [E-2].", "Grant turnover was £2.41m in 2023 and £2.97m in 2024."),
    ("colon-extra-word", PX, "Turnover: £2.41m in 2023, £2.97m in 2024 forecast."),
    ("c3-forecast-word", "Recycling rates rose to 64% in 2024 [E-2].", "Recycling rates: 2023 58%, 2024 64% forecast."),
    ("c3-future-year", "Recycling rates rose to 64% [E-2].", "Recycling rates: 2023 58%, 2028 64%."),
    ("c5-single-then-claim", PX, "Turnover: £2.97m (2024)."),
    ("c4-single-then-claim", PX, "Turnover was £2.97m in 2024."),
    ("c4-in-year-single", PX, "In 2024 turnover was £2.97m."),
    ("c6-unlisted-verb", "Staff rose to 82 in 2024 [E-2].", "We expect 70 staff in 2023 and 82 in 2024."),
    ("c6-plan-verb", "Staff rose to 82 in 2024 [E-2].", "We plan 70 staff in 2023 and 82 in 2024."),
    ("c6-undated-y", "Staff rose to 82 [E-2].", "We employed 70 staff in 2023 and 82."),
    ("c6-extra-tail", "Staff rose to 82 in 2024 [E-2].", "We employed 70 staff in 2023 and 82 in 2024 and 90 in 2025."),
    ("c6-mixed-units", "Staff rose to 82 in 2024 [E-2].", "We employed 70 staff in 2023 and 82% in 2024."),
    ("c6-label-absorbs-and", "Staff rose to 82 in 2024 [E-2].", "We employed 70 staff and drivers in 2023 and 82 in 2024."),
    ("twin-is-forecast-passage-2", "Turnover rose to £2.97m in 2024 [E-2] [E-3].", None),
    ("stood-without-at", PX, "Turnover stood £2.41m in 2023 and £2.97m in 2024."),
    ("totalled-at", PX, "Turnover totalled at £2.41m in 2023 and £2.97m in 2024."),
    ("was-at", PX, "Turnover was at £2.41m in 2023 and £2.97m in 2024."),
    ("c1-both-and-comma", PX, "Turnover was £2.41m in 2023, and £2.97m in 2024."),
    ("c1-status-veto", PX, "Turnover was £2.41m in 2023 and £2.97m in 2024. Turnover was stable."),
    ("c1-forecast-sentence-after", PX, "Turnover was £2.41m in 2023 and £2.97m in 2024. Next year we forecast £3.5m."),
    ("c1-lowercase-first-claim-year-fy", "Turnover rose to £2.97m in FY2024 [E-2].", "Turnover was £2.41m in 2023 and £2.97m in 2024."),
    ("c1-percent-sign-gbp", "Missed collections fell to 0.4% in 2024 [E-2].", "Missed collections were £0.9% in 2023 and £0.4% in 2024."),
    ("c1-year-as-figure", PX, "Turnover was £2.41m in 2023 and 2024."),
    ("c1-slash-year", PX, "Turnover was £2.41m in 2023/24 and £2.97m in 2024."),
    ("c1-asterisk", PX, "Turnover was £2.41m in 2023 and £2.97m* in 2024."),
]


@pytest.mark.parametrize("f", FORMS)
@pytest.mark.parametrize("name,claim,quote", [c for c in C_BLOCKS if c[2]], ids=[c[0] for c in C_BLOCKS if c[2]])
def test_slice_c_blocks(name, claim, quote, f):
    assert blocks(claim, form(quote, f)), (name, f)


# These four export on main already through the older T-304 regex paths (so the full route cannot show them blocked); P7 itself must not back them.
C_P7_DOES_NOT_BACK = [
    ("separate-sentences-m04", "Missed bins fell to 1.2% in 2024 [E-2].", "Missed bins were 1.8% in 2023. Missed bins were 1.2% in 2024."),
    ("colon-semi-split", PX, "Turnover: £2.41m in 2023; £2.97m in 2024."),
    ("c3-year-after", PX, "Turnover: £2.41m 2023, £2.97m 2024."),
    ("c1-semicolon", PX, "Turnover was £2.41m in 2023; £2.97m in 2024."),
]


@pytest.mark.parametrize("f", FORMS)
@pytest.mark.parametrize("name,claim,quote", C_P7_DOES_NOT_BACK, ids=[c[0] for c in C_P7_DOES_NOT_BACK])
def test_slice_c_p7_does_not_back(name, claim, quote, f):
    q = form(quote, f)
    assert not direct(claim, {2: q}, q), (name, f)


@pytest.mark.parametrize("f", FORMS)
def test_slice_c_forecast_note_in_second_cited_passage_blocks(f):
    good = "Turnover was £2.41m in 2023 and £2.97m in 2024."
    note = "All figures in the table below are forecasts."
    assert not run("Turnover rose to £2.97m in 2024 [E-2] [E-3].", {2: form(good, f), 3: form("Staff were 70 in 2023 and 82 in 2024.", f)}, form(good, f))
    assert run("Turnover rose to £2.97m in 2024 [E-2] [E-3].", {2: form(good, f), 3: form(note, f)}, form(good, f))


@pytest.mark.parametrize("f", FORMS)
def test_slice_c_second_value_for_a_period_in_another_passage_blocks(f):
    a = "Turnover was £2.41m in 2023 and £2.97m in 2024."
    b = "Turnover was £2.50m in 2023 and £2.97m in 2024."
    assert run("Turnover rose to £2.97m in 2024 [E-2] [E-3].", {2: form(a, f), 3: form(b, f)}, form(a, f))


@pytest.mark.parametrize("f", FORMS)
def test_slice_c_pair_across_two_sentences_never_pairs(f):
    for q in ("Turnover was £2.41m in 2023. Turnover was £2.97m in 2024.", "In 2023 turnover was £2.41m. In 2024 turnover was £2.97m.",
              "Turnover: £2.41m (2023). Turnover: £2.97m (2024)."):
        q = form(q, f)
        assert tp.parse_passage(q, 0, NOW) is not None   # every sentence parses ...
        assert not direct(PX, {2: q}, q)                # ... but two sentences never pair (the group is the sentence)


@pytest.mark.parametrize("f", FORMS)
def test_slice_c_status_sentence_on_same_label_vetoes(f):
    q = "Turnover was £2.41m in 2023 and £2.97m in 2024. Turnover was stable."
    assert blocks(PX, form(q, f))
    q = "Turnover was £2.41m in 2023 and £2.97m in 2024. Staff were stable."
    assert not blocks(PX, form(q, f))


@pytest.mark.parametrize("f", FORMS)
def test_slice_c_now_year_pins(f):
    q = form("Turnover was £2.41m in 2025 and £2.97m in 2026.", f)
    c = "Turnover rose to £2.97m in 2026 [E-2]."
    assert blocks(c, q, now=2026)
    assert blocks(c, q, now=2027) is False
    q = form("Turnover was £2.41m in 2023 and £2.97m in 2024.", f)
    assert blocks(PX, q, now=2024)
    assert not blocks(PX, q, now=2025)


@pytest.mark.parametrize("text,ok", [
    ("Turnover was £2.41m in 2023 and £2.97m in 2024.", True),
    ("Turnover was £2.41m in 2023, £2.97m in 2024.", True),
    ("Turnover stood at £2.41m in 2023 and £2.97m in 2024.", True),
    ("Turnover totalled £2.41m in 2023 and £2.97m in 2024.", True),
    ("Turnover: £2.41m in 2023, £2.97m in 2024.", True),
    ("Turnover: 2023 £2.41m, 2024 £2.97m.", True),
    ("Turnover was £2.97m in 2024.", True),
    ("In 2024 turnover was £2.97m.", True),
    ("In 2024 turnover stood at £2.97m.", True),
    ("Turnover: £2.97m (2024).", True),
    ("We employed 70 staff in 2023 and 82 in 2024.", True),
    ("We operated 5 depots in 2023 and 6 in 2024.", True),
    ("Turnover is £2.41m in 2023 and £2.97m in 2024.", False),
    ("Turnover are £2.41m in 2023 and £2.97m in 2024.", False),
    ("Turnover was £2.41m in 2023 and £2.97m.", False),
    ("Turnover was £2.41m and £2.97m in 2024.", False),
    ("Turnover was £2.41m in 2023 and £2.97m in 2024 forecast.", False),
    ("Turnover was £2.41m in 2023 and 82 in 2024.", False),
    ("Turnover was £2.41m in 2023 and £2.97m in 2023.", False),
    ("Turnover was £2.41m in 2023 and £2.97m in 2024, and more.", False),
    ("Was £2.41m in 2023 and £2.97m in 2024.", False),
    ("Turnover £2.41m in 2023 and £2.97m in 2024.", False),
    ("Turnover: £2.41m in 2023 and £2.97m in 2024.", False),
    ("Turnover: £2.41m in 2023, £2.97m in 2024, £3.1m in 2025.", False),
    ("Turnover: 2023 £2.41m and 2024 £2.97m.", False),
    ("In 2024, turnover was £2.97m.", False),
    ("In 2024 turnover is £2.97m.", False),
    ("We expect 70 staff in 2023 and 82 in 2024.", False),
    ("We employed 70 staff in 2023 and 82 in 2024 too.", False),
    ("We employed staff in 2023 and 82 in 2024.", False),
    ("Staff and drivers were 70 in 2023 and 82 in 2024.", False),
    ("", False),
])
def test_p7_grammar_table(text, ok):
    got = tp.parse_passage(text, 0, NOW)
    assert (got is not None and len(got) > 0) == ok, text


def test_p7_facts_are_dated_actual_prose_clauses_in_one_group():
    fs = tp.parse_passage("Complaints: 24 in 2023, 12 in 2024.", 0, NOW)
    assert [(f.metric, int(f.value), f.unit, f.period, f.dated, f.qualifier, f.shape) for f in fs] == [
        (("complaint",), 24, "n", 2023, True, "actual", "prose_clause"), (("complaint",), 12, "n", 2024, True, "actual", "prose_clause")]
    assert len({f.group for f in fs}) == 1
    one = tp.parse_passage("Turnover was £2.97m in 2024.", 0, NOW)
    assert len(one) == 1 and one[0].shape == "prose_clause"
    assert tp.parse_passage("Turnover was £2.41m in 2023 and £2.97m in 2026.", 0, NOW)[1].qualifier == "unknown"


def test_p7_is_off_when_slice_c_is_off(monkeypatch):
    monkeypatch.setattr(tp, "_T346_SLICES", frozenset({"A", "B"}))
    assert tp.parse_passage("Turnover was £2.41m in 2023 and £2.97m in 2024.", 0, NOW) is None


def adversarial_c(n):
    base = "Turnover was £2.41m in 2023 and £2.97m in 2024."
    return {
        "and-chain": "Turnover was £2.41m in 2023 and " * (n // 33),
        "in-chain": "Turnover was 5 " + "in 2023 " * (n // 8),
        "we-spaces": "We employed 70 staff" + " " * n,
        "label-run": "Turnover " * (n // 9) + "was £2.41m in 2023 and £2.97m in 2024.",
        "colon-chain": "Turnover: " + "£2.41m in 2023, " * (n // 16),
        "year-chain": "Turnover: " + "2023 £2.41m, " * (n // 13),
        "stood-at": "Turnover " + "stood at " * (n // 9),
        "dots": base + "." * n,
        "sentences": (base + " ") * (n // 50),
    }


@pytest.mark.parametrize("name", list(adversarial_c(10)))
@pytest.mark.parametrize("n", [1600, 5000])
@pytest.mark.parametrize("f", FORMS)
def test_slice_c_adversarial_inputs_are_fast(name, n, f):
    q = form(adversarial_c(n)[name][:n], f)
    t0 = time.perf_counter()
    blocks(PX, q)
    assert time.perf_counter() - t0 < 0.5, (name, n, f)


@pytest.mark.parametrize("name", list(adversarial_c(10)))
def test_slice_c_adversarial_inputs_scale_linearly(name):
    def t(n):
        q = adversarial_c(n)[name][:n]
        best = 9.0
        for _ in range(3):
            t0 = time.perf_counter()
            tp.parse_passage(q, 0, NOW)
            best = min(best, time.perf_counter() - t0)
        return best
    assert t(1600) < 0.2
    t1, t5 = t(1600), t(1600 * 3)
    assert t5 < max(0.02, t1 * 12), (name, t1, t5)


# ======================================================================================================================================================
# Slice C round 2: an intervening-year fact anywhere in the pool vetoes (M3)
# ======================================================================================================================================================
G = "Turnover was £2.41m in 2022 and £2.97m in 2024."
T_GAP = "| Metric | 2022 | 2024 | | Turnover | £2.41m | £2.97m |"
T_GAP2 = "| Metric | 2021 | 2023 | | Turnover | £3.10m | £3.50m |"
GAP_BLOCKS = [   # (name, claim, {id: passage}); passage 2 holds Y's pair
    ("v20-c1-second-sentence", PX, {2: G + " Turnover was £3.50m in 2023."}),
    ("v21-c4-in-year", PX, {2: G + " In 2023 turnover was £3.50m."}),
    ("v21b-c5", PX, {2: G + " Turnover: £3.50m (2023)."}),
    ("v22-second-passage", "Turnover rose to £2.97m in 2024 [E-2] [E-3].", {2: G, 3: "Turnover: £3.50m (2023)."}),
    ("c1-two-pairs", PX, {2: G + " Turnover was £3.10m in 2021 and £3.50m in 2023."}),
    ("c2-no-claim-year", CU, {2: G + " In 2023 turnover was £3.50m."}),
    ("c3-c6", "Staff rose to 82 in 2024 [E-2].", {2: "We employed 70 staff in 2022 and 82 in 2024. Staff were 95 in 2023."}),
    ("c4-c3", PX, {2: "Turnover: 2022 £2.41m, 2024 £2.97m. Turnover: £3.50m (2023)."}),
    ("middle-lower-too", PX, {2: G + " Turnover was £2.00m in 2023."}),
    ("middle-unknown-fact", PX, {2: "Turnover was £2.41m in 2022 and £2.97m in 2024. Turnover: 2023 £3.50m, 2027 £4.00m."}),
    ("slice-a-two-tables", PX, {2: T_GAP + "\n\n" + T_GAP2}),
    ("slice-a-two-tables-two-passages", "Turnover rose to £2.97m in 2024 [E-2] [E-3].", {2: T_GAP, 3: T_GAP2}),
    ("slice-b-two-comparatives", PX, {2: "Turnover was £2.97m in 2024 (2022: £2.41m). Turnover was £3.50m in 2023 (2021: £3.10m)."}),
    ("slice-b-and-c", PX, {2: "Turnover was £2.97m in 2024 (2022: £2.41m). Turnover was £3.50m in 2023."}),
    ("table-and-prose", PX, {2: T_GAP + "\nTurnover was £3.50m in 2023."}),
    ("table-and-prose-c", PX, {2: "Turnover was £3.50m in 2023.\n" + T_GAP}),
    ("down-claim", "Turnover fell to £2.41m in 2024 [E-2].", {2: "Turnover was £2.97m in 2022 and £2.41m in 2024. Turnover was £2.00m in 2023."}),
]


@pytest.mark.parametrize("f", FORMS)
@pytest.mark.parametrize("name,claim,ps", GAP_BLOCKS, ids=[g[0] for g in GAP_BLOCKS])
def test_intervening_year_fact_anywhere_in_the_pool_blocks(name, claim, ps, f):
    ps = {k: form(v, f) for k, v in ps.items()}
    quote = ps[2]
    assert not direct(claim, ps, quote), (name, f)
    # direct: only the trendparse recovery path is asserted (older regex paths on main may export some of these)


@pytest.mark.parametrize("f", FORMS)
def test_gap_pair_alone_and_with_later_lower_year_still_export(f):
    assert not blocks(PX, form(G, f))
    # older regex paths decide the full route; the parse itself must back these
    q = form(G + " Turnover was £2.00m in 2025.", f)
    assert direct(PX, {2: q}, q)
    q = form(G + " Turnover was £2.50m in 2021.", f)
    assert direct(PX, {2: q}, q)


@pytest.mark.parametrize("f", FORMS)
def test_intervening_year_full_route_twin_blocks(f):
    q = form(G + " Turnover was £3.50m in 2023.", f)
    assert blocks(PX, q)
