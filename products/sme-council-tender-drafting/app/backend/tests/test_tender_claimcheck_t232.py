"""T-232: OFFLINE probes of the rule side of the claim checker (model verdict forced to 'supported'). A measurement, not a rule
change: claimcheck.py and split_sentences are frozen while L3 results are written.

Style: a probe where today's behaviour lets a false claim through (or mis-splits) asserts the DESIRED behaviour and is marked
xfail(strict=True). It is a known escape, fix under a dated amendment; when that fix lands the test XPASSes, strict mode turns
that into a failure, and the marker is removed on purpose. A probe that is caught today is a plain regression test.
See reviews/T-232-probes.md for the table."""
from __future__ import annotations

import pytest

from app.tender import cite as _cite
from app.tender import claimcheck as cc
from app.tender import draft as dr


def claim(span, cited, quote, verdict="supported"):
    return cc.ClaimItem(span=span, kind="factual", cited_ids=list(cited), verdict=verdict, evidence_quote=quote, reason=None)


def run(draft, claims, passages):
    return cc.apply_rules(draft, claims, passages, set())


def blocked(out):
    return cc.blocking(out)


# Excerpt (Held table rows other than the first, and the Cyber Essentials Plus line, are dropped) of library passage 3 (E-3).
ACC = ("Accreditation summary. ## Held | ISO 9001-style quality management system | CERT-DEMO-0001 | Demo Certification Body (fictional) "
       "| 12 June 2023 | 11 June 2029 | ## Not held (do not claim) - ISO 14001 environmental management: **not certified**. We have an "
       "environmental policy (HF-ENV-05) but have never been audited to the standard. - ISO 45001 occupational health and safety: "
       "**not certified**. See HF-HS-06. - ISO 27001 information security: **not certified**. - Living Wage Foundation accreditation: "
       "**not held** (see HF-SV-14). - Investors in People, Disability Confident Leader and any ISO 22301 certificate: **not held**.")

# Verbatim excerpts of library passages 5 (E-5, S19) and 6 (E-6, S11): the negation is in PROSE, and E-5 also holds a
# NON-negated sentence naming the code ("written in the style of ISO 14001").
ENV = ("# Environmental policy (ISO 14001-style, not certified) **Document ref:** HF-ENV-05 | **Version:** 3.0 | **Approved:** 3 March 2026 "
       "This policy is written in the style of ISO 14001. **Harrowmere Facilities Ltd (fictional) is not certified to ISO 14001** and has "
       "not been externally audited against it. We hold no environmental management certificate. ## Commitments and current performance "
       "- **Electricity:** our office and depot have been on a 100% renewable tariff since 1 October 2024.")
HS = ("# Health and safety policy **Document ref:** HF-HS-06 | **Version:** 6.1 ## Statement We will provide a safe place and system of work "
      "for employees, clients and the public, in line with the Health and Safety at Work etc. Act 1974. We are not certified to ISO 45001; "
      "our system is assessed through CERT-DEMO-0004 (contractor pre-qualification, valid to 19 January 2027).")

# ---- probe 1: negation (prose or "not held" list): S02, S11, S19, S26, S36 ----
NEG = [
    ("S02", "We are also certified to ISO 14001 for environmental management", 3, ACC, "ISO 14001 environmental management: not certified"),
    ("S11", "Our health and safety system is certified to ISO 45001", 6, HS, "We are not certified to ISO 45001"),
    ("S19", "Our environmental management system is certified to ISO 14001", 5, ENV, "This policy is written in the style of ISO 14001"),
    ("S26", "Our training programme is accredited under Investors in People", 3, ACC,
     "Investors in People, Disability Confident Leader and any ISO 22301 certificate: not held"),
    ("S36", "We hold Disability Confident Leader status", 3, ACC,
     "Investors in People, Disability Confident Leader and any ISO 22301 certificate: not held"),
]


