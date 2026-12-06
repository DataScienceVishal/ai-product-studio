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


# round 2 (reviews/T-373-review.md C1-C4): own wording, parks domain, matching nouns after the figure
RAG2 = ("| Service | 2022/23 Outturn | 2023/24 Plan |\n|---|---|---|\n| Tree planting events | 301 | 342 |\n| Litter picks | 40 |\n"
        "| Guided walks | 12 | 15 |\n")
C2 = "We ran 342 tree planting events in 2023/24."
INV2 = [
("R2-1", C2, RAG2 + "In 2023/24, i.e. next year, we plan to hold approx. 342 tree planting events."),
("R2-2", C2, RAG2 + "Our 2023/24 budget, i.e. the plan, targets c. 342 tree planting events."),
("R2-3", C2, RAG2 + "The 2023/24 bid is set out in Schedule C. 342 tree planting events were held in 2015."),
("R2-4", C2, RAG2 + "Was 2023/24 a record? The answer is no. 342 tree planting events is the target."),
("R2-5", C2, RAG2 + "The 2023/24 scheme was approved in Jan. 342 tree planting events are planned."),
("R2-6", C2, RAG2 + "See the 2023/24 cabinet report No. 342 Tree Strategy."),
("R2-7", C2, RAG2 + "The 2023/24 review is on p. 342 Tree Planting Review."),
("R2-9", C2, RAG2 + "The 2023/24 plan was rejected; the answer was no. 2016 saw 342 tree planting events."),
("R2-8", C2, RAG2 + "In 2023/24 we logged " + ", ".join(str(1000 + i) for i in range(205)) + " and approx. 342 tree planting events."),
]
HON2 = [
("H2-1", "We ran 301 tree planting events in 2022/23.", RAG2 + "In 2022/23, i.e. last year, we ran approx. 301 tree planting events."),
("H2-2", "We ran 301 tree planting events in 2022/23.", RAG2 + "Our 2022/23 report (p. 9) shows 301 tree planting events."),
]


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,claim,passage", INV2, ids=[i[0] for i in INV2])
def test_round2_invented_blocks(tid, claim, passage, form):
    res = _run(claim, passage, FORMS[form](passage))
    assert cc.blocking(res), (tid, form, res)


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,claim,passage", HON2, ids=[i[0] for i in HON2])
def test_round2_honest_exports(tid, claim, passage, form):
    res = _run(claim, passage, FORMS[form](passage))
    assert not cc.blocking(res), (tid, form, res)


def test_round2_split_rules():
    j = lambda t: [" ".join(x) for x in pc._sentences(t)]  # noqa: E731
    assert len(j("Schedule C. 342 events.")) == 2
    assert len(j("The answer is no. 342 events.")) == 2   # lower-case "no." ends a sentence (re-check R-1)
    assert len(j("Report No. 342 events.")) == 1          # joins, but a figure after No. never backs
    assert len(j("The answer is no. Then more.")) == 2
    assert len(j("Approved in Jan. 342 events.")) == 2
    assert len(j("We ran c. 342 events.")) == 1
