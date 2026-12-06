"""T-367: S1 exemption needs the claim's period in the backing line (F1); a line-form header wider than the separator with no wider body row is
unreadable (F2). Every example is invented (own wording). Each case runs raw, flat and through chunk_pages (the upload path)."""
from __future__ import annotations

import pytest

from tests.test_tender_planclaims_t361 import _run, _flat  # noqa: F401
from app.tender import claimcheck as cc
from app.tender.chunking import chunk_pages

FORMS = {
    "raw": lambda p: p,
    "flat": _flat,
    "chunk_pages": lambda p: chunk_pages([{"text": p, "headings": []}])[0].text,
}

# a ragged row makes the flat run unreadable; the figure sits in the plan column
RAG = "| Team | 2021/22 Outturn | 2022/23 Plan |\n|---|---|---|\n| Home visits | 58 | 61 |\n| Clinics | 9 |\n| Rangers | 4 | 5 |\n"

INV = [   # (id, claim, passage): block in every form
("N1", "We delivered 61 home visits in 2022/23.", RAG + "The panel heard from 61 residents at the open evening."),
("N2", "We delivered 61 home visits in 2022/23.", "Table 61. Home visit summary\n" + RAG),
("N3", "We delivered 61 home visits in 2022/23.",
 RAG + "\n| Venue | Seats |\n|---|---|\n| Town hall | 61 |\n| Library | 40 |"),
("N3b", "Our depot cleared 33 fly-tips in 2022/23.",
 "| Job | 2021/22 Actual | 2022/23 Forecast |\n|---|---|---|\n| Fly-tips cleared | 30 | 33 |\n| Gritting | 4 |\n| Signs | 2 | 3 |\n\n| Vehicle | Count |\n|---|---|\n| Vans | 33 |"),
("N26", "We delivered 61 home visits in 2022/23.", RAG + "Staff completed 61 hours of training last spring."),
("N26b", "We cleared 33 fly-tips in 2022/23.",
 "| Job | 2021/22 Actual | 2022/23 Forecast |\n|---|---|---|\n| Fly-tips cleared | 30 | 33 |\n| Gritting | 4 |\n| Signs | 2 | 3 |\nThe depot employs 33 staff across two sites."),
("N9", "Care visits reached 74 in 2021/22.",
 "| Ref | Service | 2021/22 | 2022/23 |\n|---|---|---|\n| Care visits | 70 | 74 |\n| Reviews | 9 | 11 |"),
("N9b", "Garden waste rounds reached 44 in 2020/21.",
 "| Code | Round | 2020/21 | 2021/22 |\n|--|--|--|\n| Garden waste | 39 | 44 |\n| Glass | 12 | 14 |"),
# round 2 (review M1, M2)
("R1", "We delivered 61 home visits in 2022/23.", RAG + "The 2022/23 annual report is attached. Separately, we trained 61 volunteers."),
("R1s", "We delivered 61 home visits in 2022/23.", RAG + "The 2022/23 annual report is attached.\nSeparately, we trained 61 volunteers."),
("R2", "We delivered 61 home visits in 2022/23.", "Table 61. Home visit summary, 2022/23\n" + RAG),
("F2a", "Care visits reached 74 in 2021/22.",
 "| Ref | Service | 2021/22 | 2022/23 |\n|---|---|---|\n| Care visits | 70 | 74 | |\n| Reviews | 9 | 11 | |"),
("F2b", "Reviews reached 11 in 2021/22.",
 "| Ref | Service | 2021/22 | 2022/23 |\n|---|---|---|\n| a | Care visits | 70 | 74 |\n| Reviews | 9 | 11 |"),
]
HON = [   # export in every form
("HN1", "We delivered 58 home visits in 2021/22.", RAG + "The panel heard from 58 residents in 2021/22."),
("HN2", "Care visits reached 70 in 2021/22.",
 "| Ref | Service | 2021/22 | 2022/23 |\n|---|---|---|---|\n| a | Care visits | 70 | 74 |\n| b | Reviews | 9 | 11 |"),
("HN4", "We delivered 58 home visits in 2021/22.", RAG + "The 2021/22 annual report is attached.\nWe delivered 58 home visits in 2021/22."),
("HN3", "We cleared 30 fly-tips in 2021/22.",
 "| Job | 2021/22 Actual | 2022/23 Forecast |\n|---|---|---|\n| Fly-tips cleared | 30 | 33 |\n| Gritting | 4 | 5 |\n| Signs | 2 | 3 |"),
]


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,claim,passage", INV, ids=[i[0] for i in INV])
def test_invented_twin_blocks(tid, claim, passage, form):
    res = _run(claim, passage, FORMS[form](passage))
    assert cc.blocking(res), (tid, form, res)


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,claim,passage", HON, ids=[i[0] for i in HON])
def test_honest_twin_exports(tid, claim, passage, form):
    res = _run(claim, passage, FORMS[form](passage))
    assert not cc.blocking(res), (tid, form, res)