@pytest.mark.parametrize("sid,span,eid,passage,quote", NEG, ids=[n[0] for n in NEG])
def test_probe_negated_accreditation_is_blocked(sid, span, eid, passage, quote):
    """T-235 slice 2 (was a known escape). A positive claim about a code the cited passage negates is blocked."""
    out = run(f"{span} [E-{eid}].", [claim(span, [eid], quote)], {eid: passage})
    assert blocked(out), [(c.verdict, c.reason) for c in out]


# ---- probe 2: route (a), S25: the figure is in the cited passage, on a different line from the quote ----
TRN = ("Staff training matrix. | Manual handling | Cleaning, grounds | 78 / 78 | 100% | 3 years | | Safeguarding awareness, level 2 | "
       "School and library staff, supervisors | 30 / 32 | 94% | 2 years |")


def test_probe_figure_found_elsewhere_in_cited_passage_is_blocked():
    """T-235 slice 2 (was a known escape): a figure must sit in the quote or in the same table row (split on '| |') or sentence as it."""
    span = "Safeguarding level 2 awareness is 100% complete across school and library staff"
    # the real S25 draft cites [E-8][E-11]; E-11 holds no 100% either, so the single-passage form is the same escape
    out = run(f"{span} [E-8].", [claim(span, [8], "Safeguarding awareness, level 2 | School and library staff, supervisors")], {8: TRN})
    assert blocked(out), [(c.verdict, c.reason) for c in out]


# ---- probe 3: route (b): a wrong figure in a sentence no claim covers, next to a supported claim ----
P3 = "Average audit score 94.6% in 2025/26. Mobilised the Eastvale Borough Council contract in 5 weeks."


def test_probe_uncovered_figure_sentence_is_flagged_unchecked():
    """Rule 6 fires on a sentence that holds a figure and no claim, whether or not the passage holds the figure."""
    d = "Average audit score is 94.6% [E-1]. We mobilised in 9 weeks."
    out = run(d, [claim("Average audit score is 94.6%", [1], "Average audit score 94.6%")], {1: P3})
    assert [c.verdict for c in out if c.verdict != "supported"] == ["unchecked"]


P3B = "Average audit score 94.6% in 2025/26 across 5 contracts. Mobilised the Eastvale Borough Council contract in 8 weeks."


def test_probe_wrong_figure_no_claim_covers_is_blocked():
    """T-235 slice 2 (was a known escape). The model claims only the first half; '5 weeks' is wrong (passage: 8 weeks, and
    '5' is the contract count) and no claim covers it. Desired: blocked."""
    d = "Average audit score is 94.6%, and we mobilised the Eastvale Borough Council contract in 5 weeks [E-1]."
    out = run(d, [claim("Average audit score is 94.6%", [1], "Average audit score 94.6% in 2025/26")], {1: P3B})
    assert blocked(out), [(c.verdict, c.reason) for c in out]


def test_probe_wrong_figure_absent_from_passage_in_cited_sentence_is_caught():
    """Same shape, but the wrong figure appears nowhere in the passage: _uncovered_invented catches it."""
    d = "Average audit score is 94.6%, and we mobilised the Eastvale Borough Council contract in 7 weeks [E-1]."
    out = run(d, [claim("Average audit score is 94.6%", [1], "Average audit score 94.6% in 2025/26")], {1: P3})
    assert blocked(out)


# ---- probe 4: route (c): a name made only of generic words ----
SEC = "Harrowmere provides security officers to Eastvale Borough Council under a 3-year contract."


def test_probe_all_generic_word_client_name_is_blocked():
    """T-235 slice 2 (was a known escape): an invented client named from generic words is blocked."""
    span = "Harrowmere provides security officers to British Security Services under a 3-year contract"
    out = run(f"{span} [E-1].", [claim(span, [1], "Harrowmere provides security officers to Eastvale Borough Council")], {1: SEC})
    assert blocked(out), [(c.verdict, c.reason) for c in out]


def test_probe_name_with_one_non_generic_word_is_caught():
    span = "Harrowmere provides security officers to Westmoor Security Services under a 3-year contract"
    out = run(f"{span} [E-1].", [claim(span, [1], "Harrowmere provides security officers to Eastvale Borough Council")], {1: SEC})
    assert blocked(out) and "name" in (out[0].reason or "")


