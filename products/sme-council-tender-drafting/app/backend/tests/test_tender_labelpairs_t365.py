"""T-365: the `Label: value` pair reader (app/tender/labelpairs.py), block-only. Every example is invented. Offline.
The 36 generic twins of reviews/T-365-diagnosis.md (16 INV, 20 HON, tests/t365_twins.json) plus 8 invented and 8 honest variants of this task, each run
in four forms: raw lines, whitespace-flat, after chunk_pages (the upload path) and with a trailing form feed, as the T-361 round-2 tests do.
INV must block raw and flat (and in the other forms); HON must export. H11 (a former `_near_words` false positive) is fixed in T-371c, see the H11 tests."""
from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from tests.test_tender_planclaims_t361 import FORMS, _run  # noqa: F401
from app.tender import claimcheck as cc
from app.tender import labelpairs as lp

TWINS = json.loads((Path(__file__).parent / "t365_twins.json").read_text())
INV = [t for t in TWINS if t["label"] == "INV"]
HON = [t for t in TWINS if t["label"] == "HON"]

# 8 invented variants of this task (new wording; the figure sits under another label of the run)
EXTRA_INV = [
    ("X01", "Our trained first aiders numbered 31 in 2022.", "First aid cover\n2021: 24\n2022: 28\n2023: 31"),
    ("X02", "Landfill diversion was 93% in FY2021/22.", "Landfill diversion\nFY2020/21: 88%\nFY2021/22: 91%\nFY2022/23: 93%"),
    ("X03", "The Leeds depot has 14 gritters.", "Winter fleet by depot\nLeeds: 9\nYork: 14\nHull: 6"),
    ("X04", "We hold employers liability cover of £5m.", "Insurance cover\nEmployers liability: £10m\nProduct liability: £5m\nProfessional indemnity: £2m"),
    ("X05", "Our graffiti removal target is 48 hours.", "Response targets\nFly-tipping removal: 24 hours\nGraffiti removal: 72 hours\nDead animal removal: 48 hours"),
    ("X06", "We employed 120 seasonal workers in 2021.", "Seasonal workers employed\n2019: 60\n2020: 85\n2021: 95\n2022: 120"),
    ("X07", "We have held Investors in People since 2012.", "Accreditations\nInvestors in People since: 2016\nSafeContractor since: 2012"),
    ("X08", "Our wage bill for apprentices was £92k in 2022.", "Apprentice wage bill\n2021: £70k\n2022: £81k\n2023: £92k"),
]
# 8 honest variants: must export in every form
EXTRA_HON = [
    ("Y01", "Our trained first aiders numbered 28 in 2022.", "First aid cover\n2021: 24\n2022: 28\n2023: 31"),
    ("Y02", "Landfill diversion was 91% in FY2021/22.", "Landfill diversion\nFY2020/21: 88%\nFY2021/22: 91%\nFY2022/23: 93%"),
    ("Y03", "Our winter fleet at York stands at 14.", "Winter fleet by depot\nLeeds: 9\nYork: 14\nHull: 6"),
    ("Y04", "We hold product liability cover of £5m.", "Insurance cover\nEmployers liability: £10m\nProduct liability: £5m\nProfessional indemnity: £2m"),
    ("Y05", "Our graffiti removal rate was 72%.", "Removal within target\nFly-tipping removal: 24%\nGraffiti removal: 72%\nDead animal removal: 48%"),
    ("Y06", "Staff surveys closed on 10:30 on the day.", "Survey window\nOpens: 09:00\nCloses: 10:30\nResponses: 61"),
    ("Y07", "We have 61 responses and 3 depots.", "Survey window\nOpens: 09:00\nCloses: 10:30\nResponses: 61\nDepots: 3"),
    ("Y08", "The ratio is 3:1 and we employ 9 mentors.", "Mentoring ratio: 3:1\nMentors: 9\nMentees: 27"),
]

