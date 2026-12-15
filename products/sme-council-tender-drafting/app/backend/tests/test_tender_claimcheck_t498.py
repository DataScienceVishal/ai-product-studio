"""T-498 (T-497 review O-1, O-2): a "£" that ends a line or heads a table column must not bind to the next line's first cell (a year, or a cell followed
by more cells or a count noun), in the production shape (flat passage + line-keeping `kept`) and the raw shape. Also the T-497 newline forms in the
production shape, and the draft-side `£ \\n 5 bln`. All examples are invented. True = exported."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc


def _prod(claim: str, ev: str, lead: str = "") -> bool:
    span = f"{claim} [E-1]."
    item = cc.ClaimItem(span=span, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=ev, reason=None)
    out = cc.apply_rules(span, [item], {1: cc.flat_passage(ev)}, set(), kept={1: ev})
    return not cc.blocking(out) and out[0].verdict == "supported"


def _raw(claim: str, ev: str) -> bool:
    span = f"{claim} [E-1]."
    item = cc.ClaimItem(span=span, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=ev, reason=None)
    out = cc.apply_rules(span, [item], {1: ev}, set())
    return not cc.blocking(out) and out[0].verdict == "supported"


O2 = [("Turnover was £5m in 2025", "2024 2025\nTurnover £\n5m 6m"),
      ("Turnover was £2024", "Turnover £\n2024 5m\n2025 6m"),
      ("Our price is £5", "Price £\n5 staff")]


@pytest.mark.parametrize("claim,ev", O2)
@pytest.mark.parametrize("fn", [_prod, _raw])
def test_o2_header_pound_does_not_bind_next_cell(claim, ev, fn):
    assert not fn(claim, ev)


@pytest.mark.parametrize("claim,ev", [("We hold £5m", "We hold: £5m"), ("We hold £5m", "We hold £ 5m"), ("We hold £5,000", "Cost | £5,000 |\n| Fee | £6,000 |"),
                                       ("We hold £5m", "We hold £\n5m"), ("We hold £5 million", "We hold £\r\n5 million"),
                                       ("We hold £5,000", "We hold £ \n5,000"), ("Turnover was £5m in 2025", "Turnover 2025 £5m\nTurnover 2024 £4m")])
@pytest.mark.parametrize("fn", [_prod, _raw])
def test_honest_pound_forms_still_export(claim, ev, fn):
    assert fn(claim, ev)


@pytest.mark.parametrize("ev", ["We hold £\n5 bln", "We hold £\r\n5 bln", "We hold £ \n 5 bln", "We hold £\n5 mil", "We hold £\n5 (bn)"])
def test_o1_f6_forms_in_production_shape_block(ev):
    assert not _prod("We hold £5", ev)


@pytest.mark.parametrize("ev", ["We hold £\n5m", "We hold £\r\n5 million", "We hold £ \n5,000"])
def test_o1_honest_wrapped_in_production_shape_exports(ev):
    claim = "We hold " + ev.split("We hold ")[1].replace("\r\n", "").replace("\n", "").replace(" ", "").replace("million", " million")
    assert _prod(claim, ev)


def test_o1_draft_side_wrapped_pound_with_unread_word_blocks():
    assert not _prod("We hold £ \n 5 bln", "We hold £5")
    assert not _raw("We hold £ \n 5 bln", "We hold £5")


def test_pmark_is_length_preserving_and_idempotent():
    t = "Price £ \r\n 5 staff and £\n2024 and £\n5m 6m and £\n5m and £\n5 million"
    m = cc._pmark(t)
    assert len(cc.flat_passage(m)) == len(cc.flat_passage(t))
    assert m.count(cc._PMARK) == 3 and cc._pmark(m) == m


# ---- re-check 1 (reviewer C-1, S-1..S-4): model quote variants, pipe rows, odd break shapes; production shape, the quote is NOT the flat passage
def _prodq(claim: str, passage: str, quote: str) -> bool:
    span = f"{claim} [E-1]."
    item = cc.ClaimItem(span=span, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=quote, reason=None)
    out = cc.apply_rules(span, [item], {1: cc.flat_passage(passage)}, set(), kept={1: passage})
    return not cc.blocking(out) and out[0].verdict == "supported"


@pytest.mark.parametrize("quote", ["Turnover £ 5m 6m", "turnover £ 5m 6m", "Turnover  £ 5m 6m", "TURNOVER £ 5M 6M", "Turnover £ 5m 6m.", "£ 5m 6m", "Turnover £  5m 6m"])
def test_c1_model_quote_variants_block(quote):
    assert not _prodq("Turnover was £5m", "Turnover £\n5m 6m", quote)


@pytest.mark.parametrize("quote", ["Turnover £ 5m 6m", "turnover £ 5m 6m", "Turnover £ 5m 6m."])
def test_c1_quote_with_year_cell_blocks(quote):
    assert not _prodq("Turnover was £2024", "Turnover £\n2024 5m\n2025 6m", quote)


def test_c1_honest_quote_variant_still_exports_when_no_mark():
    assert _prodq("Turnover: £5m", "Turnover: £5m", "turnover: £5m.")
    assert _prodq("Turnover £5m", "Turnover £\n5m", "turnover £ 5m.")


@pytest.mark.parametrize("ev", ["Fee £\n5 | 6", "Fee £\n5 |6", "Fee £\n5|6", "Fee £\n5 | £6"])
@pytest.mark.parametrize("fn", [_prod, _raw])
def test_s1_pipe_row_blocks(ev, fn):
    assert not fn("Our fee is £5", ev)


@pytest.mark.parametrize("ev", ["Turnover £\t\n\t5m 6m", "Turnover £\r\n5m 6m", "Turnover £ \n5m 6m", "Turnover £\n\n\n5m 6m", "Turnover £ 5m 6m",
                                "Year £\n2024 4m\n2025 5m"])
@pytest.mark.parametrize("fn", [_prod, _raw])
def test_s4_odd_break_shapes_block(ev, fn):
    assert not fn("Turnover was £5m", ev)


@pytest.mark.parametrize("fn", [_prod, _raw])
def test_s6_figure_alone_on_its_line_keeps_the_t497_reading(fn):
    # "£\n5m" then a new line is a wrapped sign, not a row of cells: honest, exports (a following row is not a cell on the same line)
    assert fn("Turnover was £5m", "Turnover £\n5m\n6m 7m")


def test_s2_raw_shape_quote_is_sliced_from_flat_text():
    q = cc._pmark_quote("Turnover £ 5m 6m", ["Intro more Turnover £ 5m 6m"], ["Intro more Turnover £\x015m 6m"])
    assert q == "Turnover £\x015m 6m"


def test_s3_marked_occurrence_wins_over_unmarked_duplicate():
    q = cc._pmark_quote("Turnover £ 5m 6m", ["Turnover £ 5m 6m. Turnover £ 5m 6m"], ["Turnover £ 5m 6m. Turnover £\x015m 6m"])
    assert "\x01" in q


@pytest.mark.parametrize("claim,passage,quote", [
    ("Turnover was £5m", "Turnover £\n5m 6m", "Turnover £5m 6m"),
    ("Turnover was £5m", "Turnover £\n5m 6m", "turnover £5m 6m;"),
    ("Turnover was £2024", "Turnover £\n2024 5m\n2025 6m", "turnover £2024 5m 2025 6m"),
    ("Our fee is £5", "Fee £\n5 | 6", "fee £5 | 6")])
def test_c2_loose_quote_without_space_after_pound_blocks(claim, passage, quote):
    assert not _prodq(claim, passage, quote)


@pytest.mark.parametrize("quote", ["£5m across all contracts", "turnover £5m across all contracts.", "Turnover: £5m"])
def test_c2_honest_loose_quote_of_attached_pound_passage_exports(quote):
    assert _prodq("Turnover: £5m across all contracts", "Turnover: £5m across all contracts", quote)
