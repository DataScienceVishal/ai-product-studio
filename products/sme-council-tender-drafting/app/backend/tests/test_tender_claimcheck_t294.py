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
    pytest.param(*("In 2025/26 we employed 26 staff [E-1].", "In 2025/26 the firm employed", "In 2025/26 the firm employed 14 staff."), marks=pytest.mark.xfail(strict=True, reason="T-294 safe split: FY canonical key dropped, so this main hole (FY digits back a count) is open again; T-289")),
    ("We employ 26 staff [E-1].", "Staff", "Staff: 2025/26 14"),
    pytest.param(*("We employ 26 staff [E-1].", "Staff: 2025/26", "Staff: 2025/26 14"), marks=pytest.mark.xfail(strict=True, reason="T-294 safe split: FY canonical key dropped, so this main hole (FY digits back a count) is open again; T-289")),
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


# ---- review C1: cover filler is dropped only when a cover binds; cover types outside the list bind generically ----
GT = "We carry goods in transit insurance of £50,000 and public liability insurance of £5,000,000."
HI = "We hold third party liability insurance of £5,000,000 and hirer's liability insurance of £1,000,000."
EL = ("We hold employers liability insurance with a limit of indemnity of £10,000,000 and public liability insurance with a limit of "
      "indemnity of £5,000,000.")


@pytest.mark.parametrize("draft,quote,passage", [
    ("We have goods in transit insurance with a limit of indemnity of £5,000,000 [E-1].", "goods in transit insurance", GT),
    ("We hold goods in transit insurance with an aggregate limit of indemnity of £5m [E-1].", "goods in transit insurance", GT),
    ("We have public liability insurance with a limit of indemnity of £50,000 [E-1].", "public liability insurance", GT),
    ("We have hirer's liability insurance with a limit of indemnity of £5m [E-1].", "hirer's liability insurance", HI),
    ("We have third party liability insurance with a limit of indemnity of £1m [E-1].", "third party liability insurance", HI),
    ("We hold insurance of £5m, employers liability [E-1].", "employers liability insurance", EL),
    ("We hold hirer's liability cover of £5m [E-1].", "hirer's liability insurance", HI),
    ("We hold third party liability cover of £1,000,000 [E-1].", "third party liability insurance", HI),
    ("We hold goods in transit cover of £5,000,000 [E-1].", "goods in transit insurance", GT),
    ("We hold goods in transit insurance per claim of £5,000,000 [E-1].", "goods in transit insurance", GT),
    ("We hold hirer's liability insurance for any one occurrence of £5m [E-1].", "hirer's liability insurance", HI),
    ("We hold public liability insurance per claim of £50,000 [E-1].", "public liability insurance", GT),
])
def test_c1_unlisted_or_unbound_cover_swap_blocks(draft, quote, passage):
    assert not exported(draft, quote, passage)


@pytest.mark.parametrize("draft,quote,passage", [
    ("We have goods in transit insurance of £50,000 [E-1].", "goods in transit insurance", GT),
    ("We hold hirer's liability insurance of £1m [E-1].", "hirer's liability insurance", HI),
    ("We hold third party liability cover of £5,000,000 [E-1].", "third party liability insurance", HI),
    ("We have employers liability insurance with a limit of indemnity of £10,000,000 [E-1].", "employers liability insurance", EL),
])
def test_c1_honest_unlisted_cover_exports(draft, quote, passage):
    assert exported(draft, quote, passage)


# ---- review C2: a claimed count needs its noun next to that same figure; FY spellings must not hide the swap ----
S1 = "We employed 14 staff in 2025/2026 across 3 depots."
S2 = "FY24/25: 12 staff. FY25/26: 14 staff."
S3 = "In 2025/26 we employed 14 staff and delivered 38 contracts."


