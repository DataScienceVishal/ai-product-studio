"""T-375: a coordinated subject ("Budget and staff doubled", "Budget, staff too, doubled", ...) is about EVERY head: each needs a backed row.
Invented examples; each must-block has an honest twin where both heads doubled. Offline."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import trendclaims as tc  # noqa: E402


def T(*rows):
    return "| Measure | 2021 | 2023 |\n|---|---|---|\n" + "".join(f"| {r} | {a} | {b} |\n" for r, a, b in rows)


Y = " between 2021 and 2023"
SB = T(("Staff", 20, 30), ("Budget £k", 100, 200))     # budget doubled, staff did not
SB2 = T(("Staff", 20, 40), ("Budget £k", 100, 130))    # staff doubled, budget did not
BOTH = T(("Staff", 20, 40), ("Budget £k", 100, 200))   # both doubled

FORMS = [
    "Budget and staff doubled",
    "Both budget and staff doubled",
    "Budget, staff too, doubled",
    "Budget, as well as staff, doubled",
    "Budget, and staff alike, doubled",
    "Budget, staff included, doubled",
    "Budget, staff and all, doubled",
    "Budget, staff too, remarkably, doubled",
    "Staff and budget doubled",
]


def blocked(claim, passage):
    return tc.unbacked(claim + " [E-1].", " ".join(passage.split()), [passage])


@pytest.mark.parametrize("form", FORMS)
@pytest.mark.parametrize("table", [SB, SB2], ids=["only_budget", "only_staff"])
def test_one_head_unbacked_blocks(form, table):
    assert blocked(form + Y, table)


@pytest.mark.parametrize("form", FORMS)
def test_every_head_backed_exports(form):
    assert not blocked(form + Y, BOTH)


def test_v08_absolute_phrase_still_exports():
    assert not blocked("Staff being hired, budget, notably, doubled" + Y, SB)


def test_single_subject_unchanged():
    assert not blocked("Budget doubled" + Y, SB)
    assert blocked("Staff doubled" + Y, SB)


def test_q08_allowing_clause_skipped():
    assert not blocked("Staff, allowing for turnover, doubled" + Y, SB2)
    assert blocked("Staff, allowing for budget, doubled" + Y, SB)


# Round 2: honest compound nouns (one row, or a row for the head noun only) must export
HONEST_COMPOUND = [
    ("Following the 2021 contract award, turnover and headcount doubled by 2023", T(("Turnover £k", 400, 800), ("Headcount", 12, 24))),
    ("Health and safety training hours doubled" + Y, T(("Health and safety training hours", 50, 100))),
    ("Repairs and maintenance spend doubled" + Y, T(("Repairs and maintenance spend £k", 30, 60))),
    ("Waste and recycling collections doubled" + Y, T(("Waste and recycling collections", 500, 1000))),
    ("Staff and volunteers doubled" + Y, T(("Staff and volunteers", 30, 60))),
    ("Staff in sales and marketing doubled" + Y, T(("Staff", 20, 40))),
    ("Our staff, including apprentices and trainees, doubled" + Y, T(("Staff", 20, 40))),
    ("Revenue from cleaning and grounds contracts doubled" + Y, T(("Revenue £k", 300, 600))),
    ("Bed and breakfast bookings doubled" + Y, T(("Bed and breakfast bookings", 200, 400))),
]


@pytest.mark.parametrize("claim,table", HONEST_COMPOUND, ids=[f"h{i}" for i in (7, 8, 9, 10, 11, 12, 13, 14, 17)])
def test_honest_compound_noun_exports(claim, table):
    assert not blocked(claim, table)
