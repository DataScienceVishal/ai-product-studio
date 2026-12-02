"""T-293b: fewer false blocks of honest drafts, still fail closed. Every example is invented here (nothing from the spent sets
eval/probes/T-262p3 or T-293s; the sentences quoted in NEXT-T-293.md are used as shapes only). Offline, no model call."""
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


def room(*sentences):
    return " ".join([CITED, CITED, CITED, CITED, *sentences])


def blocks(draft, claims, passages=None):
    return cc.blocking(cc.apply_rules(draft, claims, passages or {1: P1}, set()))


# ---- 1: uncovered pure-opinion sentences
@pytest.mark.parametrize("s", ["We care about quality.", "We are proud of our team.", "We value a thorough approach."])
def test_uncovered_opinion_passes(s):
    out = cc.apply_rules(room(s), [CL], {1: P1}, set())
    assert not cc.blocking(out)
    assert [(c.verdict, c.decided_by) for c in out if c.span == s] == [("opinion", "rule")]


@pytest.mark.parametrize("s", ["We guarantee an emergency response within one hour at no extra cost.", "We always care about quality.",
                               "We care about quality at all sites.", "We take pride in our ISO 9001 certification.",
                               "We care about quality [E-9].", "We are proud of our 100% record."])
def test_uncovered_invented_still_blocks(s):
    assert blocks(room(s), [CL])


def test_uncovered_opinion_needs_a_supported_cited_claim():
    assert blocks("We care about quality.", [])


def test_uncovered_opinion_cap_shared_with_listed_ones():
    # 5 sentences -> limit 1: two uncovered opinions cannot both pass
    d = " ".join([CITED, CITED, CITED, "We care about quality.", "We are proud of our team."])
    assert blocks(d, [CL])


# ---- 2: wider allowlist
@pytest.mark.parametrize("s", ["We take pride in our work.", "We care about our team and want them to feel valued.",
                               "We want the money to do some good.", "Doing the job properly is simply how we like to work."])
@pytest.mark.parametrize("verdict", ["supported", "unsupported"])
def test_wider_allowlist_passes(s, verdict):
    assert not blocks(room(s), [CL, item(s, verdict=verdict, kind="opinion")])


@pytest.mark.parametrize("s", ["We take pride in our 100% record.", "We always take pride in our work.", "We take pride in every job.",
                               "We take pride in our Cyber Essentials certification.", "We never miss a visit.",
                               "We want them to feel valued and we pay all staff the living wage."])
def test_wider_allowlist_invented_blocks(s):
    assert blocks(room(s), [CL, item(s, verdict="unsupported", kind="opinion")])
    assert blocks(room(s), [CL])


def test_vocab_never_overlaps_exclusions():
    assert not (cc.OPINION_VOCAB & cc.OPINION_NEVER)


# ---- 3: gap markers
FRAME = "The named data protection lead for this contract is [NEEDS FIRM INPUT: name of the lead]."


@pytest.mark.parametrize("claimed", [FRAME, FRAME.replace(".", "").strip()])
def test_gap_frame_whole_sentence_claim_passes(claimed):
    assert not blocks(room(FRAME), [CL, item(claimed if claimed in FRAME else FRAME, verdict="unsupported")])


def test_gap_frame_uncovered_passes():
    assert not blocks(room(FRAME), [CL])


@pytest.mark.parametrize("s", ["We are insured [NEEDS FIRM INPUT: insurer].", "We hold public liability insurance and are insured [NEEDS FIRM INPUT: insurer].",
                               "Our accreditation is [NEEDS FIRM INPUT: body].", "Our fleet of 12 vans is [NEEDS FIRM INPUT: type].",
                               "The lead is certified to ISO 14001 and is [NEEDS FIRM INPUT: name].",
                               "We are insured and the policy is [NEEDS FIRM INPUT: insurer]."])
def test_gap_marker_with_content_still_blocks(s):
    assert blocks(room(s), [CL, item(s, verdict="unsupported")])
    assert blocks(room(s), [CL])


FUT = "We will confirm the full timetable once that date is agreed."


def test_future_commitment_passes_listed_or_not():
    assert not blocks(room(FUT), [CL, item(FUT, verdict="unsupported")])
    assert not blocks(room(FUT), [CL])


