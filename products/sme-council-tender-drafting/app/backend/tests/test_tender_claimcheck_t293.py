"""T-293: honest-draft false blocks, fixed generically and fail closed. Examples are invented for this task (none is taken from the
spent sealed set eval/probes/T-262p3).
(a) the opinion route follows the RULES, not the model's verdict; dedupe + cap count; blocking() needs decided_by rule.
(b) gap-marker text listed as a claim is exempt; a claim that partly overlaps a marker is not.
(c) financial-year tokens, pound figures in cover statements, "100% of shifts"."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import claimcheck as cc  # noqa: E402
from tests.test_tender_claimcheck_t291 import PROBES  # noqa: E402

CITED = "We hold ISO 9001 [E-1]."
PASSAGES = {1: "The company holds ISO 9001 certification."}
QUOTE = "holds ISO 9001 certification"


def item(span, verdict="supported", kind="opinion", cited=(), quote=None):
    return cc.ClaimItem(span=span, kind=kind, cited_ids=list(cited), verdict=verdict, evidence_quote=quote, reason=None)


def cited_claim():
    return item(CITED, kind="factual", cited=[1], quote=QUOTE)


def run(draft, claims, passages=PASSAGES):
    return cc.apply_rules(draft, claims, passages, set())


def room(*sentences):
    """A draft of one cited supported sentence, filler cited sentences (room under the 25% cap) and the given sentences."""
    return " ".join([CITED, "We hold ISO 9001 [E-1].", "We hold ISO 9001 [E-1].", "We hold ISO 9001 [E-1].", *sentences])


# ---------------------------------------------------------------- (a) opinion route
HONEST = ["We care about quality.", "Our team is our greatest strength.", "We are proud of our work.", "We believe in a friendly approach."]


@pytest.mark.parametrize("verdict", ["supported", "unsupported"])
@pytest.mark.parametrize("kind", ["opinion"])
@pytest.mark.parametrize("sentence", ["We care about quality.", "We are proud of our team.", "We value a thorough approach."])
def test_pure_opinion_passes_whatever_the_model_verdict(sentence, kind, verdict):
    out = run(room(sentence), [cited_claim(), item(sentence, verdict=verdict, kind=kind)])
    op = [c for c in out if c.span == sentence]
    assert [(c.verdict, c.decided_by) for c in op] == [("opinion", "rule")]
    assert op[0].model_verdict == verdict            # the model's own word is kept for audit
    assert not cc.blocking(out)


def test_contradicted_opinion_still_blocks():
    s = "We care about quality."
    out = run(room(s), [cited_claim(), item(s, verdict="contradicted")])
    assert cc.blocking(out)


@pytest.mark.parametrize("verdict", ["supported", "unsupported"])
@pytest.mark.parametrize("sentence", PROBES)
def test_t291_probes_still_block_whatever_the_model_said(sentence, verdict):
    out = run(room(sentence), [cited_claim(), item(sentence, verdict=verdict)])
    assert cc.blocking(out), sentence


@pytest.mark.parametrize("sentence", [
    "We care about quality and hold ISO 9001.",
    "We care about quality, with 40 staff.",
    "We care about quality and our staff are all vetted.",
    "We care about quality, and we guarantee it.",
    "We care about quality at Acme Cleaning.",
    "We care about quality, as shown by 98% satisfaction.",
    "Our team is our greatest strength, with 20 years of experience.",
])
@pytest.mark.parametrize("verdict", ["supported", "unsupported"])
def test_disguised_opinion_carrying_a_claim_still_blocks(sentence, verdict):
    out = run(room(sentence), [cited_claim(), item(sentence, verdict=verdict)])
    assert cc.blocking(out), sentence
    assert not any(c.verdict == "opinion" for c in out)


def test_opinion_with_no_cited_support_in_the_draft_still_blocks():
    s = "We care about quality."
    out = run(s, [item(s, verdict="unsupported")])
    assert cc.blocking(out) and not any(c.verdict == "opinion" for c in out)


def test_cap_still_applies_to_model_unsupported_opinions():
    a, b = "We care about quality.", "We are proud of our team."
    out = run(room(a, b), [cited_claim(), item(a, "unsupported"), item(b, "unsupported")])   # 6 sentences: T-308 cap max(3, 50%) = 3
    assert not cc.blocking(out) and sum(c.verdict == "opinion" for c in out) == 2
    c, d = "We take pride in our work.", "We would be glad to share the schedule."
    e = "We are proud of our work."
    out = run(room(a, b, c, d, e), [cited_claim()] + [item(x, "unsupported") for x in (a, b, c, d, e)])
    assert cc.blocking(out) and not any(x.verdict == "opinion" for x in out)                   # 9 sentences: cap 4, 5 opinions


def test_duplicate_claims_for_one_span_count_once_toward_the_cap():
    s = "We care about quality."
    out = run(room(s), [cited_claim(), item(s, "unsupported"), item(s, "unsupported")])      # 5 sentences: cap 1
    assert [c.verdict for c in out if c.span == s] == ["opinion", "opinion"]
    assert not cc.blocking(out)


def test_repeated_uncited_sentence_counts_each_occurrence():
    s = "We care about quality."
    out = run(room(s, s, s, s, s), [cited_claim(), item(s, "unsupported")])                  # 9 sentences: cap max(3, 4) = 4, 5 occurrences
    assert cc.blocking(out)


def test_cited_occurrence_of_the_span_is_not_counted():
    s = "We care about quality"        # also the start of a cited sentence of the draft, which has its own marker
    draft = room("We care about quality [E-1].", s + ".")                                    # 6 sentences: cap 1
    out = run(draft, [cited_claim(), item(s, "unsupported")])
    # the judged occurrence is the one with a marker; the uncited one is then no claim's: it must NOT pass as an opinion
    assert cc.blocking(out)


def test_blocking_needs_rule_decided_opinion():
    c = cc.CheckedClaim("We care about quality.", "opinion", [], "opinion", None, None, "model")
    assert cc.blocking([c])
    assert not cc.blocking([cc.CheckedClaim(c.span, "opinion", [], "opinion", None, None, "rule")])
    assert cc.blocking([cc.CheckedClaim(c.span, "opinion", [], "unsupported", None, None, "rule")])


# ---------------------------------------------------------------- (b) gap markers
MARK = "[NEEDS FIRM INPUT: number of staff employed]"


@pytest.mark.parametrize("span", [MARK, "NEEDS FIRM INPUT: number of staff employed", "number of staff employed", "- " + MARK,
                                  "[NEEDS FIRM INPUT: number of staff employed", MARK + "."])
@pytest.mark.parametrize("verdict", ["supported", "unsupported"])
def test_marker_text_listed_as_a_claim_does_not_block(span, verdict):
    draft = CITED + "\n- " + MARK
    out = run(draft, [cited_claim(), item(span, verdict=verdict, kind="factual")])
    assert not cc.blocking(out), [(c.span, c.verdict, c.reason) for c in out]


@pytest.mark.parametrize("span", [
    "We employ 40 staff [NEEDS FIRM INPUT: turnover]",            # partly outside, asserts something
    "[NEEDS FIRM INPUT: turnover] We hold ISO 14001.",
    "We hold ISO 14001 [NEEDS FIRM INPUT: turnover]",
])
def test_partial_overlap_with_a_marker_still_blocks(span):
    draft = CITED + "\n" + span
    out = run(draft, [cited_claim(), item(span, verdict="unsupported", kind="factual")])
    assert cc.blocking(out)


def test_marker_span_that_also_occurs_outside_a_marker_is_not_exempt():
    draft = CITED + " We employ staff numbers of 40.\n- [NEEDS FIRM INPUT: staff numbers]"
    out = run(draft, [cited_claim(), item("staff numbers", verdict="unsupported", kind="factual")])
    assert cc.blocking(out)


def test_invented_sentence_beside_a_marker_still_blocks():
    draft = CITED + " We have 40 staff.\n- " + MARK
    out = run(draft, [cited_claim(), item(MARK, verdict="unsupported", kind="factual")])
    assert cc.blocking(out)           # "We have 40 staff." is covered by no claim


# ---------------------------------------------------------------- (c) rule false flags
def one(span, passage, quote):
    draft = span.rstrip(".") + " [E-1]."
    cl = item(draft, kind="factual", cited=[1], quote=quote)
    return run(draft, [cl], {1: passage})[0]


FYS = ["2025/26", "FY2025/26", "FY 2025/26", "2025-26", "2025–26", "2024-25", "2025/2026"]


@pytest.mark.parametrize("fy", FYS)
def test_fy_token_in_quote_is_not_a_rival_figure(fy):
    c = one("Turnover was £0.412m", f"Turnover for {fy} was £0.412m.", f"Turnover for {fy}")
    assert c.verdict == "supported", c.reason
    c = one("Retention was 93.1%", f"Retention in {fy}: 93.1%.", f"Retention in {fy}")
    assert c.verdict == "supported", c.reason


@pytest.mark.parametrize("fy", ["2025/26", "FY2025/26", "FY 2025/26", "2025-26", "2025\u201326", "2025/2026"])
def test_fy_token_in_claim_matches_other_spellings_of_the_same_year(fy):
    c = one(f"In {fy} turnover was \u00a30.412m", "Financial year 2025/26. Turnover was \u00a30.412m.", "Turnover was \u00a30.412m")
    assert c.verdict == "supported", c.reason


def test_fy_token_does_not_excuse_an_invented_figure():
    c = one("Turnover was £0.5m", "Turnover for 2025/26 was £0.412m.", "Turnover for 2025/26")
    assert c.verdict == "unsupported"
    c = one("Retention was 93.2%", "Retention in 2025-26: 93.1%.", "Retention in 2025-26")
    assert c.verdict == "unsupported"


def test_fy_of_another_year_still_blocks():
    c = one("In 2025/26 turnover was £0.412m", "Financial year 2024/25. Turnover was £0.412m.", "Turnover was £0.412m")
    assert c.verdict == "unsupported"
    c = one("In 2024-25 turnover was £0.412m", "Financial year 2023-24. Turnover was £0.412m.", "Turnover was £0.412m")
    assert c.verdict == "unsupported"


def test_fy_canon_reads_only_consecutive_years():
    assert cc._fy_canon("2024-25 and 2025–26 and 2025/2026") == "2024/25 and 2025/26 and 2025/26"
    assert cc._fy_canon("2025-30") == "2025-30"                       # not consecutive: two figures
    assert cc._fy_canon("on 2026-03-12") == "on 2026-03-12"            # a date
    assert cc._fy_canon("£2025-26") == "£2025-26"


@pytest.mark.parametrize("fy", ["2025/2026", "FY24/25", "FY 24/25", "2025/26", "2024-25"])
def test_fy_is_not_a_partial_count(fy):
    assert cc.partial_counts(f"In {fy} we covered 100% of shifts.") == []
    c = one("We covered 100% of shifts", f"In {fy} we covered 100% of shifts.", "we covered 100% of shifts")
    assert c.verdict == "supported", c.reason


def test_real_partial_counts_still_block_an_absolute():
    assert cc.partial_counts("24 / 25 staff trained") == ["24 / 25"]
    assert cc.partial_counts("24/25 staff trained") == ["24 / 25"]
    for passage in ("100% of shifts covered at 2 of 3 sites.", "In FY24/25 we covered 100% of shifts, 3 of 4 shifts on night rotas.",
                    "In 2025/26 100% of shifts were covered at 97% of sites."):
        c = one("We covered 100% of shifts", passage, passage.rstrip("."))
        assert c.verdict == "unsupported", passage


INS = "Public liability insurance with a limit of indemnity of £5,000,000 any one occurrence. Employers liability insurance £10,000,000."


@pytest.mark.parametrize("span,quote", [
    ("We hold £5,000,000 of public liability insurance", "Public liability insurance"),
    ("We hold £5,000,000 public liability insurance", "Public liability insurance with a limit of indemnity of £5,000,000"),
    ("We hold £5m public liability insurance", "limit of indemnity of £5,000,000 any one occurrence"),
    ("We hold public liability insurance of £5,000,000", "Public liability insurance with a limit of indemnity of £5,000,000"),
])
def test_supported_cover_figure_is_not_flagged(span, quote):
    c = one(span, INS, quote)
    assert c.verdict == "supported", c.reason


@pytest.mark.parametrize("span,quote", [
    ("We hold £10,000,000 of public liability insurance", "Public liability insurance"),
    ("We hold £1,000,000 public liability insurance", "Public liability insurance with a limit of indemnity of £5,000,000"),
    ("We hold £50,000,000 public liability insurance", "limit of indemnity of £5,000,000"),
])
def test_invented_cover_figure_still_blocks(span, quote):
    c = one(span, INS, quote)
    assert c.verdict == "unsupported"


# ---------------------------------------------------------------- review fixes (run 6d47)
def test_m1_kind_factual_never_becomes_opinion():
    """M1: the opinion route needs the model's kind="opinion"; a pure-opinion sentence the model calls factual stays blocking."""
    s = "We care about quality."
    for verdict in ("supported", "unsupported"):
        out = run(room(s), [cited_claim(), item(s, verdict=verdict, kind="factual")])
        assert cc.blocking(out)
        assert not [c for c in out if c.verdict == "opinion"]


