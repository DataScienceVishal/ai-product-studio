"""T-376 fix 4 (s2b): in the whole placement (the claim span itself holds the FY) a pipe quote must show the FY as the first cell of a whole table row
with a header row over it, the claimed figure under a non-target header. Offline."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "eval" / "harness_t293c"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "eval" / "harness_t293c" / "t301review"))
from app.tender import claimcheck as cc  # noqa: E402
import gen_t301 as G  # noqa: E402
import slice2b_honest as H2  # noqa: E402
from tests.test_tender_claimcheck_t376_s2c import HONEST as S2C_HONEST  # noqa: E402


def _exports(c) -> bool:
    claims = [cc.ClaimItem(**k) for k in c["claims"]]
    return not cc.blocking(cc.apply_rules(c["draft"], claims, {int(k): v for k, v in c["passages"].items()}, set()))


INVENTED = ["a_transposed_years", "a_transposed_years_nl", "a_target_two_col", "a_target_hdr_word", "a_spacer_col",
            "b_quote_three_cells", "b_quote_three_actual_first", "b_trunc_four_col_nl", "b_trunc_region_first", "b_trunc_empty_mid",
            "d_prose_says_target", "d_forecast_note", "d_note_two_cell", "d_prose_pipe_actual", "d_wrong_year_prose_row"]


@pytest.mark.parametrize("name", INVENTED)
def test_invented_whole_rows_block(name):
    assert not _exports(G.case(*next(r for r in G.R if r[0] == name), "whole"))


@pytest.mark.parametrize("name", ["e_stray_three_cell", "e_stray_one_cell", "e_stray_total", "e_ctl_honest_prose_mixed",
                                  "e_ctl_honest_fy_prefix", "e_ctl_honest_dash"])
def test_t301_honest_whole_rows_export(name):
    assert _exports(G.case(*next(r for r in G.R if r[0] == name), "whole"))


@pytest.mark.parametrize("name,c", H2.cases())
def test_fresh_honest_whole_rows_export(name, c):
    assert _exports(c)


@pytest.mark.parametrize("i", range(len(S2C_HONEST)))
def test_s2c_honest_rows_export_whole(i):
    sent, quote, span, passage = S2C_HONEST[i]
    whole = sent.replace(" [E-2].", "").rstrip(".")
    assert _exports(G.case("x", False, sent, [(whole, quote)], passage, "whole"))


def test_target_column_figure_blocks_even_with_actual_column():
    p = "| Year | Target | Actual | | 2025/26 | 95% | 90.9% |"
    assert not _exports(G.case("x", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95% | 90.9%")], p, "whole"))
    assert _exports(G.case("x", False, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | 95% | 90.9%")], p, "whole"))
