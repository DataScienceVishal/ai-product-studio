"""T-279: weak nouns after ",", "and", "/" and "[...]" following a cite block like "(" and ";" tails (T-277 review suggestion 3). Offline; invented."""
from __future__ import annotations

import time

import pytest

from app.tender import claimcheck as cc
from tests.test_tender_claimcheck_t271b import run

_C = "Our staff are trained to BICSc standards"


@pytest.mark.parametrize("tail", [
    " [E-1], weekend rates.", " [E-1] and service credits.", " [E-1] / weekend rates.", " [E-1] [weekend rates].",
    " [E-1], and service credits.", " [E-1] & price freeze.", " [E-1], ten weeks.", " [E-1] or penalty-free cancellation.",
    " [E-1], [E-2], weekend rates.", " [E-1] and [E-2] and service credits.", " [E-1],weekend rates.", " [E-1] [ weekend rates ].",
    " [E-1], fees: none.", " [E-1] / 24/7 cover.",
])
def test_weak_noun_after_separator_blocks(tail):
    assert cc.blocking(run(_C + tail)), tail


@pytest.mark.parametrize("tail", [
    " [E-1], [E-2].", " [E-1] and [E-2].", " [E-1] / [E-2].", " [E-1] [E-2].", " [E-1], and [E-2].", " [E-1] and",
    " [E-1], see Appendix C.", " [E-1] [see Appendix C].", " [E-1],",
    " [E-1] / ",
])
def test_honest_tail_after_separator_passes(tail):
    assert not cc.blocking(run(_C + tail)), tail


def test_covered_words_are_dropped_before_the_test():
    d = "x [E-1], weekend rates."
    toks = [("weekend", 9, 16), ("rates", 17, 22)]
    starts = [t[1] for t in toks]
    c = d.index("]") + 1
    assert cc._sep_tail(d, c, 0, len(d), toks, starts, []) == "weekend rates"
    assert cc._sep_tail(d, c, 0, len(d), toks, starts, [(9, 22)]) is None


def test_tail_is_linear():
    for tail in (" [E-1], " * 12000 + "x.", " [E-1] and " * 9000 + "x.", " [E-1] [ " * 9000 + "x."):
        best = 1e9
        for _ in range(3):   # T-328b F3: best of three, load-robust
            t = time.perf_counter()
            cc.blocking(run(_C + tail))
            best = min(best, time.perf_counter() - t)
        assert best < 1.5, tail[:12]


def test_vl_units_constant_feeds_both_regexes():
    for u in cc._VL_UNITS.split("|"):
        assert cc._VL_STRONG.search(f"ten {u}s") and cc._HEAD_VERBLESS.search(f"ten {u}s"), u
    for u in ("week", "month", "year"):
        assert not cc._VL_STRONG_IN.search(f"ten {u}s")


def test_t494b_certificates_attached_is_an_accepted_false_block():
    """T-494b: "certificates" is not a scaffold word (it can carry a credential claim), so this once-honest tail now blocks."""
    assert cc.blocking(run(_C + " [E-1] and our certificates are attached."))
