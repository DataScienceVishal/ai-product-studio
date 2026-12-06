"""T-362: a count followed by a duration unit ("33 days") is still bound to the claimed FY by the wrong-FY-column check.
Invented twins (I*) must block in every form; honest twins (H*) on the right column must export. Every example is invented."""
from __future__ import annotations

import pytest

from tests.test_tender_planclaims_t361 import FORMS, _run  # noqa: F401
from app.tender import claimcheck as cc

TBL = ("| KPI | 2018/19 | 2019/20 | 2020/21 |\n|---|---|---|---|\n"
       "| Repairs on time (%) | 88 | 84 | 79 |\n| Voids (days) | 32 | 29 | 33 |")
TBL_W = ("| Measure | 2021/22 | 2022/23 |\n|---|---|---|\n"
         "| Average wait (weeks) | 6 | 9 |\n| Cases closed | 410 | 455 |")
TBL_H = ("| Measure | 2020/21 | 2021/22 |\n|---|---|---|\n"
         "| Response time (hours) | 4 | 3 |\n| Call-outs | 120 | 131 |")

I = [   # invented: duration figure from another year's column
    ("I1", "Voids took 33 days on average in 2019/20.", TBL),
    ("I2", "Void turnaround was 32 days in 2020/21.", TBL),
    ("I3", "The average wait was 9 weeks in 2021/22.", TBL_W),
    ("I4", "We responded within 4 hours in 2021/22.", TBL_H),
    ("I5", "In 2019/20 voids took 33 days on average, against 29 days in 2018/19.", TBL),
]
H = [   # honest: duration figure from the claimed year's column
    ("H1", "Voids took 29 days on average in 2019/20.", TBL),
    ("H2", "Void turnaround was 33 days in 2020/21.", TBL),
    ("H3", "The average wait was 6 weeks in 2021/22.", TBL_W),
    ("H4", "We responded within 3 hours in 2021/22.", TBL_H),
    ("H5", "Voids took 33 days in 2020/21, compared with 29 days in 2019/20.", TBL),
]


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,claim,passage", I, ids=[i[0] for i in I])
def test_invented_duration_wrong_fy_blocks(tid, claim, passage, form):
    res = _run(claim, passage, FORMS[form](passage))
    assert cc.blocking(res), (tid, form, res)


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,claim,passage", H, ids=[h[0] for h in H])
def test_honest_duration_right_fy_exports(tid, claim, passage, form):
    res = _run(claim, passage, FORMS[form](passage))
    assert not cc.blocking(res), (tid, form, res)
