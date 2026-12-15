"""T-277: T-273 review round 2 "Remaining suggestions". Offline; every example is invented for this task.
1. "year round-up" is not "year round" (lookahead after "round"), every real "year round" form still blocks.
2. "(...)" and ";" tails right after a citation are checked like the T-271b tail after ' - ' or ':'.
3. A date such as 24-7-2026 is not "24/7 cover"."""
from __future__ import annotations

import time

import pytest

from app.tender import claimcheck as cc
from tests.test_tender_claimcheck_t271b import _CL, partial, run


@pytest.mark.parametrize("head", ["Year round-up meeting", "Year round-up", "year round-up\n", "Year-round-up meeting"])
def test_year_round_up_heading_passes(head):
    assert not cc.blocking(run(f"{head}\n{_CL}")), head


@pytest.mark.parametrize("phrase", ["all year round", "all-year-round", "year‑round", "year-round", "Year round", "year‐round", "every year round",
                                    "all year round."])
@pytest.mark.parametrize("layout", ["{p} cover\n{c}", "Staffing - {p} cover\n{c}", "Staffing: {p}\n{c}"])
def test_year_round_forms_still_block(phrase, layout):
    assert cc.blocking(run(layout.format(p=phrase, c=_CL))), (phrase, layout)


@pytest.mark.parametrize("tail", ["all year round", "all-year-round", "year‑round cover", "year round cover"])
def test_year_round_inline_still_blocks(tail):
    assert cc.blocking(run(f"Our staff are trained to BICSc standards {tail} [E-1]."))


@pytest.mark.parametrize("draft", [
    "Our staff are trained to BICSc standards [E-1] (service credits).",
    "Our staff are trained to BICSc standards [E-1]; weekend rates.",
    "Our staff are trained to BICSc standards [E-1] (fees: none).",
    "Our staff are trained to BICSc standards [E-1] (24/7 cover).",
    "Our staff are trained to BICSc standards [E-1]; price freeze.",
    "Our staff are trained to BICSc standards [E-1] (one hour response).",
    "Our staff are trained to BICSc standards [E-1]; fees: nil.",
    "Our staff are trained to BICSc standards [E-1] (see Appendix C); weekend rates.",
    "Our staff are trained to BICSc standards [E-1] (no extra charge).",
])
def test_bracket_and_semicolon_tails_after_a_cite_block(draft):
    assert cc.blocking(run(draft)), draft


@pytest.mark.parametrize("draft", [
    "Our staff are trained to BICSc standards [E-1] (see Appendix C).",
    "Our staff are trained to BICSc standards [E-1]; see schedule.",
    "Our staff are trained to BICSc standards [E-1] (see Appendix C); see schedule.",
    "Our staff are trained to BICSc standards [E-1]. Our staff are trained to BICSc standards [E-1].",
])
def test_honest_tails_after_a_cite_still_pass(draft):
    assert not cc.blocking(run(draft)), draft


def test_tail_reason_names_the_fragment():
    out = run("Our staff are trained to BICSc standards [E-1] (service credits).")
    assert partial(out) and "service credits" in partial(out)[0].reason


@pytest.mark.parametrize("date", ["24-7-2026", "24/7/2026", "24‑7‑2026", "24 - 7 - 2026", "24-7/2026", "24/7 2026"])
def test_date_like_24_7_is_not_24_7_cover(date):
    for rx in (cc._VL_STRONG, cc._HEAD_VERBLESS, cc._COMMIT_CLAUSE, cc._HEAD_COMMIT):
        assert not rx.search(date), (rx.pattern[:30], date)
    for layout in ("Review date {d}\n{c}", "{d}\n{c}"):
        out = run(layout.format(d=date, c=_CL))
        assert not partial(out), (date, layout)   # a date is never an uncovered 24/7 clause (the cite stays unchecked for its date figure)


@pytest.mark.parametrize("phrase", ["24/7", "24-7", "24 / 7", "24/7 cover", "24/7, 365 days"])
def test_real_24_7_still_blocks(phrase):
    assert cc.blocking(run(f"Staffing - {phrase}\n{_CL}"))
    assert cc.blocking(run(f"Our staff are trained to BICSc standards {phrase} [E-1]."))


def _timed(fn):
    t = time.perf_counter()
    fn()
    return time.perf_counter() - t


def test_new_lookaheads_stay_linear():
    for n in (2000, 20000):
        bad = "year " * n + "round-" * 3 + "24 - " * n
        def go():
            cc._VL_STRONG.search(bad)
            cc._COMMIT_CLAUSE.search(bad)
            cc._HEAD_COMMIT.search(bad)
        best = min(_timed(go) for _ in range(3))   # T-328b F3: best of three, load-robust
        assert best < 1.0, n


def test_t494b_all_year_round_up_heading_is_an_accepted_false_block():
    """T-494b: "year" and "round" are not scaffold words (a year-round commitment is a claim), so this once-honest heading now blocks."""
    assert cc.blocking(run(f"All year round-up\n{_CL}"))
