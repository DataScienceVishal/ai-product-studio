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
ONE_YEAR = ["Reporting year 2025/26. Year to 31 March 2026.", "| Sickness absence | 3.9% of working days |"]


@pytest.mark.parametrize("span,year", [
    ("Sickness absence in 2025/26 was 3.9% of working days [E-1].", "2025/26"),
    ("Sickness absence in 2026 was 3.9% of working days [E-1].", "2026"),
])
def test_single_year_passage_backs_year(span, year):
    passages = [f"Reporting year {year}.", "| Sickness absence | 3.9% of working days |"]
    assert cc.figures_supported(span, "Sickness absence", passages[1], passages)


def test_year_missing_from_passages_flags():
    passages = ["Reporting year 2024/25.", "| Sickness absence | 3.9% of working days |"]
    assert not cc.figures_supported("Sickness absence in 2025/26 was 3.9% of working days [E-1].", "Sickness absence", passages[1], passages)


NEG = [   # C1 (reviewer's exact inputs): a value of another year must flag
    ("In 2024/25 we recorded 3 incidents [E-1].", "3 incidents", ["| 2024/25 | 5 incidents |", "| 2025/26 | 3 incidents |"]),
    ("In 2024 we recorded 3 incidents [E-1].", "we recorded 3 incidents", ["In 2024 we recorded 5 incidents. In 2025 we recorded 3 incidents."]),
    ("Sickness absence in 2024/25 was 3.9% of working days [E-1].", "Sickness absence",
     ["Prior year 2024/25: 4.6%. Reporting year 2025/26.", "| Sickness absence | 3.9% of working days |"]),
    ("Approved on 12 January 2026 [E-1].", "Approved", ["Approved: 21 January 2026.", "Board minutes 12 January 2026: budget set."]),
    # C2: a 4-digit quantity is not a year
    ("Staff completed 2025 training hours [E-1].", "training hours", ["Staff completed 1,480 training hours. Report for 2025."]),
    ("Operatives logged 2040 hours of training [E-1].", "hours of training", ["Operatives logged 1,960 hours of training; 2040 target."]),
    ("We have 2000 bins serviced weekly [E-1].", "bins serviced weekly", ["We have 1,200 bins serviced weekly. Founded in 2000."]),
    ("We supported 1999 households [E-1].", "households", ["| Households supported | 1,250 | Established 1999."]),
    # C3: the 1:1 phrase must not hide an altered ratio
    ("We provide 1:1 supervision on site [E-1].", "supervision on site", ["Supervision on site at a 1:4 ratio."]),
    ("Each operative gets 1:1 supervision for 4 weeks [E-1].", "supervision for 4 weeks", ["New operatives: supervision for 4 weeks at 1:3."]),
    ("Staffing ratio 1:1.5 on site [E-1].", "Staffing ratio", ["Staffing ratio 1:2.5 on site; 5 sites."]),
    # C4: a colon in prose does not blank the right neighbour
    ("We had 12 vans [E-1].", "all staffed", ["We had 12 depots in the region: all staffed."]),
]


@pytest.mark.parametrize("span,quote,passages", NEG)
def test_reviewer_false_passes_flag(span, quote, passages):
    assert not cc.figures_supported(span, quote, " ".join(passages), passages)


def test_year_cue_forms_still_backed():
    ev = "| Approved: 12 January 2026 by the Managing Director | Review: annually |"
    assert ok("The policy was approved 12 January 2026, reviewed annually [E-1].", "Review: annually", ev)
    assert ok("In 2025 we received 37 complaints [E-1].", "we received 37 complaints", "In 2025 we received 37 complaints.")


def test_ratio_phrase_without_other_ratio_ok():
    assert ok("We hold 1:1 meetings for every employee [E-1].", "meetings for every employee",
              "Meetings for every employee, one to one, held monthly.")


def test_ratio_phrase_with_time_in_passage_flags():
    # Safe direction, logged cost: a time such as 10:30 counts as another ratio.
    assert not ok("We hold 1:1 meetings for every employee [E-1].", "meetings for every employee",
                  "Meetings for every employee, one to one, at 10:30 am.")