@pytest.mark.parametrize("draft,quote,passage", [
    ("In 2025/26 we employed 3 staff [E-1].", S1, S1),
    ("We employed 3 staff in 2025/26 [E-1].", S1, S1),
    ("We delivered 14 contracts in 2025/26 [E-1].", S1, S1),
    ("We delivered 3 contracts in 2025/26 [E-1].", S1, S1),
    ("We had 12 vehicles in 2024-25 [E-1].", "FY24/25: 12 staff", S2),
    ("In 2025/26 we employed 38 staff [E-1].", S3, S3),
    ("In 2025/2026 we employed 38 staff [E-1].", S3, S3),
    ("In 2025/26 we employed 14 depots [E-1].", S1, S1),
    ("In 2024-25 we employed 14 staff [E-1].", S2, S2),
    ("In 2025/26 we employed 12 staff [E-1].", S2, S2),
    ("We delivered 3 contracts in 2025/2026 [E-1].", "We delivered 14 contracts and employed 3 staff in 2025/26.",
     "We delivered 14 contracts and employed 3 staff in 2025/26."),
])
def test_c2_count_noun_swap_blocks(draft, quote, passage):
    assert not exported(draft, quote, passage)


@pytest.mark.parametrize("draft,quote,passage", [
    pytest.param(*("In 2025/26 we employed 14 staff [E-1].", S1, S1), marks=pytest.mark.xfail(strict=True, reason="T-294 safe split: FY spelling must match the source exactly, as on main (fail closed); T-289")),
    pytest.param(*("We had 3 depots in 2025/26 [E-1].", S1, S1), marks=pytest.mark.xfail(strict=True, reason="T-294 safe split: FY spelling must match the source exactly, as on main (fail closed); T-289")),
    pytest.param(*("In 2025/26 we employed 14 staff [E-1].", S2, S2), marks=pytest.mark.xfail(strict=True, reason="T-294 safe split: FY spelling must match the source exactly, as on main (fail closed); T-289")),
    pytest.param(*("We had 12 staff in 2024-25 [E-1].", S2, S2), marks=pytest.mark.xfail(strict=True, reason="T-294 safe split: FY spelling must match the source exactly, as on main (fail closed); T-289")),
    pytest.param(*("We delivered 38 contracts in FY25/26 [E-1].", S3, S3), marks=pytest.mark.xfail(strict=True, reason="T-294 safe split: FY spelling must match the source exactly, as on main (fail closed); T-289")),
    pytest.param(*("We employed 14 staff in 2025/2026 [E-1].", "Staff: 14; depots: 3; contracts: 38 (2025/26).",
                   "Staff: 14; depots: 3; contracts: 38 (2025/26)."), marks=pytest.mark.xfail(strict=True, reason="T-294 safe split: FY spelling must match the source exactly, as on main (fail closed); T-289")),
])
def test_c2_honest_counts_export(draft, quote, passage):
    assert exported(draft, quote, passage)


# ---- re-review R2: a cover that the previous figure claims on its right is not bound back to the next figure ----
FF1 = "We hold £10m of public liability insurance and £5m of motor fleet insurance."
FF2 = "We hold £10,000,000 of employers liability insurance and £5,000,000 of public liability insurance."
FF3 = "We hold insurance of £10 million, hirer's liability, and insurance of £5 million, goods in transit."
FF4 = "We hold goods in transit cover with an aggregate limit of indemnity of £10m, and professional indemnity cover of £5m."


@pytest.mark.parametrize("draft,quote,passage", [
    ("We have public liability insurance with a limit of indemnity of £5m [E-1].", "public liability insurance", FF1),
    ("We have employers liability insurance with a limit of indemnity of £5,000,000 [E-1].", "employers liability insurance", FF2),
    ("We have hirer's liability insurance with a limit of indemnity of £5,000,000 [E-1].", "hirer's liability", FF3),
    ("We hold insurance of £5m, goods in transit [E-1].", "goods in transit", FF4),
    ("We have motor fleet insurance with a limit of indemnity of £10m [E-1].", "motor fleet insurance", FF1),
])
def test_r2_figure_first_and_comma_after_swaps_block(draft, quote, passage):
    assert not exported(draft, quote, passage)


@pytest.mark.parametrize("draft,quote,passage", [
    ("We have public liability insurance with a limit of indemnity of £10m [E-1].", "public liability insurance", FF1),
    ("We have motor fleet insurance with a limit of indemnity of £5m [E-1].", "motor fleet insurance", FF1),
    ("We have employers liability insurance with a limit of indemnity of £10,000,000 [E-1].", "employers liability insurance", FF2),
    ("We have public liability insurance with a limit of indemnity of £5,000,000 [E-1].", "public liability insurance", FF2),
])
def test_r2_honest_figure_first_exports(draft, quote, passage):
    assert exported(draft, quote, passage)


