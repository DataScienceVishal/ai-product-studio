"""T-362 review (adversarial): duration figures and the wrong-FY-column check. Every example is invented.
Invented (R-I*) must block in every form. Honest (R-H*) must export: the duration is a service standard stated in the passage prose and
only coincides with a cell in another FY column. R-H1 and R-H2 block on the T-362 branch (they export on main); fixed in round 2 (prose-stated standard skipped, unit-family row binding)."""
from __future__ import annotations

import pytest

from tests.test_tender_planclaims_t361 import FORMS, _run  # noqa: F401
from app.tender import claimcheck as cc

TV = ("| KPI | 2018/19 | 2019/20 | 2020/21 |\n|---|---|---|---|\n| Repairs on time (%) | 88 | 84 | 79 |\n| Voids (days) | 32 | 29 | 33 |")
TW = ("| Measure | 2021/22 | 2022/23 |\n|---|---|---|\n| Average wait (weeks) | 6 | 9 |\n| Cases closed | 410 | 455 |")
TH = ("| Measure | 2020/21 | 2021/22 |\n|---|---|---|\n| Response time (hours) | 4 | 3 |\n| Call-outs | 120 | 131 |")
TM = ("| Measure | 2020/21 | 2021/22 | 2022/23 |\n|---|---|---|---|\n| Pilot length (months) | 6 | 12 | 18 |\n| Sites | 3 | 5 | 8 |")
TY = ("| Measure | 2019/20 | 2020/21 | 2021/22 |\n|---|---|---|---|\n| Average tenancy (years) | 3 | 4 | 5 |\n| Tenancies | 210 | 225 | 240 |")
TWD = ("| Measure | 2020/21 | 2021/22 |\n|---|---|---|\n| Complaint response (working days) | 12 | 10 |\n| Complaints | 64 | 58 |")
TVP = ("We aim to re-let empty homes within 28 days and to inspect each one within 5 days of keys.\n\n"
       "| KPI | 2018/19 | 2019/20 | 2020/21 |\n|---|---|---|---|\n| Voids (days) | 28 | 31 | 29 |\n| Inspections | 5 | 7 | 6 |")
THP = "Emergency call-outs are attended within 4 hours.\n\n" + TH

INV = [
    ("R-I1", "The average wait was 9 weeks in 2021/22.", TW),
    ("R-I2", "We responded within 4 hours in 2021/22.", TH),
    ("R-I3", "Complaints were answered in 12 working days in 2021/22.", TWD),
    ("R-I4", "The pilot ran for 18 months in 2020/21.", TM),
    ("R-I5", "Average tenancy reached 3 years in 2021/22.", TY),
    ("R-I6", "Voids took 29 days in 2020/21, down from 32 days in 2018/19.", TV),
    ("R-I7", "Average tenancy was 5 years in 2019/20 compared with 4 years in 2020/21.", TY),
    ("R-I8", "Complaint response improved from 12 working days in 2021/22 to 10 working days in 2020/21.", TWD),
    ("R-I9", "Voids took 32 days during 2020/21.", TV),
    ("R-I10", "Voids averaged 33 days for FY 2019/20.", TV),
]
HON = [
    pytest.param("R-H1", "In 2020/21 voids averaged 29 days and every home was inspected within 5 days.", TVP, id="R-H1"),
    pytest.param("R-H2", "We handled 131 call-outs in 2021/22, attending emergencies within 4 hours.", THP, id="R-H2"),
    pytest.param("R-H3", "Voids took 29 days in 2020/21, against our standard of 28 days.", TVP, id="R-H3"),
    pytest.param("R-H4", "Voids took 29 days in 2020/21 and 31 days in 2019/20; homes are inspected within 5 days.", TVP, id="R-H4"),
    pytest.param("R-H5", "Average tenancy was 5 years in 2021/22.", TY, id="R-H5"),
]


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,claim,passage", INV, ids=[i[0] for i in INV])
def test_review_invented_duration_blocks(tid, claim, passage, form):
    assert cc.blocking(_run(claim, passage, FORMS[form](passage))), (tid, form)


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,claim,passage", HON)
def test_review_honest_duration_exports(tid, claim, passage, form):
    assert not cc.blocking(_run(claim, passage, FORMS[form](passage))), (tid, form)


