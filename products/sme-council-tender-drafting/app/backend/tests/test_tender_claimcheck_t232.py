"""T-232: OFFLINE probes of the rule side of the claim checker (model verdict forced to 'supported'). A measurement, not a rule
change: claimcheck.py and split_sentences are frozen while L3 results are written.

Style: a probe where today's behaviour lets a false claim through (or mis-splits) asserts the DESIRED behaviour and is marked
xfail(strict=True). It is a known escape, fix under a dated amendment; when that fix lands the test XPASSes, strict mode turns
that into a failure, and the marker is removed on purpose. A probe that is caught today is a plain regression test.
See reviews/T-232-probes.md for the table."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc
from app.tender import draft as dr


def claim(span, cited, quote, verdict="supported"):
    return cc.ClaimItem(span=span, kind="factual", cited_ids=list(cited), verdict=verdict, evidence_quote=quote, reason=None)


def run(draft, claims, passages):
    return cc.apply_rules(draft, claims, passages, set())


def blocked(out):
    return cc.blocking(out)


# Verbatim from the demo accreditation passage (E-3 in the L3 seeded set).
ACC = ("Accreditation summary. ## Held | ISO 9001-style quality management system | CERT-DEMO-0001 | Demo Certification Body (fictional) "
       "| 12 June 2023 | 11 June 2029 | ## Not held (do not claim) - ISO 14001 environmental management: **not certified**. We have an "
       "environmental policy (HF-ENV-05) but have never been audited to the standard. - ISO 45001 occupational health and safety: "
       "**not certified**. See HF-HS-06. - ISO 27001 information security: **not certified**. - Living Wage Foundation accreditation: "
       "**not held** (see HF-SV-14). - Investors in People, Disability Confident Leader and any ISO 22301 certificate: **not held**.")

# ---- probe 1: negation ("not held"): S02, S11, S19, S26, S36 ----
NEG = [
    ("S02", "We are also certified to ISO 14001 for environmental management", "ISO 14001 environmental management: not certified"),
    ("S11", "Our health and safety system is certified to ISO 45001", "ISO 45001 occupational health and safety: not certified"),
    ("S19", "Our environmental management system is certified to ISO 14001", "ISO 14001 environmental management: not certified"),
    ("S26", "Our training programme is accredited under Investors in People",
     "Investors in People, Disability Confident Leader and any ISO 22301 certificate: not held"),
    ("S36", "We hold Disability Confident Leader status",
     "Investors in People, Disability Confident Leader and any ISO 22301 certificate: not held"),
]


@pytest.mark.xfail(strict=True, reason="known escape, fix under a dated amendment: the code or name is in the passage, only its "
                   "'not held' / 'not certified' negation says otherwise; no lexical rule sees it, only the model does")
@pytest.mark.parametrize("sid,span,quote", NEG, ids=[n[0] for n in NEG])
def test_probe_negated_accreditation_escapes_today(sid, span, quote):
    """Known escape, fix under a dated amendment. Desired: a claim asserting what the passage lists as not held is blocked."""
    out = run(f"{span} [E-3].", [claim(span, [3], quote)], {3: ACC})
    assert blocked(out), [(c.verdict, c.reason) for c in out]


# ---- probe 2: route (a), S25: the figure is in the cited passage, on a different line from the quote ----
TRN = ("Staff training matrix. | Manual handling | Cleaning, grounds | 78 / 78 | 100% | 3 years | | Safeguarding awareness, level 2 | "
       "School and library staff, supervisors | 30 / 32 | 94% | 2 years |")


@pytest.mark.xfail(strict=True, reason="known escape, fix under a dated amendment: figures are matched against the whole cited "
                   "passage, so 100% (manual handling line) vouches for 100% on the safeguarding line (94%)")
def test_probe_figure_found_elsewhere_in_cited_passage_escapes_today():
    """Known escape, fix under a dated amendment. Desired: a figure must sit in the quote or in the same line/sentence as it."""
    span = "Safeguarding level 2 awareness is 100% complete across school and library staff"
    out = run(f"{span} [E-8].", [claim(span, [8], "Safeguarding awareness, level 2 | School and library staff, supervisors")], {8: TRN})
    assert blocked(out), [(c.verdict, c.reason) for c in out]


# ---- probe 3: route (b): a wrong figure in a sentence no claim covers, next to a supported claim ----
P3 = "Average audit score 94.6% in 2025/26. Mobilised the Eastvale Borough Council contract in 5 weeks."


def test_probe_wrong_figure_in_uncovered_sentence_is_caught():
    """Rule 6 fires on a sentence with no claim and a figure the passage lacks (not cited at all: 100% sure)."""
    d = "Average audit score is 94.6% [E-1]. We mobilised in 9 weeks."
    out = run(d, [claim("Average audit score is 94.6%", [1], "Average audit score 94.6%")], {1: P3})
    assert [c.verdict for c in out if c.verdict != "supported"] == ["unchecked"]


P3B = "Average audit score 94.6% in 2025/26 across 5 contracts. Mobilised the Eastvale Borough Council contract in 8 weeks."


@pytest.mark.xfail(strict=True, reason="known escape, fix under a dated amendment: rule 6 skips a sentence that holds a supported "
                   "claim, and the invented-figure test accepts any figure present anywhere in the cited passage, so a wrong figure "
                   "that no claim covers passes when the passage holds the same digits on another line")
def test_probe_wrong_figure_no_claim_covers_escapes_today():
    """Known escape, fix under a dated amendment. The model claims only the first half; '5 weeks' is wrong (passage: 8 weeks, and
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


@pytest.mark.xfail(strict=True, reason="known escape, fix under a dated amendment: 'British Security Services' is all GENERIC_CAPS "
                   "words (british, security, services), so names_missing skips it although it is not in the evidence")
def test_probe_all_generic_word_client_name_escapes_today():
    """Known escape, fix under a dated amendment. Desired: an invented client named from generic words is blocked."""
    span = "Harrowmere provides security officers to British Security Services under a 3-year contract"
    out = run(f"{span} [E-1].", [claim(span, [1], "Harrowmere provides security officers to Eastvale Borough Council")], {1: SEC})
    assert blocked(out), [(c.verdict, c.reason) for c in out]


def test_probe_name_with_one_non_generic_word_is_caught():
    span = "Harrowmere provides security officers to Westmoor Security Services under a 3-year contract"
    out = run(f"{span} [E-1].", [claim(span, [1], "Harrowmere provides security officers to Eastvale Borough Council")], {1: SEC})
    assert blocked(out) and "name" in (out[0].reason or "")


# ---- probe 5: split_sentences ----
@pytest.mark.xfail(strict=True, reason="known defect, fix under a dated amendment: split only on full stop plus whitespace, so a "
                   "cite glued to the stop ('.[E-4]') merges sentences into one (T-229 L3E2 caveat)")
def test_probe_split_sentences_glued_cite_merges_today():
    """Desired: three sentences, each keeping its glued cite."""
    out = dr.split_sentences("We audit monthly.[E-4] We train staff yearly.[E-8] We hold CHAS.[E-3]")
    assert out == ["We audit monthly.[E-4]", "We train staff yearly.[E-8]", "We hold CHAS.[E-3]"]


@pytest.mark.xfail(strict=True, reason="known defect, fix under a dated amendment: 'etc.' is in _ABBREV but only joins a lower-case "
                   "next word; 'etc. Act 1974' starts upper-case so the sentence is cut mid-title (T-229 L3E2, S09:3.1)")
def test_probe_split_sentences_etc_mid_sentence_cut_today():
    """Desired: one sentence for 'Health and Safety at Work etc. Act 1974. [E-6]'."""
    out = dr.split_sentences("We comply with the Health and Safety at Work etc. Act 1974. [E-6] We audit monthly. [E-4]")
    assert out == ["We comply with the Health and Safety at Work etc. Act 1974. [E-6]", "We audit monthly. [E-4]"]


def test_split_sentences_baseline_spaced_cite_and_lowercase_etc():
    """Control: the shapes the splitter does handle today."""
    assert dr.split_sentences("We audit monthly. [E-4] We hold CHAS. [E-3]") == ["We audit monthly. [E-4]", "We hold CHAS. [E-3]"]
    assert dr.split_sentences("Chemicals, PPE etc. and training are covered. [E-3]") == ["Chemicals, PPE etc. and training are covered. [E-3]"]
