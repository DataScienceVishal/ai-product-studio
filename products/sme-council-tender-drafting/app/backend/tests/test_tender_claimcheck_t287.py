"""T-287: generic claim-checker fixes. S27: a negating table cell against a positive claim. S26: a name glued to a present code by
a possessive, an opening bracket or a comma. All examples are invented."""
from __future__ import annotations

import time

import pytest

from app.tender import claimcheck as cc


def run(draft, quote, passage):
    c = cc.ClaimItem(span=draft, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=quote, reason=None)
    return cc.apply_rules(draft, [c], {1: passage}, set())[0]


ROW = "| Accreditation | Status | Valid |\n| Cyber Essentials | Not held | No |\n| Cyber Essentials Plus | Held | Yes |\n"


# ---- S27 ----
@pytest.mark.parametrize("quote", ["Not held | No", "Cyber Essentials | Not held | No", "Cyber Essentials | Not held"])
def test_positive_claim_against_negating_cell_flags(quote):
    p = "Cyber Essentials | Not held | No"
    assert run("We hold Cyber Essentials [E-1].", quote, p).verdict != "supported"


@pytest.mark.parametrize("cell", ["Expired", "Pending", "Not certified", "Lapsed", "Not applicable", "N/A", "None"])
def test_other_negating_cells_flag(cell):
    p = f"Cyber Essentials | {cell}"
    assert run("We hold Cyber Essentials [E-1].", f"Cyber Essentials | {cell}", p).verdict != "supported"


def test_positive_cell_passes():
    p = "Cyber Essentials | Held | Yes"
    assert run("We hold Cyber Essentials [E-1].", "Cyber Essentials | Held | Yes", p).verdict == "supported"


def test_negative_claim_with_negating_cell_passes():
    p = "Cyber Essentials | Not held | No"
    assert run("We do not hold Cyber Essentials [E-1].", "Cyber Essentials | Not held | No", p).verdict == "supported"


def test_bare_no_cell_does_not_flag_negative_or_plain_claims():
    p = "Incidents in last 3 years | No | Subcontractors used | No"
    assert run("We had no incidents in the last 3 years [E-1].", "Incidents in last 3 years | No", p).verdict == "supported"
    assert run("We do not use subcontractors [E-1].", "Subcontractors used | No", p).verdict == "supported"
    assert run("Our incidents record is clean [E-1].", "Incidents in last 3 years | No", p).verdict == "supported"


def test_claim_agreeing_with_pending_cell_passes():
    p = "Cyber Essentials renewal | Pending"
    assert run("Our Cyber Essentials renewal is pending [E-1].", "Cyber Essentials renewal | Pending", p).verdict == "supported"


def test_other_rows_negation_does_not_affect_this_row():
    assert run("We hold Cyber Essentials Plus [E-1].", "Cyber Essentials Plus | Held | Yes", ROW).verdict == "supported"


def test_negating_cell_helper_unrelated_row_passes():
    assert not cc.negating_cell("We train all drivers annually", "Apprentices | None", ["Apprentices | None"])


# ---- S26 ----
P26 = "The audit QMS-07 was passed in 2025."


@pytest.mark.parametrize("draft", [
    "Brindle, QMS-07 was passed in 2025 [E-1].",
    "Brindle (QMS-07) was passed in 2025 [E-1].",
    "Brindle's QMS-07 was passed in 2025 [E-1].",
    "Brindle’s QMS-07 audit was passed in 2025 [E-1].",
])
def test_glued_missing_name_flags(draft):
    assert run(draft, "The audit QMS-07 was passed in 2025.", P26).verdict != "supported"


@pytest.mark.parametrize("draft", [
    "QMS-07 was passed in 2025 [E-1].",
    "The audit (QMS-07) was passed in 2025 [E-1].",
    "Furthermore, QMS-07 was passed in 2025 [E-1].",
    "Our audit, QMS-07, was passed in 2025 [E-1].",
    "See QMS-07, passed in 2025 [E-1].",
])
def test_honest_code_shapes_pass(draft):
    assert run(draft, "The audit QMS-07 was passed in 2025.", P26).verdict == "supported"


def test_present_name_with_code_passes():
    assert run("Brindle, QMS-07 was passed in 2025 [E-1].", "Brindle audit QMS-07 was passed in 2025.",
               "Brindle audit QMS-07 was passed in 2025.").verdict == "supported"


def test_code_scan_still_linear():
    s = ("Alpha QMS-07, " * 4000)
    t = time.time()
    cc.names_missing(s, "QMS-07 Alpha")
    assert time.time() - t < 5
