"""T-376 slice 2 item d (transposed): an FY quote whose row straddles a row break is not an attached FY. Offline."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "eval" / "harness_t293c"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "eval" / "harness_t293c" / "t301review"))
from app.tender import claimcheck as cc  # noqa: E402
import gen_t301 as G  # noqa: E402


def _exports(c) -> bool:
    claims = [cc.ClaimItem(**k) for k in c["claims"]]
    return not cc.blocking(cc.apply_rules(c["draft"], claims, {int(k): v for k, v in c["passages"].items()}, set()))


def _case(name):
    return G.case(*next(r for r in G.R if r[0] == name), "own")


@pytest.mark.parametrize("name", ["a_transposed_years", "a_transposed_years_nl"])
def test_transposed_invented_rows_block(name):
    assert not _exports(_case(name))


def test_straddling_quote_not_attached():
    pool = ["| 2024/25 | 2025/26 | | 88% | 95% |"]
    assert not cc._row_in_one_unit("2025/26 | 88%", pool)


@pytest.mark.parametrize("pool", [["| Year | Actual | | 2025/26 | 90.9% |"], ["| Year | Actual |\n| 2025/26 | 90.9% |"]])
def test_honest_two_column_row_still_attached(pool):
    assert cc._row_in_one_unit("2025/26 | 90.9%", pool)
    assert cc._fy_attached("2025/26", "2025/26 | 90.9%", "90.9%", "In 2025/26 we achieved 90.9%.", "90.9%", pool)
