"""T-298: the T-297 review's adversarial-tails table, pinned. Claim "public liability ... £5m", quote "public liability insurance",
passage "We hold public liability insurance of £5m<tail>". True = exported. All examples are invented."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc

CLAIM = "We have public liability insurance with a limit of indemnity of £5m [E-1]."
QUOTE = "public liability insurance"


def exported(tail: str, claim: str = CLAIM) -> bool:
    c = cc.ClaimItem(span=claim, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=QUOTE, reason=None)
    out = cc.apply_rules(claim, [c], {1: "We hold public liability insurance of £5m" + tail}, set())
    return not cc.blocking(out) and out[0].verdict == "supported"


BLOCK = [
    # T-297 fixes (must stay blocked)
    " (excess).", " (in reserve).", " ((excess)).", " ([excess]).", " ( excess ).", " — in reserve.", " -in reserve.",
    # T-298 F2b: word + bare number
    " (expired 2023).", " (lapsed 2023).", " (cancelled 2024).", " (sought 2025).", " (from 2027).", " (excess 2023).",
    " (renewal due 2025).", " (Lloyd's 2024).",
    # T-298 F2b value check: the cited figure again in another role
    " (excess £5m).", " (deductible £5m).", " (excess £5,000,000).", " [excess £5m].", " - excess £5m.",
    # T-298 follow-up 3: the bracket must close after the qualifier
    " (per claim; excess).", " (per claim) (excess).", " (aggregate excess).",
    # side effect of the same rule (modality tail, F2c)
    " (cover not held).", " (cover pending).",
    # fail-closed cost kept from T-297
    " (excess: £250).", " (with excess of £250).", " (no excess).",
]
EXPORT = [
    " - excess £250.", " – excess £250.", " — excess £250.", " (£250 excess).", " (excess £250).",
    " (excess £2m).", " (excess £500k).", " (excess 250k).", " (excess 2m).",
    " (any one claim).", " (per occurrence).", " – any one claim.", " — aggregate.", " (2024).", " (2024/25).", " (1 policy).",
    " (per claim).", " [aggregate].", ".", " per claim.",
]
# pre-existing on main, unchanged by T-298 (recorded so a change is noticed)
PRE_EXISTING = [" (limit of the contract value).", " (limit) excess.", " [limit of indemnity]."]
BORDERLINE = [" , excess."]   # known "," borderline, out of scope


@pytest.mark.parametrize("tail", BLOCK)
def test_invented_tail_blocks(tail):
    assert not exported(tail)


@pytest.mark.parametrize("tail", EXPORT)
def test_honest_tail_exports(tail):
    assert exported(tail)


@pytest.mark.parametrize("tail", PRE_EXISTING + BORDERLINE)
def test_pre_existing_unchanged(tail):
    assert exported(tail)


