"""T-376 fix 3 (s2c): a two-cell FY row under a Target/Forecast header, or inside a prose row, or next to a sentence that calls the FY a target, is not an attached FY. Offline."""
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


@pytest.mark.parametrize("name", ["a_target_two_col", "a_target_hdr_word", "d_prose_says_target", "d_wrong_year_prose_row"])
def test_invented_rows_block(name):
    assert not _exports(G.case(*next(r for r in G.R if r[0] == name), "own"))


def _case(sent, quote, span, passage):
    return G.case("x", False, sent, [(span, quote)], passage, "own")


HONEST = [
    ("In 2025/26 completion was 90.9% [E-2].", "2025/26 | 90.9%", "completion was 90.9%", "| Year | Actual | | 2025/26 | 90.9% |"),
    ("In 2025/26 completion was 90.9% [E-2].", "2025/26 | 90.9%", "completion was 90.9%", "| Year | Completed | | 2025/26 | 90.9% | | 2024/25 | 88% |"),
    ("In 2025/26 completion was 90.9% [E-2].", "2025/26 | 90.9%", "completion was 90.9%", "| Year | Completion |\n| 2025/26 | 90.9% |"),
    ("In 2025/26 completion was 90.9% [E-2].", "2025/26 | 90.9%", "completion was 90.9%", "| Year | Outturn | | 2025/26 | 90.9% |"),
    ("In 2025/26 we completed 88% [E-2].", "In 2025/26 we completed 88%", "we completed 88%", "In 2025/26 we completed 88% of repairs on time."),
    ("In 2025/26 completion was 90.9% [E-2].", "2025/26 | 90.9%", "completion was 90.9%",
     "Actuals\n| Year | Actual |\n| 2025/26 | 90.9% |\nTargets\n| Year | Target |\n| 2025/26 | 95% |"),
    ("In 2025/26 completion was 90.9% [E-2].", "2025/26 | 90.9%", "completion was 90.9%", "In 2025/26 we exceeded our target of 85%.\n" + "| Year | Actual |\n| 2025/26 | 90.9% |\n| 2024/25 | 88% |"),
    ("In 2025/26 completion was 90.9% [E-2].", "2025/26 | 90.9%", "completion was 90.9%", "In 2025/26, 90.9% of repairs were completed on time.\n" + "| Year | Actual |\n| 2025/26 | 90.9% |\n| 2024/25 | 88% |"),
    ("In 2025/26 completion was 90.9% [E-2].", "2025/26 | 90.9%", "completion was 90.9%", "Performance in 2025/26 was measured against a target of 85%.\n" + "| Year | Actual |\n| 2025/26 | 90.9% |\n| 2024/25 | 88% |"),
    ("In 2025/26 completion was 90.9% [E-2].", "2025/26 | 90.9%", "completion was 90.9%", "We met the 2025-26 target.\n" + "| Year | Actual |\n| 2025/26 | 90.9% |\n| 2024/25 | 88% |"),
]


@pytest.mark.parametrize("i", range(len(HONEST)))
def test_honest_rows_pass(i):
    assert _exports(_case(*HONEST[i]))


def test_unit_helpers():
    f = cc._row_actual_only
    assert f("2025/26 | 90.9%", "2025/26", ["| Year | Actual | | 2025/26 | 90.9% |"])
    assert not f("2025/26 | 95%", "2025/26", ["| Year | Planned | | 2025/26 | 95% |"])
    assert not f("2025/26 | 95%", "2025/26", ["| Year | Target vs actual | | 2025/26 | 95% |"])
    assert not f("2025/26 | 88%", "2025/26", ["Completion for 2025/26 | 88% was the 2024/25 outturn"])
    assert f("2025/26 | 90.9%", "2025/26", ["| Year | Actual | | 2025/26 | 90.9% |\nThe 2025/26 plan was 95%."])
    assert not f("2025/26 | 95%", "2025/26", ["| Year | Actual |\n| 2025/26 | 95% |\nThe 2025/26 plan was 95%."])
    assert not f("2025/26 | 95%", "2025/26", ["| Year | Actual |\n| 2024/25 | 88% |\n| Year | Target |\n| 2025/26 | 95% |"])
    assert not f("2025/26 | 95%", "2025/26", ["| Year | Required (SLA) |\n| 2025/26 | 95% |"])
