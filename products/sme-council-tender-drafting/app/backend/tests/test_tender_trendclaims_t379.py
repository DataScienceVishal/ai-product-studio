"""T-379: a coordinated head with no row of its own ("Budget and headcount doubled" vs a Budget-only table) blocks when it is a measure noun;
synonym heads (workforce/employees/people) are checked against the Staff row; together with / along with / & / / coordinate too.
Honest compound nouns ("Staff in sales and marketing", "Health & safety training hours") still export. Offline."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.tender import claimcheck as cc  # noqa: E402
from app.tender import trendclaims as tc  # noqa: E402


def T(*rows):
    return "| Measure | 2021 | 2023 |\n|---|---|---|\n" + "".join(f"| {r} | {a} | {b} |\n" for r, a, b in rows)


Y = " between 2021 and 2023"
B = T(("Budget £k", 100, 200))
BS = T(("Budget £k", 100, 200), ("Staff", 20, 25))
BS2 = T(("Budget £k", 100, 200), ("Staff", 20, 40))


def blocked(claim, passage):
    return bool(tc.unbacked(claim + " [E-1].", " ".join(passage.split()), [passage]))


def blocked_prod(claim, passage):
    flat = " ".join(passage.split())
    draft = claim + " [E-2]."
    it = cc.ClaimItem(span=draft, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=flat, reason=None)
    k = {2: cc.keep_lines(passage, 1700)}
    return bool(cc.blocking(cc.apply_rules(draft, [it], {n: cc.flat_passage(t) for n, t in k.items()}, set(), k)))


INVENTED = [
    ("Staff turnover and budget doubled", T(("Budget £k", 100, 200), ("Income £k", 100, 200), ("Staff turnover %", 10, 11))),   # y03
    ("Budget and staff doubled", T(("Budget £k", 100, 200), ("Staff", 20, 25), ("Staff training budget £k", 5, 6))),                                   # x01 decoy combined label
    ("Income and staff costs doubled", T(("Income £k", 100, 200), ("Staff costs £k", 50, 55), ("Staff costs as % of income", 50, 27))),              # x12
    ("Budget and headcount doubled", B),                      # n01
    ("Budget and staff doubled", B),                          # n02
    ("Staff and budget doubled", B),                          # n03
    ("Budget and headcount have both doubled", B),            # n08
    ("Budget, staff and volunteers doubled", B),              # n04
    ("Budget and workforce doubled", BS),                     # n05 synonym, Staff +25%
    ("Budget and employees doubled", BS),                     # n06
    ("Budget and people doubled", BS),
    ("Income and workforce doubled", T(("Income £k", 10, 20), ("Staff", 20, 22))),
    ("Turnover and employees doubled", T(("Turnover £k", 400, 800))),
    ("Revenue and volunteers doubled", T(("Revenue £k", 400, 800))),
    ("Costs and staff both doubled", T(("Costs £k", 5, 10))),
    ("Budget together with headcount doubled", B),
    ("Budget along with workforce doubled", BS),
    ("Budget & staff doubled", BS),
    ("Budget/staff doubled", BS),
    ("Staff together with volunteers doubled", T(("Staff", 20, 40), ("Volunteers", 15, 18))),
    ("Staff & volunteers doubled", T(("Staff", 20, 40), ("Volunteers", 15, 18))),
    ("Staff/volunteers doubled", T(("Staff", 20, 40), ("Volunteers", 15, 18))),
    ("Budget and personnel doubled", T(("Staff", 20, 25), ("Personnel budget £k", 100, 200))),   # z04: synonym-only measure conjunct still turns the combined-row shortcut off
    ("Budget and people doubled", T(("Staff", 20, 25), ("People budget £k", 100, 200))),
]


@pytest.mark.parametrize("claim,passage", INVENTED)
def test_invented_blocks(claim, passage):
    assert blocked(claim + Y, passage)
    assert blocked_prod(claim + Y, passage)


HONEST = [
    ("Health & safety training hours doubled", T(("Health & safety training hours", 50, 100), ("Training hours", 40, 45))),   # y09
    ("Budget and staff doubled", T(("Budget £k", 100, 200), ("FTE posts", 20, 40))),                  # r04
    ("Revenue and staff doubled", T(("Income £k", 100, 200), ("Staff", 20, 40))),                     # r05
    ("Budget and workforce doubled", BS2),
    ("Budget and employees doubled", BS2),
    ("Budget together with staff doubled", BS2),
    ("Budget & staff doubled", BS2),
    ("Staff in sales and marketing doubled", T(("Staff", 20, 40))),
    ("Health and safety training hours doubled", T(("Health and safety training hours", 50, 100))),
    ("Health & safety training hours doubled", T(("Health & safety training hours", 50, 100))),
    ("Repairs/maintenance spend doubled", T(("Repairs/maintenance spend £k", 30, 60))),
    ("Repairs and maintenance spend doubled", T(("Repairs and maintenance spend £k", 30, 60))),
    ("Staff and volunteers doubled", T(("Staff and volunteers", 30, 60))),
    ("Staff and volunteer costs doubled", T(("Staff and volunteer costs £k", 30, 60))),
    ("Planning and building control fees doubled", T(("Planning and building control fees £k", 5, 10))),
    ("Staff in finance and legal doubled", T(("Staff", 20, 40))),
    ("Revenue from parks and leisure sites doubled", T(("Revenue £k", 300, 600))),
    ("Budget for training and development doubled", B),
    ("Training and induction hours doubled", T(("Training and induction hours", 50, 100))),
    ("Bed and breakfast bookings doubled", T(("Bed and breakfast bookings", 200, 400))),
]


@pytest.mark.parametrize("claim,passage", HONEST)
def test_honest_exports(claim, passage):
    assert not blocked(claim + Y, passage)
    assert not blocked_prod(claim + Y, passage)