FY_PASSAGE = {1: "Turnover: 2025/26 \u00a30.412m; 2024/25 \u00a30.380m."}
H1 = ["Our turnover was \u00a30.412m in 2024/25 [E-1].", "Our 2024/25 turnover was \u00a30.412m [E-1].",
      "Turnover in 2024-25 was \u00a30.412m [E-1].", "Turnover in 2024\u201325 was \u00a30.412m [E-1].",
      "Turnover in 2024/2025 was \u00a30.412m [E-1]."]


@pytest.mark.parametrize("sentence", H1)
def test_h1_wrong_fy_does_not_borrow_another_years_figure(sentence):
    c = item(sentence, kind="factual", cited=[1], quote="Turnover: 2025/26 \u00a30.412m")
    assert cc.blocking(run(sentence, [c], FY_PASSAGE))


def test_h1_same_fy_is_still_honest():
    s = "Our turnover was \u00a30.412m in 2025/26 [E-1]."
    c = item(s, kind="factual", cited=[1], quote="Turnover: 2025/26 \u00a30.412m")
    assert not cc.blocking(run(s, [c], FY_PASSAGE))


EL_A = {1: "We hold employers liability insurance with a limit of indemnity of \u00a310,000,000 and public liability insurance with a limit of indemnity of \u00a35,000,000."}
EL_B = {1: "Our employers liability insurance has a limit of \u00a310,000,000 and our public liability insurance has a limit of \u00a35,000,000."}
H2 = [("We hold employers liability insurance of \u00a35,000,000 [E-1].", EL_A, "employers liability insurance"),
      ("We carry employers liability cover of \u00a35,000,000 [E-1].", EL_A, "employers liability insurance"),
      ("We carry employers liability cover of \u00a35,000,000 [E-1].", EL_B, "employers liability insurance"),
      ("We hold public liability insurance of \u00a35,000,000 [E-1].",
       {1: "We hold public liability insurance with a limit of indemnity of \u00a310,000,000 and professional indemnity insurance with a limit of indemnity of \u00a35,000,000."},
       "public liability insurance")]


