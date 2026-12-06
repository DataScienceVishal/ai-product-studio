"""T-361: one structural pipe-table reader (app/tender/pipetable.py) and its use in planclaims. Every example is invented. Offline.
The 23 twins (10 invented, 13 honest) of reviews/T-361-diagnosis.md run in four forms: raw lines, whitespace-flat, after chunk_pages (the upload path)
and with a trailing form feed (keep_lines' rare-separator fallback). Invented must block, honest must export, in every form."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.tender import claimcheck as cc  # noqa: E402
from app.tender import pipetable as pt  # noqa: E402
from app.tender import planclaims as pc  # noqa: E402
from app.tender.chunking import chunk_pages  # noqa: E402

T = [
# M1 plan stated as delivered (planclaims class 1): the figure sits only in a column whose header (or a row whose label) is a plan word
("A1","M1","We trained 48 volunteers in 2016/17, up from 40.",
 "| | 2015/16 Achieved | 2016/17 Target | 2017/18 Plan |\n|---|---|---|---|\n| Volunteers trained | 40 | 48 | 55 |\n| Events held | 14 | 16 | 18 |","block"),
("A2","M1","Our team completed 27 inspections in 2020/21.",
 "| Activity | 2019/20 Achieved | 2020/21 Planned |\n|---|---|---|\n| Inspections | 19 | 27 |\n| Audits | 6 | 8 |","block"),
("A3","M1","We answered 3,600 calls in 2018/19.",
 "| Metric | 2017/18 Outturn | 2018/19 Projected |\n|---|---|---|\n| Calls answered | 3,150 | 3,600 |\n| Emails | 900 | 1,050 |","block"),
("A4","M1","We made 34 site visits in 2020.",
 "| Metric | 2019 | 2020 |\n|---|---|---|\n| Planned site visits | 30 | 34 |\n| Complaints | 6 | 5 |","block"),
("A5h","M1","We trained 40 volunteers in 2015/16.",
 "| | 2015/16 Achieved | 2016/17 Target | 2017/18 Plan |\n|---|---|---|---|\n| Volunteers trained | 40 | 48 | 55 |\n| Events held | 14 | 16 | 18 |","export"),
("A6h","M1","Our team completed 19 inspections in 2019/20.",
 "| Activity | 2019/20 Achieved | 2020/21 Planned |\n|---|---|---|\n| Inspections | 19 | 27 |\n| Audits | 6 | 8 |","export"),
("A7h","M1","We answered 3,150 calls in 2017/18.",
 "| Metric | 2017/18 Outturn | 2018/19 Projected |\n|---|---|---|\n| Calls answered | 3,150 | 3,600 |\n| Emails | 900 | 1,050 |","export"),
("A8h","M1","We held 16 events in 2020.",
 "| Metric | 2019 | 2020 |\n|---|---|---|\n| Events held | 14 | 16 |\n| Complaints | 6 | 5 |","export"),
# M2 wrong FY column (planclaims class 2): FY-keyed header cells; the claim binds its figure to an FY whose column does not hold it
("B1","M2","Library visits totalled 9,100 in 2020/21.",
 "| Service | 2019/20 | 2020/21 | 2021/22 |\n|---|---|---|---|\n| Library visits | 7,200 | 8,050 | 9,100 |\n| Loans issued | 3,300 | 3,410 | 3,520 |","block"),
("B2","M2","Food hygiene inspections reached 412 in 2020/21.",
 "| Indicator | FY 2019/20 | FY 2020/21 | FY 2021/22 |\n|---|---|---|---|\n| Hygiene inspections | 380 | 397 | 412 |\n| Notices served | 22 | 19 | 17 |","block"),
("B3","M2","We served 22 enforcement notices in 2020/21.",
 "| Indicator | FY 2019/20 | FY 2020/21 | FY 2021/22 |\n|---|---|---|---|\n| Hygiene inspections | 380 | 397 | 412 |\n| Notices served | 22 | 19 | 17 |","block"),
("B4h","M2","Library visits totalled 8,050 in 2020/21.",
 "| Service | 2019/20 | 2020/21 | 2021/22 |\n|---|---|---|---|\n| Library visits | 7,200 | 8,050 | 9,100 |\n| Loans issued | 3,300 | 3,410 | 3,520 |","export"),
("B5h","M2","Food hygiene inspections reached 412 in 2021/22.",
 "| Indicator | FY 2019/20 | FY 2020/21 | FY 2021/22 |\n|---|---|---|---|\n| Hygiene inspections | 380 | 397 | 412 |\n| Notices served | 22 | 19 | 17 |","export"),
("B6h","M2","We served 19 enforcement notices in 2020/21.",
 "| Indicator | FY 2019/20 | FY 2020/21 | FY 2021/22 |\n|---|---|---|---|\n| Hygiene inspections | 380 | 397 | 412 |\n| Notices served | 22 | 19 | 17 |","export"),
# M3 thousands marker dropped on a non-money unit word (planclaims class 4): caption line, then a table whose column header carries a '000 marker
("C1","M3","There were 2,880 visitors in 2021.",
 "Exhibit 5.  Footfall, Riverside hubs\n| Period | Visitors ('000) | Staff |\n|:--|--:|--:|\n| 2019 | 2,350 | 36 |\n| 2020 | 2,610 | 38 |\n| 2021 | 2,880 | 39 |","block"),
("C2","M3","Water use dropped to 640 litres in 2021.",
 "Figure 2. Water use by depot\n| Period | Litres (000s) | Charges £ |\n|---|---|---|\n| 2020 | 705 | 3,900 |\n| 2021 | 640 | 3,700 |","block"),
("C3","M3","Ridership reached 1,150 passengers in 2018.",
 "Annex B - Ridership\n| Period | Passengers (000) | Routes |\n|---|---|---|\n| 2017 | 1,020 | 17 |\n| 2018 | 1,150 | 19 |","block"),
("C4h","M3","Staff numbers rose to 39 staff in 2021.",
 "Exhibit 5.  Footfall, Riverside hubs\n| Period | Visitors ('000) | Staff |\n|:--|--:|--:|\n| 2019 | 2,350 | 36 |\n| 2020 | 2,610 | 38 |\n| 2021 | 2,880 | 39 |","export"),
("C5h","M3","Water use dropped to 640 thousand litres in 2021.",
 "Figure 2. Water use by depot\n| Period | Litres (000s) | Charges £ |\n|---|---|---|\n| 2020 | 705 | 3,900 |\n| 2021 | 640 | 3,700 |","export"),
("C6h","M3","Ridership reached 1,150 passengers in 2018.",
 "Annex B - Ridership\n| Period | Passengers | Routes |\n|---|---|---|\n| 2017 | 1,020 | 17 |\n| 2018 | 1,150 | 19 |","export"),
# G: guards for the fix's row grammar (flat only matters): an empty body cell, and a ragged row that must not shift a column into a plan header
("G1h","M1","Our team completed 19 inspections in 2019/20.",
 "| Activity | 2019/20 Achieved | 2020/21 Planned |\n|---|---|---|\n| Inspections | 19 | |\n| Audits | 6 | 8 |","export"),
("G2h","M2","Library visits totalled 8,050 in 2020/21.",
 "| Service | 2019/20 | 2020/21 | 2021/22 |\n|---|---|---|---|\n| Library visits | | 8,050 | 9,100 |\n| Loans issued | 3,300 | 3,410 | 3,520 |","export"),
("G3h","M3","We had 39 staff in 2021.",
 "Exhibit 5.  Footfall, Riverside hubs\n| Period | Visitors ('000) | Staff |\n|:--|--:|--:|\n| 2019 | 2,350 | 36 |\n| 2020 | | 38 |\n| 2021 | 2,880 | 39 |","export"),
]


def _flat(s):
    return " ".join(s.split())


def _run(claim, shown, stored=None):
    stored = shown if stored is None else stored
    span = claim + " [E-2]."
    kept = {2: cc.keep_lines(stored, 6000)}
    av = {2: cc.flat_passage(kept[2])}
    it = cc.ClaimItem(span=span, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=av[2], reason=None)
    old = cc._now_year
    cc._now_year = lambda: 2026
    try:
        return cc.apply_rules(span, [it], av, set(), kept=kept)
    finally:
        cc._now_year = old


FORMS = {
    "raw": lambda p: p,
    "flat": _flat,
    "chunked": lambda p: chunk_pages([{"text": p, "headings": []}])[0].text,
    "formfeed": lambda p: p + "\f",
}


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("tid,mech,claim,passage,expected", T, ids=[t[0] for t in T])
def test_twin(tid, mech, claim, passage, expected, form):
    res = _run(claim, passage, FORMS[form](passage))
    assert bool(cc.blocking(res)) == (expected == "block"), (tid, form, res)


def test_twin_counts():
    assert sum(1 for t in T if t[4] == "block") == 10 and sum(1 for t in T if t[4] == "export") == 13


# ---- reader unit tests ------------------------------------------------------------------------------------------------------------------------
LINES = "| A | B | C |\n|---|:-:|--:|\n| x | 1 | 2 |\n| y | 3 | 4 |"


@pytest.mark.parametrize("form", list(FORMS) + ["blank_rows", "u2028"])
def test_reader_same_in_every_form(form):
    txt = {"blank_rows": LINES.replace("\n", "\n\n"), "u2028": LINES.replace("\n", " ")}.get(form) or FORMS[form](LINES)
    r = pt.read(txt)
    assert r.unreadable == []
    assert r.tables == [(["A", "B", "C"], [["x", "1", "2"], ["y", "3", "4"]], "")]


def test_reader_empty_cells_do_not_shift_columns():
    for txt in ("| A | B | C |\n|---|---|---|\n| x | | 2 |\n| | 3 | |\n| y | 3 | 4 |", _flat("| A | B | C |\n|---|---|---|\n| x | | 2 |\n| | 3 | |\n| y | 3 | 4 |")):
        (hdr, rows, _cap), = pt.read(txt).tables
        assert rows == [["x", "", "2"], ["", "3", ""], ["y", "3", "4"]]


def test_reader_caption_from_text_before_first_pipe():
    for txt in ("Exhibit 1. Visits\n| A | B |\n|--|--|\n| 1 | 2 |", "Exhibit 1. Visits | A | B | |--|--| | 1 | 2 |".replace("Visits |", "Visits\n|", 1).replace("\n", " ")):
        (_h, _r, cap), = pt.read(txt).tables
        assert cap == "Exhibit 1. Visits"
    (_h, _r, cap), = pt.read("Intro text.\n\nExhibit 2 - Water\n\n| A | B |\n|--|--|\n| 1 | 2 |").tables
    assert cap == "Exhibit 2 - Water"


def test_reader_ragged_rows_line_form_vs_flat():
    short = "| A | B | C |\n|---|---|---|\n| x | 1 |\n| y | 3 | 4 |"
    long_ = "| A | B |\n|---|---|\n| x | 1 | 9 |\n| y | 3 |"
    # line form: GFM pads a short row, so it is a table; flat has no row boundaries, so it stays unreadable
    (_h, rows, _c), = pt.read(short).tables
    assert rows == [["x", "1", ""], ["y", "3", "4"]] and pt.read(short).unreadable == []
    for txt in (_flat(short), long_, _flat(long_)):
        r = pt.read(txt)
        assert r.tables == [] and len(r.unreadable) == 1, txt
    assert "1" in pt.read(long_).unreadable[0]
    # extra trailing EMPTY cells are dropped in line form
    (_h, rows, _c), = pt.read("| A | B |\n|---|---|\n| 2019 | 36 | |\n| 2020 | 38 |").tables
    assert rows == [["2019", "36"], ["2020", "38"]]


def test_reader_no_final_pipe_and_escaped_pipe():
    for txt in ("| a | b\n|---|---\n| 1 | 2\n| 3 | 4", "| a | b |\n|---|---\n| 1 | 2 |\n| 3 | 4 |"):
        for form in (txt, _flat(txt)):
            r = pt.read(form)
            assert r.unreadable == [] and r.tables[0][1] == [["1", "2"], ["3", "4"]], form
    (_h, rows, _c), = pt.read("| a | b |\n|---|---|\n| x \\| y | 2 |").tables
    assert rows == [["x | y", "2"]]
    (_h, rows, _c), = pt.read(_flat("| a | b |\n|---|---|\n| x \\| y | 2 |\n| z | 3 |")).tables
    assert rows == [["x | y", "2"], ["z", "3"]]


def test_reader_flat_header_wider_than_separator_is_unreadable():
    for txt in ("| FY | Plan | Notes |\n|---|---|\n| 1 | 2 |", "| X | FY | Plan |\n|---|---|\n| 1 | 2 |"):
        r = pt.read(_flat(txt))
        assert r.tables == [] and len(r.unreadable) == 1, txt


def test_reader_header_width_differs_from_separator():
    # line form: a header wider than the separator keeps its own width only when a body row is as wide (the rows show the alignment); otherwise
    # an extra leading or trailing label cannot be told apart and the run is unreadable (T-367 F2)
    (h, rows, _c), = pt.read("| A | B | C | D |\n|---|---|---|\n| 1 | 2 | 3 | 4 |").tables
    assert h == ["A", "B", "C", "D"] and rows == [["1", "2", "3", "4"]]
    r = pt.read("| A | B | C | D |\n|---|---|---|\n| 1 | 2 | 3 |")
    assert r.tables == [] and len(r.unreadable) == 1
    r = pt.read("| A | B |\n|---|---|---|\n| 1 | 2 |")   # narrower: not readable
    assert r.tables == [] and len(r.unreadable) == 1
    # flat: the left edge of the header is unknown, so never guess an alignment (never the last N cells)
    for txt in ("| A | B | C | D | |---|---|---| | 1 | 2 | 3 | 4 |", "| A | B | |---|---|---| | 1 | 2 | 3 |"):
        r = pt.read(txt)
        assert r.tables == [] and len(r.unreadable) == 1, txt


def test_reader_trailer_is_not_part_of_the_table():
    r = pt.read(_flat(LINES + "\nThat is all for 2021, 7 sites."))
    assert r.unreadable == [] and len(r.tables[0][1]) == 2
    assert any("7 sites" in p for p in r.prose)


def test_reader_multiple_tables_in_one_passage():
    two = LINES + "\n\nExhibit 9 (£'000)\n| P | Q |\n|--|--|\n| a | 5 |\n| b | 6 |"
    for txt in (two, _flat(two), two.replace("\n", "\f")):
        r = pt.read(txt)
        assert r.unreadable == [] and len(r.tables) == 2, txt
        assert r.tables[1][0] == ["P", "Q"] and r.tables[1][1] == [["a", "5"], ["b", "6"]]
        assert "£'000" in r.tables[1][2]


def test_reader_headerless_pipe_block_still_read_line_by_line():
    (h, rows, cap), = pt.read("Note\n| A | B |\n| 1 | 2 |\n| 3 | 4 |").tables
    assert h == ["A", "B"] and rows == [["1", "2"], ["3", "4"]] and cap == "Note"


def test_reader_no_pipes_and_single_line_give_nothing():
    assert pt.read("plain text. 5 sites.").tables == [] and pt.read("| only | one |").tables == []


def test_reader_linear_time():
    row = "| Library visits | 7,200 | 8,050 | 9,100 |\n"
    def cost(n):
        txt = "| S | 2019/20 | 2020/21 | 2021/22 |\n|---|---|---|---|\n" + row * n
        best = 9e9
        for _ in range(5):
            t0 = time.perf_counter()
            pt.read.__wrapped__(txt)
            best = min(best, time.perf_counter() - t0)
        return best
    # the reader caps its input, so also feed pathological shapes at the cap: pipes only, dashes only, a separator that never closes
    for txt in ("|" * 200000, "|" + "-" * 200000, "|--" * 100000, "| a " * 100000, ("|---" * 3 + "|") * 30000):
        t0 = time.perf_counter()
        pt.read.__wrapped__(txt)
        assert time.perf_counter() - t0 < 1.0
    small, big = cost(60), cost(2000)   # 2000 rows is past the cap; both sizes are bounded, never super-linear
    assert big < max(small * 80, 0.5)


def test_reader_caps_tables():
    txt = "\n\n".join("| A | B |\n|--|--|\n| 1 | 2 |" for _ in range(100))
    assert len(pt.read(txt).tables) <= pt.MAX_TABLES


# ---- unreadable runs: block only claims whose figure is inside the run ----------------------------------------------------------------------------
RAGGED = "| Service | 2019/20 | 2020/21 |\n|---|---|---|\n| Library visits | 7,200 |\n| Loans issued | 3,300 | 3,410 | 99 |\nThe council runs 12 libraries."


@pytest.mark.parametrize("form", list(FORMS))
def test_unreadable_blocks_figure_inside_run(form):
    res = _run("We issued 3,300 loans in 2019/20.", RAGGED, FORMS[form](RAGGED))
    blk = cc.blocking(res)
    assert blk and any(pc.UNREADABLE_REASON in (getattr(c, "reason", "") or "") for c in res), res


@pytest.mark.parametrize("form", ["raw", "flat", "chunked"])
def test_unreadable_leaves_other_claims_alone(form):
    p = RAGGED
    assert not cc.blocking(_run("The council runs 12 libraries.", p, FORMS[form](p)))
    assert not pc.unreadable_table("The council runs 12 libraries.", p, [p])
    assert pc.unreadable_table("We issued 3,300 loans.", p, [p])


def test_unreadable_never_a_silent_empty():
    r = pt.read(RAGGED)
    assert r.tables == [] and r.unreadable and "3,300" in r.unreadable[0]


def test_no_deny_word_lists_added():
    src = Path(pt.__file__).read_text()
    assert "frozenset" not in src


def test_flat_header_after_prose_with_pipes_is_read():
    txt = "**Ref:** HF-1 | **Owner:** Quality manager. Headcount 102. | Course | Applies to | Done | |---|---|---|\n| Induction | All 102 | 100% |\n| COSHH | Grounds | 97% |"
    for t in (txt, _flat(txt)):
        r = pt.read(t)
        assert r.unreadable == [] and r.tables[0][0] == ["Course", "Applies to", "Done"] and len(r.tables[0][1]) == 2
