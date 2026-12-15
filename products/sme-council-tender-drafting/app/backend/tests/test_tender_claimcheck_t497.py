"""T-497 (T-496 review F-6): a pound sign wrapped onto the next line ("£\n5 bln", a PDF line wrap) still makes the figure a pound figure,
so an unread scale word after it fails closed instead of the figure reading as a bare 5."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc


def _sup(claim_fig: str, ev: str, lead: str = "We hold insurance of") -> bool:
    span = f"{lead} {claim_fig} [E-1]."
    quote = f"{lead} {ev}."
    item = cc.ClaimItem(span=span, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=quote, reason=None)
    return cc.apply_rules(span, [item], {1: quote}, set())[0].verdict == "supported"


@pytest.mark.parametrize("ev", ["£\n5 bln", "£\r\n5 bln", "£ \n 5 bln", "£\n5 mil", "£\n5 (bn)", "£\n5\nM&S"])
def test_f6_wrapped_sign_with_unread_word_blocks(ev):
    assert not _sup("£5", ev)
    assert not _sup("£5", ev, lead="Turnover was")


@pytest.mark.parametrize("claim,ev", [("£5", "£\n5"), ("£5m", "£\n5m"), ("£5 million", "£\r\n5 million"), ("£5,000", "£ \n5,000")])
def test_f6_wrapped_sign_honest_exports(claim, ev):
    assert _sup(claim, ev)


@pytest.mark.parametrize("claim,ev", [("£5m", "£\n5"), ("£6", "£\n5"), ("£5", "£\n\n5 staff")])
def test_f6_wrong_or_two_breaks_block(claim, ev):
    assert not _sup(claim, ev)
