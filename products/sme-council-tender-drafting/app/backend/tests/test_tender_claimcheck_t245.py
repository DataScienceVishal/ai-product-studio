"""T-245: three T-244 review nits on the figure fallback: "1-to-1" is a phrase; a "label: number" cell backs only its own label;
a year anywhere in the cited passage backs the claimed year. Guards from T-243/T-244 stay."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc


def ok(span, quote, ev, passages=None):
    return cc.figures_supported(span, quote, ev, passages or [ev])


# ---- (1) 1-to-1 is a phrase -------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("span", [
    "We conduct 1-to-1 meetings for every transferring employee [E-1].",
    "Every transferring employee gets a group briefing and a 1-to-1 meeting [E-1].",
    "We hold one-to-one meetings for every transferring employee [E-1].",
    "We hold 1:1 meetings for every transferring employee [E-1].",
])
@pytest.mark.parametrize("ev", [
    "Individual meetings for every transferring employee, led by the Operations Director.",
    "Meetings for every transferring employee: 1 to 1 with the Operations Director; group briefing for all.",
])
def test_one_to_one_not_figures(span, ev):
    assert ok(span, "meetings for every transferring employee", ev)


def test_one_to_one_not_figures_in_tokens():
    assert cc.fact_tokens("a 1-to-1 meeting and 1:1 time and one-to-one") == (set(), set())


def test_one_to_one_does_not_hide_other_figures():
    assert not ok("We hold 1-to-1 meetings for 40 employees [E-1].", "meetings for every employee",
                  "Meetings for every employee, 1-to-1; 12 employees transfer.")
    assert cc.fact_tokens("ratio 1:10 and 11 to 1")[0]   # not the phrase


# ---- (2) label: number -------------------------------------------------------------------------------------------------------------
def test_label_backs_its_own_figure():
    ev = "Fleet: vans: 12, depots: 3"
    assert ok("We run 12 vans [E-1].", "Fleet", ev)
    assert ok("We run 3 depots [E-1].", "Fleet", ev)
    assert ok("We have vans: 12 [E-1].", "Fleet", ev)


@pytest.mark.parametrize("span", ["We run 3 vans [E-1].", "We operate 12 depots [E-1].", "We run 3 vans and 12 depots [E-1]."])
def test_other_label_does_not_back(span):
    assert not ok(span, "Fleet", "Fleet: vans: 12, depots: 3")


def test_label_with_second_figure_row():
    assert not ok("We run 3 vans [E-1].", "Fleet", "Fleet: 12 vans; depots: 3")
    assert ok("We received 37 complaints [E-1].", "Complaints", "Complaints: 37 received, 94% resolved")


def test_isolated_cell_still_backs():
    assert ok("We hold 6 reviews a year [E-1].", "reviews", "reviews | 6 | per year")


# ---- (3) years --------------------------------------------------------------------------------------------------------------------
PASS = ["Annual report. Year to 31 March 2026.", "| Metric | Value |\n\n| Sickness absence | 3.9% of working days |"]


@pytest.mark.parametrize("span", [
    "Sickness absence in 2025/26 was 3.9% of working days [E-1].",
    "Sickness absence for the year to 31 March 2026 was 3.9% of working days [E-1].",
    "In 2026 sickness absence was 3.9% of working days [E-1].",
])
def test_year_anywhere_in_passage_backs(span):
    passages = ["Reporting year 2025/26; also 2026. Year to 31 March 2026.", "| Sickness absence | 3.9% of working days |"]
    assert cc.figures_supported(span, "Sickness absence", passages[1], passages)


def test_year_missing_from_passages_flags():
    passages = ["Reporting year 2024/25.", "| Sickness absence | 3.9% of working days |"]
    assert not cc.figures_supported("Sickness absence in 2025/26 was 3.9% of working days [E-1].", "Sickness absence", passages[1], passages)
    assert not cc.figures_supported("Sickness absence in 2026 was 3.9% of working days [E-1].", "Sickness absence", passages[1], passages)


def test_year_does_not_excuse_other_figures():
    passages = ["Reporting year 2025/26.", "| Sickness absence | 3.9% of working days |"]
    assert not cc.figures_supported("Sickness absence in 2025/26 was 4.9% [E-1].", "Sickness absence", passages[1], passages)
    assert not cc.figures_supported("Sickness absence for the year to 30 March 2026 was 3.9% of working days [E-1].",
                                    "Sickness absence", passages[1], ["Year to 31 March 2026.", passages[1]])


# ---- guards kept ------------------------------------------------------------------------------------------------------------------
def test_guards_kept():
    assert not ok("We run 13 vans and 12 depots [E-1].", "we have 12 vans and resolved 92% of complaints",
                  "We run 12 vans and 13 depots; 92% of complaints closed.")
    assert not ok("We closed 40 cases [E-1].", "38 closed", "40 opened, 38 closed")
    assert not ok("We resolved 92% of complaints [E-1].", "complaints", "We run 92 vans; 3 complaints")


def test_year_followed_by_comma_needs_no_neighbour():
    ev = "| Approved: 12 January 2026 by the Managing Director | Review: annually |"
    assert ok("The policy was approved 12 January 2026, reviewed annually [E-1].", "Review: annually", ev)
