"""T-293d: two generic claim-checker fixes. (1) The digits of a reference code ("CERT-DEMO-0002") are not a count. (2) A markdown
separator row (|---|---|) is not a table header; the unit before it is, trimmed to the row's width. Every example is invented here.
Offline, no model call."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import claimcheck as cc  # noqa: E402

CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
QUOTE = "holds ISO 9001 certification"


def item(span, verdict="supported", kind="factual", cited=(), quote=None):
    return cc.ClaimItem(span=span, kind=kind, cited_ids=list(cited), verdict=verdict, evidence_quote=quote, reason=None)


CL = item(CITED, cited=[1], quote=QUOTE)


def blocks(draft, claims, passages):
    return cc.blocking(cc.apply_rules(draft, claims, passages, set()))


def run(claim, quote, passage):
    return blocks(CITED + " " + claim, [CL, item(claim, cited=[2], quote=quote)], {1: P1, 2: passage})


# ---- 1: reference-code digits are not a count
CERT_ROW = "| Safe Handling (basic) | CERT-DEMO-0002 | Demo Assessor Ltd (fictional) | 4 September 2026 | 3 September 2027 |"


def test_ref_code_digits_are_not_a_count():
    assert cc._counts_ok_in("We hold safe handling, certificate CERT-DEMO-0002, valid to 3 September 2027", CERT_ROW)
    claim = "We hold Safe Handling, certificate CERT-DEMO-0002, valid to 3 September 2027 [E-2]."
    assert not run(claim, CERT_ROW, CERT_ROW)


@pytest.mark.parametrize("claim", [
    "We hold Safe Handling, certificate CERT-DEMO-0003, valid to 3 September 2027 [E-2].",      # wrong certificate number
    "We hold Safe Handling, certificate CERT-DEMO-0002, valid to 3 September 2028 [E-2].",      # wrong date
    "We hold Safe Handling, certificate CERT-DEMO-2002, valid to 3 September 2027 [E-2].",      # digits altered
    "We hold Safe Handling, certificate CERT-DEMO-0002 for 40 sites, valid to 3 September 2027 [E-2]."])   # invented count
def test_ref_code_invented_variants_block(claim):
    assert run(claim, CERT_ROW, CERT_ROW)


def test_real_count_beside_a_ref_code_stays_fail_closed():
    src = "Contract CERT-DEMO-0002 covers 14 staff in 2025/2026 across 3 depots."
    assert not cc._counts_ok_in("We have 3 staff", src)   # 3 belongs to depots
    assert cc._counts_ok_in("We have 14 staff", src)


# ---- 2: separator row is not the header
COLLAPSED = ("# Hartley KPI 2025/26 **Document ref:** HF-KPI-26 | **Date:** 22 April 2026 | Contract | Audit score | Complaints | "
             "Shifts / cuts delivered | Contract value | | --- | --- | --- | --- | --- | "
             "| Eastvale offices (cleaning) | 93.1% | 16 | 100% of scheduled shifts | £412,000 | "
             "| Marlowe Fen leisure centre (security) | 91.0% | 0 conduct, 4 other | {shifts} | £168,000 |")
NEWLINE = ("| Contract | Audit score | Complaints | Shifts delivered | Contract value |\n| --- | --- | --- | --- | --- |\n"
           "| Eastvale offices (cleaning) | 93.1% | 16 | 100% of scheduled shifts | £412,000 |\n"
           "| Marlowe Fen leisure centre (security) | 91.0% | 0 conduct, 4 other | {shifts} | £168,000 |")
ROWQ = "| Marlowe Fen leisure centre (security) | 91.0% | 0 conduct, 4 other | {shifts} | £168,000 |"
TPLS = pytest.mark.parametrize("tpl", [COLLAPSED, NEWLINE], ids=["collapsed-glued-title", "newline-separator"])


@TPLS
def test_score_cell_is_not_a_partial_beside_separator(tpl):
    passage = tpl.format(shifts="100% of shifts staffed")
    claim = "At Marlowe Fen the audit score was 91.0% and 100% of shifts staffed [E-2]."
    assert not run(claim, ROWQ.format(shifts="100% of shifts staffed"), passage)
    assert not cc.partial_count_missing("and 100% of shifts staffed", passage)


@TPLS
def test_true_partial_claimed_as_100_blocks(tpl):
    passage = tpl.format(shifts="96% of shifts staffed")
    claim = "At Marlowe Fen 100% of shifts staffed [E-2]."
    assert run(claim, ROWQ.format(shifts="96% of shifts staffed"), passage)
    assert cc.partial_count_missing("100% of shifts staffed", passage)


@TPLS
def test_wrong_percentage_beside_real_table_blocks(tpl):
    passage = tpl.format(shifts="100% of shifts staffed")
    claim = "At Marlowe Fen the audit score was 93.0% and 100% of shifts staffed [E-2]."
    assert run(claim, ROWQ.format(shifts="100% of shifts staffed"), passage)


def test_partial_in_the_claimed_column_still_blocks_with_separator():
    t = "| Site | Shifts staffed | Audit score |\n| --- | --- | --- |\n| Eastvale | 93.1% of shifts staffed | 100% |"
    assert cc.partial_count_missing("100% of shifts staffed", t)


# ---- 3: T-293d review C1/S1: a bare table-cell figure binds to its column header; reference-code digits are skipped only when
# every counted figure is backed by its own noun (reviews/T-293d-review.md). Every row is invented.
TBL = "| Contract | Ref | Vehicles | Staff |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | 30 |"
TROW = TBL.splitlines()[2]
TBL2 = "| Contract | Vehicles | Staff |\n| --- | --- | --- |\n| Eastvale | 12 | 30 |\n| Northgate | 30 | 12 |"
C1P = "Contract REF-0042 covers 12 vehicles and 30 staff."
FLAT = "Eastvale REF-0042 12 30"

MUST_BLOCK = [
    ("Eastvale (REF-0042) runs 30 vehicles [E-2].", TROW, TBL),
    ("Eastvale REF-0042 runs 30 vehicles [E-2].", TROW, TBL),
    ("Eastvale (REF-0042) employs 12 staff [E-2].", TROW, TBL),
    ("Eastvale (REF-0042) has 12 staff [E-2].", TROW, TBL),
    ("Under REF-0042 Eastvale has 30 vehicles and 12 staff [E-2].", TROW, TBL),
    ("Eastvale runs 30 vehicles [E-2].", TROW, TBL),
    ("Eastvale runs 30 vehicles [E-2].", TBL, TBL),
    ("Eastvale (REF-0042) runs 30 vehicles [E-2].", FLAT, FLAT),
    ("We operate REF-0042 vehicles under contract REF-0042 [E-2].", C1P, C1P),
    ("Eastvale runs 30 vehicles [E-2].", "| Eastvale | 12 | 30 |", TBL2),
    ("Northgate employs 30 staff [E-2].", "| Northgate | 30 | 12 |", TBL2),
]
HONEST = [
    ("Eastvale (REF-0042) runs 12 vehicles [E-2].", TROW, TBL),
    ("Eastvale runs 12 vehicles and employs 30 staff [E-2].", TROW, TBL),
    ("Eastvale has 30 staff [E-2].", TBL, TBL),
    ("Northgate runs 30 vehicles [E-2].", "| Northgate | 30 | 12 |", TBL2),
    ("Eastvale has 12 vehicles [E-2].", "| Eastvale | 12 | 30 |", TBL2),
    ("Contract REF-0042 covers 12 vehicles [E-2].", C1P, C1P),
]


# re-check 6: honest, but "and employs ..." after the header is not on the exact-header allowlist (", " + clause only), so the ref-code
# path no longer backs the figure (it stays weak, as on main). Accepted over-block; moved out of HONEST.
OVERBLOCK6 = [
    ("Eastvale (REF-0042) runs 12 vehicles and employs 30 staff [E-2].", TROW, TBL),
]


def _alone(claim, quote, passage):
    c = claim.replace("[E-2]", "[E-1]")
    return blocks(c, [item(c, cited=[1], quote=quote)], {1: passage})


@pytest.mark.parametrize("claim,quote,passage", MUST_BLOCK)
def test_wrong_column_or_ref_count_blocks(claim, quote, passage):
    assert run(claim, quote, passage)
    assert _alone(claim, quote, passage)


@pytest.mark.parametrize("claim,quote,passage", OVERBLOCK6)
def test_recheck6_accepted_overblock(claim, quote, passage):
    assert run(claim, quote, passage)
    assert _alone(claim, quote, passage)


@pytest.mark.parametrize("claim,quote,passage", HONEST)
def test_right_column_exports(claim, quote, passage):
    assert not run(claim, quote, passage)
    assert not _alone(claim, quote, passage)


def test_column_fit_unit():
    s = "Eastvale runs 30 vehicles"
    m = next(cc._NUM.finditer(s))
    assert cc._column_fit(m, TBL, TROW) == "wrong"
    s2 = "Eastvale employs 30 staff"
    assert cc._column_fit(next(cc._NUM.finditer(s2)), TBL, TROW) == "right"
    s3 = "Eastvale has 30 of them"
    assert cc._column_fit(next(cc._NUM.finditer(s3)), TBL, TROW) is None


# ---- 4: T-293d re-check 1 (reviews/T-293d-review.md): with a reference code in the claim, a bare-cell figure is backed only by the
# code's own row, in the one column its own noun names, cells by position. Rows from reviews/T-293d-attack-r1.py (invented).
M4 = "| Contract | Ref | Vehicles | Staff |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | 30 |\n| Northgate | REF-0099 | 30 | 12 |"
M4_FLAT = "| Contract | Ref | Vehicles | Staff | | --- | --- | --- | --- | | Eastvale | REF-0042 | 12 | 30 | | Northgate | REF-0099 | 30 | 12 |"
TOT = "| Contract | Ref | Vehicles | Total staff |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | 30 |"
OWN = "| Contract | Ref | Owned vehicles | Hired vehicles |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | 30 |"
R1_BLOCK = [
    # re-check 3 (reviews/T-293d-attack-r3.py rows 1-3, 11, 12, 14, 15): a modifier taken as the head noun must not pick a column
    ("Eastvale (REF-0042) runs 30 hired staff 12 owned vehicles [E-2].", OWN, OWN),
    ("Eastvale (REF-0042) runs 30 hired staff, 12 owned vehicles [E-2].", OWN, OWN),
    ("Eastvale (REF-0042) runs 30 hired staff and 12 owned vehicles [E-2].", OWN, OWN),
    ("Eastvale (REF-0042) runs 12 vehicles and vehicles, 30 in total [E-2].", TOT, TOT),
    ("Eastvale (REF-0042) runs 12 owned and staff 30 hired [E-2].", OWN, OWN),
    ("Eastvale (REF-0042) staff hired 30 [E-2].", OWN, OWN),
    ("Eastvale (REF-0042) staff: 30 hired [E-2].", OWN, OWN),
    # re-check 2 C3: a modifier or another claim word must not select the column
    ("Eastvale (REF-0042) runs vehicles, 30 in total [E-2].", TOT, TOT),
    ("Eastvale (REF-0042) runs 30 hired staff [E-2].", OWN, OWN),
    # row 29: every word of the head-noun run must be in the column header
    ("Eastvale (REF-0042) runs 30 hired staff vehicles [E-2].", OWN, OWN),
    ("Eastvale (REF-0042) runs 30 hired depot vehicles [E-2].", OWN, OWN),
    ("Eastvale (REF-0042) runs 30 hired staff owned vehicles [E-2].", OWN, OWN),
    ("Eastvale (REF-0042) runs 12 owned fleet vehicles [E-2].", OWN, OWN),
    ("Eastvale (REF-0042) has 12 hired vehicles [E-2].", OWN, OWN),
    ("Eastvale (REF-0042) runs 30 vehicles [E-2].", M4, M4),
    ("Eastvale (REF-0042) runs 30 vehicles [E-2].", M4_FLAT, M4_FLAT),
    ("Eastvale (REF-0042) employs 12 staff [E-2].", M4, M4),
    ("Northgate (REF-0099) runs 12 vehicles [E-2].", M4, M4),
    ("Eastvale (REF-0099) runs 30 vehicles [E-2].", M4, M4),
    ("Eastvale (REF-0042) vehicle count: 30 [E-2].", M4, M4),
    ("REF-0042 vehicles at Eastvale total 30 [E-2].", M4, M4),
    ("Eastvale (REF-0042) runs 12 vehicles and 12 staff [E-2].", M4, M4),
    ("Eastvale (REF-0042) employs 30 staff [E-2].", "| # | Contract | Vehicles | Staff |\n| --- | --- | --- | --- |\n| 1 | Eastvale REF-0042 | 30 | |",
     "| # | Contract | Vehicles | Staff |\n| --- | --- | --- | --- |\n| 1 | Eastvale REF-0042 | 30 | |"),
]
R1_HONEST = [
    ("Eastvale (REF-0042) has 30 hired vehicles [E-2].", OWN, OWN),   # two columns hold "vehicles": the one with more claim words
    ("Eastvale (REF-0042) has 12 owned vehicles [E-2].", OWN, OWN),
    ("Eastvale (REF-0042) employs 30 total staff [E-2].", TOT, TOT),
    ("Eastvale (REF-0042) runs 12 vehicles [E-2].", M4, M4),
    ("Eastvale (REF-0042) runs 12 vehicles [E-2].", M4_FLAT, M4_FLAT),
    ("Northgate (REF-0099) runs 30 vehicles [E-2].", M4, M4),
    ("Eastvale (REF-0042) employs 30 staff [E-2].", M4, M4),
]


@pytest.mark.parametrize("claim,quote,passage", R1_BLOCK)
def test_recheck1_ref_rows_block(claim, quote, passage):
    assert run(claim, quote, passage)
    assert _alone(claim, quote, passage)


@pytest.mark.parametrize("claim,quote,passage", R1_HONEST)
def test_recheck1_ref_rows_honest(claim, quote, passage):
    assert not run(claim, quote, passage)
    assert not _alone(claim, quote, passage)


def test_recheck1_code_is_matched_whole():
    t = "| Contract | Ref | Vehicles | Staff |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 30 | 12 |\n| Northgate | REF-004 | 12 | 30 |"
    assert run("Northgate (REF-004) runs 30 vehicles [E-2].", t, t)   # 30 is REF-0042's vehicles, not REF-004's
    assert not run("Northgate (REF-004) runs 12 vehicles [E-2].", t, t)


def _t(h3, h4):
    return f"| Contract | Ref | {h3} | {h4} |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | 30 |"


R4_T = _t("Vehicles", "Staff")
R4_NONH = _t("Vehicles", "Non-hired vehicles")
R4_PLAN = _t("Owned vehicles", "Planned hired vehicles")
R4_PREV = _t("Owned vehicles", "Previous hired vehicles")
R4_SUB = _t("Owned vehicles", "Sub-contracted vehicles")
# re-check 4 (reviews/T-293d-attack-r4.py): invented qualifiers on the claim side before the figure, on the header side, or behind a
# linking word. Each blocked on main and exported on 04fc496e.
R4_BLOCK = [
    ("Eastvale (REF-0042) hired staff 30 [E-2].", R4_T),
    ("Eastvale (REF-0042) agency staff 30 [E-2].", R4_T),
    ("Eastvale (REF-0042) has part-time staff of 30 [E-2].", R4_T),
    ("Eastvale (REF-0042) runs electric hired vehicles 30 [E-2].", OWN),
    ("Eastvale (REF-0042) staff hired vehicles 30 [E-2].", OWN),
    ("Eastvale (REF-0042) drivers: 30 in hired vehicles [E-2].", OWN),
    ("Eastvale (REF-0042) employs 30 on hired vehicles [E-2].", OWN),
    ("Eastvale (REF-0042) staff work 30 across hired vehicles [E-2].", OWN),
    ("Eastvale (REF-0042) charges 30 per hired vehicle [E-2].", OWN),
    ("Eastvale (REF-0042) cut 30 from hired vehicles [E-2].", OWN),
    ("Eastvale (REF-0042) runs 30 under hired vehicles [E-2].", OWN),
    ("Eastvale (REF-0042) runs 30 hired vehicles than owned [E-2].", OWN),
    ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", R4_NONH),
    ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", R4_PLAN),
    ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", R4_PREV),
    ("Eastvale (REF-0042) runs 30 sub vehicles [E-2].", R4_SUB),
]
# honest rows the fail-closed rule now over-blocks (accepted by the reviewer: over-blocking is allowed; none were in R1_HONEST)
R4_OVERBLOCK = [
    ("Eastvale (REF-0042) hired vehicles 30 [E-2].", OWN),
    ("Eastvale (REF-0042) employs staff of 30 [E-2].", R4_T),
    ("Eastvale (REF-0042) has 30 sub-contracted vehicles and 12 owned vehicles [E-2].", R4_SUB),
]
R4_HONEST = [
    ("Eastvale (REF-0042) runs 30 sub-contracted vehicles [E-2].", R4_SUB),   # re-check 6: the exact header, now backed (was an over-block)
    ("Eastvale (REF-0042) has 30 of its hired vehicles [E-2].", OWN),
    ("Eastvale (REF-0042) has 30 hired vehicles [E-2].", OWN),
    ("Eastvale (REF-0042) has 30 non-hired vehicles [E-2].", R4_NONH),
]


@pytest.mark.parametrize("claim,t", R4_BLOCK + R4_OVERBLOCK)
def test_recheck4_blocks(claim, t):
    assert run(claim, t, t)
    assert _alone(claim, t, t)


@pytest.mark.parametrize("claim,t", R4_HONEST)
def test_recheck4_honest(claim, t):
    assert not run(claim, t, t)
    assert not _alone(claim, t, t)


# ---- re-check 5/6 (reviews/T-293d-attack-r5.py): the ref-code path is a fail-closed allowlist. A figure is backed only when the raw text
# right after it is exactly the column header's full text (optional "of"/"of its"/"of the", then the end of the sentence or ", " + a clause
# with no figure). Every row is invented: each blocked on main, and all but r5 7/11/13/24/28 exported on 486729cf.
R5_OWN = OWN
R5_T = _t("Vehicles", "Staff")
R5_BLOCK = [
    ("Eastvale (REF-0042) employs 30 (on hired vehicles) [E-2].", OWN),                    # r5 1
    ("Eastvale (REF-0042) employs 30 - on hired vehicles [E-2].", OWN),                    # r5 2
    ("Eastvale (REF-0042) employs 30 — in hired vehicles [E-2].", OWN),               # r5 3
    ("Eastvale (REF-0042) employs 30 , for hired vehicles [E-2].", OWN),                   # r5 4
    ("Eastvale (REF-0042) employs 30 \"on\" hired vehicles [E-2].", OWN),                  # r5 5
    ("Eastvale (REF-0042) charges 30 – by hired vehicle [E-2].", OWN),                # r5 6
    ("Eastvale (REF-0042) employs 30 ... on hired vehicles [E-2].", OWN),                  # r5 7
    ("Eastvale (REF-0042) employs 30 (with hired vehicles) [E-2].", OWN),                  # r5 8
    ("Eastvale (REF-0042) runs 30 owned vehicles [E-2].", _t("Hired vehicles", "Not owned vehicles")),     # r5 11
    ("Eastvale (REF-0042) runs 30 owned vehicles [E-2].", _t("Hired vehicles", "Not-owned vehicles")),     # r5 12
    ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", _t("Owned vehicles", "Not hired vehicles")),     # r5 13
    ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", _t("Owned vehicles", "Once-hired vehicles")),    # r5 14
    ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", _t("Owned vehicles", "Once hired vehicles")),    # r5 15
    ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", _t("Owned vehicles", "All but hired vehicles")),  # r5 16
    ("Eastvale (REF-0042) runs 30 staff vehicles [E-2].", _t("Vehicles", "Staff per vehicle")),            # r5 17
    ("Eastvale (REF-0042) has 30 staff vehicles [E-2].", _t("Vehicles", "Staff per vehicle")),             # r5 18
    ("Eastvale (REF-0042) employs 30 training staff [E-2].", _t("Vehicles", "Trained staff")),             # r5 19
    ("Eastvale (REF-0042) employs 30 planning staff [E-2].", _t("Vehicles", "Planned staff")),             # r5 20
    ("Eastvale (REF-0042) employs 30 staff per shift [E-2].", R5_T),                       # r5 21
    ("Eastvale (REF-0042) employs 30 staff each week [E-2].", R5_T),                       # r5 22
    ("Eastvale (REF-0042) employs 30 staff from agencies [E-2].", R5_T),                   # r5 23
    ("Eastvale (REF-0042) employs 30 staff, all agency [E-2].", R5_T),                     # r5 24
    ("Eastvale (REF-0042) employs 30 staff over two shifts [E-2].", R5_T),                 # r5 25
    ("Eastvale (REF-0042) employs 30 staff or more [E-2].", R5_T),                         # r5 26
    ("Eastvale (REF-0042) runs 12 vehicles under five years old [E-2].", R5_T),            # r5 27
    ("Eastvale (REF-0042) runs 12 vehicles but none diesel [E-2].", R5_T),                 # r5 28
    ("Eastvale (REF-0042) runs 12 vehicles after the merger [E-2].", R5_T),                # r5 29
    ("Eastvale (REF-0042) runs 30 hired vehicles if needed [E-2].", OWN),                  # r5 30
    ("Eastvale (REF-0042) runs 30 hired vehicles during peaks [E-2].", OWN),               # r5 31
    ("Eastvale (REF-0042) runs 30 hired vehicles since the tender [E-2].", OWN),           # r5 32
]
# honest rows that are on the allowlist: still exported
R5_HONEST = [
    ("Eastvale (REF-0042) runs 30 hired vehicles [E-2].", OWN),
    ("Eastvale (REF-0042) employs 30 staff [E-2].", R5_T),
    ("Eastvale (REF-0042) runs 30 of its hired vehicles [E-2].", OWN),
    ("Eastvale (REF-0042) runs 30 HIRED vehicle [E-2].", OWN),
]


@pytest.mark.parametrize("claim,t", R5_BLOCK)
def test_recheck5_allowlist_blocks(claim, t):
    assert run(claim, t, t)
    assert _alone(claim, t, t)


# honest but not on the allowlist: accepted over-blocks (stay weak, as on main)
R5_OVERBLOCK = [
    ("Eastvale (REF-0042) employs 30 staff, as the depot grew [E-2].", R5_T),   # re-check 7: the ", clause" tail is dropped
    ("Eastvale (REF-0042) runs 30 the hired vehicles [E-2].", OWN),
    ("Eastvale (REF-0042) employs 30 staff at its depot [E-2].", R5_T),
    ("Eastvale (REF-0042) runs 30 hired vehicles (all diesel-free) [E-2].", OWN),
]


@pytest.mark.parametrize("claim,t", R5_OVERBLOCK)
def test_recheck6_allowlist_overblocks(claim, t):
    assert run(claim, t, t)


@pytest.mark.parametrize("claim,t", R5_HONEST)
def test_recheck5_allowlist_honest(claim, t):
    assert not run(claim, t, t)
    assert not _alone(claim, t, t)


# ---- re-check 6/7 (reviews/T-293d-attack-r6.py): the left half of the allowlist (subject + one fixed verb right before the figure), no
# trailing clause, plural by adding s/es only. Every row is invented. r6 37, 52-54 (exported on main too, pre-existing) are left out.
def _tab(h3, h4, a="12", b="30"):
    return f"| Contract | Ref | {h3} | {h4} |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | {a} | {b} |"


R6_BLOCK = [
    ('Eastvale (REF-0042) employs 30 staff, or more [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 1
    ('Eastvale (REF-0042) employs 30 staff, or more.', _tab('Vehicles', 'Staff', '12', '30')),   # r6 2
    ('Eastvale (REF-0042) employs 30 staff, if needed [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 3
    ('Eastvale (REF-0042) employs 30 staff, rising to forty [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 4
    ('Eastvale (REF-0042) employs 30 staff, plus twelve agency drivers [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 5
    ('Eastvale (REF-0042) employs 30 staff, all of them agency workers [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 6
    ('Eastvale (REF-0042) employs 30 staff, per shift [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 7
    ('Eastvale (REF-0042) employs 30 staff, each week [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 8
    ('Eastvale (REF-0042) runs 30 hired vehicles, all electric [E-2].', _tab('Owned vehicles', 'Hired vehicles', '12', '30')),   # r6 9
    ('Eastvale (REF-0042) runs 30 hired vehicles, at most [E-2].', _tab('Owned vehicles', 'Hired vehicles', '12', '30')),   # r6 10
    ('Eastvale (REF-0042) runs 30 hired vehicles, double the owned fleet [E-2].', _tab('Owned vehicles', 'Hired vehicles', '12', '30')),   # r6 11
    ('Eastvale (REF-0042) employs 30 staff, though not in 2019 [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 12
    ('Eastvale (REF-0042) employs 30 staff, a third of them trained in first aid [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 13
    ('Eastvale (REF-0042) employs 30 staff, none of whom are drivers; it runs twelve vans [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 14
    ('Eastvale (REF-0042) employs over 30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 15
    ('Eastvale (REF-0042) employs up to 30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 16
    ('Eastvale (REF-0042) employs at least 30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 17
    ('Eastvale (REF-0042) employs fewer than 30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 18
    ('Eastvale (REF-0042) employs nearly 30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 19
    ('Eastvale (REF-0042) employs more than 30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 20
    ('Eastvale (REF-0042) no longer employs 30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 21
    ('Eastvale (REF-0042) will employ 30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 22
    ('Eastvale (REF-0042) employs agency 30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 23
    ('Eastvale (REF-0042) employs twice 30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 24
    ('Eastvale (REF-0042) employs >30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 25
    ('Eastvale (REF-0042) employs ~30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 26
    ('Eastvale (REF-0042) employs 12–30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 27
    ('Eastvale (REF-0042) employs +30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 28
    ('Eastvale (REF-0042) employs 30 staff) or more [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 29
    ('Eastvale (REF-0042) (employs 30 staff), rising [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 30
    ('Eastvale (REF-0042) employs 30 staff), or more [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 31
    ('Eastvale (REF-0042) employs (30 staff or more) [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 32
    ('Eastvale (REF-0042) employs 30 staff (or more) [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 33
    ('Eastvale (REF-0042) runs 30 not-hired vehicles [E-2].', _tab('Hired vehicles', 'Not-owned vehicles', '12', '30')),   # r6 34
    ('Eastvale (REF-0042) runs 30 Not-Owned Vehicle [E-2].', _tab('Hired vehicles', 'Not-owned vehicles', '12', '30')),   # r6 35
    ('Eastvale (REF-0042) runs 30 owned vehicles [E-2].', _tab('Hired vehicles', 'Not-owned vehicles', '12', '30')),   # r6 36
    ('Eastvale (REF-0042) has 30 staff, per vehicle [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 38
    ('Eastvale (REF-0042) holds 30 clas [E-2].', _tab('Vehicles', 'Class', '12', '30')),   # r6 39
    ('Eastvale (REF-0042) covers 30 sites, across the county [E-2].', _tab('Vehicles', 'Site', '12', '30')),   # r6 40
    ('Eastvale (REF-0042) runs 30 hired-vehicles [E-2].', _tab('Owned vehicles', 'Hired vehicles', '12', '30')),   # r6 41
    ('Eastvale (REF-0042) runs 30 hired  vehicles, or more [E-2].', _tab('Owned vehicles', 'Hired vehicles', '12', '30')),   # r6 42
    ('Eastvale (REF-0042) has 30 of its staff, on leave [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 43
    ('Eastvale (REF-0042) lost 30 of its staff [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 44
    ('Eastvale (REF-0042) has 30 of the staff, or fewer [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 45
    ('Eastvale (REF-0042) runs 30 of its hired vehicles, rarely [E-2].', _tab('Owned vehicles', 'Hired vehicles', '12', '30')),   # r6 46
    ('Eastvale (REF-0042) runs 30 of hired vehicles, or more [E-2].', _tab('Owned vehicles', 'Hired vehicles', '12', '30')),   # r6 47
    ('Eastvale (REF-0042) cut 30 of its hired vehicles [E-2].', _tab('Owned vehicles', 'Hired vehicles', '12', '30')),   # r6 48
    ('Eastvale (REF-0042) employs 30 staff and 30 staff, or more [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 49
    ('Eastvale (REF-0042) employs 30 staff; 30 staff, or more, are agency [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 50
    ('Eastvale (REF-0042) employs 30 staff, rising to 30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 51
    ('Eastvale (REF-0042) employs 30 staff, or more! [E-2]', _tab('Vehicles', 'Staff', '12', '30')),   # r6 55
    ('Eastvale (REF-0042) employs 30 staff, or more; most agency [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 56
    ('Eastvale (REF-0042) employs 30 staff, i.e. more than the owned fleet [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r6 57
]


@pytest.mark.parametrize("claim,t", R6_BLOCK)
def test_recheck6_left_half_and_tail_block(claim, t):
    assert run(claim, t, t)
    assert _alone(claim, t, t)


R6_HONEST = [
    ("Eastvale (REF-0042) employs 30 staff [E-2].", _tab("Vehicles", "Staff")),
    ("Eastvale (REF-0042) has 12 of the vehicles [E-2].", _tab("Vehicles", "Staff")),
    ("Eastvale (REF-0042) covers 30 sites [E-2].", _tab("Vehicles", "Site")),
    ("Eastvale (REF-0042) holds 30 class [E-2].", _tab("Vehicles", "Class")),
]


@pytest.mark.parametrize("claim,t", R6_HONEST)
def test_recheck6_honest(claim, t):
    assert not run(claim, t, t)
    assert not _alone(claim, t, t)


# ---- re-check 7 (reviews/T-293d-attack-r7.py): the text before the figure must be, from the claim or sentence start,
# "<Name> (<CODE>) <verb> " or "<Name> <verb> " with the code's own row name; the tail takes ")" only after an unclosed "(".
R7_BLOCK = [
    ('Eastvale (REF-0042) No-longer employs 30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r7 6
    ('Eastvale (REF-0042) partner X runs 30 hired vehicles [E-2].', _tab('Owned vehicles', 'Hired vehicles', '12', '30')),   # r7 10
    ('Eastvale (REF-0042) (formerly) employs 30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r7 11
    ('Eastvale (REF-0042) (not) employs 30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r7 12
    ('Eastvale (REF-0042) (in future) has 30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r7 15
    ('If Eastvale (REF-0042) runs 30 hired vehicles [E-2].', _tab('Owned vehicles', 'Hired vehicles', '12', '30')),   # r7 17
    ('It is false that Eastvale (REF-0042) runs 30 hired vehicles [E-2].', _tab('Owned vehicles', 'Hired vehicles', '12', '30')),   # r7 18
    ('Next year Eastvale (REF-0042) employs 30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r7 22
    ('Eastvale (REF-0042) runs 30 vehicleses [E-2].', _tab('Staff', 'Vehicles', '12', '30')),   # r7 42
    ('Eastvale (REF-0042) employs 30 staff) [E-2].', _tab('Vehicles', 'Staff', '12', '30')),   # r7 44
]


@pytest.mark.parametrize("claim,t", R7_BLOCK)
def test_recheck7_anchored_lead_blocks(claim, t):
    assert run(claim, t, t)
    assert _alone(claim, t, t)


# ---- re-check 8 (reviews/T-293d-attack-r8.py): on the ref path the tail runs to the end of the claim, the cell is the bare unsigned
# figure, the subject name is cells[0] or a header that is exactly "Contract" / "Contract name", the lead is anchored at \A only.
_T8 = _tab('Vehicles', 'Staff', '12', '30')
_OWN8 = _tab('Owned vehicles', 'Hired vehicles', '12', '30')
R8_BLOCK = [
    ('Eastvale (REF-0042) employs 30 staff.[E-2] Or more.', _T8),   # r8 29
    ('Eastvale (REF-0042) employs 30 staff [E-2]. or more.', _T8),   # r8 30
    ('Eastvale (REF-0042) employs 30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '–30')),   # r8 67
    ('Eastvale (REF-0042) employs 30 staff [E-2].', _tab('Vehicles', 'Staff', '12', '- 30')),   # r8 68
    ('Acme Agency (REF-0042) employs 30 staff [E-2].', _tab('Contractor', 'Staff', 'Acme Agency', '30')),   # r8 71
    ('Terminated (REF-0042) employs 30 staff [E-2].', _tab('Contract status', 'Staff', 'Terminated', '30')),   # r8 72
    ('Acme (REF-0042) employs 30 staff [E-2].', _tab('Contracting partner', 'Staff', 'Acme', '30')),   # r8 73
    ('Lost (REF-0042) runs 30 vehicles [E-2].', _tab('Contract outcome', 'Vehicles', 'Lost', '30')),   # r8 74
    ('Formerly; Eastvale (REF-0042) employs 30 staff [E-2].', _T8),   # r8 75
    ('In future; Eastvale (REF-0042) employs 30 staff [E-2].', _T8),   # r8 76
    ('If it wins; Eastvale (REF-0042) employs 30 staff [E-2].', _T8),   # r8 77
    ('Hypothetically; Eastvale (REF-0042) employs 30 staff [E-2].', _T8),   # r8 78
    ('Not so; Eastvale (REF-0042) employs 30 staff [E-2].', _T8),   # r8 79
    ('Until last year; Eastvale (REF-0042) runs 30 hired vehicles [E-2].', _OWN8),   # r8 81
]


@pytest.mark.parametrize("claim,t", R8_BLOCK)
def test_recheck8_ref_path_fails_closed(claim, t):
    assert run(claim, t, t)
    assert _alone(claim, t, t)


# ---- re-check 9 (reviews/T-293d-attack-r9.py): the first column names the contract only under an empty / contract / client / project / name header.
R9_BLOCK = [
    ('Terminated (REF-0042) employs 30 staff [E-2].', "| Status | Ref | Vehicles | Staff |\n| --- | --- | --- | --- |\n| Terminated | REF-0042 | 12 | 30 |"),   # r9 2
    ('Acme Agency (REF-0042) employs 30 staff [E-2].', "| Subcontractor | Ref | Vehicles | Staff |\n| --- | --- | --- | --- |\n| Acme Agency | REF-0042 | 12 | 30 |"),   # r9 3
]


@pytest.mark.parametrize("claim,t", R9_BLOCK)
def test_recheck9_first_column_must_be_a_name(claim, t):
    assert run(claim, t, t)
    assert _alone(claim, t, t)
