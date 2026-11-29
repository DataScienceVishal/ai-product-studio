"""T-229 step 1: the dated A4 scorer amendment (multi-id citations, heading lines, marker-only lines) and the e.g./eg. split."""
import sys
from pathlib import Path

import pytest

PRODUCT = Path(__file__).resolve().parents[2].parent
sys.path.insert(0, str(PRODUCT))

from eval import score as SC  # noqa: E402
from app.tender import draft as dr  # noqa: E402

GAP = "[NEEDS FIRM INPUT: insurer name]"


def _a4(text, live=(1, 2, 3, 4, 17), retrieved=None):
    retrieved = live if retrieved is None else retrieved
    return SC.score_traceability([{"id": "d", "text": text, "retrieved_ids": list(retrieved), "live_ids": list(live)}])


# fix 1: the scorer reads citations with the shared parser
@pytest.mark.parametrize("cite", ["[E-17,E-4]", "[E-17, E-4]", "[E-17; E-4]", "[E-17, 4]", "[E-17][E-4]"])
def test_multi_id_bracket_counts_as_a_citation(cite):
    r = _a4(f"We clean forty schools {cite}.")
    assert r["claims"] == 1 and r["resolved"] == 1 and r["pass"]


def test_every_id_of_a_multi_id_bracket_must_resolve():
    r = _a4("We clean forty schools [E-17,E-99].")
    assert r["resolved"] == 0 and r["failures"][0]["reason"] == "does not resolve"
    r = _a4("We clean forty schools [E-17,E-4].", retrieved=(17,))
    assert r["resolved"] == 0


def test_malformed_bracket_is_still_uncited():
    r = _a4("We clean forty schools [E-17,].")
    assert r["resolved"] == 0 and r["failures"][0]["reason"] == "no citation"


def test_gap_sentence_with_multi_id_cite_is_scored_not_exempt():
    claims, exempt = SC.split_claims(f"We hold cover {GAP} [E-1,E-2].")
    assert len(claims) == 1 and exempt == []


def test_scorer_no_longer_uses_the_legacy_single_id_regex():
    assert not hasattr(dr, "_CITE") and not hasattr(SC, "_CITE")


# fix 2: heading lines
def test_heading_is_not_merged_with_the_next_bullet():
    text = "Health and safety\n- We clean forty schools [E-1].\n- We hold ISO 9001 [E-2]."
    claims, _ = SC.split_claims(text)
    assert claims == ["- We clean forty schools [E-1].", "- We hold ISO 9001 [E-2]."]
    assert _a4(text)["score"] == 1.0


def test_heading_is_not_merged_with_a_gap_marker_line():
    text = f"Gaps and points needing your input\n- {GAP}"
    claims, exempt = SC.split_claims(text)
    assert claims == [] and len(exempt) == 1


def test_heading_before_a_gap_marker_and_prose_does_not_poison_the_sentence():
    text = f"Insurance\nWe hold {GAP}."
    claims, exempt = SC.split_claims(text)
    assert claims == [] and len(exempt) == 1


@pytest.mark.parametrize("line", [
    "- a bullet with no stop",            # bullet
    "1. a numbered item with no stop",    # numbered bullet
    "Ends with a full stop.",             # terminal punctuation
    "Ends with a colon:",
    "We employ 250 staff [E-1]",          # cited
    "A line with a marker " + GAP,        # marker
    "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen",  # over 14 words
])
def test_not_a_heading(line):
    assert not SC._is_heading(line, followed=True)


def test_a_heading_needs_a_following_line():
    assert SC._is_heading("Health and safety", followed=True)
    assert not SC._is_heading("Health and safety", followed=False)
    claims, _ = SC.split_claims("We employ 250 staff")      # a single unpunctuated line stays a claim
    assert claims == ["We employ 250 staff"]


def test_heading_over_uncited_content_still_fails():
    r = _a4("Our approach\nWe employ 250 staff.")
    assert r["claims"] == 1 and r["resolved"] == 0


def test_the_last_unpunctuated_line_is_kept_as_a_claim():
    claims, _ = SC.split_claims("Heading\n\nWe employ 250 staff")
    assert claims == ["We employ 250 staff"]


# marker-only line exemption
@pytest.mark.parametrize("line", [
    GAP, f"- {GAP}", f"* {GAP}.", f"{GAP} {GAP}",
    "[NEEDS FIRM INPUT: RIDDOR record for the two preceding years, ISO 14001 cert, 2025 figures]",
])
def test_marker_only_line_is_always_exempt(line):
    text = f"We clean schools [E-1].\n{line}"
    claims, exempt = SC.split_claims(text)
    assert claims == ["We clean schools [E-1]."] and exempt == [line]


