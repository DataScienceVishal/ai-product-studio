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