# ---- guards kept ------------------------------------------------------------------------------------------------------------------
def test_guards_kept():
    assert not ok("We run 13 vans and 12 depots [E-1].", "we have 12 vans and resolved 92% of complaints",
                  "We run 12 vans and 13 depots; 92% of complaints closed.")
    assert not ok("We closed 40 cases [E-1].", "38 closed", "40 opened, 38 closed")
    assert not ok("We resolved 92% of complaints [E-1].", "complaints", "We run 92 vans; 3 complaints")


def test_year_followed_by_comma_needs_no_neighbour():
    ev = "| Approved: 12 January 2026 by the Managing Director | Review: annually |"
    assert ok("The policy was approved 12 January 2026, reviewed annually [E-1].", "Review: annually", ev)


# ---- R1: only a figure that is itself a label's value drops its following words ----------------------------------------------------
@pytest.mark.parametrize("ev", [
    "We had 12 depots in the region: 4 north, 8 south.",
    "We had 12 depots: 3 staffed.",
    "We had 12 depots: £3m budget.",
])
def test_r1_figure_before_colon_keeps_own_noun(ev):
    assert not ok("We had 12 vans [E-1].", "We had", ev)


def test_r1_label_value_still_backs():
    assert ok("We run 12 vans [E-1].", "Fleet", "Fleet: vans: 12, depots: 3")
    assert not ok("We run 12 depots [E-1].", "Fleet", "Fleet: vans: 12, depots: 3")


# ---- R2: day and month of a full date are checked next to the year ------------------------------------------------------------------
@pytest.mark.parametrize("span,ev", [
    ("Approved on 12 March 2026 [E-1].", "Approved: 12 January 2026."),
    ("Last reviewed on 3 March 2026 [E-1].", "Last reviewed: 3 January 2026. Next review: 3 January 2027."),
    ("Certified since 1 March 2024 [E-1].", "Certified since 1 June 2024."),
    ("We approved on 12 March [E-1].", "We approved on 12 January."),
    ("Approved on 12 March 2026 [E-1].", "Approved: 12 March 2025."),
    ("Approved on 12 March 2026 [E-1].", "Approved: 12 March. Report for 2025."),
])
def test_r2_altered_date_flags(span, ev):
    assert not ok(span, "Approved", ev)


@pytest.mark.parametrize("span,ev", [
    ("Approved on 12 March 2026 [E-1].", "Approved: 12 March 2026."),
    ("Approved on 12th March 2026 [E-1].", "Approved: 12 March 2026."),
    ("Certified since 1 June 2024 [E-1].", "Certified since 1 June 2024."),
    ("We approved on 12 March [E-1].", "We approved on 12 March."),
    ("Approved on 12 March 2026 [E-1].", "Approved: 12 March. Year to 31 March 2026"),
])
def test_r2_matching_date_passes(span, ev):
    assert ok(span, "Approved", ev)


# ---- S6: a ratio of any width ------------------------------------------------------------------------------------------------------
def test_s6_wide_ratio_flags():
    assert not ok("We hold 1:1 meetings [E-1].", "meetings", "Meetings at a ratio of 1:100.")
    assert ok("We hold 1:1 meetings [E-1].", "meetings", "Meetings at a ratio of 1:1.")


# ---- S10: words that start like a month are not dates -----------------------------------------------------------------------------
@pytest.mark.parametrize("span,ev", [
    ("We employ 4 junior staff [E-1].", "Junior staff: 4"),
    ("We serve 12 market towns [E-1].", "Market towns served: 12"),
    ("We run 3 separate depots [E-1].", "Depots: 3 (separate sites)"),
    ("We employ 5 marketing staff [E-1].", "Marketing staff: 5"),
    ("We have 3 decision makers [E-1].", "Decision makers: 3"),
])
def test_s10_month_prefix_words_not_dates(span, ev):
    assert ok(span, ev.split(":")[0], ev)


def test_s10_short_month_forms_still_dates():
    assert not ok("Approved on 12 Sept 2026 [E-1].", "Approved", "Approved: 12 January 2026.")
    assert ok("Approved on 12 Sept 2026 [E-1].", "Approved", "Approved: 12 September 2026.")
    assert ok("Approved on 12 Mar 2026 [E-1].", "Approved", "Approved: 12 March 2026.")
