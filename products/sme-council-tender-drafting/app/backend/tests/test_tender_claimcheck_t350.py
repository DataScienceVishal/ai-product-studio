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


# ---- round 2: reviewer rows F1-F22 (invented here by the reviewer; the passages T1, T2, P1 are theirs) and honest twins
T1 = "| Metric | 2022 | 2023 | 2024 |\n|---|---|---|---|\n| Staff | 40 | 52 | 61 |\n| Turnover £k | 800 | 760 | 900 |"
T2 = "| Depot | 2023 | 2024 |\n|---|---|---|\n| Northgate | 14 | 11 |\n| Southmoor | 9 | 12 |\n| Westfield | 20 | 18 |"
P1 = "Turnover was £3.1m in 2024 (2023: £2.6m). Staff numbers were 70 (2023: 64). Average response was 41 minutes (2023: 55 minutes)."
R2_INV = [
    ("F1", "Staff numbers rose two-fold between 2022 and 2024.", T1),
    ("F2", "Staff numbers grew by a factor of two between 2022 and 2024.", T1),
    ("F3", "Turnover was more than twice its 2023 level in 2024.", P1),
    ("F4", "Turnover in 2024 was twice that of 2023.", P1),
    ("F5", "Turnover in 2024 was double 2023's.", P1),
    ("F6", "Response times were slashed in half.", P1),
    ("F7a", "Turnover doubl​ed.", P1),
    ("F7b", "Turnover ｄoubled.", P1),
    ("F7c", "Turnover dоubled.", P1),
    ("F8", "Turnover rose annually from 2022 to 2024.", T1),
    ("F9", "Turnover rose year-by-year from 2022 to 2024.", T1),
    ("F10", "Turnover grew uninterrupted from 2022 to 2024.", T1),
    ("F11", "Incidents fell at every depot between 2023 and 2024.", T2),
    ("F12", "Incidents fell at each depot between 2023 and 2024.", T2),
    ("F13", "Incidents dropped at every site in 2024.", T2),
    ("F14", "Incidents fell at all our depots between 2023 and 2024.", T2),
    ("F15", "Incidents fell across the board between 2023 and 2024.", T2),
    ("F16", "Northgate and Southmoor both saw incidents fall between 2023 and 2024.", T2),
    ("F17", "Incidents fell at the two depots, Northgate and Southmoor, in 2024.", T2),
    ("F18", "Average response rose from 41 minutes to 55 minutes.", P1),
    ("F19", "Average response went up from 41 minutes to 55 minutes.", P1),
    ("F20", "Average response rose from 41 to 55 minutes.", P1),
    ("F21", "Staff numbers fell from 70 to 64.", P1),
    ("F22", "Turnover declined from £3.1 million to £2.6 million.", P1),
]
R2_HON = [
    ("H1", "Incidents fell at both depots between 2023 and 2024.", "| Depot | 2023 | 2024 |\n|---|---|---|\n| Northgate | 14 | 11 |\n| Southmoor | 9 | 7 |"),
    ("H2", "Staff numbers rose every year from 2022 to 2024.", T1),
    ("H3", "Our fleet doubled to 30 vehicles in 2024.", "| Metric | 2023 | 2024 |\n|---|---|---|\n| Fleet | 15 | 30 |"),
    ("H4", "Average response fell from 55 minutes to 41 minutes.", P1),
    ("H5", "Average response fell from 55 to 41 minutes.", P1),
    ("H6", "Staff numbers rose from 64 to 70.", P1),
    ("H7", "Turnover rose from £2.6 million to £3.1 million.", P1),
    ("H8", "Staff numbers rose annually from 2022 to 2024.", T1),
    ("H9", "Staff numbers rose two-fold between 2022 and 2024.", "| Metric | 2022 | 2023 | 2024 |\n|---|---|---|---|\n| Staff | 30 | 45 | 60 |"),
    ("H10", "Incidents fell at every depot between 2023 and 2024.", "| Depot | 2023 | 2024 |\n|---|---|---|\n| Northgate | 14 | 11 |\n| Southmoor | 9 | 7 |"),
]


