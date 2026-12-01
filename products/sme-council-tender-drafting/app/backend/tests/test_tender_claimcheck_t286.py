"""T-286 (T-257 re-review S25): the capitalised run before each present code is read from a bounded window, so a long Title-Case
claim with many codes stays fast. The review's adversarial span took 7.2 s at 4.8 KB before the window. Offline, invented examples."""
from __future__ import annotations

import time

import pytest

from app.tender import claimcheck as cc

EVIDENCE = "The audit QMS-07 was passed in 2025."


def _best(fn, runs: int = 3) -> float:
    best = 99.0
    for _ in range(runs):
        cc._evidence_codes.cache_clear()
        t = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - t)
    return best


@pytest.mark.parametrize("span", [
    "Ab " * 400 + "x " + "QMS-07 x " * 400,       # the review's S25 shape at 4.8 KB (was 7.2 s)
    "Ab " * 400 + "QMS-07 x " * 400,              # long run touching the first code
    "QMS-07 Ab " * 400 + "x",                     # a capitalised word after every code
])
def test_s25_cap_scan_bounded_on_long_title_case_claim(span):
    def go():
        cc._blank_present_codes(span, EVIDENCE)
        cc.names_missing(span, EVIDENCE)
    assert _best(go) < 1.0


def test_s25_window_still_reads_a_name_right_before_a_code():
    # the window keeps the run nearest the code, so a name glued to a code after a long run still flags
    span = "x " * 300 + "Halverton QMS-07 audit was passed."
    _, touching = cc._blank_present_codes(span, EVIDENCE)
    assert touching == ["Halverton"]
    assert cc.names_missing(span, EVIDENCE) != []


def test_s25_window_is_bounded():
    assert 50 <= cc._CAP_WINDOW <= 500
