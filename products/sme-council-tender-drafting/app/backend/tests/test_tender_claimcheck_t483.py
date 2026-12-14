"""T-483: cited figure after a non-restatement word with digit-group separators other than the UK comma (T-480 review suggestion 1),
and the honest-ambiguity pins (suggestion 4). Claim "public liability ... £5m", quote "public liability insurance". True = exported.
All examples are invented."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc
from .test_tender_claimcheck_t298 import QUOTE, exported

SEPS = {"space": " ", "nbsp": " ", "thin": " ", "nnbsp": " ", "apos": "'", "rsquo": "’"}
SEP_BLOCK = [f" (excess £5{s}000{s}000)." for s in SEPS.values()] + [
    " (excess £5 000 000).", " (excess £5'000'000).", " [excess £5 000 000].", " - excess £5 000 000.", " (deductible 5 000 000).",
    " (excess £5 000 000).", " (excess £5 000 000).", " (excess £5 000 000).", " (excess £5’000’000).",
    " (excess £5.000,000).", " (excess £0,005bn).", " (excess £5,000.000,0).", " (excess £5.000.000,00).",
    " (aggregate £5 000 000) (excess).",
]
HONEST_EXPORT = [
    " (aggregate £5m).", " [cover £5m].", " - total £5m.", " (aggregate £5,000,000).", " (aggregate £5 000 000).", " (excess £250 000).",
    " (excess £250,000).", " (excess £2 500).", " (excess £12 500 staff).",
    # re-check 2 C3: a unit-like word after a stray comma is read as the unit and the value is checked (these export on main)
    " (staff 12, M&E works follow).", " (phase 2, M & E).", " (phase £250, K-Rail used).", " (staff 2, BN roads).",
    " (phase 2, Million Ltd).", " (staff 12, m/s).",
]

STRAY = ["£5,m", "5,m", "£5,000,k", "£5,.000m", "£5,,000,000", "£5,000,,000", "£5,,000k",
         "£5, m", "5, m", "£5,\u00a0m", "£5,\tm", "£5,000, k"]   # re-check 1 C2: whitespace before the unit
STRAY_BLOCK = [f"{o}{w} {f})." if o == " (" else f"{o}{w} {f}." for o in (" (", " [", " - ") for w in ("excess", "deductible", "reserve", "uninsured", "pending", "staff")
               for f in STRAY]
STRAY_BLOCK = [t.replace(" [", " [", 1).replace(")", "]", 1) if t.startswith(" [") else t for t in STRAY_BLOCK]


@pytest.mark.parametrize("tail", STRAY_BLOCK)
def test_stray_separator_fails_closed(tail):
    assert not exported(tail)


@pytest.mark.parametrize("tail", SEP_BLOCK)
def test_separator_spelling_of_cited_figure_blocks(tail):
    assert not exported(tail)


@pytest.mark.parametrize("tail", HONEST_EXPORT[:3] + HONEST_EXPORT[3:])
def test_honest_restatements_and_other_figures_export(tail):
    assert exported(tail)


def _ex(claim: str, source: str) -> bool:
    c = cc.ClaimItem(span=claim, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=QUOTE, reason=None)
    out = cc.apply_rules(claim, [c], {1: source}, set())
    return not cc.blocking(out) and out[0].verdict == "supported"


def test_ambiguous_5_000_blocks_against_5000_claim():
    claim = "We have public liability insurance with a limit of indemnity of £5,000 [E-1]."
    assert not _ex(claim, "We hold public liability insurance of £5,000 (excess £5.000).")


def test_ambiguous_5_000_exports_against_5m_claim():
    assert exported(" (excess £5.000).")


def test_space_grouped_5000_blocks_against_5000_claim():
    claim = "We have public liability insurance with a limit of indemnity of £5,000 [E-1]."
    assert not _ex(claim, "We hold public liability insurance of £5,000 (excess £5 000).")
