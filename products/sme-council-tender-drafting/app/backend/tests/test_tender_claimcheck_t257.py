"""T-257: generic claim-checker fixes (decimal scale with a leading 0, a quote over adjacent table cells, reference codes
present in the passage, a rise claimed where the source says fall, review nits S16 to S18). All examples are invented."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc


def ok(span, quote, ev=None):
    ev = ev or quote
    return cc.figures_supported(span, quote, ev, [ev])


def run(draft, quote, passage):
    c = cc.ClaimItem(span=draft, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=quote, reason=None)
    return cc.apply_rules(draft, [c], {1: passage}, set())[0]


# ---- (1) leading-zero decimal scales (pinned: the generic Decimal scaling already covers them) ---------------------------------
@pytest.mark.parametrize("span,ev", [
    ("Turnover was £0.168m", "Turnover was £168,000"),
    ("Turnover was £168,000", "Turnover was £0.168 million"),
    ("Contract value £0.5bn", "Contract value £500,000,000"),
    ("We hold 0.25 million records", "We hold 250,000 records"),
    ("We hold 250,000 records", "We hold 0.25 million records"),
])
def test_leading_zero_scale_equal(span, ev):
    assert ok(span, ev)


@pytest.mark.parametrize("span,ev", [
    ("Turnover was £0.168m", "Turnover was £186,000"),
    ("Turnover was £0.168m", "Turnover was £1,680,000"),
    ("Contract value £0.5bn", "Contract value £50,000,000"),
    ("We hold 0.25 million records", "We hold 25,000 records"),
])
def test_leading_zero_scale_different_flags(span, ev):
    assert not ok(span, ev)


# ---- (2) a quote over a row label and the next cell ---------------------------------------------------------------------------
TABLE = "| Certification | Status | | Cyber Essentials Plus | Held until March 2027 | | Staff turnover | 12% |"


@pytest.mark.parametrize("quote", ["Cyber Essentials Plus | Held until March 2027", "Cyber Essentials Plus Held until March 2027"])
def test_quote_over_adjacent_cells_is_a_row_quote(quote):
    assert cc.quote_cell_row(quote, [TABLE]) is not None
    assert run("We hold Cyber Essentials Plus, valid until March 2027 [E-1].", quote, TABLE).verdict == "supported"


def test_quote_over_adjacent_cells_tab_separated():
    assert cc.quote_cell_row("Staff turnover 12%", ["Staff turnover\t12%"]) is not None


@pytest.mark.parametrize("quote", ["Status Cyber Essentials Plus", "Cyber Essentials Held", "Plus | Held until March 2027"])
def test_partial_or_non_adjacent_cells_are_no_row_quote(quote):
    assert cc.quote_cell_row(quote, [TABLE]) is None


def test_row_quote_does_not_hide_a_changed_figure():
    assert run("Staff turnover is 15% [E-1].", "Staff turnover | 12%", TABLE).verdict == "unsupported"


# ---- (3) codes present in the passage are not missing names -------------------------------------------------------------------
P = "Certificate number: CERT-QMS-0001 issued by UKAS. Ref Qa-Ab-12"


@pytest.mark.parametrize("span", ["Certificate CERT-QMS-0001 issued", "Certificate CERT/QMS/0001", "See Qa-Ab-12"])
def test_code_in_passage_is_not_a_name(span):
    assert cc.names_missing(span, P) == []


@pytest.mark.parametrize("span", ["Certificate CERT-QMS-0002 issued", "Certificate CERT-QMS issued"])
def test_code_not_in_passage_still_flags(span):
    assert cc.names_missing(span, P)


def test_invented_person_next_to_a_present_code_still_flags():
    assert cc.names_missing("Sarah Jones holds CERT-QMS-0001", P)


# ---- (4) direction ------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("span,src", [
    ("Missed bins rose to 1.2% last year", "Missed bins fell to 1.2% last year"),
    ("Missed bins went up to 1.2% last year", "Missed bins were down to 1.2% last year"),
    ("Complaints increased to 1.2%", "Complaints decreased to 1.2%"),
    ("Missed bins rose from 1.2% to 4.1%", "Missed bins fell from 4.1% to 1.2%"),
])
def test_opposite_direction_flags(span, src):
    assert not ok(span, src)


@pytest.mark.parametrize("span,src", [
    ("Missed bins rose to 1.2% last year", "Missed bins rose to 1.2% last year"),
    ("Missed bins increased to 1.2%", "Missed bins went up to 1.2%"),
    ("Missed bins were 1.2% last year", "Missed bins fell to 1.2% last year"),     # one side has no direction: unchanged
    ("Missed bins fell from 4.1% to 1.2%", "Missed bins down to 1.2% from 4.1%"),
])
def test_same_or_one_sided_direction_passes(span, src):
    assert ok(span, src)


def test_t304_trend_word_on_a_direction_free_single_figure_is_flagged():
    """T-304: the claim's "fell to" / "rose to" is a trend the single-figure source never states (before T-304 this passed as "one-sided")."""
    assert not ok("Missed bins fell to 1.2% last year", "Missed bins were 1.2% last year")


def test_direction_through_apply_rules():
    assert run("Missed bins rose to 1.2% [E-1].", "Missed bins fell to 1.2%", "Missed bins fell to 1.2%").verdict == "unsupported"


# ---- (5) S16 to S18 -----------------------------------------------------------------------------------------------------------
def test_year_pair_with_other_separator_is_a_ratio():
    assert cc._ratios("a 2025:2026 split") == ["2025:2026"]


@pytest.mark.parametrize("t", ["in 2025 to 2026", "in 2025-2026", "in 2025/2026", "in 2025 - to - 2026"])
def test_year_range_is_no_ratio(t):
    assert cc._ratios(t) == []


def test_spaced_numeric_date_is_not_a_date():
    assert cc._numeric_dates("Pupils aged 5-11. 2026 intake") == "Pupils aged 5-11. 2026 intake"
    assert cc._numeric_dates("on 12/03/2026 and 2026-03-12") == "on 12 march 2026 and 12 march 2026"


@pytest.mark.parametrize("claim,src,expect", [
    ("Satisfaction was 100 per cent", "Satisfaction was one hundred per cent", True),
    ("Satisfaction was 100 per cent", "Satisfaction was a hundred per cent", True),
    ("Satisfaction was 90 per cent", "Satisfaction was one hundred per cent", False),
    ("Satisfaction was 90 per cent", "Satisfaction was a hundred per cent", False),
    ("Growth was 200 per cent", "Growth was two hundred per cent", True),
])
def test_hundred_per_cent(claim, src, expect):
    assert ok(claim, src) is expect
