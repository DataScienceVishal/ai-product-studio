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
    cc.quote_cell_row(cell, [passage])
    assert time.perf_counter() - t < 1.0
    _, secs = _check(cell, passage)
    assert secs < 1.0, secs


def test_wide_passage_row_still_read():
    # security re-check 1 S-2: a wide row is still the evidence row, so its 'Expired' cell negates the claim
    for n in (62, 64, 66, 300):
        cells = ["Cyber Essentials Plus", "Expired"] + ["x"] * n
        assert cc.quote_cell_row("Cyber Essentials Plus | Expired", ["| " + " | ".join(cells) + " |"]) is not None


def _cred_check(passage: str):
    claim = "We hold Cyber Essentials Plus certification [E-2]."
    it = cc.ClaimItem(span=claim, kind="factual", cited_ids=[2], verdict="supported", evidence_quote="Cyber Essentials Plus", reason=None)
    return cc.blocking(cc.apply_rules(claim, [it], {2: passage}, set()))


def test_wide_row_negating_cell_blocks():
    for status in ("Expired", "Pending"):
        for n in (64, 66, 300):
            cells = ["Cyber Essentials Plus", status] + [f"note{i}" for i in range(n)]
            assert _cred_check(" | ".join(cells)), (status, n, "pipe")
            assert _cred_check("| " + " | ".join(cells) + " |"), (status, n, "outer")
            assert _cred_check("\t".join(cells)), (status, n, "tab")


def test_honest_table_claim_still_supported():
    tab = "| Year | Turnover | |---|---| | 2025 | £3.41m | | 2026 | £3.82m |"
    blocked, _ = _check("| 2025 | £3.41m | | 2026 | £3.82m |", tab)
    assert not blocked


def test_prose_quote_of_wide_row_blocks():
    # reviewer re-check 1 R1: the quote is the wide row's cells as prose (no pipes); the run reaches the cap, fail closed
    claim = "We hold Cyber Essentials Plus certification [E-2]."
    for n in (63, 70, 120):
        cells = ["Cyber Essentials Plus", "Expired"] + [f"note{i}" for i in range(n)]
        quote = " ".join(cells)
        it = cc.ClaimItem(span=claim, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=quote, reason=None)
        assert cc.blocking(cc.apply_rules(claim, [it], {2: "| " + " | ".join(cells) + " |"}, set())), n


def test_honest_wide_row_cell_quote_not_capped():
    cells = ["Cyber Essentials Plus", "Held"] + [f"note{i}" for i in range(100)]
    assert not cc.quote_run_capped("Cyber Essentials Plus | Held", ["| " + " | ".join(cells) + " |"])