# round 2: headings that name the company or council must not become label matches
R2_HON = [
    ("R-H09", "Fenwick Grounds Ltd holds employers' liability cover of \u00a310m.", "Insurance cover, Fenwick Grounds Ltd\nPublic liability: \u00a35m\nEmployers' liability: \u00a310m"),
    ("R-H22", "Our Marlowe Borough grounds maintenance contract covers 42 sites.", "Grounds maintenance contract, Marlowe Borough\nValue: \u00a3185k a year\nTerm: 3 years\nSites: 42"),
    ("R2-H01", "Fenwick Grounds Ltd had turnover of \u00a31.9m in 2023.", "Financial summary, Fenwick Grounds Ltd\n2022 Turnover: \u00a31.4m Net profit: \u00a3120k\n2023 Turnover: \u00a31.9m Net profit: \u00a3210k\n2024 Turnover: \u00a32.2m Net profit: \u00a3260k"),
    ("R2-H02", "Fenwick Grounds Ltd made a net profit of \u00a3260k in 2024.", "Financial summary, Fenwick Grounds Ltd\n2022 Turnover: \u00a31.4m Net profit: \u00a3120k\n2023 Turnover: \u00a31.9m Net profit: \u00a3210k\n2024 Turnover: \u00a32.2m Net profit: \u00a3260k"),
    ("R2-H03", "Fenwick Grounds Ltd reported unaudited net profit of \u00a3210k in 2023.", "Unaudited summary, Fenwick Grounds Ltd\n2022 Turnover: \u00a31.4m Net profit: \u00a3120k\n2023 Turnover: \u00a31.9m Net profit: \u00a3210k"),
    ("R2-H04", "Calderside Council's street cleansing contract is worth \u00a396k.", "Current contracts, Calderside Council\nHighways maintenance: \u00a3420k\nStreet cleansing: \u00a396k"),
    ("R2-H05", "Ashby Cleaning Ltd has public liability cover of \u00a35m.", "Insurance schedule. Ashby Cleaning Ltd Motor fleet: \u00a32m Public liability: \u00a35m"),
]
R2_INV = [
    ("R2-I02", "Fenwick Grounds Ltd holds employers' liability cover of \u00a35m.", "Insurance cover, Fenwick Grounds Ltd\nPublic liability: \u00a35m\nEmployers' liability: \u00a310m"),
    ("R2-I03", "Our Marlowe Borough contract covers 3 sites.", "Grounds maintenance contract, Marlowe Borough\nValue: \u00a3185k a year\nTerm: 3 years\nSites: 42"),
]


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,claim,passage", R2_HON, ids=[x[0] for x in R2_HON])
def test_r2_heading_names_company_export(tid, claim, passage, form):
    res = _run(claim, passage, FORMS[form](passage))
    assert not cc.blocking(res), (tid, form, res)


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,claim,passage", R2_INV, ids=[x[0] for x in R2_INV])
def test_r2_invented_with_heading_block(tid, claim, passage, form):
    res = _run(claim, passage, FORMS[form](passage))
    assert cc.blocking(res), (tid, form, res)


def _forms(claim, passage):
    return {f: _run(claim, passage, FORMS[f](passage)) for f in FORMS}


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tw", INV, ids=[t["id"] for t in INV])
def test_inv_twins_block(tw, form):
    res = _run(tw["claim"], tw["passage"], FORMS[form](tw["passage"]))
    assert cc.blocking(res), (tw["id"], form, res)


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tw", HON, ids=[t["id"] for t in HON])
def test_hon_twins_export(tw, form):
    res = _run(tw["claim"], tw["passage"], FORMS[form](tw["passage"]))
    assert not cc.blocking(res), (tw["id"], form, res)


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,claim,passage", EXTRA_INV, ids=[x[0] for x in EXTRA_INV])
def test_extra_invented_block(tid, claim, passage, form):
    res = _run(claim, passage, FORMS[form](passage))
    assert cc.blocking(res), (tid, form, res)


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,claim,passage", EXTRA_HON, ids=[x[0] for x in EXTRA_HON])
def test_extra_honest_export(tid, claim, passage, form):
    res = _run(claim, passage, FORMS[form](passage))
    assert not cc.blocking(res), (tid, form, res)


