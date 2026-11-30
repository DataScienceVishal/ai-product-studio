"""T-244: the row/sentence figure fallback needs the same neighbour word for each claim figure the quote lacks; partial-count
check does not flag a claim whose predicate a sibling clause backs with a full count; known limit recorded as xfail."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc


# ---- (1) neighbour word on the fallback ------------------------------------------------------------------------------------------
@pytest.mark.parametrize("span,quote,evidence", [   # real backing in the same row or sentence still passes
    ("We run 12 vans from three depots [E-1].", "from three depots", "We run 12 vans from three depots."),
    ("We run 12 vans [E-1].", "depots", "We run 12 vans and 3 depots"),
    ("We run 12 vans [E-1].", "Fleet", "| Fleet | We run 12 vans | 3 depots |"),
    ("We closed 38 cases and received 37 complaints [E-1].", "38 closed", "37 complaints received, 38 closed"),
    ("In 2025/26 we received 37 complaints and resolved 35 [E-1].", "we received 37 complaints",
     "In 2025/26 we received 37 complaints and resolved 35."),
])
def test_neighbour_word_backed_still_supported(span, quote, evidence):
    assert cc.figures_supported(span, quote, evidence, [evidence])


@pytest.mark.parametrize("span,quote,evidence", [   # must flag
    ("We run 13 vans and 12 depots [E-1].", "we have 12 vans and resolved 92% of complaints",
     "We run 12 vans and 13 depots; 92% of complaints closed."),                       # T-243 residual: coincidental %
    ("We closed 40 cases [E-1].", "38 closed", "40 opened, 38 closed"),                 # T-243 N1
    ("We operate 12 depots [E-1].", "vans", "We run 12 vans and 3 depots"),             # 12 is vans, not depots
    ("We run 12 vans and 40 depots [E-1].", "depots", "12 vans, 3 depots, 40 drivers"),
])
def test_coincidental_figure_flagged(span, quote, evidence):
    assert not cc.figures_supported(span, quote, evidence, [evidence])


# ---- (2) partial count about another predicate ------------------------------------------------------------------------------------
EV = "Complaints: 3 received. 1 of 3 bin complaints escalated; all 3 resolved within 5 days."


@pytest.mark.parametrize("claim", [
    "All complaints were resolved within 5 days [E-1].",
    "All complaints were resolved [E-1].",
])
def test_full_count_for_predicate_backs_claim(claim):
    assert cc.partial_count_missing(claim, EV) == []
    assert cc.added_purpose_missing(claim, EV) == []


@pytest.mark.parametrize("claim,evidence", [   # the partial count is the claim's own predicate: must still flag
    ("All complaints were escalated [E-1].", EV),
    ("All complaints were resolved and escalated [E-1].", EV),
    ("All staff completed first aid and induction [E-1].", "Staff training: all 102 completed induction; 30 of 32 completed first aid."),
    ("All complaints were resolved within 5 days [E-1].", "Complaints: 3 received. 1 of 3 bin complaints resolved; 2 are open."),
    ("All cleaning staff completed COSHH awareness [E-1].", "| COSHH awareness | Cleaning | 76/78 | | 2 years |"),
])
def test_own_predicate_partial_still_flagged(claim, evidence):
    assert cc.partial_count_missing(claim, evidence)


# ---- (3) known limitation ---------------------------------------------------------------------------------------------------------
@pytest.mark.xfail(strict=True, reason="T-242 review re-review 3: 'all electric' ties the fleet/electric row on the anchor and the "
                                       "Euro 6 row wins the whole-claim tiebreak; accepted miss, advisory checker")
def test_fleet_all_electric_and_euro6_known_miss():
    ev = "| Fleet emissions | Euro 6 | 14 / 14 | 100% | | Vans | Electric | 4 / 14 | 29% |"
    assert cc.partial_count_missing("Our fleet is all electric and Euro 6 [E-1].", ev)


# ---- bare table-cell figures (found in the L3 E2 replay: "Week -6 activities ..." against "| -6 | Contract kick-off ... |") ---------
WEEKS = "| Week | Activity | |---|---| | -6 | Contract kick-off; confirm specification | | -5 | Site surveys; draft method statements |"


def test_week_label_cell_backs_claim():
    span = "Week -6 activities are contract kick-off and confirmation of specification [E-1]."
    assert cc.figures_supported(span, "Contract kick-off; confirm specification", WEEKS, [WEEKS])


def test_week_label_of_another_row_flagged_when_cell_absent():
    span = "Week -7 activities are contract kick-off [E-1]."
    assert not cc.figures_supported(span, "Contract kick-off", WEEKS, [WEEKS])


def test_percent_in_prose_still_needs_neighbour_word():
    ev = "We run 12 vans and 13 depots; 92% of complaints closed."
    assert not cc._bare_cell(next(cc._NUM.finditer("92%")), ev)
    assert not cc.figures_supported("We resolved 92% of staff surveys [E-1].", "We run 12 vans", ev, [ev])


def test_percent_table_cell_backs_row_figure():
    ev = "| Course | Staff | Complete | | Safeguarding | 30 / 32 | 94% |"
    assert cc.figures_supported("Safeguarding is 94% complete [E-1].", "Safeguarding", ev, [ev])


def test_bare_cell_not_for_pounds():
    assert not cc._bare_cell(next(cc._NUM.finditer("£5")), "| Cover | £5 |")


def test_function_words_skipped_for_neighbour():
    p = "Suppliers are paid within 30 days. 95% of suppliers are local."
    assert cc.figures_supported("Suppliers are paid within 30 days and 95% are local suppliers [E-1].", "paid within 30 days", p, [p])


# ---- review B1: true claims whose quote names the row but not the figure must pass --------------------------------------------------
ROW = "| Manual handling | Cleaning, grounds | 78 / 78 | 100% | 3 years |"


@pytest.mark.parametrize("span,quote,ev", [
    ("Manual handling is 100% complete for cleaning and grounds staff (78 of 78) [E-1].", "Manual handling | Cleaning, grounds", ROW),
    ("Manual handling: 78/78 trained, refreshed every 3 years [E-1].", "Manual handling", ROW),
    ("The contract is worth £412,000 pa [E-1].", "Contract", "Contract: £412,000 a year; 3 years from 1 April 2022."),
    ("The contract is worth £412,000 per annum [E-1].", "Contract", "Contract: £412,000 annually; 3 years."),
    ("Herbicide use fell 64% [E-1].", "Herbicide use down", "Herbicide use down 64% by volume between 2022 and 2025."),
    ("Herbicide use was reduced by 64% [E-1].", "Herbicide use", "Herbicide use down 64% by volume."),
    ("We have 12 electric vans [E-1].", "Fleet", "Fleet: 12 vans, all electric"),
    ("We run 12 vans [E-1].", "Fleet", "Fleet: we run 12 electric vans in total"),
])
def test_b1_paraphrase_still_supported(span, quote, ev):
    assert cc.figures_supported(span, quote, ev, [ev])


@pytest.mark.parametrize("span,quote,ev", [
    ("Manual handling: 76 of 78 trained [E-1].", "Manual handling", ROW),               # a count the row does not hold
    ("The contract is worth £412,000 for 2 years [E-1].", "Contract", "Contract: £412,000 a year; 3 years from 1 April 2022."),
    ("Herbicide use fell 46% [E-1].", "Herbicide use", "Herbicide use down 64% by volume."),
    ("We run 13 vans and 12 depots [E-1].", "Fleet", "Fleet: 12 vans and 13 depots."),     # swapped figures
    ("We closed 40 cases [E-1].", "cases", "40 opened, 38 closed cases"),
])
def test_b1_real_errors_still_flagged(span, quote, ev):
    assert not cc.figures_supported(span, quote, ev, [ev])
