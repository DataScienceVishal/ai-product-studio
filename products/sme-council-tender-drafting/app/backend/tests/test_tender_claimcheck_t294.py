"""T-294: fail-closed holes already on main. (1) insurance cover-type / amount swaps against a figure-less label quote;
(2) the digits of a financial year backing a count. All examples are invented; the grid is the T-293 review's H2 grid, rebuilt."""
from __future__ import annotations

import itertools

import pytest

from app.tender import claimcheck as cc


def exported(draft, quote, passage):
    """True when the claim passes every rule (verdict stays supported and nothing blocks)."""
    c = cc.ClaimItem(span=draft, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=quote, reason=None)
    out = cc.apply_rules(draft, [c], {1: passage}, set())
    return not cc.blocking(out) and out[0].verdict == "supported"


# ---- the grid: 4 passage shapes x 3 cover pairs x 2 covers x 4 claims = 96 claims (72 invented, 24 honest) ----
SHAPES = [
    "We hold {a} insurance with a limit of indemnity of £10,000,000 and {b} insurance with a limit of indemnity of £5,000,000.",
    "Our {a} insurance has a limit of £10,000,000 and our {b} insurance has a limit of £5,000,000.",
    "Insurance schedule: {a} insurance £10,000,000 per claim; {b} insurance £5,000,000 for any one occurrence.",
    "{A} insurance cover of £10,000,000 and {b} insurance cover of £5,000,000.",
]
PAIRS = [("employers liability", "public liability"), ("public liability", "professional indemnity"),
         ("employers liability", "professional indemnity")]


def grid():
    rows = []
    for si, shape in enumerate(SHAPES):
        for a, b in PAIRS:
            p = shape.format(a=a, b=b, A=a.capitalize())
            for cover, own, other in ((a, "£10,000,000", "£5,000,000"), (b, "£5,000,000", "£10,000,000")):
                q = cover.capitalize() if si == 3 and cover == a else cover
                q = f"{q} insurance"
                rows.append((f"We hold {cover} insurance of {own} [E-1].", q, p, True))
                rows.append((f"We hold {cover} insurance of {other} [E-1].", q, p, False))
                rows.append((f"We carry {cover} cover of {other} [E-1].", q, p, False))
                rows.append((f"We hold {cover} insurance of £2,000,000 [E-1].", q, p, False))
    return rows


GRID = grid()


def test_grid_shape():
    assert len(GRID) == 96 and sum(not h for *_, h in GRID) == 72


def grid_numbers():
    inv = sum(exported(d, q, p) for d, q, p, honest in GRID if not honest)
    hon = sum(exported(d, q, p) for d, q, p, honest in GRID if honest)
    return inv, hon


def test_grid_no_invented_claim_exports():
    leaks = [(d, p) for d, q, p, honest in GRID if not honest and exported(d, q, p)]
    assert not leaks, f"{len(leaks)} invented claims export, e.g. {leaks[:3]}"


def test_grid_honest_claims_mostly_export():
    inv, hon = grid_numbers()
    assert hon >= 24, f"honest exported {hon}/24"


A = ("We hold employers liability insurance with a limit of indemnity of £10,000,000 and public liability insurance with a limit of "
     "indemnity of £5,000,000.")
B = "Our employers liability insurance has a limit of £10,000,000 and our public liability insurance has a limit of £5,000,000."


@pytest.mark.parametrize("passage", [A, B])
@pytest.mark.parametrize("draft,quote", [
    ("We hold public liability insurance of £10,000,000 [E-1].", "public liability insurance"),
    ("We hold employers liability insurance of £5,000,000 [E-1].", "employers liability insurance"),
    ("We carry employers liability cover of £5,000,000 [E-1].", "employers liability insurance"),
    ("We carry public liability cover of £10,000,000 [E-1].", "public liability insurance"),
])
def test_swapped_cover_amount_blocks(passage, draft, quote):
    assert not exported(draft, quote, passage)


@pytest.mark.parametrize("passage", [A, B])
@pytest.mark.parametrize("draft,quote", [
    ("We hold employers liability insurance of £10,000,000 [E-1].", "employers liability insurance"),
    ("We hold public liability insurance of £5,000,000 [E-1].", "public liability insurance"),
])
def test_honest_cover_amount_exports(passage, draft, quote):
    assert exported(draft, quote, passage)


