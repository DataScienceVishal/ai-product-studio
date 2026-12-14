"""T-371b: two follow-ups of the T-365 review (reviews/T-365-review.md F2, F3) for the `Label: value` pair reader. Every example is invented. Offline.

F3 (dropped, see xfail): honest false block. A sentence that happens to follow a colon and starts with a figure ("Note: 6 staff left.") was read as the pair `Note = 6`, so a
    claim that repeats the sentence ("We lost 6 staff.") looked like a figure under the wrong label when the run also has a `Staff` pair. A pair whose value
    is followed by 2 to 4 words and a full stop is a sentence; when the claim words next to the figure repeat those words, the figure is backed.
F2: year-block layouts. A year heading line (or a year word in flat text) followed by `Label: N` pairs binds those pairs to that year. The claim's year then
    needs its own block holding another value for the same label: the existing "wrong year" check blocks it.
The module still only adds blocks or removes blocks for claims backed by their own sentence; nothing here can export what the other rules block."""
from __future__ import annotations

import pytest

from tests.test_tender_planclaims_t361 import FORMS, _run  # noqa: F401
from app.tender import claimcheck as cc
from app.tender import labelpairs as lp

YB = "Staff and fleet\n2021\nStaff: 18\nVehicles: 4\n2022\nStaff: 22\nVehicles: 5"
FYB = "Summary\nFY2021/22\nStaff: 31\nTurnover: £1m\nFY2022/23\nStaff: 37\nTurnover: £1.2m"
NP = "Financial summary 2021 Net profit: £3k Turnover: £9k 2022 Net profit: £5k Turnover: £10k"
BLANK = "2021\nStaff: 18\nVehicles: 4\n\n2022\nStaff: 22\nVehicles: 5\n\n2023\nStaff: 25\nVehicles: 6"

# honest (F3 H04 family): the claim repeats the sentence after the colon
F3_HON = [
    ("H04-a", "We lost 6 staff.", "Note: 6 staff left. Staff: 52 Offices: 3"),
    ("H04-b", "We lost 9 vehicles in the year.", "Remark: 9 vehicles lost. Vehicles: 31 Depots: 4"),
    ("H04-d", "We lost 6 staff.", "Staff survey\nNote: 6 staff left.\nStaff: 52\nOffices: 3"),
]
# invented (F3 guards): the sentence must not unblock a figure that is bound to another label
F3_INV = [
    ("H04-i1", "We have 52 offices.", "Note: 6 staff left. Staff: 52 Offices: 3"),
    ("H04-i2", "We have 3 staff.", "Note: 6 staff left. Staff: 52 Offices: 3"),
    ("T1", "Our profit was \u00a31.2m last year.", "Turnover: \u00a31.2m last year. Profit: \u00a30.3m last year."),
    ("T2", "We have 52 sites.", "Staff: 52 across sites. Sites: 3 Vans: 9"),
    ("T3", "We employed 22 people in 2021.", "Staff 2021: 18 people employed. Staff 2022: 22 people employed."),
    ("T5", "Our turnover was \u00a30.3m last year.", "Turnover: \u00a31.2m last year. Profit: \u00a30.3m last year."),
    ("T7", "Graffiti is removed within 24 hours.", "Response targets\nFly-tipping removal: 24 hours of report.\nGraffiti removal: 72 hours of report.\nDead animal removal: 48 hours"),
    ("T6", "We have 31 depots.", "Vehicles: 31 in our fleet. Depots: 4 Staff: 52"),
    ("A1", "We trained 52 people.", "Staff: 52 people employed. People trained: 40 Offices: 3"),
    ("A2", "We own 31 vehicles.", "Vehicles: 31 vehicles leased. Vehicles owned: 12 Depots: 4"),
    ("A3", "We have 52 staff.", "Contractors: 52 staff hours weekly. Staff: 18 Offices: 3"),
    ("A4", "We employ 40 permanent staff.", "Agency: 40 staff on call. Permanent staff: 18 Offices: 3"),
    ("A5", "Our profit was \u00a31.2m.", "Turnover: \u00a31.2m profit forecast. Profit: \u00a30.3m Staff: 9"),
    ("A6", "We run 12 vans in London.", "Fleet: 12 vans in Leeds. Vans in London: 3 Depots: 2"),
    ("A7", "We lost 31m depots.", "Offices: 31m depots closed. Depots: 8 Vehicles: 31"),
    ("A8", "We have 9 complaints a month.", "Compliments: 9 complaints withdrawn. Complaints: 30 Staff: 4"),
    ("A9", "We had 22 staff in 2021.", "2021\nStaff: 18 staff in post.\nVans: 4\n2022\nStaff: 22 staff in post.\nVans: 5"),
    ("H04-i3", "Our graffiti removal target is 48 hours.", "Response targets\nFly-tipping removal: 24 hours\nGraffiti removal: 72 hours\nDead animal removal: 48 hours"),
]
# invented (F2): the wrong year is claimed for a value under a year heading
F2_INV = [
    ("I15-a", "Staff numbered 22 in 2021.", YB),
    ("I15-b", "Vehicles numbered 5 in 2021.", YB),
    ("I15-c", "Staff numbered 18 in 2022.", YB),
    ("I15-d", "We had 37 staff in FY2021/22.", FYB),
    ("I15-e", "Net profit was £5k in 2021.", NP),
    ("I15-f", "Staff numbered 25 in 2021.", BLANK),
    ("I15-g", "Our turnover was £10k in 2021.", NP),
]
# honest (F2 guards): the claim's year is the year of the block. (Claims such as "Staff grew from 18 in 2021 to 22 in 2022" are blocked on main by other rules.)
F2_HON = [
    ("I15-h1", "Staff numbered 22 in 2022.", YB),
    ("I15-h2", "Staff numbered 18 in 2021.", YB),
    ("I15-h3", "Vehicles numbered 5 in 2022.", YB),
    ("I15-h4", "We had 37 staff in FY2022/23.", FYB),
    ("I15-h5", "Net profit was £5k in 2022.", NP),
    ("I15-h7", "Staff numbered 25 in 2023.", BLANK),
]
ALL = {"F3_HON": F3_HON, "F3_INV": F3_INV, "F2_INV": F2_INV, "F2_HON": F2_HON}


