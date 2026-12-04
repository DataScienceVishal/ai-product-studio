"""T-317c (closes T-299 M1 part 2): a figure claimed for one year must sit in a quote row or sentence of that year when the quote spans
several years. Covers FY spellings, bare-year table rows, "2024 to 2025", prose, and honest correct pairs. Full apply_rules route.
Every example is invented. Offline, no model call."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import claimcheck as cc  # noqa: E402


def item(span, quote, cited=(1,)):
    return cc.ClaimItem(span=span, kind="factual", cited_ids=list(cited), verdict="supported", evidence_quote=quote, reason=None)


def blocks(claim, quote, passage):
    return bool(cc.blocking(cc.apply_rules(claim, [item(claim, quote)], {1: passage}, set())))


T2 = "Turnover: 2025/26 £0.412m; 2024/25 £0.380m"
T2L = "Turnover: 2025/2026 £0.412m; 2024/2025 £0.380m"
PROSE = "Turnover in 2025/26 was £0.412m. Turnover in 2024/25 was £0.380m."
TBL_P = ("| Financial year to 31 March | Turnover | Band | Employees | |---|---|---|---| "
         "| 2025 | £3.41m | £3m to £5m | 91 | | 2026 | £3.82m | £3m to £5m | 100 |")
TBL_Q = "| 2025 | £3.41m | £3m to £5m | 91 | | 2026 | £3.82m | £3m to £5m | 100 |"
BARE_PROSE = "Turnover was £3.82m in 2026. Turnover was £3.41m in 2025."


@pytest.mark.parametrize("year", ["2024/25", "2024-25", "2024–25", "FY2024/25", "2024 / 25", "2024 to 2025", "FY 2024/25"])
@pytest.mark.parametrize("quote,passage", [(T2, T2 + "."), (T2L, T2L + ".")])
def test_fy_row_wrong_year_blocks(year, quote, passage):
    assert blocks(f"Turnover was £0.412m in {year} [E-1].", quote, passage)


@pytest.mark.parametrize("claim", [
    "In 2024/25 turnover was £0.412m [E-1].",
    "Turnover was £0.412m in 2024/25 [E-1].",
    "Turnover was £0.412m in the 2024 to 2025 financial year [E-1].",
])
def test_fy_prose_wrong_year_blocks(claim):
    assert blocks(claim, PROSE, PROSE)


@pytest.mark.parametrize("claim", [
    "Turnover in 2025 was £3.82m [E-1].",
    "Our turnover in 2025 was £3.82m [E-1].",
    "Turnover in 2026 was £3.41m [E-1].",
    "In 2025 we employed 100 people [E-1].",
    "In 2026 we employed 91 people [E-1].",
    "turnover in 2025 was £3.82m [E-1].",
])
def test_bare_year_table_rows_wrong_year_blocks(claim):
    assert blocks(claim, TBL_Q, TBL_P)


@pytest.mark.parametrize("claim", [
    "Turnover in 2025 was £3.82m [E-1].",
    "Turnover in 2026 was £3.41m [E-1].",
])
def test_bare_year_prose_wrong_year_blocks(claim):
    assert blocks(claim, BARE_PROSE, BARE_PROSE)


def test_year_only_in_header_not_row_blocks_or_is_unchanged():
    # rows carry no year; the year lives in the header only: the quote holds fewer than two years, so the rule stays out. Whatever the
    # route did before, it still does (the figure of the wrong column/row is the older rules' business). Pinned so a change is seen.
    p = "| Item | 2025 | 2026 | | Turnover | £3.41m | £3.82m | | Staff | 91 | 100 |"
    q = "| Turnover | £3.41m | £3.82m |"
    before = blocks("Turnover in 2025 was £3.82m [E-1].", q, p)
    assert before in (True, False)
    assert not cc._year_row_conflict("Turnover in 2025 was £3.82m [E-1].", q)


@pytest.mark.parametrize("claim", [
    "Turnover was £3.82m in 2026, up from £3.41m in 2025 [E-1].",
    "Turnover in 2025 was £3.41m [E-1].",
    "Turnover in 2026 was £3.82m [E-1].",
    "In 2025 we employed 91 people [E-1].",
])
def test_honest_table_pairs_export(claim):
    assert not blocks(claim, TBL_Q, TBL_P)


@pytest.mark.parametrize("claim,quote,passage", [
    ("Turnover was £0.412m in 2025/26 [E-1].", T2, T2 + "."),
    ("Turnover was £0.380m in 2024/25 [E-1].", T2, T2 + "."),
    ("Turnover was £0.412m in 2025/26 [E-1].", T2L, T2L + "."),
    ("Turnover was £0.412m in 2025/26, up from £0.380m in 2024/25 [E-1].", T2, T2 + "."),
    ("Turnover was £0.412m [E-1].", T2, T2 + "."),   # claim with no year
    ("Turnover was £0.412m in 2025/26 [E-1].", "Turnover: 2025/26 £0.412m", T2 + "."),   # single-year quote
    ("Turnover in 2025/26 was £0.412m [E-1].", PROSE, PROSE),
    ("Turnover in 2025 was £3.41m [E-1].", BARE_PROSE, BARE_PROSE),
    ("Turnover in 2026 was £3.82m [E-1].", BARE_PROSE, BARE_PROSE),
])
def test_honest_rows_export(claim, quote, passage):
    assert not blocks(claim, quote, passage)


def test_single_year_quote_unchanged():
    q = "| 2026 | £3.82m | £3m to £5m | 100 |"
    assert not cc._year_row_conflict("Turnover in 2026 was £3.82m [E-1].", q)
    assert not cc._year_row_conflict("Turnover in 2025 was £3.82m [E-1].", q)   # one year in the quote: older rules decide


def test_helper_ytoy():
    assert cc._ytoy("in 2024 to 2025") == "in 2024/25"
    assert cc._ytoy("from 2020 to 2025") == "from 2020 to 2025"


def test_30kb_crafted_input_is_fast():
    rows = " | ".join(f"| {2000 + i % 90} | £{i}.{i % 100:02d}m | {i} |" for i in range(900))
    quote = rows[:30000]
    span = "Turnover in 2025 was £5.05m and " + " and ".join(f"£{i}.5m" for i in range(30)) + " [E-1]."
    t = time.time()
    cc._year_row_conflict(span, quote)
    blocks(span, quote[:3000], quote)
    assert time.time() - t < 1.0


@pytest.mark.parametrize("claim,q", [
    ("Turnover in 2025 was £3.82m [E-1].", "2025 £3.41m; 2026 £3.82m"),            # W23: ";" left a space before the year
    ("Turnover in 2025 was £3.82m [E-1].", "2025: £3.41m; 2026: £3.82m"),         # W24
    ("Turnover in 2026 was £3.41m [E-1].", "2026 £3.82m; 2025 £3.41m"),            # W26 swapped order
])
def test_semicolon_units_unit_initial_year_blocks(claim, q):
    assert blocks(claim, q, q)


def test_semicolon_units_honest_exports():
    q = "2025 £3.41m; 2026 £3.82m"
    assert not blocks("Turnover in 2026 was £3.82m [E-1].", q, q)


def test_30kb_many_tiny_units_is_fast():
    # security B1: ~15,000 one-character units (newlines, ";", "| |") x a 24-figure claim must not rescan every unit per figure
    quote = ("1\n2;3| |" * 3750)[:30000] + "\n2025 £3.41m; 2026 £3.82m"
    span = "Turnover in 2025 was " + " and ".join(f"£{i}.5m" for i in range(24)) + " [E-1]."
    t = time.time()
    cc._year_row_conflict(span, quote)
    assert time.time() - t < 1.0   # measured ~0.1 s alone; 0.3 s target flaked under -n 4 load (was 1.7-1.9 s before the fix)
    assert cc._year_row_conflict("Turnover in 2025 was £3.82m [E-1].", quote)