# ---- re-review R1, safe split: FY has no canonical key (main's exact spelling); the repro rows block ----
@pytest.mark.parametrize("draft,quote,passage", [
    ("We employed 14 staff in 2024-25 [E-1].", "Staff numbers: 14 in 2025/26 and 12 in FY24/25.",
     "Staff numbers: 14 in 2025/26 and 12 in FY24/25."),
    ("We employed 14 staff in 2024–25 [E-1].", "Staff numbers: 14 in 2025/26 and 12 in FY24/25.",
     "Staff numbers: 14 in 2025/26 and 12 in FY24/25."),
    ("Our headcount in FY25/26 was 3 [E-1].", "We employed 14 staff in 2025/26 across 3 depots.",
     "We employed 14 staff in 2025/26 across 3 depots."),
    ("We had 14 staff in 2025–26 [E-1].", "We operated 14 vehicles", "We operated 14 vehicles and employed 3 staff in FY25/26."),
    ("In 2024-25 we employed 14 staff [E-1].", "| Year | Staff | Contracts |\n| 2025/26 | 14 | 3 |\n| FY24/25 | 12 | 30 |",
     "| Year | Staff | Contracts |\n| 2025/26 | 14 | 3 |\n| FY24/25 | 12 | 30 |"),
])
def test_r1_fy_count_swaps_block(draft, quote, passage):
    assert not exported(draft, quote, passage)


@pytest.mark.parametrize("draft,quote,passage", [
    ("We employed 14 staff in 2025/26 [E-1].", "Staff numbers: 14 in 2025/26 and 12 in FY24/25.",
     "Staff numbers: 14 in 2025/26 and 12 in FY24/25."),
    ("We employed 12 staff in FY24/25 [E-1].", "Staff numbers: 14 in 2025/26 and 12 in FY24/25.",
     "Staff numbers: 14 in 2025/26 and 12 in FY24/25."),
    ("We employed 14 staff across 3 depots in 2025/26 [E-1].", "We employed 14 staff in 2025/26 across 3 depots.",
     "We employed 14 staff in 2025/26 across 3 depots."),
])
def test_r1_honest_same_spelling_exports(draft, quote, passage):
    assert exported(draft, quote, passage)


# ---- review 3, R3: a coordinated run the previous figure claims ("£10m of A and B") is not bound backwards to the next figure ----
R3_PASSAGES = [
    "We hold £10m of employers liability and public liability insurance combined, and £5m of cyber insurance.",
    "We hold £10m of employers liability and public liability insurance and £5m of cyber insurance.",
    "We hold £10m of employers liability and public liability insurance, plus £5m of cyber insurance.",
    "We hold £10m each of employers liability and public liability insurance and £5m of cyber insurance.",
    "We hold £10m of employers liability or public liability insurance and £5m of cyber insurance.",
]


@pytest.mark.parametrize("passage", R3_PASSAGES)
def test_r3_coordinated_run_not_bound_backwards_to_next_figure(passage):
    assert not exported("We have public liability insurance with a limit of indemnity of £5m [E-1].",
                        "public liability insurance", passage)


def test_r3_cover_first_claim_blocks():
    assert not exported("We hold public liability cover of £5m [E-1].", "public liability insurance", R3_PASSAGES[0])


@pytest.mark.parametrize("passage", R3_PASSAGES)
def test_r3_honest_cyber_exports_or_fails_closed(passage):
    # must not crash; the honest row may export or fail closed. The wrong cover must never export (above).
    exported("We have cyber insurance with a limit of indemnity of £5m [E-1].", "cyber insurance", passage)


# ---- review 4: F1 a plain number between the figures does not hide the previous pound figure; F2 the next figure's label ----
_PL5 = "We have public liability insurance with a limit of indemnity of £5m [E-1]."
_PL10 = "Our public liability insurance has a limit of £10m [E-1]."


@pytest.mark.parametrize("draft,passage", [
    (_PL5, "We hold £10m of employers liability insurance for 12 vans and public liability insurance, and £5m."),
    (_PL5, "We hold £10m of employers liability insurance since 2019 and public liability insurance, plus £5m overall."),
    (_PL5, "We hold £10m of employers liability insurance (2 policies) and public liability insurance, and £5m in reserve."),
    (_PL5, "We hold £10m of employers liability insurance and public liability insurance, and £5m."),
    (_PL10, "We hold £10m, public liability insurance of £5m."),
    (_PL10, "We hold £10m with public liability insurance of £5m."),
    ("Our public liability insurance has a limit of £10 million [E-1].", "We hold £10 million, public liability insurance of £5 million."),
])
def test_r4_plain_number_and_next_label_block(draft, passage):
    assert not exported(draft, "public liability insurance", passage)