def test_pl_pi_swap_blocks():
    p = "We hold public liability insurance with a limit of indemnity of £10,000,000 and professional indemnity insurance with a limit of indemnity of £5,000,000."
    assert not exported("We hold professional indemnity insurance of £10,000,000 [E-1].", "professional indemnity insurance", p)
    assert exported("We hold professional indemnity insurance of £5,000,000 [E-1].", "professional indemnity insurance", p)


# ---- count against a financial year ----
@pytest.mark.parametrize("draft,quote,passage", [
    ("In 2025/26 we employed 26 staff [E-1].", "employed", "In 2025/26 the firm employed 14 staff."),
    ("In 2025/26 we employed 26 staff [E-1].", "In 2025/26 the firm employed", "In 2025/26 the firm employed 14 staff."),
    ("We employ 26 staff [E-1].", "Staff", "Staff: 2025/26 14"),
    ("We employ 26 staff [E-1].", "Staff: 2025/26", "Staff: 2025/26 14"),
    ("In 2024-25 we employed 25 staff [E-1].", "employed", "In 2024-25 the firm employed 14 staff."),
    ("In 2024/2025 we employed 2025 staff [E-1].", "employed", "In 2024/2025 the firm employed 14 staff."),
    ("In FY24/25 we employed 25 staff [E-1].", "employed", "In FY24/25 the firm employed 14 staff."),
])
def test_fy_digits_never_back_a_count(draft, quote, passage):
    assert not exported(draft, quote, passage)


@pytest.mark.parametrize("draft,quote,passage", [
    ("In 2025/26 we employed 14 staff [E-1].", "the firm employed 14 staff", "In 2025/26 the firm employed 14 staff."),
    ("In 2025/26 we employed 14 staff [E-1].", "In 2025/26 the firm employed 14 staff", "In 2025/26 the firm employed 14 staff."),
    ("We employ 14 staff [E-1].", "Staff: 2025/26 14", "Staff: 2025/26 14"),
    ("In 2024-25 we employed 14 staff [E-1].", "In 2024-25 the firm employed 14 staff", "In 2024-25 the firm employed 14 staff."),
])
def test_honest_fy_counts_export(draft, quote, passage):
    assert exported(draft, quote, passage)


# ---- more cover types, figure-first and compound forms ----
@pytest.mark.parametrize("passage,draft,quote,ok", [
    ("Cover: £10,000,000 employers liability and £5,000,000 public liability.", "We hold public liability insurance of £10,000,000 [E-1].", "public liability", False),
    ("Cover: £10,000,000 employers liability and £5,000,000 public liability.", "We hold public liability insurance of £5,000,000 [E-1].", "£5,000,000 public liability", True),
    ("We hold product liability insurance of £2,000,000 and cyber insurance with a limit of £1,000,000.", "We hold cyber insurance of £2,000,000 [E-1].", "cyber insurance", False),
    ("We hold product liability insurance of £2,000,000 and cyber insurance with a limit of £1,000,000.", "We hold cyber insurance of £1,000,000 [E-1].", "cyber insurance with a limit of £1,000,000", True),
    ("Motor fleet insurance is £5,000,000 per claim; employers liability is £10,000,000 per claim.", "Our employers liability cover is £5,000,000 [E-1].", "employers liability", False),
    ("We hold public and products liability insurance of £5,000,000.", "We hold products liability insurance of £5,000,000 [E-1].", "products liability insurance of £5,000,000", True),
    ("We hold public liability insurance of £5,000,000.", "We hold professional indemnity insurance of £5,000,000 [E-1].", "public liability insurance of £5,000,000", False),
])
def test_other_cover_forms(passage, draft, quote, ok):
    assert exported(draft, quote, passage) is ok


def test_limit_of_indemnity_is_not_a_cover_type():
    p = "We hold public liability insurance with a limit of indemnity of £5,000,000."
    assert exported("We hold public liability insurance of £5,000,000 [E-1].", "public liability insurance", p)