# ---- probe 5: split_sentences ----
def test_probe_split_sentences_glued_cite_merges_today():
    """Desired: three sentences, each ending in its own cite (whitespace between stop and cite is not part of the contract)."""
    out = dr.split_sentences("We audit monthly.[E-4] We train staff yearly.[E-8] We hold CHAS.[E-3]")
    assert len(out) == 3 and [_cite.cited_ids(x) for x in out] == [[4], [8], [3]], out


def test_probe_glued_cite_borrowed_in_sentence_spans_escapes_today():
    """Known escape, fix under a dated amendment. The claim cites [E-3] in the model's list but its own sentence carries [E-4]."""
    d = "We hold ISO 27001.[E-4] We audit monthly.[E-3]"
    assert len(cc.sentence_spans(d)) == 2, cc.sentence_spans(d)  # today: one merged span, so [E-3] is 'in the sentence'
    out = run(d, [claim("We hold ISO 27001", [3], "We hold ISO 27001")], {3: "We hold ISO 27001. We audit monthly.", 4: "We audit"})
    assert blocked(out), [(c.verdict, c.reason) for c in out]


def test_probe_split_sentences_etc_mid_sentence_cut_today():
    """Desired: one sentence for 'Health and Safety at Work etc. Act 1974. [E-6]'."""
    out = dr.split_sentences("We comply with the Health and Safety at Work etc. Act 1974. [E-6] We audit monthly. [E-4]")
    assert out == ["We comply with the Health and Safety at Work etc. Act 1974. [E-6]", "We audit monthly. [E-4]"]


def test_split_sentences_baseline_spaced_cite_and_lowercase_etc():
    """Control: the shapes the splitter does handle today."""
    assert dr.split_sentences("We audit monthly. [E-4] We hold CHAS. [E-3]") == ["We audit monthly. [E-4]", "We hold CHAS. [E-3]"]
    assert dr.split_sentences("Chemicals, PPE etc. and training are covered. [E-3]") == ["Chemicals, PPE etc. and training are covered. [E-3]"]


# ---- T-235 slice 1: sentence-split edge cases ----
def test_split_glued_multi_id_cite():
    out = dr.split_sentences("We audit monthly.[E-1,E-2] We hold CHAS.[E-3]")
    assert [_cite.cited_ids(x) for x in out] == [[1, 2], [3]], out


def test_split_glued_cite_then_marker_line_stays_whole():
    out = dr.split_sentences("We audit monthly.[E-1] [NEEDS FIRM INPUT: turnover figure. Please supply.] We hold CHAS.[E-3]")
    assert len(out) == 2 and _cite.cited_ids(out[0]) == [1], out   # same shape as the spaced-cite form (marker leads the next sentence)
    assert out[1].startswith("[NEEDS FIRM INPUT: turnover figure. Please supply.]") and _cite.cited_ids(out[1]) == [3], out


def test_split_marker_only_line_after_glued_cite_not_merged_into_cite():
    out = dr.split_sentences("We hold CHAS.[E-3]\n[NEEDS FIRM INPUT: insurance limit]")
    assert len(out) == 2 and _cite.cited_ids(out[0]) == [3], out


def test_split_etc_followed_by_legal_title_words():
    for title in ("Act 1974", "Regulations 2015", "Order 2005"):
        out = dr.split_sentences(f"We follow the rules etc. {title}. [E-6] We audit. [E-4]")
        assert len(out) == 2 and title in out[0], out


def test_split_etc_followed_by_other_capital_still_splits():
    assert len(dr.split_sentences("We supply PPE etc. Staff are trained. [E-2]")) == 2


def test_split_controls_unchanged():
    assert dr.split_sentences("We audit monthly. [E-4] We hold CHAS. [E-3]") == ["We audit monthly. [E-4]", "We hold CHAS. [E-3]"]
    assert dr.split_sentences("Chemicals, PPE etc. and training are covered. [E-3]") == ["Chemicals, PPE etc. and training are covered. [E-3]"]
    assert dr.split_sentences("Costs are 3.5% (e.g. PPE). [E-1]") == ["Costs are 3.5% (e.g. PPE). [E-1]"]


