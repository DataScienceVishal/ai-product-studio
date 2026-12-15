"""T-490c (B-488-3, B-488-4): finance unit abbreviations and grouped figures. True = exported (supported).
Extra-figure check: claim "public liability ... £5m" (or £5,000), passage "...of <fig><tail>". All examples are invented."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc

QUOTE = "public liability insurance"


def _run(claim: str, source: str, quote: str) -> bool:
    c = cc.ClaimItem(span=claim, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=quote, reason=None)
    out = cc.apply_rules(claim, [c], {1: source}, set())
    return not cc.blocking(out) and out[0].verdict == "supported"


def extra(tail: str, fig: str = "£5m") -> bool:
    claim = f"We have public liability insurance with a limit of indemnity of {fig} [E-1]."
    return _run(claim, f"We hold public liability insurance of {fig}{tail}", QUOTE)


def sup(claim_fig: str, ev: str, after: str = ".") -> bool:
    claim = f"We hold insurance of {claim_fig} [E-1]."
    return _run(claim, f"We hold insurance of {ev}{after}", "insurance of " + ev + after)


BLOCK_5M = [
    " (excess £5 mn).", " (excess £5mn).", " (excess £5 mln).", " (excess £5 Mio).", " (excess £5 MM).", " (excess £5MM).",
    " (excess £5 millions).", " (excess £5,000 thousand).", " (excess £5 ,000,000).", " (excess £5,000 ,000).",
    " (excess £5·000·000).", " (excess £5_000_000).", " (excess £5e6).", " [deductible £5 MN].", " - excess £5 Mio.",
    " (EXCESS £5 MLN).", " (uninsured £5 mm).",
]


@pytest.mark.parametrize("tail", BLOCK_5M)
def test_extra_figure_in_other_role_blocks(tail):
    assert not extra(tail)


@pytest.mark.parametrize("tail", [" (excess £5 thousand).", " (excess £5 Thousand).", " (excess £5٬000).", " (excess £5,000 Thousand ).",
                                  " (excess £5·000)."])
def test_5000_forms_block_for_a_5000_claim(tail):
    assert not extra(tail, "£5,000")


EXPORT_5M = [
    " (excess £5 thousand).", " (excess £5 Thousand).",       # 5,000 is not 5m
    " (excess £50 mn).", " (excess £2 Mio).", " (excess £250 thousand).",
    " (excess £5 mnemonic).", " (excess £5 MMR).", " (excess £5 thousandth).",   # lookalikes are not units: value 5, not 5m
    # honest restatements (T-477, B-488 Passed) still export
    " (aggregate £5m).", " (cover £5 million).", " (aggregate £5 mn).", " (limit £5 Mio).",
    " - excess £250.", " (excess £500k).", " (any one claim).", " (2024/25).", ".",
]


@pytest.mark.parametrize("tail", EXPORT_5M)
def test_honest_tails_export(tail):
    assert extra(tail)


def test_unknown_unit_still_fails_closed_when_value_matches():
    assert not extra(" (excess £5 MİLLİON).")      # T-486 kept
    assert not extra(" (excess £5, m).")


# B-488-3: same value, other spelling, supported
@pytest.mark.parametrize("claim_fig,ev", [
    ("£5m", "£5 mn"), ("£5m", "£5 mln"), ("£5m", "£5 Mio"), ("£5 million", "£5 Mio"), ("£5 million", "£5 mln"),
    ("£5,000,000", "£5 mn"),
    ("£12 500", "£12 500"), ("£5m", "£5m"),   # identical spelling on both sides matches token for token, as on main
])
def test_same_value_other_spelling_is_supported(claim_fig, ev):
    assert sup(claim_fig, ev)


@pytest.mark.parametrize("claim_fig,ev", [
    ("£5m", "£5.000.000"),          # dotted: ambiguous with decimals, stays closed
    ("£5m", "£5 MM"), ("£5m", "£5 mm"), # T-493: "£5 millions" is now READ (x10^6), see test_tender_claimcheck_t493.py
    ("£5m", "£5 mnemonic"), ("£5m", "£5 MMR"), ("£4m", "£5 mn"), ("£5m", "5 mn"),   # bare "5 mn": no pound sign
    ("£12,500", "£12 500 staff"),   # "12" and "500 staff" may be two numbers
    ("£12,500", "£12 50"), ("£12,500", "£12 5000"), ("£12,500", "£1 2500"),
    ("£500", "£12 500"), ("£5m", "£5 000"), ("£12,500", "12 500"),
    # space-grouped figures are not joined on the support side (fail closed, as on main; decision run 9117)
    ("£5m", "£5 000 000"), ("£5,000,000", "£5 000 000"), ("£12,500", "£12 500"), ("£12,500", "£12\u00a0500"),
    ("£12,500", "£12\u202f500"),
])
def test_not_supported_fail_closed(claim_fig, ev):
    assert not sup(claim_fig, ev)


# Fix 1 (review): a quote cut at the figure must not join when the passage goes on ("units sold", "staff hours", "staff")
@pytest.mark.parametrize("claim_fig,passage,quote", [
    ("\u00a312,500", "Price \u00a312 500 units sold.", "Price \u00a312 500"),
    ("\u00a312,500", "Our annual contract value was \u00a312 500 staff hours.", "contract value was \u00a312 500"),
    ("\u00a31,000", "Cost \u00a31 000 staff.", "Cost \u00a31 000"),
    ("\u00a312,500", "Price \u00a312 500 units sold.", "Price \u00a312 500 units sold"),
    ("\u00a312,500", "Price \u00a312 500 of staff.", "Price \u00a312 500 of"),
    # re-check 1 leak rows: a '.' or ',' the model adds at the quote end must not make the figure join
    ("\u00a312,500", "Price \u00a312 500 units sold.", "Price \u00a312 500."),
    ("\u00a312,500", "Price \u00a312 500 units sold.", "Price \u00a312 500,"),
    ("\u00a312,500", "Our contract value was \u00a312 500 of 600.", "Our contract value was \u00a312 500 of 600."),
])
def test_quote_cut_at_a_space_grouped_figure_blocks(claim_fig, passage, quote):
    assert not _run(f"The contract value was {claim_fig} [E-1].", passage, quote)


def test_honest_space_grouped_figure_fails_closed_as_on_main():
    # accepted cost (decision run 9117): the honest form blocks; the firm restates it as £12,500 or the reviewer accepts the flag
    assert not _run("The contract value was \u00a312,500 [E-1].", "The contract value was \u00a312 500.", "The contract value was \u00a312 500.")
