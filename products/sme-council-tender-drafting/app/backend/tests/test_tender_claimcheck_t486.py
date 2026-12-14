"""T-486 (T-485 security L1): a unit or number word with a Turkish dotted/dotless i, matched case-insensitively, must not raise
(it maps to the ASCII word via unit_key, so the cited figure in another role still blocks). Claim "public liability ... \u00a35m", quote "public liability insurance". True = exported. All examples are invented."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc
from app.tender.trendclaims import unit_key

from .test_tender_claimcheck_t298 import QUOTE, exported

ODD_UNITS = [" (excess 5 m\u0131ll\u0131on).", " (excess \u00a35 M\u0130LL\u0130ON).", " (excess \u00a35, m\u0131ll\u0131on).",
             " - deductible 5 M\u0130LL\u0130ON.", " [reserve \u00a35 m\u0131ll\u0131on]."]


@pytest.mark.parametrize("tail", ODD_UNITS)
def test_non_ascii_unit_case_form_blocks_without_error(tail):
    assert not exported(tail)


@pytest.mark.parametrize("tail", [" (aggregate \u00a35 MILLION).", " (excess \u00a3250 Million)."])
def test_ascii_case_forms_unchanged(tail):
    assert exported(tail)


def test_unit_key_maps_turkish_i_forms():
    assert unit_key("m\u0131ll\u0131on") == unit_key("M\u0130LL\u0130ON") == "million"
    assert unit_key("\u212a") == "k"


TURKISH_CLAIMS = [
    "Turnover reached \u00a35 m\u0131ll\u0131on in 2025 [E-1].",
    "Turnover reached \u00a35 M\u0130LL\u0130ON, up from \u00a34.1m in 2024 [E-1].",
    "Turnover rose f\u0131ve-fold to \u00a32.5 B\u0130LL\u0130ON [E-1].",
    "We employ \u00a35\u212a staff and tr\u0131pled output, s\u0130x times over [E-1].",
    "Retention was f\u0131ve per cent in 2025 [E-1].",     # review C1: _word_value
    "Retention was F\u0130VE point two per cent [E-1].",
    "Turnover doubled in f\u0131ve years to 2025 [E-1].",     # review C1: trendclaims._anchor
    "Turnover was s\u0130x times as high in 2025 [E-1].",
]
SOURCE = "Turnover 2025: \u00a35 m\u0131ll\u0131on. Turnover 2024: \u00a34.1 M\u0130LL\u0130ON. Output rose f\u0130ve-fold, to \u00a32.5bn."


@pytest.mark.parametrize("claim", TURKISH_CLAIMS)
def test_rules_do_not_raise_on_turkish_i_unit_words(claim):
    c = cc.ClaimItem(span=claim, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=QUOTE, reason=None)
    cc.apply_rules(claim, [c], {1: SOURCE}, set())     # must not raise: a KeyError here marks every sentence of the draft unchecked