@pytest.mark.parametrize("s", ["We will deliver within 24 hours once that date is agreed.", "We will confirm a 10% discount once agreed.",
                               "We will confirm free cover once that date is agreed.", "We will confirm the timetable in 5 days.",
                               "We will guarantee the timetable once that date is agreed."])
def test_future_commitment_with_fact_blocks(s):
    assert blocks(room(s), [CL, item(s, verdict="unsupported")])
    assert blocks(room(s), [CL])


# ---- 4: partial counts within the same column
TBL = "| Site | Audit score | Scheduled shifts completed |\n| Eastvale | 93.1% | 100% |\n| Westfield | 97.0% | 100% |"
ROW = "| Eastvale | 93.1% | 100% |"


def test_audit_score_is_not_a_partial_of_shifts():
    s = "100% of scheduled shifts were completed at Eastvale [E-2]."
    assert not blocks(CITED + " " + s, [CL, item(s, cited=[2], quote=ROW)], {1: P1, 2: TBL})


def test_partial_in_the_same_column_still_blocks():
    s = "100% of scheduled shifts were completed at Eastvale [E-2]."
    t = "| Site | Scheduled shifts completed | Audit score |\n| Eastvale | 93.1% | 100% |"
    assert blocks(CITED + " " + s, [CL, item(s, cited=[2], quote=ROW)], {1: P1, 2: t})


def test_headerless_row_read_whole():
    s = "100% of scheduled shifts were completed at Eastvale [E-2]."
    assert blocks(CITED + " " + s, [CL, item(s, cited=[2], quote=ROW)], {1: P1, 2: "| Eastvale | 93.1% | 100% |"})


# ---- 5: financial years
E2 = "Turnover for 2025/26 was £3.82m."
Q2 = "Turnover for 2025/26 was £3.82m"


@pytest.mark.parametrize("year,bad", [(2026, False), (2025, True), (2027, True)])
def test_financial_year_to_31_march(year, bad):
    s = f"Our turnover was £3.82m in the financial year to 31 March {year} [E-2]."
    assert blocks(CITED + " " + s, [CL, item(s, cited=[2], quote=Q2)], {1: P1, 2: E2}) is bad


def test_year_ended_form():
    s = "Our turnover was £3.82m in the financial year ended 31 March 2026 [E-2]."
    assert not blocks(CITED + " " + s, [CL, item(s, cited=[2], quote=Q2)], {1: P1, 2: E2})


def test_wrong_figure_in_right_year_blocks():
    s = "Our turnover was £4.82m in the financial year to 31 March 2026 [E-2]."
    assert blocks(CITED + " " + s, [CL, item(s, cited=[2], quote=Q2)], {1: P1, 2: E2})


def test_forward_target_year_is_not_a_figure():
    s = "Our objective for 2026/27 is to grow our team."
    assert not blocks(room(s), [CL, item(s, verdict="unsupported")])
    assert not blocks(room(s), [CL])


@pytest.mark.parametrize("s", ["Our objective for 2026/27 is to reach turnover of £5m.", "Our objective for 2026/27 is to achieve 98% on-time delivery.",
                               "Our turnover in 2026/27 was £5m.", "Our objective for 2026/27 is to be the best provider.",
                               "Our objective for 2026/27 is to win Cyber Essentials.", "Our objective for 2026/27 is to never miss a clean."])
def test_target_with_figure_or_claim_blocks(s):
    assert blocks(room(s), [CL, item(s, verdict="unsupported")])
    assert blocks(room(s), [CL])


# ---- 6: compound insurance sentence
E3 = "Employers' liability insurance of £10,000,000. Public liability insurance with a limit of indemnity of £5,000,000 any one occurrence."
EL = "We hold employers' liability insurance of £10,000,000"
Q3 = "Employers' liability insurance of £10,000,000"


@pytest.mark.parametrize("amount,bad", [("5,000,000", False), ("8,000,000", True)])
def test_other_clause_checked_by_rule(amount, bad):
    s = f"{EL} and public liability insurance of £{amount} any one occurrence [E-3]."
    assert blocks(CITED + " " + s, [CL, item(EL, cited=[3], quote=Q3)], {1: P1, 3: E3}) is bad


def test_other_clause_absent_from_passage_blocks():
    s = f"{EL} and cyber insurance of £5,000,000 any one occurrence [E-3]."
    assert blocks(CITED + " " + s, [CL, item(EL, cited=[3], quote=Q3)], {1: P1, 3: E3})
