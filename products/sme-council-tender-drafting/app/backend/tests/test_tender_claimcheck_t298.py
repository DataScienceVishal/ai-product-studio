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
    # T-477 S1b: honest restatements of the cited figure (restatement allow-list)
    " (aggregate £5m).", " (cover £5m).", " (PL £5m).", " (total £5m).", " (limit £5m).", " [aggregate £5m].", " - cover £5m.",
    " (Aggregate £5M).", " (aggregate 5m).", " (limit £5 million).",
]
# T-477 S1b / S2: the cited figure again in a non-limit role (excess, deductible, reserve, uninsured), in any spelling, with or without a sign
BLOCK += [
    " [excess £5m].", " - excess £5m.", " – excess £5m.", " (uninsured £5m).", " (reserve £5m).", " (EXCESS £5M).", " (excess £5 million).",
    " (excess £5,000k).", " (excess £5.0m).", " (excess £5 m).", " (excess £5m per claim).", " [deductible £5m].", " — deductible £5m.",
    " (aggregate £5m) (excess).", " (aggregate £5m; excess).", " (aggregate £5m) and excess.", " (cover £5m per claim) (excess).",
    " (aggregate £5m), excess.",
    # T-477 C1: end marker inside the still-open restatement bracket
    " (cover £5m.) excess.", " (cover £5m.) (excess).", " (aggregate £5m.) not held.", " (cover £5m | excess).",
    " (cover £5m\nexcess).", " (cover £5m. pending).",
    " (self-insured).", " (foo £5m).", " (unknown £5m).", " (aggregate excess £5m).",
    " (lapsed 5m).",   # side effect of the S2 value check (same value as the cited figure, any word not on the allow-list)
    " (excess 5m).", " - excess 5m.", " (excess 5 million).", " (excess 5,000k).", " (deductible 5m).", " [reserve 5m].", " (EXCESS 5M).",
]
# T-477 S1a: honest word + bare year/number tails that fail closed (not separable from "(expired 2023)" without a lexicon): documented cost
FAIL_CLOSED_HONEST = [" (renewed 2024).", " (from 1 April 2024).", " (Aviva 2024).", " (policy 12345).", " (renewal due 2025)."]
# Known leaks (invented tails that still export). strict xfail: a later fix shows as XPASS and must flip the row to BLOCK.
PRE_EXISTING = [" (limit of the contract value).", " (limit) excess.", " [limit of indemnity]."]
BORDERLINE = [" , excess."]   # known "," borderline, out of scope
# T-477 S2: a different currency is a different figure here (borderline); S3 modality / figure-first classes (F2c follow-up)
KNOWN_LEAKS = PRE_EXISTING + BORDERLINE + [" (excess $5m).", " (excess €5m).", " (£5m excess).", " (pending 2m).",
                                           " (cancelled £1).", " (from £1m).", " (cover) not held.", " - cover not held.",
                                           " (limit £5m) [excess]."]   # the second £5m binds the cover itself (pre-existing on main)


@pytest.mark.parametrize("tail", BLOCK)
def test_invented_tail_blocks(tail):
    assert not exported(tail)


@pytest.mark.parametrize("tail", EXPORT)
def test_honest_tail_exports(tail):
    assert exported(tail)


@pytest.mark.parametrize("tail", FAIL_CLOSED_HONEST)
def test_honest_word_year_tail_fails_closed(tail):
    assert not exported(tail)


@pytest.mark.parametrize("tail", KNOWN_LEAKS)
@pytest.mark.xfail(strict=True, reason="known leak: an invented tail still exports (T-477 note, remaining leaks)")
def test_known_leak_exports(tail):
    assert not exported(tail)   # desired behaviour; XPASS means the leak was fixed: move the row to BLOCK


def test_value_check_compares_value_not_text():
    assert not exported(" (excess 5m).") and not exported(" (excess £5m).") and exported(" (excess 5k).")
    # a restatement word is never enough on its own to license a different role: "excess" in the same bracket still blocks
    assert not exported(" (aggregate excess £5m).")