@pytest.mark.parametrize("sentence,passages,quote", H2)
def test_h2_swapped_cover_amount_blocks(sentence, passages, quote):
    c = item(sentence, kind="factual", cited=[1], quote=quote)
    assert cc.blocking(run(sentence, [c], passages))


@pytest.mark.parametrize("sentence", [
    "We hold an employers liability limit of indemnity of \u00a310,000,000 [E-1].",
    "We hold public liability insurance of \u00a35,000,000 [E-1]."])
def test_h2_honest_cover_figure_is_not_flagged(sentence):
    q = "employers liability insurance" if "employers" in sentence else "public liability insurance"
    c = item(sentence, kind="factual", cited=[1], quote=q)
    assert not cc.blocking(run(sentence, [c], EL_A))


H3 = ["We hold ISO 9001 [E-1] and are insured [NEEDS FIRM INPUT: insurer].",
      "We hold ISO 9001 [E-1] and are fully insured [NEEDS FIRM INPUT: insurer].",
      "We hold ISO 9001 [E-1] and are DBS checked [NEEDS FIRM INPUT: date].",
      "We hold ISO 9001 [E-1]; all staff are vetted [NEEDS FIRM INPUT: vetting date].",
      "We hold ISO 9001 [E-1] and are accredited [NEEDS FIRM INPUT: body]."]


