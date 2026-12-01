"""T-271b (fallback for T-271): T-268 review findings 2-4 and 6 only. Finding 1 (honest headings) is NOT ported: headings with listed
words fail closed exactly as on main. Every example is invented for this task."""
from __future__ import annotations

import re
import time

import pytest

from app.tender import claimcheck as cc

PASSAGES = {1: "All operatives are trained to BICSc standards before they start work."}
_CL = "Our staff are trained to BICSc standards [E-1]."
CL = cc.ClaimItem(span="Our staff are trained to BICSc standards", kind="factual", cited_ids=[1], verdict="supported",
                  evidence_quote="trained to BICSc standards", reason=None)
LOW = cc.ClaimItem(span="our staff are trained to BICSc standards", kind="factual", cited_ids=[1], verdict="supported",
                   evidence_quote="trained to BICSc standards", reason=None)


def run(draft, claim=CL):
    return cc.apply_rules(draft, [claim], PASSAGES, set())


def partial(out):
    return [c for c in out if "part of this sentence" in (c.reason or "")]


def test_f6_staffing_case_blocks_through_the_clause_check_not_only_the_fact_trigger():
    # "Staffing" alone is only a heading; the second line is the commitment, and the reason names it
    out = run(f"Staffing - Price freeze for the contract term\n{_CL}")
    assert partial(out) and "Price freeze" in partial(out)[0].reason


@pytest.mark.parametrize("draft", [
    f"Pricing (frozen for three years) - {_CL}",
    f"Response (two hours): {_CL}",
    f"Response (within 45 minutes)\n{_CL}",
    f"{_CL[:-1].replace(' [E-1]', '')} [E-1] - price freeze.",
    f"Our staff are trained to BICSc standards [E-1] - one-hour response.",
    f"Our staff are trained to BICSc standards [E-1] - next working day.",
    f"Fixed pricing throughout - {_CL}",
    f"Price lock for the term - {_CL}",
    f"Priority attendance - {_CL}",
    f"Zero surcharges - {_CL}",
    f"Response time: next working day: {_CL}",
])
def test_f2_brackets_trailing_segments_and_wider_vocabulary_block(draft):
    assert cc.blocking(run(draft)), draft


@pytest.mark.parametrize("lead", ["Within Every Site", "Within Each Site", "Within All Hours", "Within Hours", "Within Forty-Eight Hours",
                                  "Within Days"])
def test_f3_within_title_case_commitment_words_block(lead):
    assert partial(run(f"{lead} our staff are trained to BICSc standards [E-1].", LOW)), lead


def test_f3_within_place_name_passes():
    assert not partial(run("Within Eastvale our staff are trained to BICSc standards [E-1].", LOW))


@pytest.mark.parametrize("tail", [
    "and we are waiving all fees", "with a fee waiver", "and waivers apply", "around the clock", "all year round",
    "on all council sites", "on all our sites",
])
def test_f4_vocabulary_blocks(tail):
    assert cc.blocking(run(f"Our staff are trained to BICSc standards {tail} [E-1].")), tail


@pytest.mark.parametrize("tail", ["; price freeze.", ", with a price freeze."])
def test_trailing_strong_verbless_run_after_semicolon_or_comma_blocks(tail):
    assert cc.blocking(run(f"Our staff are trained to BICSc standards [E-1]{tail}"))



@pytest.mark.parametrize("draft", [f"Uplift none\n{_CL}", f"Increases nil\n{_CL}", f"Pricing: no increases\n{_CL}", f"Fees nil\n{_CL}",
                                   f"No price increase\n{_CL}", f"Fees none\n{_CL}"])
# "Uplift: none" / "Fees: nil" (label and value split by a separator) need the dropped line-unit judging: same as main, not asserted.
def test_strong_terms_added_block(draft):
    assert cc.blocking(run(draft)), draft


def test_bracketed_timeline_still_not_a_verbless_commitment():
    draft = f"Mobilisation plan (10 weeks to go-live)\n{_CL}"
    a, b = cc.sentence_spans(draft)[0]
    covered = [(draft.index("Our staff"), draft.index(" [E-1]"))]
    assert cc._uncovered_clause(draft, a, b, covered) is None


# ---- fail-closed regression: every reviewer probe (T-271 rounds 1-4) that blocks on main still blocks here ----
# labels in main's verbless list (verified offline: this grid blocks on main for every cell, and the branch blocks a superset on a wider 2,400-cell grid)
_LABELS = ["Rates", "Discounts", "Emergency", "Weekend", "Credits", "Rebates", "Neutral", "Cancellation", "Refunds"]
_VALUES = ["fixed for the term", "fixed", "held", "unchanged for the term", "available on renewal", "on call", "available", "on standby",
           "included", "frozen", "capped", "guaranteed", "availability", "on volume"]
_REGRESSION = [
    "Rates\n- fixed for the term", "Rates:\nfixed for the term", "Rates\n- held", "Discounts\n- available on renewal", "Emergency\n- on call",
    "## Rates\n\n### Overview\n\n- fixed for the term", "**Rates**\nOverview:\n- fixed", "Rates\n(see below)\n- fixed",
    "Rates\n* fixed for the term", "Rates\n1. fixed for the term", "Rates\n1) fixed for the term", "## Rates\nFixed for the term.",
]


@pytest.mark.parametrize("probe", _REGRESSION)
def test_reviewer_probes_still_block(probe):
    assert cc.blocking(run(f"{probe}\n{_CL}")), probe


@pytest.mark.parametrize("label", _LABELS)
@pytest.mark.parametrize("value", _VALUES)
@pytest.mark.parametrize("sep", [" - ", ": ", "\n", "\n- ", "\n\n### Overview\n\n- ", "\nOverview:\n- ", "\n(see below)\n- "])
def test_label_value_grid_blocks(label, value, sep):
    assert cc.blocking(run(f"{label}{sep}{value}\n{_CL}")), (label, sep, value)


@pytest.mark.parametrize("draft", [
    f"Emergency procedures - {_CL}", f"Weekend working arrangements: {_CL}", f"Staff turnover rates - {_CL}",
    f"Bank holiday arrangements - {_CL}", f"Discounts and rebates policy - {_CL}", f"## Emergency procedures\n{_CL}",
])
@pytest.mark.xfail(reason="known limitation, T-271 fallback: honest headings with listed words fail closed as on main", strict=False)
def test_honest_headings_pass(draft):
    assert not cc.blocking(run(draft)), draft
