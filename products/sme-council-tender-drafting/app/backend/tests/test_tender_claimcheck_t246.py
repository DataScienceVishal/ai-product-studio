"""T-246: generic figure-rule fixes (decimal scales, spoken numbers, a parenthesis right after the quote, a table row label as the
quote) and review nits S7, S8, S11, S12, S14. Every example here is invented for this task. Each fix has positives and negatives:
a genuinely different number must still flag."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc


def ok(span, quote, ev, passages=None):
    return cc.figures_supported(span, quote, ev, passages or [ev])


def claim(span, cited, quote):
    return cc.ClaimItem(span=span, kind="factual", cited_ids=cited, verdict="supported", evidence_quote=quote, reason=None)


# ---- (1) decimal millions and thousands -----------------------------------------------------------------------------------------------
@pytest.mark.parametrize("span,ev", [
    ("Our order book stands at £3.82m [E-1].", "Order book: £3,820,000"),
    ("Our order book stands at £3.82 million [E-1].", "Order book: £3,820,000"),
    ("Our order book stands at £3,820,000 [E-1].", "Order book: £3.82m"),
    ("Our order book stands at £3,820,000 [E-1].", "| Measure | Value | | Order book | £3.82 million |"),
    ("Our order book stands at £1.1m [E-1].", "Order book: £1,100,000"),          # 1.1 * 10**6 is not exact in floating point
    ("Our order book stands at £2.35bn [E-1].", "Order book: £2,350,000,000"),
    ("We process about 3.8k invoices [E-1].", "We process about 3,800 invoices"),
    ("We process about 3,800 invoices [E-1].", "We process about 3.8k invoices"),
    ("We hold 2.5 million records [E-1].", "We hold 2,500,000 records"),
    ("Spend of £250.5k [E-1].", "Spend of £250,500"),
])
def test_decimal_scale_equal_values_pass(span, ev):
    assert ok(span, ev.split(":")[0] if ":" in ev else ev.split(" ")[0], ev)


@pytest.mark.parametrize("span,quote,ev", [
    ("Our order book stands at £3.82m [E-1].", "Order book", "Order book: £3,900,000"),
    ("Our order book stands at £3.82m [E-1].", "Order book", "Order book: £3,280,000"),
    ("Our order book stands at £3.82m [E-1].", "Order book", "Order book: £3.28m"),
    ("Our order book stands at £3.82m [E-1].", "Order book", "Order book: £382,000"),
    ("Our order book stands at £3.82m [E-1].", "Order book", "Order book: £3.82"),
    ("Our order book stands at £3,820,000 [E-1].", "Order book", "Order book: £3.28m"),
    ("We process about 3.8k invoices [E-1].", "We process about", "We process about 3,900 invoices"),
    ("We process about 3.8k invoices [E-1].", "We process about", "We process about 3.8 invoices"),
    ("We hold 2.5 million records [E-1].", "We hold", "We hold 2,000,000 records"),
])
def test_decimal_scale_wrong_value_flags(span, quote, ev):
    assert not ok(span, quote, ev)


def test_scale_is_exact_decimal():
    assert cc.fact_tokens("£3.82m")[0] == {("£", "3820000", "")}
    assert cc.fact_tokens("£1.1m")[0] == {("£", "1100000", "")}
    assert cc.fact_tokens("£0.45m")[0] == {("£", "450000", "")}
    assert cc.fact_tokens("3.8k")[0] == {("", "3800", "")}
    assert cc.fact_tokens("£2.5 million")[0] == {("£", "2500000", "")}


def test_bare_m_is_not_a_scale():
    # "10m" alone is metres or minutes (T-243): not 10,000,000
    assert cc.fact_tokens("a 10m high wall")[0] == {("", "10", "")}
    assert cc.fact_tokens("a 5 k run")[0] == {("", "5", "")}   # a spaced bare k is not a scale


def test_scaled_figure_neighbour_words_ignore_the_scale_word():
    ev = "Annual turnover of £3,820,000 for the year"
    assert ok("Annual turnover reached £3.82m for the year [E-1].", "for the year", ev)


# ---- (2) spoken decimals and number words ---------------------------------------------------------------------------------------------
@pytest.mark.parametrize("span,ev", [
    ("Missed collections fell to three point nine per cent [E-1].", "Missed collections fell to 3.9%."),
    ("Missed collections fell to three point nine percent [E-1].", "Missed collections fell to 3.9%."),
    ("Staff retention is seventy-one per cent [E-1].", "Staff retention is 71%."),
    ("Staff retention is seventy one per cent [E-1].", "Staff retention is 71%."),
    ("Staff retention is seventy-one per cent [E-1].", "Staff retention is 71 per cent."),
    ("Staff retention is ninety per cent [E-1].", "Staff retention is 90%."),
    ("Staff retention is thirteen per cent [E-1].", "Staff retention is 13%."),
])
def test_spoken_figures_pass(span, ev):
    quote = "Staff retention is" if "retention" in span else "Missed collections fell to"
    assert ok(span, quote, ev)


@pytest.mark.parametrize("span,quote,ev", [
    ("Missed collections fell to three point nine per cent [E-1].", "Missed collections fell to", "Missed collections fell to 3.8%."),
    ("Missed collections fell to three point nine per cent [E-1].", "Missed collections fell to", "Missed collections fell to 9.3%."),
    ("Missed collections fell to three point nine per cent [E-1].", "Missed collections fell to", "Missed collections fell to 39%."),
    ("Staff retention is seventy-one per cent [E-1].", "Staff retention is", "Staff retention is 17%."),
    ("Staff retention is seventy-one per cent [E-1].", "Staff retention is", "Staff retention is 81%."),
    ("Staff retention is seventy-one per cent [E-1].", "Staff retention is", "Staff retention is 7.1%."),
    ("Staff retention is seventy per cent [E-1].", "Staff retention is", "Staff retention is 71%."),
])
def test_spoken_figures_wrong_value_flags(span, quote, ev):
    assert not ok(span, quote, ev)


def test_spoken_figures_are_read_in_the_quote_too():
    assert not ok("Staff retention is 71 per cent [E-1].", "Staff retention is seventeen per cent", "Staff retention is seventeen per cent.")
    assert ok("Staff retention is 71 per cent [E-1].", "Staff retention is seventy-one per cent", "Staff retention is seventy-one per cent.")


def test_symbol_drift_is_kept():
    # unchanged T-242 behaviour: "95%" claimed against "95 percent" is still a symbol drift
    assert not ok("Retention is 95% [E-1].", "Retention is 95 percent", "Retention is 95 percent.")


def test_bare_number_words_are_not_figures():
    # a number word that is not a percentage or a "point" decimal adds no figure to the claim
    assert cc.fact_tokens("We have one office and two vans") == (set(), set())
    assert cc.fact_tokens("three point nine per cent")[0] == {("", "3.9", "")}
    assert cc.fact_tokens("seventy-one per cent")[0] == {("", "71", "")}
    assert cc.fact_tokens("one point five")[0] == {("", "1.5", "")}


# ---- (3) a parenthesis right after the quoted clause ----------------------------------------------------------------------------------
PAREN = "The team reduced missed collections (from 4.1% to 1.2%) across the borough. Complaints rose slightly."


@pytest.mark.parametrize("span", [
    "We cut missed collections to 1.2% [E-1].",
    "We reduced missed collections from 4.1% to 1.2% [E-1].",
])
def test_parenthesis_after_quote_backs_the_figure(span):
    assert ok(span, "reduced missed collections", PAREN)


def test_parenthesis_figure_needs_no_neighbour_word():
    # "a year" is not repeated inside the parenthesis; the figure sits right after the quoted clause
    ev = "Staff costs were 11% of turnover (£412,000). Other text."
    assert ok("Staff costs were £412,000 a year [E-1].", "of turnover", ev)
    assert not ok("Staff costs were £421,000 a year [E-1].", "of turnover", ev)
    # the same claim is flagged when the figure is not directly after the quote
    ev2 = "Staff costs were 11% of turnover and fines were small (£412,000). Other text."
    assert not ok("Staff costs were £412,000 a year [E-1].", "of turnover", ev2)


@pytest.mark.parametrize("span,quote,ev", [
    # a different figure than the parenthesis holds
    ("We cut missed collections to 1.5% [E-1].", "reduced missed collections", PAREN),
    ("We cut missed collections from 4.2% to 1.2% [E-1].", "reduced missed collections", PAREN),
    # the parenthesis is in the NEXT sentence
    ("We cut missed collections to 1.2% [E-1].", "reduced missed collections",
     "The team reduced missed collections. Complaints about noise rose (from 4.1% to 1.2%)."),
    # a full stop sits between the quote and the parenthesis
    ("We cut missed collections to 1.2% [E-1].", "reduced missed collections",
     "The team reduced missed collections. (From 4.1% to 1.2%) Next sentence."),
    # other words sit between the quote and the parenthesis
    ("Staff costs were £412,000 a year [E-1].", "of turnover",
     "Staff costs were 11% of turnover and fines were small (£412,000). Other text."),
    # a parenthesis that follows other words of the same row
    ("Our staff costs were £412,000 [E-1].", "Staff costs", "Staff costs were 11% of turnover. Fines were small (£412,000)."),
])
def test_parenthesis_not_after_quote_does_not_back(span, quote, ev):
    assert not ok(span, quote, ev)


def test_parenthesis_of_a_different_row_does_not_back():
    ev = "| Measure | Value | | Missed collections | 4.1% (from 6.0%) | | Late starts | 12 (from 30) |"
    assert not ok("We reduced late starts to 4.1% [E-1].", "Late starts", ev)
    assert not ok("We reduced missed collections to 12 [E-1].", "Missed collections", ev)


def test_parens_after_helper():
    assert cc._parens_after("reduced missed collections", [PAREN]) == ["from 4.1% to 1.2%"]
    assert cc._parens_after("across the borough", [PAREN]) == []
    assert cc._parens_after("not in text", [PAREN]) == []


# ---- (4) a table row label as the quote -----------------------------------------------------------------------------------------------
TABLE = ("| Accreditation | Status | Expiry | | Cyber Essentials Plus | Held | 3 September 2027 | "
         "| ISO 9001 | Held | 14 May 2028 |")


def test_row_label_quote_gives_the_row():
    assert cc.quote_cell_row("Cyber Essentials Plus", [TABLE]) is not None
    assert "3 September 2027" in cc.quote_cell_row("Cyber Essentials Plus", [TABLE])
    assert cc.quote_cell_row("ISO 9001", [TABLE]) is not None
    assert cc.quote_cell_row("Held", [TABLE]) is None        # a one-word value cell is no row label


def test_row_label_helper_requires_a_whole_cell_and_a_table():
    assert cc.quote_cell_row("Cyber Essentials", [TABLE]) is None          # only part of a cell
    assert cc.quote_cell_row("Cyber Essentials Plus", ["We hold Cyber Essentials Plus."]) is None   # prose, not a row
    assert cc.quote_cell_row("the", ["| the | b |"]) is None                # no content word


def _rules(text, quote, passage):
    return cc.apply_rules(f"{text} [E-1].", [claim(text, [1], quote)], {1: passage}, set())[0]


def test_row_label_quote_is_not_too_short():
    c = _rules("Our Cyber Essentials Plus certificate is held and expires on 3 September 2027", "Cyber Essentials Plus", TABLE)
    assert c.verdict == "supported", c.reason


def test_row_label_quote_still_checks_the_figure_in_the_row():
    c = _rules("Our Cyber Essentials Plus certificate is held and expires on 3 September 2028", "Cyber Essentials Plus", TABLE)
    assert c.verdict == "unsupported"
    c = _rules("Our Cyber Essentials Plus certificate is held and expires on 14 May 2028", "Cyber Essentials Plus", TABLE)
    assert c.verdict == "unsupported"   # another row's date


def test_row_label_quote_different_row_figure_flags():
    c = _rules("We hold ISO 9001 which expires on 3 September 2027", "ISO 9001", TABLE)
    assert c.verdict == "unsupported"


def test_row_label_does_not_excuse_an_unbacked_name():
    c = _rules("Our Cyber Essentials Plus certificate was issued by Zentrix Audit and expires on 3 September 2027 [E-1].",
               "Cyber Essentials Plus", TABLE)
    assert c.verdict == "unsupported"


def test_short_quote_that_is_not_a_cell_is_still_too_short():
    c = _rules("Our Cyber Essentials Plus certificate is held and expires on 3 September 2027", "Plus", TABLE)
    assert c.verdict == "unsupported" and "short" in (c.reason or "")


# ---- S7: a bare 19xx/20xx count is not a year ---------------------------------------------------------------------------------------
@pytest.mark.parametrize("span,ev", [
    ("We service bins; 2000 are wheeled [E-1].", "Our crews collect 1,200 bins a week. Founded in 2000."),
    ("Since 2000 trained staff joined us [E-1].", "Our crews collect 1,200 bins a week. Founded in 2000."),
    ("We keep 2000 bins in stock [E-1].", "Our crews collect 1,200 bins a week. Founded in 2000."),
])
def test_year_looking_count_is_not_a_year(span, ev):
    assert not ok(span, "Our crews collect", ev)


QUOTE_OF = {"We were founded in 2000 [E-1].": "Founded in", "In 2026 we ran 12 vans [E-1].": "vans",
            "Founded in 2000 and growing [E-1].": "Our crews collect bins", "Established 2025/26 [E-1].": "Year to"}


@pytest.mark.parametrize("span,ev", [
    ("We were founded in 2000 [E-1].", "Our crews collect 1,200 bins a week. Founded in 2000."),
    ("In 2026 we ran 12 vans [E-1].", "Fleet: 12 vans. Year 2026."),
    ("Founded in 2000 and growing [E-1].", "Our crews collect bins. Founded in 2000."),
    ("Established 2025/26 [E-1].", "Our crews collect bins. Year to 31 March 2025/26."),
])
def test_year_in_context_still_a_year(span, ev):
    assert ok(span, QUOTE_OF[span], ev)


def test_year_helpers():
    t = "We service bins; 2000 are wheeled"
    assert not cc._years(t)
    assert not cc._years("Since 2000 trained staff joined")
    assert [m.group(1) for m in cc._years("| 2026 | 12 vans |")] == ["2026"]
    assert [m.group(1) for m in cc._years("Founded in 2000.")] == ["2000"]
    assert [m.group(1) for m in cc._years("In 2026 we ran 12 vans")] == ["2026"]


# ---- S8: year context is read on the un-normalised span -------------------------------------------------------------------------------
@pytest.mark.parametrize("span,quote,ev", [
    ("In 2026 we ran 12 vans [E-1].", "ran", "Fleet: 12 vans. Year 2026."),
    ("In 2025 we held 4 audits [E-1].", "held", "Report for 2025. We held 4 audits."),
    ("In 2025 we held 4 audits and cleaned 9 schools [E-1].", "held", "Report for 2025. We held 4 audits and cleaned 9 schools."),
])
def test_year_before_function_word_is_a_year(span, quote, ev):
    assert ok(span, quote, ev)


def test_year_before_function_word_other_year_flags():
    assert not ok("In 2027 we ran 12 vans [E-1].", "ran", "Fleet: 12 vans. Year 2026.")
    assert not ok("In 2025 we held 5 audits [E-1].", "held", "Report for 2025. We held 4 audits.")


# ---- S11: numeric source dates -----------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("span,ev", [
    ("The policy was approved on 12 March 2026 [E-1].", "Approved: 12/03/2026"),
    ("The policy was approved on 12 March 2026 [E-1].", "Approved: 2026-03-12"),
    ("The policy was approved on 12 March 2026 [E-1].", "Approved: 12.03.2026"),
    ("The policy was approved on 12/03/2026 [E-1].", "Approved: 12 March 2026"),
    ("The policy was approved on 2026-03-12 [E-1].", "Approved: 12 March 2026"),
    ("The policy was approved on 3 December 2026 [E-1].", "Approved: 03/12/2026"),
])
def test_numeric_dates_match_written_dates(span, ev):
    assert ok(span, "Approved", ev)


@pytest.mark.parametrize("span,ev", [
    ("The policy was approved on 12 March 2026 [E-1].", "Approved: 12/04/2026"),
    ("The policy was approved on 12 March 2026 [E-1].", "Approved: 03/12/2026"),     # day first: 3 December
    ("The policy was approved on 12 March 2026 [E-1].", "Approved: 13/03/2026"),
    ("The policy was approved on 12 March 2026 [E-1].", "Approved: 12/03/2025"),
    ("The policy was approved on 12 March 2026 [E-1].", "Approved: 2026-04-12"),
    ("The policy was approved on 12/03/2026 [E-1].", "Approved: 12 April 2026"),
])
def test_numeric_dates_altered_flags(span, ev):
    assert not ok(span, "Approved", ev)


def test_numeric_date_helper():
    assert cc._numeric_dates("on 12/03/2026 and 2026-03-12") == "on 12 march 2026 and 12 march 2026"
    assert cc._numeric_dates("score 45/12/2026") == "score 45/12/2026"
    assert cc._numeric_dates("2025/26 and 78/80") == "2025/26 and 78/80"


# ---- S12: a year range is not a ratio ---------------------------------------------------------------------------------------------------
def test_year_range_is_not_a_ratio():
    assert cc._ratios("programme 2025 to 2026, 1:1.") == ["1:1"]
    assert cc._ratios("programme 2025-to-2026") == []
    assert cc._ratios("staffing of 1:4 and 3 to 1") == ["1:4", "3 to 1"]
    assert ok("We hold 1:1 meetings [E-1].", "We hold", "We hold 1:1 meetings; programme 2025 to 2026.")


def test_real_ratio_still_blocks_one_to_one():
    assert not ok("We hold 1:1 meetings [E-1].", "We hold", "We hold meetings at 1:4 ratio; programme 2025 to 2026.")
    assert not ok("We hold 1:1 supervision [E-1].", "supervision", "Supervision is 1:4, 2025 to 2026.")


# ---- S14: scope is computed only when needed -------------------------------------------------------------------------------------------------
def test_scope_is_lazy(monkeypatch):
    calls = []
    real = cc.quote_scope
    monkeypatch.setattr(cc, "quote_scope", lambda *a, **k: (calls.append(1), real(*a, **k))[1])
    assert ok("We hold 12 vans [E-1].", "We hold 12 vans", "We hold 12 vans.")   # quote holds the figure
    assert not calls
    assert ok("We hold 12 vans [E-1].", "We hold", "We hold 12 vans.")
    assert len(calls) == 1                                                    # once, not twice
    calls.clear()
    assert ok("Approved on 12 March 2026 [E-1].", "Approved", "Approved on 12 March 2026.")
    assert len(calls) == 1


# ---- S13 known limit (documented only) --------------------------------------------------------------------------------------------------
@pytest.mark.xfail(strict=True, reason="S13 known limit: a shared label noun backs a different verb (see _missing_in_context docstring)")
def test_s13_label_form_known_limit():
    assert not ok("We closed 40 complaints [E-1].", "Complaints", "Complaints: 40 received, 38 closed.")


# ---- review C1: a sentence-start year in the source is still a year (strict reading is for the claim only) ----------------------------
@pytest.mark.parametrize("span,quote,passages", [
    ("In 2026 we recorded 3 incidents [E-1].", "we recorded 3 incidents",
     ["2025 was a hard year: we recorded 3 incidents.", "In 2026 we recorded 7 incidents."]),
    ("In 2026 we recorded 3 incidents [E-1].", "recorded 3 incidents", ["2025 recorded 3 incidents.", "Report for 2026."]),
    ("In 2026 we recorded 3 incidents [E-1].", "we recorded 3 incidents", ["2025 we recorded 3 incidents.", "Report for 2026."]),
    ("In 2026 we recorded 3 incidents [E-1].", "we recorded 3 incidents", ["2025 was a hard year; we recorded 3 incidents. Report for 2026."]),
    ("Sickness absence in 2026 was 3.9% [E-1].", "Sickness absence",
     ["2025 was our baseline year. | Sickness absence | 3.9% |", "Reporting year 2026."]),
])
def test_c1_sentence_start_source_year_blocks_single_year_fallback(span, quote, passages):
    assert not ok(span, quote, " ".join(passages), passages)


def test_c1_one_real_year_still_falls_back():
    assert ok("In 2026 we recorded 3 incidents [E-1].", "we recorded 3 incidents", "Report for 2026. We recorded 3 incidents.",
              ["Report for 2026. We recorded 3 incidents."])
    assert len(cc._years("2025 was a hard year", loose=True)) == 1 and not cc._years("2025 was a hard year")


# ---- review C2: the parenthesis supplies only the left neighbour ----------------------------------------------------------------------
@pytest.mark.parametrize("span,quote,ev", [
    ("We reduced missed collections from 1.2% to 4.1% [E-1].", "reduced missed collections", PAREN),
    ("We increased missed collections to 1.2% [E-1].", "reduced missed collections", PAREN),
    ("Missed collections rose to 4.1% [E-1].", "Missed collections", "Missed collections (fell from 4.1% to 1.2%)."),
    ("We respond within 4 hours [E-1].", "Average response time", "Average response time (4 days)."),
    ("We run 12 vans [E-1].", "Our fleet", "Our fleet (12 depots) is large."),
    ("We run 12 vans [E-1].", "Our fleet", "Our fleet (12 depots, 40 vans) is large."),
])
def test_c2_parenthesis_swap_unit_direction_flag(span, quote, ev):
    assert not ok(span, quote, ev)


@pytest.mark.parametrize("span,quote,ev", [
    ("We run 12 vans [E-1].", "Our fleet", "Our fleet (12 vans) is large."),
    ("Staff costs were £412,000 [E-1].", "of turnover", "Staff costs were 11% of turnover (£412,000). Other."),
    ("We cut missed collections to 1.2% [E-1].", "reduced missed collections", PAREN),
    ("We respond within 4 hours [E-1].", "Average response time", "Average response time (4 hours) in the year."),
])
def test_c2_parenthesis_real_backing_passes(span, quote, ev):
    assert ok(span, quote, ev)


# ---- review C3: dash variants in compound number words --------------------------------------------------------------------------------
@pytest.mark.parametrize("dash", ["-", "\u2013", "\u2014", "\u2010", "\u2011", "\u2212", " "])
def test_c3_compound_number_words_any_dash(dash):
    assert cc.fact_tokens(f"Retention is twenty{dash}one per cent")[0] == {("", "21", "")}
    assert ok("Retention is 21% [E-1].", "Retention is", f"Retention is twenty{dash}one per cent.") is False   # symbol drift kept (T-242 rule)
    assert ok("Retention is 21 per cent [E-1].", "Retention is", f"Retention is twenty{dash}one per cent.")
    assert not ok("Retention is 1 per cent [E-1].", "Retention is", f"Retention is twenty{dash}one per cent.")
    assert not ok(f"Retention is twenty{dash}one per cent [E-1].", "Retention is", "Retention is 1%.")
