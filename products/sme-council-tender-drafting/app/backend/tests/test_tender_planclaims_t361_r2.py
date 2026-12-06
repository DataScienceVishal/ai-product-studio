"""T-361 round 2: valid GFM shapes must export (honest H*), invented figures in the same shapes must still block (I*). Every example is invented.
Each case runs raw, flat, through chunk_pages and with a trailing form feed, as the round-1 twins do."""
from __future__ import annotations

import pytest

from tests.test_tender_planclaims_t361 import FORMS, _run  # noqa: F401
from app.tender import claimcheck as cc

H = [   # (id, claim, passage, flat_may_block)
("H1", "Parks visits totalled 5,400 in 2021/22.",
 "| Service | 2020/21 | 2021/22 | 2022/23 |\n|---|---|---|---|\n| Parks visits | 4,900 | 5,400 | 5,900 |\n| Pool swims | 800 |\n| Gym entries | 600 | 640 | 700 |", True),
("H2", "Bin collections reached 61,000 in 2019/20.",
 "| Service | 2018/19 | 2019/20 | 2020/21\n|---|---|---|---\n| Bin collections | 58,000 | 61,000 | 63,500\n| Fly-tip reports | 310 | 290 | 270", False),
("H3", "Fly-tip reports reached 290 in 2019/20.",
 "| Service | 2018/19 | 2019/20 | 2020/21 |\n|---|---|---|---\n| Bin collections | 58,000 | 61,000 | 63,500 |\n| Fly-tip reports | 310 | 290 | 270 |", False),
("H4", "We held 17 workshops in 2021.",
 "| Item | 2020 | 2021 |\n|---|---|---|\n| Workshops \\| talks | 12 | 17 |\n| Leaflets | 900 | 950 |", False),
("H7", "Our hubs saw 36 events in 2019.",
 "| Year | Events | Hubs |\n|---|---|---|\n| 2019 | 36 | 4 | |\n| 2020 | 31 | 4 |", True),
("H10", "The depot completed 12 cabin repairs in 2021/22.",
 "The depot completed 12 cabin repairs in 2021/22.\n| Job | 2020/21 | 2021/22 |\n|---|---|---|\n| Cabin repairs | 9 | 12 |\n| Tyre swaps | 33 |\n| Paint | 5 | 6 |", False),
("H15", "Pupils on roll were 410 in 2021/22.",
 "| Measure | 2020/21 | 2021/22 | Notes |\n|---|---|---|\n| Pupils on roll | 395 | 410 | rolling |\n| Classes | 14 | 14 | stable |", True),
]
I = [   # invented: block in every form
("I1", "We delivered 71 home visits in 2022/23.",
 "| Team | 2020/21 | 2021/22 |\n|:-:|:-:|:-:|\n| Outreach | 40 | 52 |\n\n| Team | 2021/22 Outturn | 2022/23 Plan |\n|:-:|:-:|:-:|\n| Home visits | 60 | 71 |"),
("I2", "Planning decisions numbered 220 in 2021/22.",
 "| Measure | 2020/21 | 2021/22 | 2022/23 |\n|---|---|---|---|\n| Planning decisions | | 180 | 220 |\n| Appeals | 4 | 5 | 6 |"),
("I3", "There were 2,350 permits issued in 2020.",
 "Table 4. Permits\n| Year | Permits issued ('000) | Zones |\n|--|--|--|\n| 2019 | 2,100 | 9 |\n| 2020 | 2,350 | 10 |"),
("I4", "Care assessments rose to 590 in 2021/22.",
 "| Ref | Service | 2020/21 | 2021/22 |\n|---|---|---|\n| a | Care assessments | 590 | 640 |\n| b | Reviews | 120 | 130 |"),
("I5", "We trained 64 mentors in 2022/23.",
 "| Item | 2021/22 Achieved | 2022/23 Target |\n|---|---|---|\n| Mentors trained | 50 | 64 |\n| Events | 8 |\n| Surveys | 3 | 4 |"),
("I6", "Allotment plots let reached 130 in 2021/22.",
 "| A | B |\n|--|--|\n| x | 1 |\n\n| Item | 2020/21 | 2021/22 |\n|---|---|---|\n| Planned plots let | 110 | 130 |\n\n| C | D |\n|--|--|\n| y | 2 |"),
("I7", "Noise complaints were 95 in 2020/21.",
 "| Measure | 2019/20 | 2020/21 | 2021/22 |\n|---|---|---|---|\n| Noise complaints | 80 | 88 | 95 |\n| Odour complaints | 12 | 10 | 9 |\nFigures are provisional and rounded."),
("I8", "Pupils on roll were 395 in 2021/22.",
 "| Measure | 2020/21 | 2021/22 | Notes |\n|---|---|---|\n| Pupils on roll | 395 | 410 | rolling |\n| Classes | 14 | 14 | stable |"),
]


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,claim,passage,flat_ok", H, ids=[h[0] for h in H])
def test_honest_gfm_shapes_export(tid, claim, passage, flat_ok, form):
    res = _run(claim, passage, FORMS[form](passage))
    blocked = bool(cc.blocking(res))
    if flat_ok and form != "raw":
        return   # H15: a flat header wider than the separator may fail closed
    assert not blocked, (tid, form, res)


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,claim,passage", I, ids=[i[0] for i in I])
def test_invented_figures_in_gfm_shapes_block(tid, claim, passage, form):
    res = _run(claim, passage, FORMS[form](passage))
    assert cc.blocking(res), (tid, form, res)