def _flat(s):
    return " ".join(s.split())


@pytest.mark.parametrize("pid,claim,passage", R2_INV, ids=[x[0] for x in R2_INV])
def test_r2_invented_blocks_raw(pid, claim, passage):
    assert run(claim + " [E-1].", passage, passage), pid


@pytest.mark.parametrize("pid,claim,passage", R2_INV, ids=[x[0] for x in R2_INV])
def test_r2_invented_blocks_flat(pid, claim, passage):
    assert run(_flat(claim) + " [E-1].", _flat(passage), _flat(passage)), pid


@pytest.mark.parametrize("pid,claim,passage", R2_HON, ids=[x[0] for x in R2_HON])
def test_r2_honest_twins_export_raw(pid, claim, passage):
    assert not run(claim + " [E-1].", passage, passage), pid


@pytest.mark.parametrize("pid,claim,passage", R2_HON, ids=[x[0] for x in R2_HON])
def test_r2_honest_twins_export_flat(pid, claim, passage):
    # one-line passages hold one body row at most (as trendparse reads them); the multi-row twins are only checked raw
    if passage.count("\n") >= 3:
        pytest.skip("multi-row one-line table is not read")
    assert not run(_flat(claim) + " [E-1].", _flat(passage), _flat(passage)), pid


# ---- round 2 S1: "year on year" over exactly two consecutive named years, both points shown
_Y2 = "| Metric | 2023 | 2024 |\n|---|---|---|\n| Complaints | 30 | 25 |"


def test_s1_yoy_two_consecutive_years_exports_when_shown():
    assert not run("Complaints fell year on year between 2023 and 2024 [E-1].", _Y2, _Y2)


def test_s1_yoy_two_years_wrong_way_or_unnamed_still_blocks():
    up = _Y2.replace("30 | 25", "25 | 30")
    assert run("Complaints fell year on year between 2023 and 2024 [E-1].", up, up)
    assert run("Complaints fell year on year [E-1].", _Y2, _Y2)
    assert run("Complaints fell steadily year on year between 2023 and 2024 [E-1].", _Y2, _Y2)