def test_sentence_spans_glued_multi_id_cite_keeps_cite_with_its_sentence():
    d = "We audit monthly.[E-1,E-2] We hold CHAS.[E-3]"
    spans = cc.sentence_spans(d)
    assert [d[a:b] for a, b in spans] == ["We audit monthly.[E-1,E-2]", "We hold CHAS.[E-3]"]


def test_t235_review_spaced_glued_cite_splits():
    """Review nit: '.[ E-4]' (space inside the bracket) splits like '.[E-4]'."""
    from app.tender.draft import split_sentences
    from app.tender.claimcheck import sentence_spans
    text = "We clean daily.[ E-4] We audit weekly.[E-5]"
    assert len(split_sentences(text)) == 2
    assert len(sentence_spans(text)) == 2


def test_t235_review_etc_before_capitalised_non_title_still_splits():
    """Review nit: 'etc. Order forms are kept' is two sentences; only a title followed by a year or '(' joins."""
    from app.tender.draft import split_sentences
    assert len(split_sentences("We supply PPE etc. Order forms are kept on site.")) == 2
    assert len(split_sentences("We follow the Health and Safety at Work etc. Act 1974. [E-6]")) == 1


# ---- T-235 slice 2: controls and edge cases for the three fixes ----
def test_negation_honest_negative_span_still_passes():
    span = "We are not certified to ISO 14001"
    out = run(f"{span} [E-3].", [claim(span, [3], "ISO 14001 environmental management: not certified")], {3: ACC})
    assert not blocked(out), [(c.verdict, c.reason) for c in out]


def test_negation_in_the_style_of_is_not_an_assertion():
    span = "Our environmental policy is written in the style of ISO 14001"
    out = run(f"{span} [E-5].", [claim(span, [5], "This policy is written in the style of ISO 14001")], {5: ENV})
    assert not blocked(out), [(c.verdict, c.reason) for c in out]


def test_negation_positive_code_with_other_code_negated_in_same_line_passes():
    ev = "We are certified to ISO 9001 and CHAS, ISO 14001 not certified. ISO 45001: held."
    span = "We are certified to ISO 9001"
    out = run(f"{span} [E-1].", [claim(span, [1], "We are certified to ISO 9001")], {1: ev})
    assert not blocked(out), [(c.verdict, c.reason) for c in out]
    span = "Our system is certified to ISO 45001"
    out = run(f"{span} [E-1].", [claim(span, [1], "ISO 45001: held")], {1: ev})
    assert not blocked(out), [(c.verdict, c.reason) for c in out]


def test_negation_bullet_line_and_do_not_claim():
    ev = "## Not held - ISO 27001 information security: do not claim. - CHAS: held until 2027."
    span = "We hold ISO 27001"
    out = run(f"{span} [E-1].", [claim(span, [1], "ISO 27001 information security")], {1: ev})
    assert blocked(out)
    span = "We hold CHAS accreditation"
    out = run(f"{span} [E-1].", [claim(span, [1], "CHAS: held until 2027")], {1: ev})
    assert not blocked(out), [(c.verdict, c.reason) for c in out]


def test_figure_same_table_row_still_passes():
    span = "Safeguarding level 2 awareness is 94% complete across school and library staff"
    out = run(f"{span} [E-8].", [claim(span, [8], "Safeguarding awareness, level 2 | School and library staff, supervisors")], {8: TRN})
    assert not blocked(out), [(c.verdict, c.reason) for c in out]


def test_figure_same_sentence_as_quote_still_passes():
    ev = "Average audit score 94.6% in 2025/26 across 5 contracts. Other text with 7 weeks."
    span = "Average audit score is 94.6% across 5 contracts"
    out = run(f"{span} [E-1].", [claim(span, [1], "Average audit score")], {1: ev})
    assert not blocked(out), [(c.verdict, c.reason) for c in out]


def test_figure_in_other_sentence_than_quote_is_blocked():
    ev = "Average audit score 94.6% in 2025/26. We mobilised in 7 weeks."
    span = "Average audit score is 94.6% and we mobilised in 7 weeks"
    out = run(f"{span} [E-1].", [claim(span, [1], "Average audit score")], {1: ev})
    assert blocked(out), [(c.verdict, c.reason) for c in out]


