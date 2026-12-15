"""T-495 (F-1, S-1, S-2): scale-like words outside the read set (bln, bns, bil, bill, grand, thou, mrd, lakh(s), crore(s), mi) are unreadable
after a pound figure: fail closed, both directions. Honest restatements keep exporting. All examples are invented. True = exported."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc


def _sup(claim_fig: str, ev: str, lead: str = "We hold insurance of") -> bool:
    claim = f"{lead} {claim_fig} [E-1]."
    c = cc.ClaimItem(span=claim, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=f"{lead} {ev}.", reason=None)
    out = cc.apply_rules(claim, [c], {1: f"{lead} {ev}."}, set())
    return not cc.blocking(out) and out[0].verdict == "supported"


WORDS = ["bln", "bil", "bill", "bns", "mrd", "grand", "thou", "lakh", "lakhs", "crore", "crores", "mi"]
SPACINGS = ["", " ", " "]
CASES = ["", "BLN", "Grand"]


def _spell(w, sp, case):
    return {"": w, "BLN": w.upper(), "Grand": w.capitalize()}[case]


@pytest.mark.parametrize("w", WORDS)
@pytest.mark.parametrize("sp", SPACINGS)
@pytest.mark.parametrize("case", CASES)
def test_new_unread_word_claim_vs_plain_evidence_blocks(w, sp, case):
    assert not _sup(f"£5{sp}{_spell(w, sp, case)}", "£5")


@pytest.mark.parametrize("w", WORDS)
@pytest.mark.parametrize("sp", SPACINGS)
@pytest.mark.parametrize("case", CASES)
def test_new_unread_word_in_evidence_backs_nothing(w, sp, case):
    assert not _sup("£5", f"£5{sp}{_spell(w, sp, case)}")


@pytest.mark.parametrize("w", WORDS)
@pytest.mark.parametrize("other", ["£5m", "£5,000,000", "£5bn", "£5k", "£5 thousand", "£5 million", "£5 bln"])
def test_new_unread_word_never_matches_another_spelling(w, other):
    assert not _sup(f"£5 {w}", other)
    assert not _sup(other, f"£5 {w}")


# Out of scope (reported, not fixed): the extra-figure check (_UNIT_ALT, "(excess £5 bln)") does not know these words; same as main.


# ---- honest restatements keep exporting (identical text both sides)
@pytest.mark.parametrize("fig", ["£5 per hour", "£5m of turnover", "£250 each", "£5 by", "£5 bonus", "£5 miles", "£5 mileage", "£5 to be paid",
                                 "£12.5m turnover", "£5 million in mill fees", "£5 billing", "£5 grandparents", "£5 thousand", "£5 million",
                                 "£5 billion", "£5 bn", "£5 bonds", "£5 mill fees", "£5 thousand miles", "£5 grants", "£5 lakeside"])
def test_honest_restatement_exports(fig):
    if fig.startswith("£5 mill fees"):
        pytest.skip("covered below as deliberate block")
    assert _sup(fig, fig)


def test_bn_and_glued_bn_stay_readable():
    assert _sup("£5 bn", "£5bn")
    assert _sup("£5bn", "£5,000,000,000")
    assert _sup("£12.5m turnover", "£12,500,000 turnover")


# ---- S-2: accepted fail-closed honest blocks. DELIBERATE: "b" and "mill" are unread scale-like words, so these block even when the
# claim restates the evidence verbatim. Changing them must be a decision, not a side effect.
@pytest.mark.parametrize("fig", ["£5 b/f", "£5 b", "£5 mill hire", "£5 bill", "£5 mi"])
def test_accepted_honest_fail_closed_blocks(fig):
    assert not _sup(fig, fig)
