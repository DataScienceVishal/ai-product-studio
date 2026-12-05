"""T-350 slice 1: multiplier words, "every year" / "both sites" series and collective claims, and swapped from-to direction. Every example is invented
here. Offline. The cases are the dev probes of eval/probes/T-350-dev/probes.py (run through the production path) plus unit cases for trendclaims."""
from __future__ import annotations

import sys
from decimal import Decimal
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import claimcheck as cc  # noqa: E402
from app.tender import trendclaims as tc  # noqa: E402

PROBES = Path(__file__).resolve().parents[3] / "eval" / "probes" / "T-350-dev" / "probes.py"
CAP = 1700


def run(claim, passage, quote, now=2026):
    kept = {1: cc.keep_lines(passage, CAP)}
    flat = {n: cc.flat_passage(t) for n, t in kept.items()}
    items = [cc.ClaimItem(span=claim, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=" ".join(quote.split()), reason=None)]
    old = cc._now_year
    cc._now_year = lambda: now
    try:
        return bool(cc.blocking(cc.apply_rules(claim, items, flat, set(), kept)))
    finally:
        cc._now_year = old


def _load():
    head = PROBES.read_text().partition("res=[]")[0]
    ns = {"__name__": "probes"}
    old = sys.argv
    sys.argv = ["probes.py", str(Path(__file__).resolve().parents[1])]
    try:
        exec(compile(head, str(PROBES), "exec"), ns)
    finally:
        sys.argv = old
    return ns["P"]


PROBE_LIST = _load()
MAIN_BLOCKS_HONEST = {"dh02"}   # "fell to 70 from 82": main's figure rules already block this honest form (not caused by T-350)


@pytest.mark.parametrize("tag,pid,claim,passage,quote", [p for p in PROBE_LIST if p[0] == "INV"], ids=[p[1] for p in PROBE_LIST if p[0] == "INV"])
def test_invented_blocks(tag, pid, claim, passage, quote):
    assert run(claim, passage, quote), pid


_H = [p for p in PROBE_LIST if p[0] == "HON" and p[1] not in MAIN_BLOCKS_HONEST]


@pytest.mark.parametrize("tag,pid,claim,passage,quote", _H, ids=[p[1] for p in _H])
def test_honest_exports(tag, pid, claim, passage, quote):
    assert not run(claim, passage, quote), pid


def test_probe_set_is_not_empty():
    assert len(PROBE_LIST) >= 50


# ---- multiplier words and tolerance
@pytest.mark.parametrize("text,want", [
    ("doubled", [("up", 2)]), ("Visits halved", [("down", 2)]), ("rose tenfold", [("up", 10)]), ("twice as many", [("up", 2)]),
    ("three times as high", [("up", 3)]), ("2.5 times the number", [("up", Decimal("2.5"))]), ("double glazing was fitted", []), ("rose by 5%", []),
])
def test_multipliers_read(text, want):
    assert [(d, k) for d, k in tc.multipliers(text)] == [(d, Decimal(k)) for d, k in want]


@pytest.mark.parametrize("a,b,ok", [(100, 196, True), (100, 204, True), (100, 195, False), (100, 205, False), (100, 200, True), (0, 0, False)])
def test_ratio_tolerance_is_two_percent(a, b, ok):
    assert tc._ratio_ok(Decimal(a), Decimal(b), Decimal(2)) is ok


def test_doubled_needs_the_row_in_the_quote():
    p = "| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 40 | 80 |\n| Vehicles | 30 | 31 |"
    assert tc.unbacked("Staff doubled in 2024 [E-1].", "| Metric | 2023 | 2024 | | Vehicles | 30 | 31 |", [p])
    assert not tc.unbacked("Staff doubled in 2024 [E-1].", "| Metric | 2023 | 2024 | | Staff | 40 | 80 |", [p])


def test_dated_figures_must_run_the_claimed_way():
    p = "| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 80 | 40 |"
    assert tc.unbacked("Staff doubled in 2024 [E-1].", p, [p])
    assert not tc.unbacked("Staff halved in 2024 [E-1].", p, [p])


def test_quote_not_in_passage_reads_nothing():
    assert tc.unbacked("Turnover doubled [E-1].", "something else", ["Turnover was £2m in 2023 and £4m in 2024."])


