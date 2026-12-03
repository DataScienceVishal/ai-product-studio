"""T-293g: two generic false blocks fixed, still fail closed: (1) a list item or heading glued after the last table row by whitespace
collapsing must not shift that row's columns; (2) "min/mins" and "hr/hrs" after a digit read as minutes/hours on both sides.
Passages are the real library passages (eval/replay_data/library_passages.json), collapsed as live_passages does. Offline."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.tender import claimcheck as cc  # noqa: E402

LIB = json.loads((Path(__file__).resolve().parents[3] / "eval" / "replay_data" / "library_passages.json").read_text())
E2 = " ".join(LIB["2"].split())
E26 = " ".join(LIB["26"].split())
CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
QUOTE = "holds ISO 9001 certification"
ROW26 = "| 2026 | £3.82m | £3m to £5m | 100 |"
ROW25 = "| 2025 | £3.41m | £3m to £5m | 91 |"
ROW24 = "| 2024 | £2.97m | £2m to £3m | 82 |"
CALL = "| Marlowe Fen depot (security) | 90.5% | 0 | 64 call-outs, 22 min average | £58,000 |"


def item(span, cited=(), quote=None):
    return cc.ClaimItem(span=span, kind="factual", cited_ids=list(cited), verdict="supported", evidence_quote=quote, reason=None)


def blocks(span, quote, passage, n):
    span = f"{span} [E-{n}]."
    claims = [item(CITED, [1], QUOTE), item(span, [n], quote)]
    return cc.blocking(cc.apply_rules(" ".join([CITED] * 4) + " " + span, claims, {1: P1, n: passage}, set()))


def test_units_split_trailing_bullet():
    us = cc._units(E2)
    assert any(u.strip(" |") == ROW26.strip(" |") for u in us)
    assert any(u.startswith("- Accounts for all three years") for u in us)
    assert all("Accounts" not in u for u in us if u.count("|") >= 2)


@pytest.mark.parametrize("tail", ["- x", "* x", "+ x", "## x", "### Heading here"])
def test_units_markers(tail):
    us = cc._units(f"| A | B | | --- | --- | | 1 | 2 | {tail}")
    assert any(u.strip(" |") == "1 | 2" for u in us)


@pytest.mark.parametrize("p", ["| A | B | | --- | --- | | 1 | - |", "| A | B | | --- | --- | | 1 | -5 |",
                               "| A | B | | --- | --- | | 1 | - n/a | 3 |", "| A | B | | --- | --- | | 1 | - 5 |"])
def test_units_no_split_when_not_trailing_bullet(p):
    assert not any(u.strip(" |") == "1" for u in cc._units(p))


# ---- row-trim (S293V-02 claim 2)
@pytest.mark.parametrize("span", ["an average of 100 employees", "an average of 100 employees in the financial year 2026"])
def test_last_row_employees_exports(span):
    assert not blocks(span, ROW26, E2, 2)


@pytest.mark.parametrize("span", ["an average of 91 employees", "an average of 82 employees", "an average of 3 employees",
                                  "an average of 101 employees", "an average of 99 employees"])
def test_last_row_wrong_count_blocks(span):
    assert blocks(span, ROW26, E2, 2)


def test_wrong_row_blocks():
    assert blocks("an average of 100 employees in 2025", ROW25, E2, 2)
    assert blocks("an average of 100 employees in 2024", ROW24, E2, 2)
    assert blocks("an average of 91 employees in 2026", ROW26, E2, 2)


def test_wrong_column_blocks():
    assert blocks("a turnover band of 100", ROW26, E2, 2)


# ---- unit abbreviations (S293V-06)
@pytest.mark.parametrize("span", ["and had 64 call-outs, averaging 22 minutes", "64 call-outs, 22 minutes average",
                                  "64 call-outs with a 22 min average"])
def test_min_abbreviation_exports(span):
    assert not blocks(span, CALL, E26, 26)


@pytest.mark.parametrize("span", ["and had 64 call-outs, averaging 22 hours", "and had 64 call-outs, averaging 23 minutes",
                                  "and had 65 call-outs, averaging 22 minutes", "and had 64 call-outs, averaging 22 hrs",
                                  "and had 64 call-outs, averaging 2 minutes", "and had 22 call-outs, averaging 64 minutes"])
def test_min_abbreviation_negatives_block(span):
    assert blocks(span, CALL, E26, 26)


def test_hr_hrs_abbreviation():
    p = "| Task | Time | | --- | --- | | Induction | 3 hrs | Each visit takes 2 hr on site."
    assert not blocks("Induction takes 3 hours", "| Induction | 3 hrs |", p, 5)
    assert not blocks("Each visit takes 2 hours on site", "Each visit takes 2 hr on site", p, 5)
    assert blocks("Induction takes 3 minutes", "| Induction | 3 hrs |", p, 5)
    assert blocks("Induction takes 4 hours", "| Induction | 3 hrs |", p, 5)


def test_norm_digit_bound():
    assert "minutes" in cc._norm_words("22 min") and "minutes" in cc._norm_words("22mins")
    assert "hours" in cc._norm_words("3 hrs")
    assert "minutes" not in cc._norm_words("the min fee") and "hours" not in cc._norm_words("hr team")