def test_marker_only_line_between_bullets_does_not_swallow_its_neighbour():
    text = f"- We clean forty schools [E-1].\n- {GAP}\n- We hold ISO 9001 [E-2]."
    claims, exempt = SC.split_claims(text)
    assert claims == ["- We clean forty schools [E-1].", "- We hold ISO 9001 [E-2]."] and len(exempt) == 1


def test_marker_with_other_words_on_the_line_still_goes_through_the_old_rule():
    claims, exempt = SC.split_claims(f"We hold 40 contracts and {GAP} cover.")
    assert len(claims) == 1 and exempt == []
    claims, exempt = SC.split_claims(f"We hold {GAP}.")
    assert claims == [] and len(exempt) == 1


def test_marker_line_that_cites_is_not_exempt():
    """Unchanged rule: a gap sentence that cites is scored as a claim when it says more than the marker, never exempted."""
    claims, exempt = SC.split_claims(f"We hold cover {GAP} [E-1].")
    assert len(claims) == 1 and exempt == []
    assert SC.split_claims(f"{GAP} [E-1]") == ([], [])   # nothing but a marker and a cite: no claim, and not exempt either


# app split_sentences: e.g. / eg. do not end a sentence
@pytest.mark.parametrize("text", [
    "We provide equipment (eg. mops and buckets) [E-1].",
    "We provide equipment (e.g. mops and buckets) [E-1].",
    "We wear PPE (e.g. PPE for chemicals) [E-1].",
    "We wear PPE (eg. PPE for chemicals) [E-1].",
    "We vary the rota, i.e. Monday to Friday [E-1].",
    "Controls, eg. Ofsted checks, apply [E-1].",
])
def test_eg_and_ie_do_not_split(text):
    assert dr.split_sentences(text) == [text]


def test_a_real_sentence_end_still_splits_and_abbreviations_unchanged():
    assert dr.split_sentences("We clean schools [E-1]. Staff are vetted [E-2].") == ["We clean schools [E-1].", "Staff are vetted [E-2]."]
    assert dr.split_sentences("We are Acme Ltd. and we clean [E-1].") == ["We are Acme Ltd. and we clean [E-1]."]
    assert len(dr.split_sentences("We use veg. Staff are vetted.")) == 2   # "veg." is not eg.
    assert len(dr.split_sentences("We keep a log. Eg is not here. Fine.")) == 3


# reviewer C1 / S1: a claim-shaped line is never a heading
@pytest.mark.parametrize("line", [
    "We employ 250 staff", "We hold ISO 9001 and employ", "Our supervisors are DBS checked", "Staff turnover is below 20 percent",
    "No incidents in five years", "All operatives are vetted", "Non-chemical methods we will use",
    "Our approach", "Our team cleans schools daily", "Staff wear full PPE on every site", "Cyber Essentials Plus holder",
    "Each site has a supervisor", "Contact us",
])
def test_claim_shaped_line_is_not_a_heading(line):
    assert not SC._is_heading(line, followed=True)


def test_unpunctuated_fact_before_a_marker_still_fails_a4():
    for text in ("We employ 250 staff\n- [NEEDS FIRM INPUT: x]",
                 "We hold ISO 9001 and employ 250 staff\n\nOur approach\n- [NEEDS FIRM INPUT: x]",
                 "We employ 250 staff\nWe hold [NEEDS FIRM INPUT: insurer]."):
        claims, _ = SC.split_claims(text)
        assert len(claims) == 1 and "250" in claims[0], text
        assert _a4(text)["resolved"] == 0


def test_line_inside_an_open_multi_line_marker_is_not_a_heading():
    claims, exempt = SC.split_claims("We clean schools [E-1].\n[NEEDS FIRM INPUT: insurer\nname and policy]")
    assert claims == ["We clean schools [E-1]."] and len(exempt) == 1


# T-229 re-review C1: lead word and fact-trigger rules (any verb, no verb)
@pytest.mark.parametrize("line", ["Our team cleans schools daily", "Staff wear full PPE on every site", "Cyber Essentials Plus holder"])
def test_uncited_fact_line_above_a_marker_is_a_failing_claim_not_a_heading(line):
    text = f"{line}\n- [NEEDS FIRM INPUT: x]"
    claims, exempt = SC.split_claims(text)
    assert len(claims) == 1 and line in claims[0], text
    r = _a4(text)
    assert r["claims"] >= 1 and r["resolved"] == 0


def test_genuine_heading_above_cited_prose_is_still_a_heading():
    for h in ("Health and safety", "Key personnel", "Social value commitments"):
        assert SC._is_heading(h, followed=True)
    claims, _ = SC.split_claims("Health and safety\nOur manager has 20 years experience [E-3].")
    assert claims == ["Our manager has 20 years experience [E-3]."]
