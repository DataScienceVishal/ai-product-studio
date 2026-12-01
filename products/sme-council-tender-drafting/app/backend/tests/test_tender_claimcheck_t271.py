"""T-271: T-268 review findings 1-4 and 6, T-262 S1. Heading nouns no longer block; bracket text, trailing segments and wider
vocabulary do; "Within <Name>" no longer swallows commitment words. Every example is invented for this task."""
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


@pytest.mark.parametrize("draft", [
    f"Emergency procedures - {_CL}",
    f"Weekend working arrangements: {_CL}",
    f"Staff turnover rates - {_CL}",
    f"Section A: Emergency planning\n{_CL}",
    f"Bank holiday arrangements - {_CL}",
    f"Carbon neutral operations - {_CL}",
    f"Credit checks and references - {_CL}",
    f"Discounts and rebates policy - {_CL}",
    f"## Emergency procedures\n{_CL}",
])
def test_f1_honest_headings_with_list_words_do_not_block(draft):
    assert not cc.blocking(run(draft)), draft


@pytest.mark.parametrize("draft", [
    f"Price freeze for the term - {_CL}",
    f"Response time: forty-five minutes: {_CL}",
    f"Weekend rates - {_CL}",
    f"Emergency cover\n{_CL}",
    f"Staffing\nPrice freeze for the contract term\n{_CL}",
])
def test_f1_verbless_commitments_still_block_with_the_clause_reason_or_any_block(draft):
    assert cc.blocking(run(draft)), draft


def test_f6_staffing_case_blocks_through_the_clause_check_not_only_the_fact_trigger():
    # "Staffing" alone is only a heading; the second line is the commitment, and the reason names it
    out = run(f"Staffing - Price freeze for the contract term\n{_CL}")
    assert partial(out) and "Price freeze" in partial(out)[0].reason