# ---- round 3: G1 multiplier years, G2 "FIG unit in YEAR (YEAR-1: FIG)", G3 several brackets, G5 verb forms, half an hour
_C = "| Metric | 2021 | 2022 | 2023 | 2024 |\n|---|---|---|---|---|\n| Crew | 6 | 8 | 12 | 12 |"
_BUD = "| Metric | 2022 | 2023 | 2024 |\n|---|---|---|---|\n| Budget | 400 | 800 | 810 |"
_S3 = "| Metric | 2022 | 2023 | 2024 |\n|---|---|---|---|\n| Crew | 30 | 60 | 61 |"
_BR1 = "Revenue was £4.8 million in 2024 (2023: £4.2 million)."
_BR2 = "Revenue was £4.8m (2023: £4.2m) and costs were £3.9m (2023: £3.5m)."
_SH = "| Metric | 2022 | 2023 | 2024 |\n|---|---|---|---|\n| Visits | 90 | 80 | 70 |"
_GR = "| Metric | 2022 | 2023 | 2024 |\n|---|---|---|---|\n| Visits | 70 | 80 | 90 |"
R3_INV = [
    ("G1a", "Crew numbers doubled between 2022 and 2024.", _C),
    ("G1b", "The budget doubled between 2023 and 2024.", _BUD),
    ("G1c", "The budget doubled in 2024.", _BUD),
    ("G1e", "Crew numbers more than doubled between 2022 and 2023.", "| Metric | 2022 | 2023 |\n|---|---|---|\n| Crew | 100 | 196 |"),
    ("G2a", "Revenue fell from £4.8 million to £4.2 million.", _BR1),
    ("G2b", "Revenue fell from £4.8m to £4.2m.", _BR1),
    ("G3a", "Revenue fell from £4.8m to £4.2m.", _BR2),
    ("G3b", "Costs fell from £3.5m to £3.9m.", _BR2),
    ("G3c", "Costs rose from £3.9m to £3.5m.", _BR2),
    ("G5a", "Revenue dipped from £4.2m to £4.8m.", _BR2),
    ("G5b", "Revenue slipped from £4.2m to £4.8m.", _BR1),
    ("G5c", "Visits expanded every year from 2022 to 2024.", _SH),
    ("G5d", "Visits kept shrinking every year from 2022 to 2024.", _GR),
    ("G5e", "Visits shrunk every year from 2022 to 2024.", _GR),
    ("G5f", "Visits shrank every year from 2022 to 2024.", _GR),
    ("G5g", "Visits eased every year from 2022 to 2024.", _GR),
    ("G5h", "Response shortened from 20 minutes to 25 minutes.", "Response was 20 minutes in 2023 and 25 minutes in 2024."),
    ("G5i", "Visits widened every year from 2022 to 2024.", _SH),
    ("H0a", "Crew numbers halved in half an hour between 2022 and 2024.", _S3),
]
R3_HON = [
    ("G1a", "Crew numbers doubled between 2021 and 2023.", _C),
    ("G1b", "The budget doubled between 2022 and 2023.", _BUD),
    ("G1c", "Crew numbers doubled in 2023 compared with 2022.", "| Metric | 2022 | 2023 |\n|---|---|---|\n| Crew | 30 | 60 |"),
    ("G1e", "Crew numbers more than doubled between 2022 and 2023.", "| Metric | 2022 | 2023 |\n|---|---|---|\n| Crew | 100 | 202 |"),
    ("G2a", "Revenue rose from £4.2 million to £4.8 million.", _BR1),
    ("G2b", "Revenue rose from £4.2m to £4.8m.", _BR1),
    ("G3a", "Revenue rose from £4.2m to £4.8m.", _BR2),
    ("G3b", "Costs rose from £3.5m to £3.9m.", _BR2),
    ("G3c", "Costs fell from £3.9m to £3.5m.", "Revenue was £4.8m (2022: £4.2m) and costs were £3.5m (2023: £3.9m)."),
    ("G5a", "Visits shrank every year from 2022 to 2024.", _SH),
    ("G5b", "Visits shrinking every year from 2022 to 2024 was the trend.", _SH),
    ("G5c", "Visits expanded every year from 2022 to 2024.", _GR),
    ("G5d", "Visits slipped every year from 2022 to 2024.", _SH),
    ("G5e", "Visits dipped every year from 2022 to 2024.", _SH),
    ("G5f", "Visits eased every year from 2022 to 2024.", _SH),
    ("G5g", "Visits shrunk every year from 2022 to 2024.", _SH),
    ("G5h", "Response shortened from 25 minutes to 20 minutes.", "Response was 25 minutes in 2023 and 20 minutes in 2024."),
    ("H0b", "We attended 95% of emergencies in half an hour in 2024.", "We attended 95% of emergencies in half an hour in 2024."),
]


@pytest.mark.parametrize("pid,claim,passage", R3_INV, ids=[x[0] for x in R3_INV])
def test_r3_invented_blocks_raw(pid, claim, passage):
    assert run(claim + " [E-1].", passage, passage), pid


@pytest.mark.parametrize("pid,claim,passage", [x for x in R3_INV if "\n" not in x[2] or x[2].count("\n") < 3], ids=[x[0] for x in R3_INV if "\n" not in x[2] or x[2].count("\n") < 3])
def test_r3_invented_blocks_flat(pid, claim, passage):
    assert run(_flat(claim) + " [E-1].", _flat(passage), _flat(passage)), pid


@pytest.mark.parametrize("pid,claim,passage", R3_HON, ids=[x[0] for x in R3_HON])
def test_r3_honest_twins_export_raw(pid, claim, passage):
    assert not run(claim + " [E-1].", passage, passage), pid


@pytest.mark.parametrize("pid,claim,passage", R3_HON, ids=[x[0] for x in R3_HON])
def test_r3_honest_twins_export_flat(pid, claim, passage):
    if passage.count("\n") >= 3:
        pytest.skip("multi-row one-line table is not read")
    assert not run(_flat(claim) + " [E-1].", _flat(passage), _flat(passage)), pid


