"""T-273: generic closes of the T-271b review gaps. Offline; every example is invented for this task (no spent eval set read).
1. around-the-clock / round-the-clock / all-year-round (hyphen and space variants) on a heading line block.
2. A commercial label and its value split by a separator or separator line ("Uplift: none", "Fees\\n---\\nnil"), and weak commercial
   nouns in the trailing segment after a cite ("[E-1]: weekend rates."), block.
3. Honest headings with listed words still fail closed (xfails in test_tender_claimcheck_t271b.py stay): a generic exemption would also
   let "Weekend cover at standard rates" and "Fees: nil" through, because the checker cannot tell a heading from a one-line claim."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc
from tests.test_tender_claimcheck_t271b import _CL, run


@pytest.mark.parametrize("phrase", [
    "around the clock", "around-the-clock", "Around The Clock", "round the clock", "round-the-clock", "all year round", "all-year-round",
    "All Year Round", "every year round", "24/7", "24-7", "24 / 7",
])
@pytest.mark.parametrize("layout", ["Staffing - {p} cover\n{c}", "{p} cover\n{c}", "Staffing: {p}\n{c}", "Staffing\n- {p} cover\n{c}",
                                    "Staffing – {p} cover\n{c}"])
def test_around_the_clock_variants_on_heading_lines_block(phrase, layout):
    assert cc.blocking(run(layout.format(p=phrase, c=_CL))), (phrase, layout)


@pytest.mark.parametrize("tail", ["around-the-clock", "round the clock", "all-year-round", "all year round"])
def test_around_the_clock_variants_inline_block(tail):
    assert cc.blocking(run(f"Our staff are trained to BICSc standards {tail} [E-1]."))


@pytest.mark.parametrize("label", ["Uplift", "Fees", "Charges", "Costs", "Price", "Pricing", "Surcharges", "Increases", "Rates"])
@pytest.mark.parametrize("value", ["none", "nil", "None", "Nil", "no change", "no increase", "nought"])
@pytest.mark.parametrize("sep", [": ", " - ", ":\n", "\n", "\n---\n", "\n\n", "\n\n---\n\n", " – "])
def test_label_value_split_by_separator_blocks(label, value, sep):
    assert cc.blocking(run(f"{label}{sep}{value}\n{_CL}")), (label, sep, value)


@pytest.mark.parametrize("draft", [
    "Our staff are trained to BICSc standards [E-1]: weekend rates.",
    "Our staff are trained to BICSc standards [E-1] - weekend rates.",
    "Our staff are trained to BICSc standards [E-1]: service credits.",
    "Our staff are trained to BICSc standards [E-1]: bank holiday cover.",
    "Our staff are trained to BICSc standards [E-1]: Uplift: none",
    "Our staff are trained to BICSc standards [E-1]\nUplift\n---\nnone",
])
def test_weak_nouns_and_label_value_in_trailing_segment_block(draft):
    assert cc.blocking(run(draft)), draft


def test_plain_cited_sentence_still_passes():
    assert not cc.blocking(run(_CL))


def test_label_value_rule_needs_a_commercial_label():
    assert not cc._label_value("conflicts of interest", [("none", 0, 4)])
    assert not cc._label_value("", [("none", 0, 4)])
    assert cc._label_value("uplift", [("none", 0, 4)])
