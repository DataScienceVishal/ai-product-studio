"""T-334: a quote row with more than 64 cells fails closed in the claim checker, in linear time (was 32-109 s on main)."""
import time

from app.tender import claimcheck as cc

CLAIM = "In 2026 turnover was £3.82m, up from £3.41m the year before [E-2]."


def _check(quote: str, passage: str):
    it = cc.ClaimItem(span=CLAIM, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=quote, reason=None)
    t = time.perf_counter()
    out = cc.apply_rules(CLAIM, [it], {2: passage}, set())
    return cc.blocking(out), time.perf_counter() - t


def test_7000_cell_rows_block_fast():
    q = "| 2025 | £3.41m " + "| 1 " * 7000 + "| | 2026 | £3.82m " + "| 1 " * 7000 + "|"
    blocked, secs = _check(q, "| Year | Turnover | |---|---| " + q)
    assert blocked
    assert secs < 1.0, secs


def test_row_width_cap_boundary():
    # the cap counts non-empty cells, so outer pipes and tabs do not move it
    assert not cc.quote_row_too_wide("| a " * 64 + "|")
    assert cc.quote_row_too_wide("| a " * 65 + "|")
    assert not cc.quote_row_too_wide(" | ".join(["a"] * 64))
    assert cc.quote_row_too_wide(" | ".join(["a"] * 65))
    assert not cc.quote_row_too_wide("\t".join(["a"] * 64))
    assert cc.quote_row_too_wide("\t".join(["a"] * 65))


def test_one_cell_quote_against_wide_passage_row_is_fast():
    # security S-1: the quote is one long cell, the passage row has 7000 narrow cells plus that cell
    cell = "Turnover in 2026 was " + "very " * 6000 + "high £3.82m"
    passage = "| Year | Turnover | |---|---| " + "| a " * 7000 + "| " + cell + " |"
    t = time.perf_counter()
    assert cc.quote_cell_row(cell, [passage]) is None
    assert time.perf_counter() - t < 1.0
    blocked, secs = _check(cell, passage)
    assert secs < 1.0, secs


def test_passage_row_at_cap_still_read():
    cells = ["Cyber Essentials Plus", "Held"] + ["x"] * 62
    row = "| " + " | ".join(cells) + " |"
    assert cc.quote_cell_row("Cyber Essentials Plus | Held", [row]) is not None
    assert cc.quote_cell_row("Cyber Essentials Plus | Held", ["| " + " | ".join(cells + ["y"]) + " |"]) is None


def test_honest_table_claim_still_supported():
    tab = "| Year | Turnover | |---|---| | 2025 | £3.41m | | 2026 | £3.82m |"
    blocked, _ = _check("| 2025 | £3.41m | | 2026 | £3.82m |", tab)
    assert not blocked