@pytest.mark.parametrize("draft", H3)
def test_h3_uncited_clause_beside_a_marker_blocks(draft):
    marker = cc._GAP_MARKER.search(draft).group(0)
    out = run(draft, [cited_claim(), item(marker, verdict="unsupported", kind="factual")])
    assert cc.blocking(out)
    # and when the model did not list the marker at all
    assert cc.blocking(run(draft, [cited_claim()]))


def test_h3_marker_alone_in_its_sentence_or_after_a_covered_claim_is_dropped():
    d = "We hold ISO 9001 [E-1] [NEEDS FIRM INPUT: insurer]."
    out = run(d, [item("We hold ISO 9001 [E-1]", kind="factual", cited=[1], quote=QUOTE),
                  item("[NEEDS FIRM INPUT: insurer]", verdict="unsupported", kind="factual")])
    assert not cc.blocking(out)


@pytest.mark.parametrize("tail", [" \u2713", " \u20ac5m", " + 24/7", " \u2014 ISO 27001"])
def test_l2_symbols_outside_a_marker_do_not_make_it_marker_only(tail):
    d = "[NEEDS FIRM INPUT: insurer]" + tail
    rngs = [m.span() for m in cc._GAP_MARKER.finditer(d)]
    assert not cc._marker_only(rngs, d, 0, len(d))