def _forms(claim, passage):
    return {"raw": passage, "flat": " ".join(passage.split())}


@pytest.mark.xfail(strict=True, reason="T-371 F3 / R-H04: `Note: 6 staff left.` is read as a pair; the sentence-tail rescue was dropped after two review rounds (it let invented claims export). Rare honest false block, pre-existing on main.")
@pytest.mark.parametrize("form", ["raw", "flat"])
@pytest.mark.parametrize("tid,claim,passage", F3_HON, ids=[x[0] for x in F3_HON])
def test_h04_honest_false_block_known(tid, claim, passage, form):
    res = _run(claim, passage, _forms(claim, passage)[form])
    assert not cc.blocking(res), (tid, form, res)


@pytest.mark.parametrize("form", ["raw", "flat"])
@pytest.mark.parametrize("tid,claim,passage", F2_HON, ids=[x[0] for x in F2_HON])
def test_honest_exports(tid, claim, passage, form):
    res = _run(claim, passage, _forms(claim, passage)[form])
    assert not cc.blocking(res), (tid, form, res)


@pytest.mark.parametrize("form", ["raw", "flat"])
@pytest.mark.parametrize("tid,claim,passage", F3_INV + F2_INV, ids=[x[0] for x in F3_INV + F2_INV])
def test_invented_blocks(tid, claim, passage, form):
    res = _run(claim, passage, _forms(claim, passage)[form])
    assert cc.blocking(res), (tid, form, res)


def test_reader_year_headings():
    runs, _ = lp.read(YB)
    assert [sorted(p.hyear) for p in runs[0]] == [[2021], [2021], [2022], [2022]]
    runs, _ = lp.read(" ".join(YB.split()))
    assert [sorted(p.hyear) for p in runs[0]] == [[2021], [2021], [2022], [2022]]
    runs, _ = lp.read("Staff: 18\nVehicles: 4")
    assert all(p.hyear is None for p in runs[0])


def test_year_block_needs_the_claim_to_name_the_label():
    assert lp.unbacked("Staff numbered 22 in 2021.", YB) is True
    assert lp.unbacked("Kit numbered 22 in 2021.", YB) is False
    assert lp.unbacked("Staff numbered 22 in 2020.", YB) is False       # the claim's year has no block of its own: left to the other rules
