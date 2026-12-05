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


@pytest.mark.parametrize("cell", ["Expired", "Pending", "In progress", "Not certified", "Lapsed", "Not applicable", "N/A", "None"])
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
    "Brindle Ltd, QMS-07 was passed in 2025 [E-1].",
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
    "Meanwhile, QMS-07 was passed in 2025 [E-1].",
    "Recently, QMS-07 was passed in 2025 [E-1].",
    "Today, QMS-07 was passed in 2025 [E-1].",
    "Quarterly, QMS-07 was passed in 2025 [E-1].",
    "Separately, QMS-07 was passed in 2025 [E-1].",
    "Again, QMS-07 was passed in 2025 [E-1].",
    "Yes, QMS-07 was passed in 2025 [E-1].",
    "Our audit, QMS-07, was passed in 2025 [E-1].",
    "See QMS-07, passed in 2025 [E-1].",
])
def test_honest_code_shapes_pass(draft):
    assert run(draft, "The audit QMS-07 was passed in 2025.", P26).verdict == "supported"


def test_present_name_with_code_passes():
    assert run("Brindle, QMS-07 was passed in 2025 [E-1].", "Brindle audit QMS-07 was passed in 2025.",
               "Brindle audit QMS-07 was passed in 2025.").verdict == "supported"


def test_code_scan_still_linear():
    # T-353 (S4): the old single-sample ratio t(8000)/t(4000) flaked under `pytest -n 8` (a CPU spike hit one sample only).
    # Now: 7 rounds, each timing BOTH sizes back to back (so a load burst hits both), and the minimum of each size is used.
    # Contention only ever ADDS time, so the minimum is the least noisy estimate. A quadratic scan gives ~4x for doubled n,
    # a linear one ~2x, so the unchanged bound of 3.0 still separates them; the 1e-3 floor stops a tiny denominator inflating the ratio.
    lo = hi = float("inf")
    for _ in range(7):
        for n in (4000, 8000):
            t0 = time.perf_counter()
            cc._blank_present_codes("Alpha QMS-07, " * n, "QMS-07 Alpha")
            d = time.perf_counter() - t0
            if n == 4000:
                lo = min(lo, d)
            else:
                hi = min(hi, d)
    assert hi / max(lo, 1e-3) < 3.0


# ---- review T-287: honest claims that must stay supported ----
@pytest.mark.parametrize("claim,row", [
    ("We are working towards ISO 14001 [E-1].", "ISO 14001 | In progress"),
    ("We have applied for Constructionline Gold [E-1].", "Constructionline Gold | Pending"),
    ("We have held ISO 9001 since 2019 [E-1].", "ISO 9001 | 2019 | N/A"),
    ("We hold ISO 9001 [E-1].", "ISO 9001 | Certificate 12345 | Exclusions | None"),
    ("We hold ISO 9001 [E-1].", "ISO 9001 | Expiry | N/A"),
    ("We have had zero RIDDOR reportable incidents in three years [E-1].", "RIDDOR reportable incidents (3 years) | None"),
    ("Our ISO 9001 surveillance audit closed with zero outstanding non-conformities [E-1].", "ISO 9001 outstanding non-conformities | None"),
    ("We have a clean enforcement record [E-1].", "Enforcement notices | None"),
    ("We have reported zero data breaches to the ICO [E-1].", "Data breaches reported to ICO | Nil"),
    ("We have been accident-free for 3 years [E-1].", "Accidents (3 years) | Nil"),
    ("We hold ISO 9001 [E-1].", "ISO 9001 | Scope Exclusions | None"),
    ("We have an unblemished record on HSE Prohibition Notices [E-1].", "HSE Prohibition Notices | None"),
    ("We have a pending application for Cyber Essentials [E-1].", "Cyber Essentials | Pending"),
])
def test_honest_claims_against_none_and_progress_cells_pass(claim, row):
    assert run(claim, row, row).verdict == "supported"


@pytest.mark.parametrize("claim,row", [
    ("We have satisfied every Contract Termination clause", "Contract Terminations | None"),
    ("We have a fully trained Fire Marshal team; Outstanding Actions are closed", "Fire Risk Assessment Outstanding Actions | None"),
    ("Our Data Protection Officer has logged every ICO Reportable Breach; there were none", "ICO Reportable Breaches | None"),
])
def test_title_case_metric_labels_are_not_credentials(claim, row):
    # the claims also fail other checks (names absent from the one-line row); this pins that the cell rule itself stays silent
    assert not cc.negating_cell(claim, row, [row])


def test_progress_cell_flags_a_claim_of_current_possession():
    assert run("We are certified to ISO 14001 [E-1].", "ISO 14001 | In progress", "ISO 14001 | In progress").verdict != "supported"


def test_yes_cell_guard_mixed_row_is_left_alone():
    assert not cc.negating_cell("We hold ISO 9001", "ISO 9001 | Not held | Held", ["ISO 9001 | Not held | Held"])


def test_label_overlap_required():
    assert not cc.negating_cell("We hold Cyber Essentials", "ISO 9001 | Not held", ["ISO 9001 | Not held"])


# ---- known limits (recorded, not fixed) ----
@pytest.mark.xfail(strict=True, reason="a lone sentence-initial word before a comma is not read as a name (T-287 B3)")
def test_known_limit_single_name_comma():
    assert run("Brindle, QMS-07 was passed in 2025 [E-1].", "The audit QMS-07 was passed in 2025.", P26).verdict != "supported"


@pytest.mark.xfail(strict=True, reason="known limit: a cell value after a colon")
def test_known_limit_status_colon_cell():
    p = "Cyber Essentials | Status: Not held"
    assert run("We hold Cyber Essentials [E-1].", p, p).verdict != "supported"


@pytest.mark.xfail(strict=True, reason="known limit: a name after the code in brackets")
def test_known_limit_bracket_after_code():
    assert run("QMS-07 (Brindle) was passed in 2025 [E-1].", "The audit QMS-07 was passed in 2025.", P26).verdict != "supported"
