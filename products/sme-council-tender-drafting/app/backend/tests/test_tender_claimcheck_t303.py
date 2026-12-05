"""T-303 (tightening only): a claim figure backed by a markdown table cell must match that column's header. A claim that names a metric noun the
figure's column header and row label do not carry ("82 contracts" against the Employees column) is not backed. Full apply_rules route; every
example invented; offline. A claim with no metric noun at all keeps the old behaviour."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import claimcheck as cc  # noqa: E402


@pytest.fixture(autouse=True)
def _pin_year(monkeypatch):
    monkeypatch.setattr(cc, "_now_year", lambda: 2026)


def blocks(claim, table, quote):
    it = cc.ClaimItem(span=claim, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=quote, reason=None)
    return bool(cc.blocking(cc.apply_rules(claim, [it], {2: table}, set())))


SEP = "|---|---|---|"
HDR = "| Financial year to 31 March | Turnover | Employees |"
R24 = "| 2024 | £2.97m | 82 |"
T = " ".join([HDR, SEP, R24, "| 2025 | £3.41m | 91 |"])
T_BUD = " ".join(["| Financial year to 31 March | Turnover | Budget |", SEP, "| 2024 | £2.97m | £3.50m |"])

# the three rows of reviews/T-293e-attack.py, with the FY alias and with bare years / no year
ORIG = [
    ("We held 82 contracts in the year to 31 March 2024 [E-2].", T, R24),
    ("We held 82 contracts in 2024 [E-2].", T, R24),
    ("We held 82 contracts [E-2].", T, R24),
    ("Profit was £2.97m in the year to 31 March 2024 [E-2].", T, R24),
    ("Profit was £2.97m in 2024 [E-2].", T, R24),
    ("Profit was £2.97m [E-2].", T, R24),
    ("Turnover was £3.50m in the year to 31 March 2024 [E-2].", T_BUD, "| 2024 | £2.97m | £3.50m |"),
    ("Turnover was £3.50m in 2024 [E-2].", T_BUD, "| 2024 | £2.97m | £3.50m |"),
    ("Turnover was £3.50m [E-2].", T_BUD, "| 2024 | £2.97m | £3.50m |"),
]


@pytest.mark.parametrize("claim,table,quote", ORIG)
def test_original_rows_block(claim, table, quote):
    assert blocks(claim, table, quote)


def tbl(h1, h2, h3, row=("2024", "£2.97m", "82")):
    return " ".join([f"| {h1} | {h2} | {h3} |", SEP, "| " + " | ".join(row) + " |"]), "| " + " | ".join(row) + " |"


SWAPS = [
    # (claim, header cells, row)
    ("Staff numbers were £2.97m in 2024 [E-2].", ("Year", "Turnover", "Employees"), ("2024", "£2.97m", "82")),
    ("Our employees generated £2.97m in 2024 [E-2].", ("Year", "Turnover", "Employees"), ("2024", "£2.97m", "82")),
    ("Turnover of 82 in 2024 [E-2].", ("Year", "Turnover", "Employees"), ("2024", "£2.97m", "82")),
    ("Our workforce was £3.50m in 2024 [E-2].", ("Year", "Turnover", "Budget"), ("2024", "£2.97m", "£3.50m")),
    ("Headcount stood at 40 in 2024 [E-2].", ("Year", "Customers", "Complaints"), ("2024", "40", "12")),
    ("Complaints were 40 in 2024 [E-2].", ("Year", "Customers", "Complaints"), ("2024", "40", "12")),
    ("We won 12 customers in 2024 [E-2].", ("Year", "Customers", "Complaints"), ("2024", "40", "12")),
    ("Sales were £0.9m in 2024 [E-2].", ("Year", "Sales", "Profit"), ("2024", "£4.1m", "£0.9m")),
    ("Profit was £4.1m in 2024 [E-2].", ("Year", "Sales", "Profit"), ("2024", "£4.1m", "£0.9m")),
    ("Revenue was £0.9m in 2024 [E-2].", ("YEAR", "REVENUE", "PROFIT"), ("2024", "£4.1m", "£0.9m")),
    ("We hold 12 vehicles in 2024 [E-2].", ("Metric", "depots", "STAFF"), ("2024", "7", "12")),
    ("Costs were £4.1m in 2024 [E-2].", ("Staff", "Turnover", "Year"), ("82", "£4.1m", "2024")),
    ("Our contracts totalled £1.2m [E-2].", ("Year", "Contracts", "Value"), ("2024", "38", "£1.2m")),
]


@pytest.mark.parametrize("claim,hdr,row", SWAPS)
def test_column_swap_blocks(claim, hdr, row):
    table, quote = tbl(*hdr, row=row)
    assert blocks(claim, table, quote)


HONEST = [
    ("We employed 82 staff in 2024 [E-2].", T, R24),
    ("We employed 82 employees in 2024 [E-2].", T, R24),
    ("We had 82 people in 2024 [E-2].", T, R24),
    ("Our workforce was 82 in 2024 [E-2].", T, R24),
    ("Turnover of £2.97m in 2024 [E-2].", T, R24),
    ("Revenue was £2.97m in 2024 [E-2].", T, R24),
    ("Revenue was £2.97m during 2024 [E-2].", T, R24),
    ("Our staff numbered 82 during 2024 [E-2].", T, R24),
]


@pytest.mark.parametrize("claim,table,quote", HONEST)
def test_honest_exports(claim, table, quote):
    assert not blocks(claim, table, quote)


def test_honest_upper_case_header():
    table, quote = tbl("YEAR", "TURNOVER", "EMPLOYEES")
    assert not blocks("Turnover was £2.97m in 2024 [E-2].", table, quote)
    assert not blocks("We employed 82 staff in 2024 [E-2].", table, quote)


def test_honest_metric_word_after_figure():
    table, quote = tbl("Year", "Turnover", "Employees")
    assert not blocks("In 2024, £2.97m was our turnover [E-2].", table, quote)
    assert not blocks("In 2024 we had 82 staff [E-2].", table, quote)


def test_honest_row_label_table():
    table = "| Measure | 2024 | |---|---| | Contracts held | 82 | | Turnover | £2.97m |"
    assert not blocks("We held 82 contracts [E-2].", table, "| Contracts held | 82 |")
    assert not blocks("Turnover was £2.97m [E-2].", table, "| Turnover | £2.97m |")


def test_no_metric_noun_keeps_old_behaviour():
    table, quote = tbl("Year", "Turnover", "Employees")
    for claim in ("The 2024 figure was 82 [E-2].", "In 2024 we reached 82 [E-2].", "We recorded 82 in 2024 [E-2]."):
        assert not blocks(claim, table, quote)


# round 2: synonym-pair columns must still block (a01-a05 of reviews/T-303-attack.py)
SYN_PAIR = [
    ("We employ 300 staff [E-2].", ("Year", "Staff", "People supported"), ("2024", "42", "300")),
    ("We employ 20 staff [E-2].", ("Year", "Staff", "Agency workers"), ("2024", "12", "20")),
    ("We hold 9 contracts [E-2].", ("Year", "Contracts held", "Awards won"), ("2024", "14", "9")),
    ("We serve 40 customers [E-2].", ("Year", "Customers", "Complaints from clients"), ("2024", "900", "40")),
    ("Our headcount was 11 in 2024 [E-2].", ("Year", "Headcount", "FTE"), ("2024", "14", "11")),
]


@pytest.mark.parametrize("claim,hdr,row", SYN_PAIR)
def test_synonym_pair_columns_still_block(claim, hdr, row):
    table, quote = tbl(*hdr, row=row)
    assert blocks(claim, table, quote)


# round 2: unknown nouns and role nouns keep main's behaviour (honest)
ROLE = [
    ("Our team of 82 [E-2].", ("Year", "Turnover", "Employees"), ("2024", "£2.97m", "82")),
    ("We have 82 operatives [E-2].", ("Year", "Turnover", "Employees"), ("2024", "£2.97m", "82")),
    ("We employ 82 carers [E-2].", ("Year", "Turnover", "Staff"), ("2024", "£2.97m", "82")),
    ("We employ 82 cleaners [E-2].", ("Year", "Turnover", "Staff"), ("2024", "£2.97m", "82")),
    ("We run 40 vehicles [E-2].", ("Year", "Fleet size", "Staff"), ("2024", "40", "82")),
    ("We operate 3 depots [E-2].", ("Year", "Sites", "Staff"), ("2024", "3", "82")),
]


@pytest.mark.parametrize("claim,hdr,row", ROLE)
def test_role_and_asset_nouns_export(claim, hdr, row):
    table, quote = tbl(*hdr, row=row)
    assert not blocks(claim, table, quote)


def test_pound_cell_regex_is_linear():
    import re
    import time
    m = next(cc._NUM.finditer("Profit was £2.97m"))
    t0 = time.perf_counter()
    assert not cc._pound_cell_hits(m, " " * 5000 + "x")
    assert not cc._pound_cell_hits(m, " " * 5000)
    assert time.perf_counter() - t0 < 0.2
    assert cc._pound_cell_hits(m, " £2.97m ") and cc._pound_cell_hits(m, "2.97") and not cc._pound_cell_hits(m, "£2.98m")
