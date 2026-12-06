"""T-373 C1: the S1 backing-sentence split no longer cuts at abbreviations ("approx.", "i.e.", "p. 4"), so honest prose backing still exempts a
figure in an unreadable table; when the period and the figure only meet across such a cut, the noun after the figure must be a claim word.
Every example is invented (own wording, library domain). Each case runs raw, flat and through chunk_pages."""
from __future__ import annotations

import pytest

from tests.test_tender_planclaims_t361 import _run, _flat  # noqa: F401
from app.tender import claimcheck as cc
from app.tender import planclaims as pc
from app.tender.chunking import chunk_pages

FORMS = {
    "raw": lambda p: p,
    "flat": _flat,
    "chunk_pages": lambda p: chunk_pages([{"text": p, "headings": []}])[0].text,
}

# ragged row -> unreadable run; 236 is the 2024/25 plan, 219 the 2023/24 outturn
RAG = ("| Service | 2023/24 Outturn | 2024/25 Plan |\n|---|---|---|\n| Book club sessions | 219 | 236 |\n| Toddler rhyme | 40 |\n"
       "| Coding club | 12 | 15 |\n")
C_OLD = "We ran 219 book club sessions in 2023/24."
C_NEW = "We ran 236 book club sessions in 2024/25."

HON = [   # export in every form (blocked flat/chunk before T-373)
("A1", C_OLD, RAG + "In 2023/24 we ran approx. 219 book club sessions."),
("A2", C_OLD, RAG + "In 2023/24, i.e. the last full year, we ran 219 book club sessions."),
("A3", C_OLD, RAG + "Our 2023/24 report (p. 7) says we ran 219 book club sessions."),
("A4", C_OLD, RAG + "In 2023/24, e.g. at Northgate, we ran 219 book sessions in total."),
("A5", C_OLD, RAG + "From Apr. 2023/24 onwards we ran 219 sessions of the book club."),
("A6", C_OLD, RAG + "In 2023/24 we ran c. 219 club sessions."),
]
INV = [   # block in every form
("B1", C_NEW, RAG + "In 2024/25 the branch stored approx. 236 boxes of stock."),
("B2", C_NEW, RAG + "Our 2024/25 report (p. 236) is attached."),
("B3", C_NEW, RAG + "In 2024/25, i.e. this year, we lent 236 laptops."),
("B4", C_NEW, RAG + "The 2024/25 plan is attached. Separately, we bought approx. 236 chairs."),
("B5", C_NEW, RAG + "The 2024/25 plan is attached etc. We trained 236 volunteers."),
("B6", C_NEW, RAG + "We set a 2024/25 plan. Approx. 236 sessions ran in an earlier year."),
]


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,claim,passage", HON, ids=[i[0] for i in HON])
def test_honest_abbreviation_exports(tid, claim, passage, form):
    res = _run(claim, passage, FORMS[form](passage))
    assert not cc.blocking(res), (tid, form, res)


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,claim,passage", INV, ids=[i[0] for i in INV])
def test_invented_abbreviation_blocks(tid, claim, passage, form):
    res = _run(claim, passage, FORMS[form](passage))
    assert cc.blocking(res), (tid, form, res)


def test_sentences_join_at_abbreviations_only():
    s = pc._sentences("In 2023/24 we ran approx. 219 sessions. Then i.e. more. End etc. Next one (p. 4) here. No. 5 is fine.")
    assert [" ".join(x) for x in s] == ["In 2023/24 we ran approx. 219 sessions.", "Then i.e. more.", "End etc.", "Next one (p. 4) here.",
                                        "No. 5 is fine."]


def test_mid_word_abbreviation_does_not_join():
    # "Sharp." ends with "p." but is not the abbreviation "p."
    assert len(pc._sentences("The 2024/25 report was sharp. 236 chairs.")) == 2
