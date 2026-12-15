"""T-273 review round 1: C1 (linear 24/7 pattern), C2 (label/value state words shared with _VL_CORE), reviewer suggestions 1 and 3.
Offline, invented examples only."""
from __future__ import annotations

import time

import pytest

from app.tender import claimcheck as cc
from tests.test_tender_claimcheck_t271b import CL, PASSAGES, _CL, run


@pytest.mark.parametrize("junk", ["-" * 29000, " -" * 14500, "‐" * 29000, " " * 29000])
def test_c1_twentyfour_slash_seven_pattern_is_linear(junk):
    # best of 3 so a loaded CI box cannot fail it; the quadratic pattern took 2.6 to 3.6 s per run, linear takes about 0.03 s
    best = 9.0
    for _ in range(3):
        t = time.perf_counter()
        cc.apply_rules(f"{_CL[:-1]} - 24{junk}x.", [CL], PASSAGES, set())
        cc._VL_STRONG.search("24" + junk + "x")
        cc._VL_STRONG_IN.search("24" + junk + "x")
        best = min(best, time.perf_counter() - t)
    assert best < 0.5


@pytest.mark.parametrize("label", ["Price", "Prices", "Pricing", "Fees", "Charges", "Costs", "Uplift", "Surcharges"])
@pytest.mark.parametrize("value", ["fixed", "frozen", "held", "locked", "capped", "unchanged", "guaranteed", "protected", "stable", "static",
                                   "Fixed"])
@pytest.mark.parametrize("sep", [": ", " - ", "\n", "\n---\n", ":\n"])
def test_c2_label_state_word_split_by_separator_blocks(label, value, sep):
    assert cc.blocking(run(f"{label}{sep}{value}\n{_CL}")), (label, sep, value)


def test_c2_uplift_state_word_adjacent_is_a_strong_term():
    assert cc._VL_STRONG.search("uplift capped") and cc._VL_STRONG.search("uplifts frozen")


@pytest.mark.parametrize("phrase", ["year-round", "year round", "all-year-round", "day and night", "day-and-night"])
def test_year_round_and_day_and_night_block_in_tail_and_heading(phrase):
    assert cc.blocking(run(f"Our staff are trained to BICSc standards [E-1] {phrase}."))
    assert cc.blocking(run(f"Cover - {phrase}\n{_CL}"))


@pytest.mark.parametrize("draft", [
    f"{_CL[:-1]} [E-1]: see Appendix B.", _CL,
])
def test_honest_cases_still_pass(draft):
    assert not cc.blocking(run(draft)), draft


def test_a_claim_covering_the_label_value_line_is_not_flagged():
    draft = "Fees: nil [E-1]."
    claim = cc.ClaimItem(span="Fees: nil", kind="factual", cited_ids=[1], verdict="supported", evidence_quote="No fees are charged.", reason=None)
    out = cc.apply_rules(draft, [claim], {1: "No fees are charged."}, set())
    assert not [c for c in out if "part of this sentence" in (c.reason or "")]


@pytest.mark.parametrize("draft", [f"Conflicts of interest: none\n{_CL}", f"Subcontracting: none\n{_CL}", f"Increases in headcount: none\n{_CL}"])
def test_t494b_uncited_none_label_is_an_accepted_false_block(draft):
    """T-494b: "none" is an OPINION_NEVER word (an uncited "none" is itself a claim: no subcontracting, no conflicts), so the short-run
    allowlist blocks these label lines. They passed under the denylist because a one-word run held no credential word."""
    assert cc.blocking(run(draft)), draft