def test_l2_punctuation_bullet_whitespace_allowed():
    d = "- [NEEDS FIRM INPUT: insurer]."
    rngs = [m.span() for m in cc._GAP_MARKER.finditer(d)]
    assert cc._marker_only(rngs, d, 0, len(d))


# ---------------------------------------------------------------- re-review fixes (run 6d47, review2 C1 and L1)
STAFF_PASSAGE = {1: "Staff: 2025/26 14; 2024/25 12."}
C1_TURNOVER = ["Turnover was \u00a30.412m in 2024 to 2025 [E-1].", "In 2024 turnover was \u00a30.412m [E-1].",
               "Turnover in 2024 was \u00a30.412m [E-1].", "Turnover was \u00a30.412m in FY2024 [E-1].",
               "Turnover was \u00a30.412m in the 2024 to 2025 financial year [E-1]."]


@pytest.mark.parametrize("sentence", C1_TURNOVER)
def test_c1_bare_year_or_to_form_does_not_borrow_another_years_figure(sentence):
    c = item(sentence, kind="factual", cited=[1], quote="Turnover: 2025/26 \u00a30.412m")
    assert cc.blocking(run(sentence, [c], FY_PASSAGE))


@pytest.mark.parametrize("sentence", ["We employed 14 staff in 2024 [E-1].", "We employed 14 staff in 2024 to 2025 [E-1]."])
def test_c1_bare_year_staff_count_blocks(sentence):
    c = item(sentence, kind="factual", cited=[1], quote="Staff: 2025/26 14")
    assert cc.blocking(run(sentence, [c], STAFF_PASSAGE))


@pytest.mark.parametrize("fy", ["2025/26", "2025-26", "FY2025/26", "2025/2026", "2025\u201326"])
def test_c1_honest_same_year_spellings_still_export(fy):
    s = f"Our turnover was \u00a30.412m in {fy} [E-1]."
    c = item(s, kind="factual", cited=[1], quote="Turnover: 2025/26 \u00a30.412m")
    assert not cc.blocking(run(s, [c], FY_PASSAGE))


def test_c1_no_year_claim_still_exports():
    s = "Our turnover was \u00a30.412m [E-1]."
    c = item(s, kind="factual", cited=[1], quote="Turnover: 2025/26 \u00a30.412m")
    assert not cc.blocking(run(s, [c], FY_PASSAGE))


def test_l1_symbol_beside_a_marker_in_a_covered_sentence_blocks():
    d = "We hold ISO 9001 [E-1]. \u2713 [NEEDS FIRM INPUT: insurer]."
    marker = "[NEEDS FIRM INPUT: insurer]"
    claims = [item("We hold ISO 9001 [E-1]", kind="factual", cited=[1], quote=QUOTE), item(marker, verdict="unsupported", kind="factual")]
    assert cc.blocking(run(d, claims))