@pytest.mark.parametrize("draft", [
    f"Pricing (frozen for three years) - {_CL}",
    f"Response (two hours): {_CL}",
    f"Response (within 45 minutes)\n{_CL}",
    f"{_CL[:-1].replace(' [E-1]', '')} [E-1] - price freeze.",
    f"Our staff are trained to BICSc standards [E-1]: weekend rates.",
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


def test_f2_trailing_honest_note_does_not_block():
    assert not cc.blocking(run("Our staff are trained to BICSc standards [E-1] - emergency procedures."))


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


def test_regexes_stay_linear_on_adversarial_input():
    rx = [cc._VL_STRONG, cc._VL_STRONG_IN, cc._VL_WEAK_TIME, cc._VL_WEAK_PRICE, cc._VL_WEAK_ALL, cc._COMMIT_CLAUSE]
    for text in ["no a " * 20000, "one" + " " * 100000, "1" * 100000, "one-" * 25000, "price " * 20000, "within " + "A " * 50000]:
        t0 = time.perf_counter()
        for r in rx:
            r.search(text)
        assert time.perf_counter() - t0 < 1.0
    big = "Our staff are trained to BICSc standards [E-1] - " + "Emergency procedures - Weekend rates ( " * 3000 + "\n"
    t0 = time.perf_counter()
    run(big)
    assert time.perf_counter() - t0 < 3.0


@pytest.mark.parametrize("heading", ["Mobilisation plan (10 weeks to go-live)", "Mobilisation plan (10 weeks to go-live) -", "Mobilisation (12 weeks)"])
def test_f2_mobilisation_week_timelines_in_brackets_are_not_verbless_commitments(heading):
    # called directly: the digits themselves are a separate fact trigger that this task does not touch
    draft = f"{heading}\n{_CL}"
    a, b = cc.sentence_spans(draft)[0]
    covered = [(draft.index("Our staff"), draft.index(" [E-1]"))]
    assert cc._uncovered_clause(draft, a, b, covered) is None


@pytest.mark.parametrize("head", [
    "Rates fixed", "Rates unchanged", "Discounts available", "Discounts on renewal", "Rebates on volume", "Emergency team on standby",
    "Weekend availability", "Prices held", "Fees capped", "Charges frozen", "Emergency callout included", "Credits guaranteed",
])
@pytest.mark.parametrize("sep", [" - ", ": ", "\n"])
def test_review_weak_noun_with_any_other_content_word_fails_closed(head, sep):
    assert cc.blocking(run(f"{head}{sep}{_CL}")), head


@pytest.mark.parametrize("tail", ["; price freeze.", ", with a price freeze."])
def test_trailing_strong_verbless_run_after_semicolon_or_comma_blocks(tail):
    assert cc.blocking(run(f"Our staff are trained to BICSc standards [E-1]{tail}"))


@pytest.mark.parametrize("label,value", [("Rates", "fixed for the term"), ("Rates", "unchanged for the term"), ("Rates", "held"),
                                         ("Rates", "fixed"), ("Discounts", "available"), ("Weekend", "availability"),
                                         ("Pricing", "frozen")])
@pytest.mark.parametrize("sep", [": ", " - ", " – ", " — "])
@pytest.mark.parametrize("end", ["\n", " "])
def test_round2_label_and_value_split_by_separator_is_judged_together(label, value, sep, end):
    assert cc.blocking(run(f"{label}{sep}{value}{end}{_CL}")), (label, sep, value)


@pytest.mark.parametrize("draft", [
    f"Weekend working arrangements: {_CL}", f"Section A: Emergency planning\n{_CL}", f"Staff turnover rates: policy\n{_CL}",
    f"Emergency procedures – {_CL}", f"Discounts and rebates policy: {_CL}",
])
def test_round2_honest_split_headings_still_pass(draft):
    assert not cc.blocking(run(draft)), draft


# ---- round 4: a lone weak heading noun is judged with the NEXT non-empty line, bullet marker stripped ----
@pytest.mark.parametrize("head,value", [
    ("Rates", "- fixed for the term"), ("Rates", "* fixed for the term"), ("Rates", "1. fixed for the term"),
    ("Rates", "1) fixed for the term"), ("Rates", "a) fixed for the term"), ("Rates", "• fixed for the term"),
    ("Rates:", "fixed for the term"), ("Rates", "fixed"), ("Rates", "- held"), ("Discounts", "- available on renewal"),
    ("Emergency", "- on call"), ("Weekend", "- included"), ("## Rates", "Fixed for the term."),
    ("Pricing", "- fixed for the term"), ("Rates -", "fixed for the term"), ("Rates\n", "- fixed for the term"),
])
def test_round4_lone_weak_heading_with_next_line_blocks(head, value):
    assert cc.blocking(run(f"{head}\n{value}\n{_CL}")), (head, value)


@pytest.mark.parametrize("draft", [
    f"Emergency\n- procedures\n{_CL}", f"Emergency\nprocedures\n{_CL}", f"Rates\n- overview\n{_CL}", f"Pricing\n- overview\n{_CL}",
    f"Emergency procedures\n{_CL}", f"Weekend working arrangements\n{_CL}", f"Staff turnover rates\n{_CL}",
    f"Mobilisation plan: overview\n{_CL}", f"Staffing: overview\n{_CL}",
])
def test_round4_honest_lone_headings_still_pass(draft):
    assert not cc.blocking(run(draft)), draft


@pytest.mark.parametrize("draft", [f"Uplift: none\n{_CL}", f"Increases: none\n{_CL}", f"Pricing: no increases\n{_CL}", f"Fees: nil\n{_CL}"])
def test_round4_suggested_verbless_terms_block(draft):
    assert cc.blocking(run(draft)), draft


@pytest.mark.parametrize("unit", ["Rates\n", "Emergency\n", "Rates\n- ", "a - "])
def test_round4_repeated_lone_headings_are_linear(unit):
    t0 = time.perf_counter()
    run((unit * (30000 // len(unit)))[:29900] + _CL)
    assert time.perf_counter() - t0 < 2.0
