"""T-278: T-277 review suggestions 1, 2, 4, 5. Offline; every example is invented for this task.
1. `_post_cite_tail` is linear (unclosed "(" groups are not rescanned per cite).
2. A covered token no longer skips the whole tail group: covered tokens are dropped and the remainder is tested.
4. 24/7/365 and 24-7-52 are 24/7 clauses again (the reason names the clause); real dates still are not.
5. The date lookahead is one constant, `_NOT_DATE`."""
from __future__ import annotations

import re
import time

import pytest

from app.tender import claimcheck as cc
from tests.test_tender_claimcheck_t271b import _CL, partial, run

def _best_of(fn, n=3):
    """T-328b F3: best of n runs, so a loaded CI host cannot fail a linear-time check on one slow scheduler slice."""
    best, out = 1e9, None
    for _ in range(n):
        t = time.perf_counter()
        out = fn()
        best = min(best, time.perf_counter() - t)
    return best, out


_CLAIMED = "Our staff are trained to BICSc standards"


@pytest.mark.parametrize("unit", [" [E-1] (", " [E-1]; (", "; [E-1] (", " [E-1] ( [E-1];"])
def test_post_cite_tail_is_linear(unit):
    n = 64000 // len(unit)
    draft = _CLAIMED + unit * n + "x."
    took, out = _best_of(lambda: run(draft))
    assert took < 1.0, (unit, took)
    assert not cc.blocking(out)   # nothing but empty brackets: still honest


def test_post_cite_tail_linear_with_a_commitment_at_the_end():
    draft = _CLAIMED + " [E-1] (" * 8000 + "service credits."
    took, out = _best_of(lambda: run(draft))
    assert took < 1.0, took
    assert cc.blocking(out)


@pytest.mark.parametrize("draft", [
    f"{_CLAIMED} [E-1] (Our staff are trained to BICSc standards, service credits).",
    f"{_CLAIMED} [E-1]; {_CLAIMED}, weekend rates.",
    f"{_CLAIMED} [E-1] ({_CLAIMED}; fees: none).",
    f"{_CLAIMED} [E-1] (Our staff are trained to BICSc standards, 24/7 cover).",
])
def test_covered_token_does_not_hide_the_rest_of_the_group(draft):
    assert cc.blocking(run(draft)), draft


@pytest.mark.parametrize("tail", [
    "(see Appendix C)", "; see schedule", "(attached as PDF)", "(see our policy)",
    "; details below", "(see [E-2])",
    f"({_CLAIMED})", f"; {_CLAIMED}",
])
def test_honest_tails_still_pass(tail):
    assert not cc.blocking(run(f"{_CLAIMED} [E-1] {tail}.")), tail


# T-494b: the short-run decision is an allowlist; these were honest tails under the denylist and now block (accepted fail-closed cost:
# "certificate(s)" and "renewed"/"annually" can each carry a credential or frequency claim, so they are not scaffold words).
@pytest.mark.parametrize("tail", ["(certificate on file)", "; certificates are attached", "(renewed annually)"])
def test_t494b_accepted_false_blocks(tail):
    assert cc.blocking(run(f"{_CLAIMED} [E-1] {tail}.")), tail


@pytest.mark.parametrize("phrase", ["24/7/365", "24-7-52", "24/7/52", "24‑7‑365", "24 / 7 / 365"])
def test_24_7_365_names_the_24_7_clause(phrase):
    assert re.search(cc._VL_CORE, phrase), phrase   # the hyphen / spaced forms are covered by _VL_CORE only (as on main)
    if "/" in phrase and " " not in phrase:
        for rx in (cc._COMMIT_CLAUSE, cc._HEAD_COMMIT, cc._HEAD_VERBLESS):
            assert rx.search(phrase), (rx.pattern[:30], phrase)
    assert cc.blocking(run(f"Staffing - {phrase}\n{_CL}"))
    out = run(f"{_CLAIMED} {phrase} [E-1].")
    assert cc.blocking(out)


def test_24_7_365_reason_names_the_clause():
    out = run(f"{_CLAIMED} 24/7/365 [E-1].")
    assert partial(out) and "24/7/365" in partial(out)[0].reason


@pytest.mark.parametrize("date", ["24-7-2026", "24/7/2026", "24 - 7 - 2026", "24/7 2026", "24-7-26", "24/7/3652", "24/7/5"])
def test_dates_are_still_not_24_7(date):
    for rx in (cc._HEAD_VERBLESS, cc._COMMIT_CLAUSE, cc._HEAD_COMMIT):
        assert not rx.search(date), (rx.pattern[:30], date)


@pytest.mark.parametrize("rx_name", ["_COMMIT_CLAUSE", "_HEAD_COMMIT", "_HEAD_VERBLESS", "_VL_STRONG"])
def test_not_date_rule_is_shared_behaviour(rx_name):
    # every 24/7 pattern applies the same date exemption: 24/7 and 24/7/365 match, dates do not (behaviour, not a source grep)
    rx = getattr(cc, rx_name)
    for ok in ("24/7", "24/7/365", "24/7 cover"):
        assert rx.search(ok), (rx_name, ok)
    for date in ("24-7-2026", "24/7/2026", "24/7 2026", "24/7/3652"):
        assert not rx.search(date), (rx_name, date)