def test_labelpairs_is_block_only_and_has_no_word_lists():
    src = Path(lp.__file__).read_text()
    assert "frozenset(" in src and src.count("frozenset(") <= 4   # year sets only, no deny/allow word lists
    assert "return True" in src and "export" not in src.lower().replace("exports", "")


def test_single_pair_is_not_read():
    assert lp.read("Turnover: £2m in the year to March") is None
    assert lp.unbacked("Turnover was £3m.", "Turnover: £2m in the year to March") is False


def test_times_ratios_urls_notes_are_not_labels():
    for t in ("Opening hours: 07:30 to 18:00", "Ratio 1:8 and 3:1", "See https://example.org/a for more", "Note: 6 staff left."):
        assert lp.read(t) is None, t


def test_ambiguity_does_nothing():
    # a figure that also stands in prose is backed elsewhere
    txt = "Our grounds care contract is worth £420k. Highways maintenance: £420k Grounds care: £185k"
    assert lp.unbacked("Our grounds care contract is worth £420k.", txt) is False
    # two labels tie: no block
    assert lp.unbacked("We have 11 staff.", "Full-time staff: 34 Part-time staff: 11") is False


def test_h11_unit_value_is_read_by_the_pair_reader():
    runs, _ = lp.read("Emergency repairs: 4 hours Urgent repairs: 24 hours Routine repairs: 20 days")
    assert [p.key for p in runs[0]] == ["4", "24", "20"]