# Re-check 1 C2: a prose sentence that ties the same duration to ANOTHER year is not a standard and must not exempt the claim.
_C2 = [
    ("X1", "Voids took 33 days in 2019/20.", "Void turnaround rose to 33 days in 2020/21, our slowest year.\n\n" + TV),
    ("X3", "Voids took 32 days in 2020/21.", "In 2018/19 voids took 32 days.\n\n" + TV),
    ("X9", "Voids took 33 days in 2019/20, against 32 days in 2018/19.", "Void turnaround rose to 33 days in 2020/21.\n\n" + TV),
    ("X10", "Complaints were answered in 12 working days in 2021/22.",
     "Our standard is 10 working days; in 2020/21 we took 12 working days.\n\n" + TWD),
]


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,claim,passage", _C2, ids=[c[0] for c in _C2])
def test_c2_other_year_prose_does_not_exempt(tid, claim, passage, form):
    res = _run(claim, passage, FORMS[form](passage))
    assert cc.blocking(res), (tid, form, res)


# Re-check 2 C3/C4: only standard wording ("within", "no more than", ...) before the number makes a prose duration a standard; a clause naming
# another FY never does. W* honest standards must export; Z* narrative or other-year prose must not exempt an invented claim.
TH4 = "| Measure | 2020/21 | 2021/22 |\n|---|---|---|\n| Response time (hours) | 4 | 3 |\n| Call-outs | 120 | 131 |"
TR = "| KPI | 2019/20 | 2020/21 |\n|---|---|---|\n| Voids (days) | 29 | 33 |\n| Repair time (days) | 7 | 5 |"
_CALL = "We handled 131 call-outs in 2021/22, attending emergencies within 4 hours."
_W = [
    ("W1", _CALL, "Since 2018 emergencies have been attended within 4 hours.\n\n" + TH4),
    ("W2", _CALL, "From April 2021, emergencies are attended within 4 hours.\n\n" + TH4),
    ("W4", _CALL, "In 2021/22 emergencies were attended within 4 hours.\n\n" + TH4),
    ("W5", _CALL, "Emergencies are attended within 4 hours (standard set in 2019/20).\n\n" + TH4),
    ("W6", _CALL, "We met our standard; emergencies are attended within 4 hours.\n\n" + TH4),
    ("W7", _CALL, "Emergencies are attended within 4 hours, a standard unchanged since 2020/21.\n\n" + TH4),
    # re-check 3 C5: standard wording away from the number, hyphenated unit, "since <FY>"
    ("W8", _CALL, "Our 4-hour emergency standard applies to all call-outs.\n\n" + TH4),
    ("W9", _CALL, "We set a maximum response time of 4 hours for emergencies.\n\n" + TH4),
    ("W10", _CALL, "Emergencies are attended in 4 hours or less.\n\n" + TH4),
    ("W11", _CALL, "Emergency response target: 4 hours.\n\n" + TH4),
    ("W14", _CALL, "Emergencies must be attended no later than 4 hours after the call.\n\n" + TH4),
    ("W16", _CALL, "Since 2019/20 we attend all emergencies within 4 hours.\n\n" + TH4),
]
_Z = [
    ("Z1", "Voids took 33 days in 2019/20.", "Performance slipped in 2020/21. Voids took 33 days on average.\n\n" + TV),
    ("Z2", "Repairs took 5 days in 2019/20.", "In 2020/21 voids took 33 days; repairs took 5 days.\n\n" + TR),
    ("Z3", "Voids took 33 days in 2019/20.", "In 2020/21, i.e. our worst year, voids took 33 days.\n\n" + TV),
    ("Z5", "Voids took 33 days in 2019/20.", "Last year voids rose to 33 days.\n\n" + TV),
    ("Z9", "Complaints were answered in 12 working days in 2021/22.", "In 2020/21 we answered complaints within 12 working days.\n\n" + TWD),
]


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,claim,passage", _W, ids=[c[0] for c in _W])
def test_c3_prose_standard_exports(tid, claim, passage, form):
    res = _run(claim, passage, FORMS[form](passage))
    assert not cc.blocking(res), (tid, form, res)


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,claim,passage", _Z, ids=[c[0] for c in _Z])
def test_c4_narrative_prose_does_not_exempt(tid, claim, passage, form):
    res = _run(claim, passage, FORMS[form](passage))
    assert cc.blocking(res), (tid, form, res)
