"""T-492 (B-492-1): "thousand" is a scale word for a pound figure, so "£250 thousand" is read as £250,000 and cannot be backed by "£250 MM"
(250 million), "£250 millions" or "£250 mil". True = exported (supported). All examples are invented."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc


def _sup(claim_fig: str, ev: str) -> bool:
    claim = f"We hold insurance of {claim_fig} [E-1]."
    c = cc.ClaimItem(span=claim, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=f"insurance of {ev}.", reason=None)
    out = cc.apply_rules(claim, [c], {1: f"We hold insurance of {ev}."}, set())
    return not cc.blocking(out) and out[0].verdict == "supported"


@pytest.mark.parametrize("ev", ["£250 MM", "£250 mm", "£250 millions", "£250 mil", "£250 million", "£250m", "£250 mn", "£250 Mio", "£250,000,000"])
def test_thousand_claim_is_not_backed_by_a_million_spelling(ev):
    assert not _sup("£250 thousand", ev)


@pytest.mark.parametrize("claim,ev", [("£250 thousand", "£250 thousand"), ("£250 thousand", "£250,000"), ("£250 thousand", "£250k"),
                                      ("£250,000", "£250 thousand"), ("£250k", "£250 thousand"), ("£5 million", "£5 million")])
def test_same_value_still_exports(claim, ev):
    assert _sup(claim, ev)


@pytest.mark.parametrize("claim", ["£250,000,000", "£250m", "£250 mn"])
def test_million_claim_is_not_backed_by_thousand(claim):
    assert not _sup(claim, "£250 thousand")
