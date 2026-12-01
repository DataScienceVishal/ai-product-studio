"""T-257 review round 1: C1 (code blanking must not hide a name at the start of a sentence), C2 (one-word value cells are no
label), C3 (linear code scan). Offline, invented examples only."""
from __future__ import annotations

import time

import pytest

from app.tender import claimcheck as cc
from tests.test_tender_claimcheck_t257 import run

PASSAGE = "The audit QMS-07 was passed in 2025. Certificate CERT-QMS-0001 is held."


@pytest.mark.parametrize("draft", [
    "QMS-07 Halverton audit was passed [E-1].",
    "Halverton QMS-07 audit was passed [E-1].",
    "CERT-QMS-0001 Halverton holds the certificate [E-1].",
    "Halverton CERT-QMS-0001 holds the certificate [E-1].",
    "We hold Halverton CERT-QMS-0001 cover [E-1].",
    "Acme Halverton QMS-07 audit was passed [E-1].",
])
def test_c1_name_next_to_present_code_still_flags_at_sentence_start(draft):
    assert cc.names_missing(draft, PASSAGE) != [], draft
    assert run(draft, "The audit QMS-07 was passed in 2025.", PASSAGE).verdict != "supported"


@pytest.mark.parametrize("draft", [
    "QMS-07 audit was passed [E-1].",
    "The QMS-07 audit was passed [E-1].",
    "Our CERT-QMS-0001 certificate is held [E-1].",
    "Certificate CERT-QMS-0001 is held [E-1].",
    "CERT/QMS/0001 is held [E-1].",
])
def test_c1_code_alone_or_with_common_words_still_passes(draft):
    assert cc.names_missing(draft, PASSAGE) == [], draft


def test_c1_neighbour_name_present_in_evidence_passes():
    assert cc.names_missing("Halverton QMS-07 audit was passed", PASSAGE + " Halverton Ltd.") == []


TABLE = "Scheme | Status | Current\nDisability Confident | Not held | Yes\nLiving Wage | Held | Yes"


def test_c2_two_value_cells_are_no_row_quote_reviewer_example():
    assert cc.quote_cell_row("Held | Yes", [TABLE]) is None
    assert cc.quote_cell_row("Held Yes", [TABLE]) is None
    r = run("We are a Disability Confident employer [E-1].", "Held | Yes", TABLE)
    assert r.verdict != "supported"


def test_c2_one_value_cell_still_no_row_quote():
    assert cc.quote_cell_row("Held", [TABLE]) is None


def test_c2_label_plus_value_cells_still_a_row_quote():
    assert cc.quote_cell_row("Living Wage | Held", [TABLE]) is not None
    assert cc.quote_cell_row("Living Wage | Held | Yes", [TABLE]) is not None
    assert cc.quote_cell_row("Scheme | Status", [TABLE]) is not None


def test_c2_run_with_a_two_word_cell_is_a_label():
    t = "Measure | Result\nCyber Essentials Plus | Held until March 2027 | Yes"
    assert cc.quote_cell_row("Held until March 2027 | Yes", [t]) is not None


def test_c2_two_rows_matching_is_ambiguous():
    t = "Cyber Essentials | Held | Yes\nBusiness | Held | Yes\nA | B | C"
    assert cc.quote_cell_row("Cyber Essentials | Held", [t]) is not None
    t2 = "Cyber Essentials | Held\nOther\nCyber Essentials | Held"
    assert cc.quote_cell_row("Cyber Essentials | Held", [t2]) is not None   # the same row twice is one row
    t3 = "Cyber Essentials | Held | Yes\nCyber Essentials | Held | No"
    assert cc.quote_cell_row("Cyber Essentials | Held", [t3]) is None


@pytest.mark.parametrize("seg", ["a/", "Ab/", "A1/", "ab-"])
def test_c3_code_scan_is_linear(seg):
    s = seg * 32000 + "x"
    best = 99.0
    for _ in range(3):
        cc._evidence_codes.cache_clear()
        t = time.perf_counter()
        cc._blank_present_codes(s, s)
        cc.names_missing("Certificate CERT-QMS-0001 held", s)
        best = min(best, time.perf_counter() - t)
    assert best < 1.0, best


def test_c3_codes_still_found_after_linear_pattern():
    assert cc._REF_CODE.search("see CERT-QMS-0001.")
    assert cc._REF_CODE.search("(QMS/07)")
