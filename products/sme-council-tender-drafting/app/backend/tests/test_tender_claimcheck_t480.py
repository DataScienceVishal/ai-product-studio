"""T-480: bracket pairing in the restatement/qualifier rules (T-477 review S4) and continental-style figures (S1).
Claim "public liability ... £5m", quote "public liability insurance". True = exported. All examples are invented."""
from __future__ import annotations

import pytest

from .test_tender_claimcheck_t298 import exported

MIXED_BLOCK = [
    " (cover £5m]. excess).", " [cover £5m). excess].", " (cover £5m]. pending).", " [aggregate £5m) excess].",
    " (aggregate]. excess).", " [aggregate). excess].", " (aggregate] excess).", " [aggregate) excess].",
    " (per claim]. excess).", " [per claim). excess].", " (cover £5m] (excess).", " [total £5m) (excess).",
]
MATCHED_EXPORT = [
    " (aggregate £5m)", " (aggregate £5m).", " (cover £5m).", " [cover £5m].", " - total £5m.", " (PL £5m).", " [aggregate £5m].",
    " (aggregate).", " [aggregate].", " (per claim).", " [per claim].", " (any one claim).", " ().", " [].", " (excess £250).", " [excess £250].",
]
S1_BLOCK = [
    " (excess £5.000.000).", " (excess 5,0m).", " (excess £5,0 million).", " [excess £5.000.000].", " - excess £5.000.000.",
    " (deductible 5,0m).",
]


@pytest.mark.parametrize("tail", MIXED_BLOCK)
def test_mixed_bracket_pair_blocks(tail):
    assert not exported(tail)


@pytest.mark.parametrize("tail", MATCHED_EXPORT)
def test_matched_bracket_pair_exports(tail):
    assert exported(tail)


@pytest.mark.parametrize("tail", S1_BLOCK)
def test_continental_figure_fails_closed(tail):
    assert not exported(tail)


@pytest.mark.parametrize("tail", [" (aggregate £5,000,000).", " (aggregate £5.0m).", " (excess £250,000).", " (excess £2.5m).",
                                  " (excess £250,000.50)."])
def test_honest_uk_figures_still_export(tail):
    assert exported(tail)


@pytest.mark.parametrize("tail", [" (excess £5,000,000).", " (excess £5.0m)."])
def test_uk_spelling_of_cited_figure_still_blocks_as_excess(tail):
    assert not exported(tail)
