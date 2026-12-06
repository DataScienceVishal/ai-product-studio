"""T-366 part 1: the 6% band is for whole-word multipliers (3..10) only; decimal factors stay strict. Invented examples. Offline."""
from __future__ import annotations

import sys
from decimal import Decimal
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import trendclaims as tc  # noqa: E402

T = "| Measure | 2020 | 2024 |\n|---|---|---|\n| Callouts | 100 | {b} |\n"


def blocked(claim, b):
    p = T.format(b=b)
    return tc.unbacked(claim + " [E-1].", " ".join(p.split()), [p])


def test_decimal_factor_over_slightly_different_ratio_blocks():
    assert blocked("Callouts rose by a factor of 3.4, from 100 in 2020 to 358 in 2024", 358)


def test_decimal_times_over_slightly_different_ratio_blocks():
    assert blocked("Callouts were 3.4 times as high at 358 in 2024 as at 100 in 2020", 358)


def test_exact_decimal_factor_backed():
    assert not blocked("Callouts rose by a factor of 3.4, from 100 in 2020 to 340 in 2024", 340)


def test_quadrupled_at_4_2x_still_backed():
    assert not blocked("Callouts quadrupled between 2020 and 2024", 420)


def test_five_times_within_band_still_backed():
    assert not blocked("Callouts rose five times as high between 2020 and 2024", 520)


@pytest.mark.parametrize("k,r,ok", [("3.4", "3.58", False), ("3.4", "3.4", True), ("4", "4.2", True), ("3", "3.17", True), ("3", "3.5", False)])
def test_ratio_ok_band(k, r, ok):
    assert tc._ratio_ok(Decimal(100), Decimal(r) * 100, Decimal(k)) is ok


def test_factor_4_0_written_decimal_keeps_strict_band():
    assert blocked("Callouts rose by a factor of 4.0, from 100 in 2020 to 420 in 2024", 420)
    assert not blocked("Callouts rose by a factor of 4.0, from 100 in 2020 to 400 in 2024", 400)