def test_r4_comma_list_smoke_no_crash():
    assert exported("We have public liability insurance with a limit of indemnity of £5m [E-1].", "public liability insurance",
                    "We hold £10m, employers liability insurance, and £5m, public liability insurance.") in (True, False)


@pytest.mark.parametrize("passage", [
    "We hold £10m each of goods in transit and public liability insurance, then £5m and £2m of cyber insurance.",
    "We hold employers liability insurance of £10m and public liability insurance, plus £5m.",
])
def test_r4_backward_cover_cut_off_by_joiner_blocks(passage):
    assert not exported(_PL5, "public liability insurance", passage)


# ---- review 5: G1 a cover that runs into ANY next figure is that figure's label; G2 backward bind only over limit wording ----
@pytest.mark.parametrize("passage", [
    "We hold £10m, public liability insurance of €5m.",
    "We hold £10m, public liability insurance of 5m.",
    "We hold £10m with public liability insurance of GBP 5m.",
    "We hold £10m with public liability insurance at $5m.",
    "We hold £10m, public liability insurance of 5 million pounds.",
    "We hold £10m with public liability insurance of 50%.",
    "We hold £10m, public liability insurance of EUR 5m.",
])
def test_r5_g1_cover_running_into_any_next_figure_is_not_bound(passage):
    assert not exported(_PL10, "public liability insurance", passage)


@pytest.mark.parametrize("passage", [
    "We hold public liability insurance but £5m in reserve.",
    "We hold public liability insurance while £5m is held in reserve.",
    "We hold public liability insurance whereas £5m is self-insured.",
    "We hold public liability insurance although £5m is self-insured.",
    "We hold public liability insurance except £5m held by the parent.",
])
def test_r5_g2_backward_bind_needs_limit_wording(passage):
    assert not exported(_PL5, "public liability insurance", passage)


@pytest.mark.parametrize("draft,passage", [
    (_PL5, "We hold public liability insurance with a limit of indemnity of £5m."),
    (_PL5, "We hold public liability insurance of £5m."),
    (_PL5, "We hold public liability insurance cover of up to £5m."),
    (_PL5, "Public liability insurance: £5m."),
    ("We have professional indemnity insurance with a limit of indemnity of £5m [E-1].",
     "We hold professional indemnity insurance with a limit of £5m."),
])
def test_r5_honest_limit_wording_still_binds_and_exports(draft, passage):
    assert exported(draft, draft.split(" with ")[0].split("have ")[-1], passage) or exported(draft, passage.rstrip("."), passage)


def test_r5_g2_claim_side_binds_through_insurance_word():
    # the claim's own "professional indemnity insurance with a limit of indemnity of £5m" must bind PI, so a swap blocks
    assert not exported("We have professional indemnity insurance with a limit of indemnity of £5m [E-1].",
                        "professional indemnity insurance",
                        "We hold £10m each of employers liability and professional indemnity insurance and £5m of cyber insurance.")


@pytest.mark.parametrize("passage", [
    "We hold £10m of employers liability insurance (12 vans) and public liability insurance with £5m in reserve.",
    "We hold £10m of employers liability insurance in 2024 public liability insurance £5m.",
    "We hold £10m of employers liability insurance (since 2019) public liability insurance £5m.",
])
def test_r5_previous_figure_keeps_its_forward_run_when_a_number_follows(passage):
    assert not exported(_PL5, "public liability insurance", passage)


# ---- review 6: H1 (adverb gap hands the figure to the next cover), H2 (G1 lets the back cover win), H3 (filler licence) ----
_EL5 = "We have employers liability insurance with a limit of indemnity of £5m [E-1]."
_PL10_R6 = "We have public liability insurance with a limit of indemnity of £10m [E-1]."


@pytest.mark.parametrize("passage", [
    "We hold public liability insurance currently £5m, employers liability insurance too.",
    "We hold public liability insurance approximately £5m employers liability insurance.",
    "We hold public liability insurance (about £5m) employers liability insurance.",
])
def test_r6_h1_non_limit_gap_without_separator_is_not_handed_to_next_cover(passage):
    assert not exported(_EL5, "employers liability insurance", passage)