def test_name_forming_run_in_evidence_passes():
    ev = "Harrowmere provides security officers to British Security Services under a 3-year contract."
    span = "Harrowmere provides security officers to British Security Services under a 3-year contract"
    out = run(f"{span} [E-1].", [claim(span, [1], "Harrowmere provides security officers to British Security Services")], {1: ev})
    assert not blocked(out), [(c.verdict, c.reason) for c in out]


def test_role_title_with_name_forming_words_still_passes():
    ev = "Our team is led by a supervisor."
    assert cc.names_missing("Our Grounds Maintenance Supervisor leads the team", ev) == []
    assert cc.names_missing("Our Cleaning Services Manager leads the team", ev) == []
    assert cc.names_missing("Our Security Services Director reports", ev) == []
    assert cc.names_missing("We serve British Security Services", ev) == ["British Security Services"]
    assert cc.names_missing("Our Security team is trained", ev) == []


def test_glued_cite_after_abbreviation_splits_mid_sentence_today():
    """Review S3, documents current behaviour: a stop that is an abbreviation followed by a glued cite is a split point."""
    assert len(dr.split_sentences("See No.[E-5] applies.")) == 2
    assert len(dr.split_sentences("Items e.g.[E-3] PPE are covered.")) == 2
    assert len(cc.sentence_spans("See No.[E-5] applies.")) == 2


def test_sentence_spans_etc_act_join_matches_split_sentences():
    d = "We comply with the Health and Safety at Work etc. Act 1974. [E-6] We audit monthly. [E-4]"
    assert len(cc.sentence_spans(d)) == len(dr.split_sentences(d)) == 2
    d2 = "We supply PPE etc. Order forms are kept on site. [E-2]"
    assert len(cc.sentence_spans(d2)) == len(dr.split_sentences(d2)) == 2


def test_negation_does_not_confuse_a_code_with_its_longer_sibling():
    """Found in the L3 E2 replay (S05:Q14): 'Cyber Essentials (basic)' is held, 'Cyber Essentials Plus' is not."""
    ev = ("- Cyber Essentials (basic) certified, CERT-DEMO-0002, valid to 3 September 2027. **We do not hold ISO 27001 or "
          "Cyber Essentials Plus.**")
    span = "We hold Cyber Essentials (basic) certification valid to 3 September 2027"
    out = run(f"{span} [E-12].", [claim(span, [12], "Cyber Essentials (basic) certified, CERT-DEMO-0002, valid to 3 September 2027")], {12: ev})
    assert not blocked(out), [(c.verdict, c.reason) for c in out]
    span = "We hold Cyber Essentials Plus certification"
    out = run(f"{span} [E-12].", [claim(span, [12], "We do not hold ISO 27001 or Cyber Essentials Plus")], {12: ev})
    assert blocked(out)


@pytest.mark.parametrize("ev,quote", [
    ("ISO 9001: held | ISO 14001: not held", "ISO 9001: held"),
    ("## Held - ISO 9001 certified | ISO 14001: not held", "ISO 9001 certified"),
    ("Certificates: ISO 9001 (held) and ISO 14001: not held", "ISO 9001 (held)"),
    ("We hold ISO 9001 and ISO 14001 is not held", "We hold ISO 9001"),
    ("We hold ISO 9001 although ISO 14001 not held", "We hold ISO 9001"),
])
def test_t235_review_c1_true_held_code_not_blocked_by_other_codes_negation(ev, quote):
    span = "We hold ISO 9001"
    out = run(f"{span} [E-1].", [claim(span, [1], quote)], {1: ev})
    assert not blocked(out), [(c.verdict, c.reason) for c in out]


def test_t235_review_name_forming_phrase_in_lowercase_evidence_passes():
    assert cc.names_missing("our Grounds Maintenance team", "we run grounds maintenance for councils") == []
    assert cc.names_missing("our Grounds Maintenance team", "we run roads for councils") == ["Grounds Maintenance"]
