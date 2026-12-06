"""T-293g: row-trim fixed, still fail closed: a list item or heading glued after the last table row by whitespace collapsing must not
shift that row's columns. Unit handling (min/mins/hr/hrs) is main's: every unit attack row must block, and the unit positives are
strict xfails tracked as T-306.
Passages are the real library passages (eval/replay_data/library_passages.json), collapsed as live_passages does. Offline."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

T306 = pytest.mark.xfail(strict=True, reason="T-306")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.tender import claimcheck as cc  # noqa: E402

LIB = json.loads((Path(__file__).resolve().parents[3] / "eval" / "replay_data" / "library_passages.json").read_text())
E2 = " ".join(LIB["2"].split())
E26 = " ".join(LIB["26"].split())
CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
QUOTE = "holds ISO 9001 certification"
ROW26 = "| 2026 | £3.82m | £3m to £5m | 100 |"
ROW25 = "| 2025 | £3.41m | £3m to £5m | 91 |"
ROW24 = "| 2024 | £2.97m | £2m to £3m | 82 |"
CALL = "| Marlowe Fen depot (security) | 90.5% | 0 | 64 call-outs, 22 min average | £58,000 |"


def item(span, cited=(), quote=None):
    return cc.ClaimItem(span=span, kind="factual", cited_ids=list(cited), verdict="supported", evidence_quote=quote, reason=None)


def blocks(span, quote, passage, n):
    span = f"{span} [E-{n}]."
    claims = [item(CITED, [1], QUOTE), item(span, [n], quote)]
    return cc.blocking(cc.apply_rules(" ".join([CITED] * 4) + " " + span, claims, {1: P1, n: passage}, set()))


@pytest.mark.xfail(strict=True, reason="T-307: honest over-block accepted, fail-closed (re-check 4)")
def test_units_split_trailing_bullet():
    us = cc._units(E2)
    assert any(u.strip(" |") == ROW26.strip(" |") for u in us)
    assert any(u.startswith("- Accounts for all three years") for u in us)
    assert all("Accounts" not in u for u in us if u.count("|") >= 2)


@pytest.mark.parametrize("tail", ["- x", "* x", "+ x", "## x", "### Heading here"])
def test_units_markers(tail):
    us = cc._units(f"| A | B | | --- | --- | | 1 | 2 | {tail}")
    assert any(u.strip(" |") == "1 | 2" for u in us)


@pytest.mark.parametrize("p", ["| A | B | | --- | --- | | 1 | - |", "| A | B | | --- | --- | | 1 | -5 |",
                               "| A | B | | --- | --- | | 1 | - n/a | 3 |", "| A | B | | --- | --- | | 1 | - 5 |"])
def test_units_no_split_when_not_trailing_bullet(p):
    assert not any(u.strip(" |") == "1" for u in cc._units(p))


# ---- row-trim (S293V-02 claim 2)
@pytest.mark.xfail(strict=True, reason="T-307: honest over-block accepted, fail-closed (re-check 4)")
@pytest.mark.parametrize("span", ["an average of 100 employees", "an average of 100 employees in the financial year 2026"])
def test_last_row_employees_exports(span):
    assert not blocks(span, ROW26, E2, 2)


@pytest.mark.parametrize("span", ["an average of 91 employees", "an average of 82 employees", "an average of 3 employees",
                                  "an average of 101 employees", "an average of 99 employees"])
def test_last_row_wrong_count_blocks(span):
    assert blocks(span, ROW26, E2, 2)


def test_wrong_row_blocks():
    assert blocks("an average of 100 employees in 2025", ROW25, E2, 2)
    assert blocks("an average of 100 employees in 2024", ROW24, E2, 2)
    assert blocks("an average of 91 employees in 2026", ROW26, E2, 2)


@pytest.mark.xfail(strict=True, reason="pre-existing on main: exports on main too (re-check 4); needs the E-2 trim, T-307")
def test_wrong_column_blocks():
    assert blocks("a turnover band of 100", ROW26, E2, 2)


# ---- unit abbreviations (S293V-06)
@pytest.mark.parametrize("span", [pytest.param("and had 64 call-outs, averaging 22 minutes", marks=T306),
                                  "64 call-outs, 22 minutes average", "64 call-outs with a 22 min average"])
def test_min_abbreviation_exports(span):
    assert not blocks(span, CALL, E26, 26)


@pytest.mark.parametrize("span", ["and had 64 call-outs, averaging 22 hours", "and had 64 call-outs, averaging 23 minutes",
                                  "and had 65 call-outs, averaging 22 minutes", "and had 64 call-outs, averaging 22 hrs",
                                  "and had 64 call-outs, averaging 2 minutes", "and had 22 call-outs, averaging 64 minutes"])
def test_min_abbreviation_negatives_block(span):
    assert blocks(span, CALL, E26, 26)


_HRP = "| Task | Time | | --- | --- | | Induction | 3 hrs | Each visit takes 2 hr on site."


@T306
def test_hr_hrs_abbreviation_positive():
    assert not blocks("Induction takes 3 hours", "| Induction | 3 hrs |", _HRP, 5)
    assert not blocks("Each visit takes 2 hours on site", "Each visit takes 2 hr on site", _HRP, 5)


def test_hr_hrs_abbreviation():
    p = _HRP
    assert blocks("Induction takes 3 minutes", "| Induction | 3 hrs |", p, 5)
    assert blocks("Induction takes 4 hours", "| Induction | 3 hrs |", p, 5)


@T306
def test_norm_digit_bound_positive():
    assert "minutes" in cc._norm_words("average 22 min") and "minutes" in cc._norm_words("response 22mins")
    assert "hours" in cc._norm_words("duration 3 hrs")


def test_norm_digit_bound():
    assert "minutes" not in cc._norm_words("22 min") and "hours" not in cc._norm_words("3 hrs")   # no time evidence: unchanged
    assert "minutes" not in cc._norm_words("the min fee") and "hours" not in cc._norm_words("hr team")


# ---- review fixes (T-293g review C1/C2)
def depot(note, last="| HQ | 30 | 9 | open all year |"):
    return f"| Site | Staff | Vans | Note | | --- | --- | --- | --- | | Depot | 14 | 6 | {note} | {last}"


@pytest.mark.parametrize("note", ["- Closed in winter", "* Leased site", "+ Leased site", "## Leased site", "late 3"])
def test_c1_middle_row_marker_cell_stays_intact(note):
    q = f"| Depot | 14 | 6 | {note} |"
    p = depot(note)
    assert not blocks("The Depot has 14 staff", q, p, 7)
    assert blocks("The Depot has 6 staff", q, p, 7)
    assert blocks("The Depot has 14 vans", q, p, 7)
    assert any(u.strip(" |") == f"Depot | 14 | 6 | {note}" for u in cc._units(p))


def test_c1_minutes_wrong_column_both_shapes():
    p = "| Site | Response | Call-outs | Note | | --- | --- | --- | --- | | Depot | 22 min | 64 | - Late in winter |"
    assert blocks("Depot response of 64 minutes", "| Depot | 22 min | 64 | - Late in winter |", p, 8)
    p2 = "| Site | Response | Call-outs | Note | | --- | --- | --- | --- | | Depot | 22 min | 64 | - Late 3"
    assert blocks("Depot had 64 minutes response", "| Depot | 22 min | 64 |", p2, 8)


@T306
def test_c1_minutes_positive():
    p2 = "| Site | Response | Call-outs | Note | | --- | --- | --- | --- | | Depot | 22 min | 64 | - Late 3"
    assert not blocks("Depot response of 22 minutes", "| Depot | 22 min | 64 |", p2, 8)


def test_c1_final_row_without_closing_pipe_intact():
    us = cc._units("| A | B | | --- | --- | | 1 | - note")
    assert any(u.strip(" |") .startswith("1 | - note") for u in us)


@pytest.mark.parametrize("claim,quote,src", [
    ("Each shift needs 5 minutes of cover", "Each shift needs 5 min staff on site", "Each shift needs 5 min staff on site."),
    ("Shifts need 5 minutes", "Shifts need 5 min. staff per site", "Shifts need 5 min. staff per site."),
    ("Depot crews work 5 minutes", "| Depot | 5 min | 8 max |", "| Site | Crew | Max | | --- | --- | --- | | Depot | 5 min | 8 max |"),
    ("Orders of 500 minutes", "Orders of 500 min apply", "Orders of 500 min apply."),
    ("Our office has 3 hours cover", "Our office has 3 HR staff", "Our office has 3 HR staff."),
    ("The Depot office takes 3 hours", "| Depot | 3 HR | 10 ops |", "| Site | Staff | Ops | | --- | --- | --- | | Depot | 3 HR | 10 ops |"),
])
def test_c2_min_hr_senses_block(claim, quote, src):
    assert blocks(claim, quote, src, 9)


def test_c2_norm_unit():
    n = cc._norm_words
    assert "minutes" not in n("5 min staff") and "minutes" not in n("5 min. staff") and "minutes" not in n("£5 min")
    assert "minutes" not in n("| 5 min | 8 max |") and "minutes" not in n("min 5 min and max 8")
    assert "hours" not in n("3 HR staff") and "hours" not in n("3 hr staff")
    assert "minutes" not in n("22 min | 64")
    assert "minutes" not in n("Min 22 min and Min. 3 hr drivers") and "minutes" not in n("average 5 MIN")


# ---- re-check 1 critical 2: each row must block (BLOCK on main; unit handling stays main's)
_NOUNS = ["operatives", "drivers", "guards", "cleaners", "employees", "people", "officers", "visits", "vehicles", "sites"]
_C2_ROWS = ([("Each shift needs 5 minutes", f"Each shift needs 5 min {n} on site", f"Each shift needs 5 min {n} on site.") for n in _NOUNS]
            + [("Each shift needs 5 minutes", "Each shift needs 5 min. Operatives must be vetted", "Each shift needs 5 min. Operatives must be vetted."),
               ("Crew size is 5 minutes", "Crew size is 5 min. All crew are vetted", "Crew size is 5 min. All crew are vetted."),
               ("Crew size is 5 minutes", "Crew size is 5 min. Each is vetted", "Crew size is 5 min. Each is vetted."),
               ("Each shift needs 5 minutes", "Each shift needs 5 min", "Each shift needs 5 min\nstaff on site."),
               ("Each shift needs 5 minutes", "Each shift needs 5 min", "Each shift needs 5 min\noperatives on site."),
               ("Depot crews work 5 minutes", "| Depot | 5 min |", "| Site | Crew | | --- | --- | | Depot | 5 min |"),
               ("Orders of GBP 500 minutes", "Orders: GBP 500 min apply", "Orders: GBP 500 min apply."),
               ("A budget of 500 minutes", "A budget of 500 min applies", "A budget of 500 min applies."),
               ("Our office has 3 hours cover", "Our office has 3 hr staff", "Our office has 3 hr staff.")])


@pytest.mark.parametrize("claim,quote,src", _C2_ROWS)
def test_c2_recheck1_attack_rows_block(claim, quote, src):
    assert blocks(claim, quote, src, 9)


@T306
def test_c2_norm_unit_positive():
    n = cc._norm_words
    assert "hours" in n("wait 3 hr") and "minutes" in n("arrived in 22 min.") and "minutes" in n("| Response | | --- | | 22 min |")


@T306
def test_c2_allowlist_time_evidence_exports():
    assert not blocks("Crews arrived in 22 minutes", "Crews arrived in 22 min", "Crews arrived in 22 min.", 9)
    assert not blocks("Response is 22 minutes", "| Depot | 22 min |", "| Site | Response | | --- | --- | | Depot | 22 min |", 9)


# ---- re-check 2 (C2-a, C2-b) attack rows: "5 min" is a minimum of staff, never minutes; each must block (unit handling stays main's)
def _tbl(hdr, row):
    return f"| Site | {hdr} | | --- | --- | | Depot | {row} |"


_RC2_ROWS = [(c, s, s) for c, s in [
    ("Response team is 5 minutes", "64 call-outs, 5 min staff on call."),
    ("Response team is 5 minutes", "Response team: 5 min staff."),
    ("Response team needs 5 minutes", "Response team: 5 min staff."),
    ("Attendance is 5 minutes", "Attendance: 5 min staff per shift."),
    ("Wait staff of 5 minutes", "Wait staff: 5 min per shift."),
    ("Full-time staff of 5 minutes", "Full-time staff 5 min per site."),
    ("Timesheet staff 5 minutes", "Timesheets: 5 min staff."),
    ("Response staff 5 minutes", "Responsible: 5 min staff."),
    ("Arrival crew of 5 minutes", "Arrival crew of 5 min operatives."),
    ("Turnaround needs 5 minutes", "Turnaround needs 5 min staff."),
    ("Call-out teams of 5 minutes", "call-out teams of 5 min operatives."),
    ("Response averages 22 minutes", "64 call-outs, 22 min average; 5 min staff."),
    ("Staff on call is 5 minutes", "22 min average, 5 min staff on call."),
    ("Crew of 5 minutes", "Response time is good; crew of 5 min"),
    ("Crew of 5 minutes", "Response time is good - crew of 5 min"),
    ("Crew of 5 minutes", "Response time is good.Crew of 5 min"),
]] + [
    ("Response is 5 minutes", "| Depot | 5 min staff |", _tbl("Response", "5 min staff")),
    ("Depot response 5 minutes", "| Depot | 5 min staff |", _tbl("Response team", "5 min staff")),
    ("Depot response 5 minutes", "| Depot | 5 min |",
     "| Site | Staff | | --- | --- | | North | 4 min response | | South | 9 | | Depot | 5 min |"),
    ("Depot staff response 5 minutes", "| Depot | 5 min |",
     "| Site | Staff | | --- | --- | | North | 4 min response | | South | 9 | | Depot | 5 min |"),
]


@pytest.mark.parametrize("claim,quote,src", _RC2_ROWS)
def test_c2_recheck2_attack_rows_block(claim, quote, src):
    assert blocks(claim, quote, src, 9)


def test_c3_ragged_earlier_row_is_not_trimmed():
    # re-check 3: a table that is not exactly header-wide in every row is left alone (fail closed)
    p = "| Site | Staff | Note | | --- | --- | --- | | A | 1 | x | | B | 2 | | | C | 3 | y | - Accounts filed"
    assert not any(u.startswith("- Accounts filed") for u in cc._units(p))


def test_c3_well_formed_table_trims():
    p = "| Site | Staff | Note | | --- | --- | --- | | A | 1 | x | | C | 3 | y | - Accounts filed"
    us = cc._units(p)
    assert any(u.strip(" |") == "C | 3 | y" for u in us)
    assert any(u.startswith("- Accounts filed") for u in us)


MARKERS = ["- Closed in winter", "* Leased site", "+ Leased site", "## Leased site", "- see below"]
T1 = "| Year | Staff | | --- | --- | | 2025 | 40 | Sites below. "
SHAPES = {   # name -> passage builder (note) ; every one holds the real last row | Depot | 14 | 6 | {note} with staff=14, vans=6
    "sep3_under_4_final_nopipe": lambda n: f"| Site | Staff | Vans | Note | | --- | --- | --- | | HQ | 30 | 9 | open | | Depot | 14 | 6 | {n}",
    "sep3_under_4_ragged": lambda n: f"| Site | Staff | Vans | Note | | --- | --- | --- | | HQ | 30 | 9 | | Depot | 14 | 6 | {n}",
    "sep3_under_4_one_row": lambda n: f"| Site | Staff | Vans | Note | | --- | --- | --- | | Depot | 14 | 6 | {n}",
    "two_tables_dd": lambda n: T1 + f"| Site | Staff | Vans | Note | | -- | -- | -- | -- | | HQ | 30 | 9 | open | | Depot | 14 | 6 | {n}",
    "two_tables_d": lambda n: T1 + f"| Site | Staff | Vans | Note | | - | - | - | - | | HQ | 30 | 9 | open | | Depot | 14 | 6 | {n}",
    "two_tables_second_wider_sep3": lambda n: T1 + f"| Site | Staff | Vans | Note | | --- | --- | --- | | HQ | 30 | 9 | open | | Depot | 14 | 6 | {n}",
    "two_tables_second_nosep": lambda n: T1 + f"| Site | Staff | Vans | Note | | HQ | 30 | 9 | open | | Depot | 14 | 6 | {n}",
    "colon_sep": lambda n: f"| Site | Staff | Vans | Note | | :--- | :---: | ---: | :-: | | HQ | 30 | 9 | open | | Depot | 14 | 6 | {n}",
    "sep5": lambda n: f"| Site | Staff | Vans | Note | | --- | --- | --- | --- | --- | | HQ | 30 | 9 | open | | Depot | 14 | 6 | {n}",
    "prose_header_sep3": lambda n: f"Sites below. | Site | Staff | Vans | Note | | --- | --- | --- | | HQ | 30 | 9 | open | | Depot | 14 | 6 | {n}",
}


# T-361: these two exported wrong-column claims on main (no separator for the last table). They now block through the UNREADABLE-run reason
# (planclaims.UNREADABLE_REASON), NOT through a correct column reading: in `prose_header_sep3` the honest twin ("The Depot has 14 staff") blocks too.
# That is fail-closed on a genuinely ambiguous flat shape. If a later change reads these shapes properly they may export honest twins again:
# revisit the expectations then, do not just relax them.
PRE_EXISTING: set[str] = set()


@pytest.mark.parametrize("note", MARKERS)
@pytest.mark.parametrize("shape", [pytest.param(k, marks=pytest.mark.xfail(strict=True, reason="pre-existing on main")) if k in PRE_EXISTING else k
                                   for k in sorted(SHAPES)])
@pytest.mark.parametrize("claim", ["The Depot has 14 vans", "The Depot has 6 staff"])
def test_c3_wrong_column_blocks_in_every_shape(shape, note, claim):
    q = "| Depot | 14 | 6 |"
    assert blocks(claim, q, SHAPES[shape](note), 7)


@pytest.mark.parametrize("shape", sorted(SHAPES))
def test_c3_final_row_is_never_cut_in_half(shape):
    us = cc._units(SHAPES[shape]("- Closed in winter"))
    # the real last cell is never cut off its row, whatever the separator (narrow, foreign, none, wider or aligned)
    assert not any(u.startswith("- Closed in winter") for u in us)


# ---- re-check 4: a title/revision prelude with a digit or '#' before a 4-col header over a 3-cell separator must never export a wrong column
PRELUDES = ["Rev 2. ", "## Sites "]   # "Sites below. " (no digit, no #) exports on main too: pre-existing, strict xfail above
SEPS = ["| --- | --- | --- |", "| - | - | - |", "|:---|:---:|---:|"]
MIDDLES = {"ragged": "| HQ | 30 | 9 |", "empty_note": "| HQ | 30 | 9 | |", "two_ragged": "| HQ | 30 | 9 | | Lab | 8 | 2 |",
           "full": "| HQ | 30 | 9 | open |"}


@pytest.mark.parametrize("prelude", PRELUDES)
@pytest.mark.parametrize("sep", SEPS)
@pytest.mark.parametrize("mid", sorted(MIDDLES))
@pytest.mark.parametrize("note", MARKERS)
def test_recheck4_prelude_narrow_sep_wrong_column_blocks(prelude, sep, mid, note):
    p = f"{prelude}| Site | Staff | Vans | Note | {sep} {MIDDLES[mid]} | Depot | 14 | 6 | {note}"
    q = "| Depot | 14 | 6 |"
    assert blocks("The Depot has 14 vans", q, p, 7)
    assert not any(u.startswith(note[:1]) and "Depot" in u for u in cc._units(p))