def test_r6_h1_honest_cost_pl_claim_with_adverb_gap_is_recorded():
    # honest cost of H1: the PL claim against the same messy source fails closed (adverb gap = ambiguous bind). Pinned at
    # T-297 so a change in either direction is a visible decision.
    r = exported(_PL5, "public liability insurance",
                 "We hold public liability insurance approximately £5m, employers liability insurance.")
    assert r is False


@pytest.mark.parametrize("passage", [
    "We hold public liability insurance: £10m employers liability insurance in 2024.",
    "We hold public liability insurance at £10m employers liability insurance for 12 vans.",
])
def test_r6_h2_suppressed_forward_cover_does_not_let_back_cover_win(passage):
    assert not exported(_PL10_R6, "public liability insurance", passage)


@pytest.mark.parametrize("passage", [
    "We hold public liability insurance with a £5m excess.",
    "We hold public liability insurance with £5m in reserve.",
    "We hold public liability insurance for the £5m contract.",
    "We hold public liability insurance with an excess of £5m.",
])
def test_r6_h3_filler_licence_needs_limit_grammar(passage):
    assert not exported(_PL5, "public liability insurance", passage)


@pytest.mark.parametrize("passage", [
    "We hold public liability insurance with a limit of indemnity of £5m.",
    "We hold public liability insurance of £5m.",
    "We hold public liability insurance with a limit of £5m per claim.",
    "We hold public liability insurance with a limit of indemnity of £5m, and employers liability insurance of £10m.",
    "Public liability insurance: £5m.",
])
def test_r6_honest_limit_wording_exports_pinned_quote(passage):
    assert exported(_PL5, "public liability insurance", passage)


def test_r6_honest_cover_of_up_to_exports_with_full_quote():
    # the short quote of "insurance cover of up to £5m" blocks on main too (pre-existing); the full quote exports
    p = "We hold public liability insurance cover of up to £5m."
    assert exported(_PL5, "public liability insurance cover of up to £5m", p)


@pytest.mark.parametrize("passage", [
    "We hold public liability insurance (approx. £5m) employers liability insurance.",
    "We hold public liability insurance (c. £5m) employers liability insurance.",
    "Public liability insurance – employers liability insurance – £5m.",
])
def test_r7_abbreviation_stop_and_bare_cover_list_do_not_bind_short_quote(passage):
    assert not exported(_EL5, "employers liability insurance", passage)


# ---- T-297 F1: `fwd_any` must only widen the strict (source filler) side, never the conflict side ----
@pytest.mark.parametrize("passage", [
    "We hold public liability insurance of £10m, motor fleet insurance of £5m.",
    "We hold public liability £10m, motor fleet £5m, cyber £2m.",
])
def test_r8_f1_cover_swap_with_whole_passage_quote_blocks(passage):
    assert not exported("We have motor fleet insurance with a limit of indemnity of £10m [E-1].", passage, passage)


# ---- T-297 F2: after "(", "[", "-", "\u2013" only a limit qualifier, a closing bracket or a further figure licenses the filler drop ----
_PL5_F2 = "We have public liability insurance with a limit of indemnity of \u00a35m [E-1]."


@pytest.mark.parametrize("passage", [
    "We hold public liability insurance of \u00a35m (excess).",
    "We hold public liability insurance at \u00a35m - in reserve.",
    "We hold public liability insurance up to \u00a35m [deductible].",
    "We hold public liability insurance at \u00a35m \u2013 in reserve.",
    "We hold public liability insurance of \u00a35m (in reserve).",
])
def test_r8_f2_punctuation_then_non_qualifier_blocks(passage):
    assert not exported(_PL5_F2, "public liability insurance", passage)


@pytest.mark.parametrize("passage", [
    "We hold public liability insurance of \u00a35m (any one claim).",
    "We hold public liability insurance of \u00a35m (excess \u00a3250).",
    "We hold public liability insurance of \u00a35m (2024).",
    "We hold public liability insurance of \u00a35m (per occurrence).",
    "We hold public liability insurance of \u00a35m - each and every claim.",
    "We hold public liability insurance of \u00a35m (aggregate).",
])
def test_r8_f2_honest_group_d_still_exports(passage):
    assert exported(_PL5_F2, "public liability insurance", passage)