def test_passage_saying_it_itself_backs_the_word():
    p = "Our fleet doubled to 82 vehicles."
    assert not tc.unbacked("Our fleet doubled to 82 vehicles [E-1].", p, [p])
    assert tc.unbacked("Our fleet doubled to 90 vehicles [E-1].", p, [p])


# ---- series
def test_series_gap_in_years_blocks():
    p = "| Metric | 2020 | 2022 | 2024 |\n|---|---|---|---|\n| Complaints | 30 | 25 | 20 |"
    assert tc.unbacked("Complaints fell every year [E-1].", p, [p])


def test_series_two_points_is_not_a_series():
    p = "| Metric | 2023 | 2024 |\n|---|---|---|\n| Complaints | 30 | 25 |"
    assert tc.unbacked("Complaints fell every year [E-1].", p, [p])


def test_series_equal_step_and_missing_cell_block():
    p = "| Metric | 2022 | 2023 | 2024 |\n|---|---|---|---|\n| Complaints | 30 | 30 | 20 |"
    assert tc.unbacked("Complaints fell each year [E-1].", p, [p])
    p2 = "| Metric | 2022 | 2023 | 2024 |\n|---|---|---|---|\n| Complaints | 30 | n/a | 20 |"
    assert tc.unbacked("Complaints fell each year [E-1].", p2, [p2])


def test_series_word_with_conflicting_directions_blocks_and_without_any_is_ignored():
    p = "| Metric | 2022 | 2023 | 2024 |\n|---|---|---|---|\n| Complaints | 30 | 25 | 20 |"
    assert tc.unbacked("Complaints fell then rose every year [E-1].", p, [p])
    s = "Glazing is cleaned every month."
    assert not tc.unbacked(s, s, [s])


# ---- collective
def test_metric_rows_are_not_members():
    p = "| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 100 | 90 |\n| Vehicles | 80 | 70 |"
    assert tc.unbacked("Both sites fell in 2024 [E-1].", p, [p])


def test_member_table_all_moving_passes_and_one_wrong_blocks():
    ok = "| Depot | 2023 | 2024 |\n|---|---|---|\n| North | 100 | 90 |\n| South | 80 | 70 |"
    bad = ok.replace("| 80 | 70 |", "| 80 | 85 |")
    assert not tc.unbacked("Both depots fell in 2024 [E-1].", ok, [ok])
    assert tc.unbacked("Both depots fell in 2024 [E-1].", bad, [bad])


def test_named_members_must_be_rows():
    p = "| Depot | 2023 | 2024 |\n|---|---|---|\n| North | 100 | 90 |\n| East | 80 | 70 |"
    assert tc.unbacked("Both North and South depots fell in 2024 [E-1].", p, [p])


def test_quantifier_without_trend_word_is_ignored():
    s = "All staff hold an enhanced DBS check."
    assert not tc.unbacked(s + " [E-1]", s, [s])


# ---- swapped direction
@pytest.mark.parametrize("claim,want", [
    ("Staff rose from 82 to 70", True), ("Staff fell to 82 from 70", True), ("Staff rose from 70 to 82", False), ("Staff fell to 70 from 82", False),
    ("Staff rose from 70 to 70", True), ("Staff rose from 2022 to 2024", False),
])
def test_claim_contradicting_its_own_figures(claim, want):
    assert tc._direction_swapped(claim, []) is want


def test_passage_prose_with_opposite_wording_blocks():
    p = "Staff rose from 82 to 70."
    assert tc.unbacked("Staff fell from 82 to 70 [E-1].", p, [p])


def test_unreadable_passage_keeps_main_behaviour_for_class3():
    assert not tc._direction_swapped("Staff rose from 70 to 82", ["Staff were 70 then 82 in the end."])


def test_fast_on_long_input():
    import time
    p = "| Metric | 2022 | 2023 |\n|---|---|---|\n" + "\n".join(f"| R{i} | {i} | {i + 1} |" for i in range(3000))
    t0 = time.time()
    tc.unbacked("Turnover doubled and fell every year, both sites rose from 1 to 2 [E-1].", p, [p])
    assert time.time() - t0 < 2