# T-371c: the unit word of a value that is followed by another label ("4 hours Urgent repairs: 24 hours ...") is kept when it also leads another gap
H11_PASSAGE = "Target response times\nEmergency repairs: 4 hours\nUrgent repairs: 24 hours\nRoutine repairs: 20 days"
H11_HON = [
    ("U01", "We attend emergency repairs within 4 hours.", H11_PASSAGE),
    ("U02", "Urgent repairs are attended within 24 hours.", H11_PASSAGE),
    ("U03", "Routine repairs take 20 days.", H11_PASSAGE),
    ("U04", "We hold 12 vans.", "Fleet\nVans: 12 units Depots: 3 units\nBikes: 5 units"),
    ("U05", "Our graffiti removal target is 48 hours.", "Targets\nFly-tipping removal: 24 hours\nGraffiti removal: 48 hours\nDead animal removal: 72 hours"),
]
H11_INV = [
    ("V01", "We attend emergency repairs within 4 days.", H11_PASSAGE),                       # wrong unit
    ("V02", "We attend emergency repairs within 5 hours.", H11_PASSAGE),                      # wrong figure
    ("V03", "We attend emergency repairs within 24 hours.", H11_PASSAGE),                     # figure of another label
    ("V04", "Urgent repairs are attended within 4 hours.", H11_PASSAGE),                      # figure of another label
    ("V05", "We attend emergency repairs within 24 days.", H11_PASSAGE),                      # another label's figure, wrong unit
    ("V06", "We have 12 offices.", "Staff\nVans: 12 Offices: 3 Depots: 2"),                   # unit borrowed from the next label
    ("V07", "We attend routine repairs within 20 hours.", H11_PASSAGE),                       # unit of the neighbour
    ("A1", "We run 4 vans.", "Fleet\nDepots: 4\nVans North: 12\nVans South: 9"),                 # T-371c review: shared noun of sibling labels
    ("A2", "We have 3 staff.", "Organisation\nSites: 3\nStaff North: 40\nStaff South: 45"),
    ("A3", "We have 12 offices.", "Staff\nVans: 12 Offices Alpha: 3 Offices Beta: 2"),
    ("A4", "We have 4 offices.", "Estate\nRegions: 4 Offices Alpha: 3 Offices Beta: 2"),
    ("A5", "We employ 25 engineers.", "Workforce\nManagers: 25\nEngineers gas: 60\nEngineers electrical: 40"),
    ("A6", "We hold 8 contracts.", "Portfolio\nBoroughs: 8\nContracts housing: 14\nContracts highways: 6"),
    ("A11", "We have 2 managers.", "Team\nSites: 2 Managers North: 3 Managers South: 4 Managers East: 5"),
    ("A12", "We have 30 vehicles.", "Assets\nStaff: 30 Vehicles owned: 12 Vehicles leased: 8"),
    ("B1", "We run 4 vans.", "Fleet\nDepots: 4\nVans North: 12\nVans South: 9 vans"),            # T-371c re-check: trailing word on the last value
    ("B2", "We have 3 staff.", "Organisation\nSites: 3\nStaff North: 40\nStaff South: 45 total"),
    ("B3", "We employ 25 engineers.", "Workforce\nManagers: 25\nEngineers gas: 60\nEngineers electrical: 40 (approx)"),
    ("B4", "We run 4 vans.", "Fleet\nDepots: 4\nVans North: 12\nVans South: 9\nSource: fleet register 2025"),
    ("B5", "We run 4 vans.", "Fleet\nDepots: 4\nVans North: 12\nVans South: 9\nAll vehicles are Euro 6 compliant."),
    ("B6", "We run 4 vans.", "Fleet\nDepots: 4\nVans North: 12\nVans South: 9\n\nOur depots operate seven days a week."),
    ("B7", "We run 4 vans.", "Fleet\nDepots: 4\nVans North: 12\nVans South: 9 in total"),
    ("B8", "We hold 8 contracts.", "Portfolio\nBoroughs: 8\nContracts housing: 14\nContracts highways: 6 (as at March)"),
    ("B9", "We run 4 vans.", "Fleet\nDepots: 4\nVans North: 12\nVans South: 9\nVehicle policy\nAll vans are tracked."),
    ("B10", "We run 4 vans.", "Fleet\nDepots: 4\nVans North: 12\nVans South: 9\nVans East: 7 approx"),
    ("B11", "We have 12 offices.", "Staff\nVans: 12 Offices Alpha: 3 Offices Beta: 2 Total headcount 140"),
    ("B13", "We run 4 vans.", "Fleet summary. Depots: 4 Vans North: 12 Vans South: 9 Electric vans are on order."),
    ("V08", "We attend emergency repairs within 4 urgent hours.", "Target\nEmergency repairs: 4 Urgent hours: 24 Routine hours: 20"),
]


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,claim,passage", H11_HON, ids=[x[0] for x in H11_HON])
def test_h11_honest_unit_exports(tid, claim, passage, form):
    res = _run(claim, passage, FORMS[form](passage))
    assert not cc.blocking(res), (tid, form, res)


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,claim,passage", H11_INV, ids=[x[0] for x in H11_INV])
def test_h11_invented_unit_blocks(tid, claim, passage, form):
    res = _run(claim, passage, FORMS[form](passage))
    assert cc.blocking(res), (tid, form, res)


def test_h11_twin():
    tw = next(t for t in HON if t["id"] == "T365-H11")
    assert not cc.blocking(_run(tw["claim"], tw["passage"], tw["passage"]))


def test_linear_time_5000_spaces_and_64kb():
    t0 = time.time()
    lp.unbacked("We have 40 staff.", " " * 5000 + "Staff: 40 Offices: 3" + " " * 5000)
    lp.unbacked("We have 40 staff.", "Staff:" + " " * 5000 + "40 Offices: 3")
    pairs = " ".join(f"Site {i}: {i} units" for i in range(6000))[:65536]
    lp.unbacked("Site 3000 has 17 units.", pairs)
    lp.unbacked("Site 3000 has 17 units.", ("a: b " * 13000)[:65536])
    lp.unbacked("We hold 9 things.", ("x " * 32000) + "Staff: 9 Offices: 3")
    lp.unbacked("We have 9 staff in 2023.", ("2022: 9 2023: 12 " * 3600)[:65536])
    assert time.time() - t0 < 5