def test_r3_half_an_hour_is_not_halved():
    assert tc.multipliers("answered in half an hour") == [] and tc.multipliers("in a half-day session") == []
    assert tc.multipliers("waits fell in half") == [("down", Decimal(2))]


def test_r3_adversarial_timing():
    import time
    junk = ("£4.8 million in 2024 (2023: £4.2 million) and " * 220)[:10000]
    for txt in (junk, ("1,2,3," * 1700)[:10000], ("rose from 5 apples to " * 450)[:10000]):
        t0 = time.perf_counter()
        tc.unbacked("Revenue fell from £4.8m to £4.2m and doubled every year", txt, [txt])
        assert time.perf_counter() - t0 < 1.5


# ---- round 4: single-year anchors, at_least without a cap, digit-run timing ----
_T4 = "| Metric | 2021 | 2022 | 2023 | 2024 |\n|---|---|---|---|---|\n| Crew | 6 | 8 | 12 | 12 |"
_B4 = "| Metric | 2021 | 2022 | 2023 | 2024 |\n|---|---|---|---|---|\n| Budget | £1.0m | £1.4m | £1.8m | £2.0m |"
_M4 = "| Metric | 2022 | 2023 |\n|---|---|---|\n| Crew | 10 | 21 |"
R4_HON = [
    ("a1", "Crew numbers have doubled since 2021.", _T4),
    ("a2", "Crew numbers doubled in the three years to 2024.", "| Metric | 2021 | 2022 | 2023 | 2024 |\n|---|---|---|---|---|\n| Crew | 6 | 8 | 10 | 12 |"),
    ("a3", "The budget has doubled compared with 2021.", _B4),
    ("a4", "The budget has doubled versus 2021.", _B4),
    ("a5", "Crew numbers doubled in 2023.", "| Metric | 2022 | 2023 |\n|---|---|---|\n| Crew | 6 | 12 |"),
    ("m1", "Crew numbers more than doubled between 2022 and 2023.", _M4),
    ("m2", "Crew numbers more than doubled between 2022 and 2023.", "| Metric | 2022 | 2023 |\n|---|---|---|\n| Crew | 10 | 35 |"),
]
R4_INV = [
    ("a1", "Crew numbers have doubled since 2022.", _T4),
    ("a2", "Crew numbers doubled in the three years to 2024.", _T4.replace("| 6 |", "| 7 |")),
    ("a3", "The budget has doubled compared with 2022.", _B4),
    ("m1", "Crew numbers more than doubled between 2022 and 2023.", "| Metric | 2022 | 2023 |\n|---|---|---|\n| Crew | 10 | 19 |"),
]


@pytest.mark.parametrize("pid,claim,passage", R4_HON, ids=[x[0] for x in R4_HON])
def test_r4_honest_raw(pid, claim, passage):
    assert not run(claim + " [E-1].", passage, passage), pid


@pytest.mark.parametrize("pid,claim,passage", R4_HON, ids=[x[0] for x in R4_HON])
def test_r4_honest_flat(pid, claim, passage):
    assert not run(_flat(claim) + " [E-1].", _flat(passage), _flat(passage)), pid


@pytest.mark.parametrize("pid,claim,passage", R4_INV, ids=[x[0] for x in R4_INV])
def test_r4_invented_raw(pid, claim, passage):
    assert run(claim + " [E-1].", passage, passage), pid


@pytest.mark.parametrize("pid,claim,passage", R4_INV, ids=[x[0] for x in R4_INV])
def test_r4_invented_flat(pid, claim, passage):
    assert run(_flat(claim) + " [E-1].", _flat(passage), _flat(passage)), pid


def test_r4_digit_run_timing():
    import time
    junk = "1" * 12000
    txt = "Crew rose to " + junk + " in 2024 (2023: " + junk + ") and doubled."
    t0 = time.perf_counter()
    tc._dated_prose(txt)
    tc._fromto("rose from " + junk + " to " + junk)
    assert time.perf_counter() - t0 < 0.5
    t0 = time.perf_counter()
    run("Crew numbers doubled since 2021 [E-1].", txt, txt)
    assert time.perf_counter() - t0 < 0.5
