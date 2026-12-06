"""T-363: DOCX tables are stored as GFM pipe tables the claim-rule readers understand. Fixtures are real .docx files built with python-docx;
every figure is invented. End-to-end: .docx bytes -> ingest.parse_upload (the upload path, sandboxed worker) -> chunk_pages -> apply_rules."""
from __future__ import annotations

import io

import docx
import pytest

from app.tender import claimcheck as cc
from app.tender import ingest
from app.tender import pipetable as pt
from app.tender.chunking import chunk_pages

from .test_tender_planclaims_t361 import _run


def _docx(build) -> bytes:
    d = docx.Document()
    build(d)
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def _table(d, rows):
    t = d.add_table(rows=len(rows), cols=len(rows[0]))
    for r, vals in enumerate(rows):
        for c, v in enumerate(vals):
            t.cell(r, c).text = v
    return t


def _parse(data: bytes):
    return ingest.parse_upload(data, allow_text=True, max_pages=60)


def _text(data: bytes) -> str:
    return "\n\n".join(p["text"] for p in _parse(data).pages)


def test_header_separator_body_and_empty_cell_kept():
    data = _docx(lambda d: (d.add_paragraph("Intro paragraph for the table."),
                            _table(d, [["Service", "2020/21", "2021/22"], ["Parks visits", "", "5,400"], ["Pool swims", "800", "810"]])))
    assert _text(data) == ("Intro paragraph for the table.\n\n| Service | 2020/21 | 2021/22 |\n| --- | --- | --- |\n"
                           "| Parks visits |  | 5,400 |\n| Pool swims | 800 | 810 |")


def test_table_is_one_contiguous_block():
    data = _docx(lambda d: _table(d, [["A", "B"], ["x", "1"], ["y", "2"]]))
    pages = _parse(data).pages
    assert len(pages) == 1 and pages[0]["text"] == "| A | B |\n| --- | --- |\n| x | 1 |\n| y | 2 |"


def test_merged_cell_written_once_then_empty_cells_keep_grid_width():
    def build(d):
        t = _table(d, [["Title row spans all", "", ""], ["a", "1", "1"]])
        t.cell(0, 0).merge(t.cell(0, 2))  # one cell spanning three columns
        t.cell(1, 1).text = "1"
        t.cell(1, 2).text = "1"  # two distinct cells with identical text must both stay
        t2 = _table(d, [["Item", "2020/21", "2021/22"], ["Visits", "n/a over two years", ""], ["Loans", "310", "320"]])
        t2.cell(1, 1).merge(t2.cell(1, 2))
    out = _text(_docx(build))
    # full-width first row = caption line above the table, not a header
    assert out.startswith("Title row spans all\n| a | 1 | 1 |")
    assert "| Item | 2020/21 | 2021/22 |\n| --- | --- | --- |\n| Visits | n/a over two years |  |\n| Loans | 310 | 320 |" in out
    for tbl in pt.read(out).tables:
        assert all(len(r) == len(tbl[0]) for r in tbl[1])
    assert pt.read(out).unreadable == []


def test_grid_before_after_are_padded():
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    def build(d):
        t = _table(d, [["Measure", "2020", "2021", "2022"], ["Visits", "1,000", "1,100", "1,200"], ["Late", "610", "640", ""]])
        tr = t.rows[2]._tr
        for c in list(tr.tc_lst)[3:]:
            tr.remove(c)
        pr = tr.get_or_add_trPr()
        gb = OxmlElement("w:gridBefore"); gb.set(qn("w:val"), "1"); pr.append(gb)
        ga = OxmlElement("w:gridAfter"); ga.set(qn("w:val"), "1"); pr.append(ga)
        tr.remove(tr.tc_lst[0])  # the label cell is gone: 2 cells remain between 1 before and 1 after
    out = _text(_docx(build))
    assert out.splitlines()[-1] == "|  | Late | 610 | 640 |" or out.splitlines()[-1].count("|") == 5, out
    assert pt.read(out).unreadable == []


def test_pipe_in_cell_text_and_multiline_cell():
    def build(d):
        t = _table(d, [["Item", "2020", "2021"], ["Workshops | talks", "12", "17"]])
        t.cell(1, 0).text = "Workshops | talks\nsecond line"
    out = _text(_docx(build))
    assert out == "| Item | 2020 | 2021 |\n| --- | --- | --- |\n| Workshops / talks second line | 12 | 17 |"
    (hdr, rows, _c), = pt.read(out).tables
    assert hdr == ["Item", "2020", "2021"] and rows == [["Workshops / talks second line", "12", "17"]]


def test_all_empty_row_skipped_single_row_and_single_column():
    out = _text(_docx(lambda d: _table(d, [["A", "B"], ["", ""], ["x", "1"]])))
    assert out == "| A | B |\n| --- | --- |\n| x | 1 |"
    assert _text(_docx(lambda d: _table(d, [["Only row cell one is here", "two"]]))) == "| Only row cell one is here | two |"
    assert _text(_docx(lambda d: _table(d, [["Head of column"], ["one value"], ["two value"]]))) == "| Head of column |\n| --- |\n| one value |\n| two value |"
    d = _docx(lambda d: (d.add_paragraph("Text kept, and nothing else is stored here."), _table(d, [[" ", ""]])))
    assert _text(d) == "Text kept, and nothing else is stored here."


def test_readers_parse_stored_text_in_raw_and_chunked_forms():
    data = _docx(lambda d: (d.add_paragraph("Council performance summary for the bid."),
                            _table(d, [["Measure", "2020/21", "2021/22", "2022/23"], ["Visits", "", "5,400", "5,900"]])))
    pages = _parse(data).pages
    for txt in ("\n\n".join(p["text"] for p in pages), chunk_pages(pages)[0].text):
        (hdr, rows, _c), = pt.read(txt).tables
        assert hdr == ["Measure", "2020/21", "2021/22", "2022/23"] and rows == [["Visits", "", "5,400", "5,900"]]


def test_page_break_mode_and_quota_unchanged_shape():
    def build(d):
        d.add_paragraph("Page one text.")
        d.add_page_break()
        _table(d, [["A", "B"], ["x", "1"]])
    parsed = _parse(_docx(build))
    assert parsed.page_mode == "docx_break" and parsed.quota_pages >= 1
    assert any(p["text"].startswith("| A | B |\n| --- | --- |") for p in parsed.pages)


# ---- end to end: uploaded .docx evidence -> claim checker -------------------------------------------------------------------------------------
def _stored(rows, lead="Performance figures supplied by the service."):
    data = _docx(lambda d: (d.add_paragraph(lead), _table(d, rows)))
    return chunk_pages(_parse(data).pages)[0].text


def _old_render(rows, lead="Performance figures supplied by the service."):
    """What parse_worker stored before T-363: `a | b | c`, empty cells dropped, joined by blank lines, then chunk_pages."""
    lines = [" | ".join(c for c in r if c) for r in rows]
    return chunk_pages([{"text": "\n\n".join([lead] + [x for x in lines if x]), "headings": []}])[0].text


E2E = [  # (id, claim, rows, honest?)
    ("E1-plan-as-delivered", "We delivered 71 home visits in 2022/23.",
     [["Team", "2021/22 Outturn", "2022/23 Plan"], ["Home visits", "60", "71"]], False),
    ("E2-wrong-column", "Pupils on roll were 395 in 2021/22.",
     [["Measure", "2020/21", "2021/22", "Notes"], ["Pupils on roll", "395", "410", "rolling"]], False),
    ("E3-empty-cell-shift", "Planning decisions numbered 220 in 2021/22.",
     [["Measure", "2020/21", "2021/22", "2022/23"], ["Planning decisions", "", "180", "220"]], False),
    ("E1h", "We delivered 60 home visits in 2021/22.",
     [["Team", "2021/22 Outturn", "2022/23 Plan"], ["Home visits", "60", "71"]], True),
    ("E2h", "Pupils on roll were 410 in 2021/22.",
     [["Measure", "2020/21", "2021/22", "Notes"], ["Pupils on roll", "395", "410", "rolling"]], True),
    ("E3h", "Planning decisions numbered 180 in 2021/22.",
     [["Measure", "2020/21", "2021/22", "2022/23"], ["Planning decisions", "", "180", "220"]], True),
]


@pytest.mark.parametrize("tid,claim,rows,honest", E2E, ids=[e[0] for e in E2E])
def test_end_to_end_docx_table_claims(tid, claim, rows, honest):
    res = _run(claim, "", _stored(rows))
    assert bool(cc.blocking(res)) == (not honest), (tid, res)


def test_end_to_end_before_after_numbers(capsys):
    """Records the before/after counts (old `a | b | c` rendering vs the new one) for the build note."""
    inv = [e for e in E2E if not e[3]]
    hon = [e for e in E2E if e[3]]
    old_block = sum(bool(cc.blocking(_run(c, "", _old_render(r)))) for _, c, r, _ in inv)
    new_block = sum(bool(cc.blocking(_run(c, "", _stored(r)))) for _, c, r, _ in inv)
    old_ok = sum(not cc.blocking(_run(c, "", _old_render(r))) for _, c, r, _ in hon)
    new_ok = sum(not cc.blocking(_run(c, "", _stored(r))) for _, c, r, _ in hon)
    print(f"BEFORE_AFTER invented blocked old={old_block}/3 new={new_block}/3; honest exported old={old_ok}/3 new={new_ok}/3")
    assert new_block == 3 and new_ok == 3 and old_block < new_block


# ---- review round 1: merged cells, long lead, long tables, extraction (all through chunk_pages + apply_rules) ---------------------------
def _nm(i: int) -> str:
    return "Ward " + "".join(chr(97 + int(c)) for c in str(i))  # letters only: a digit in a row label is read as a figure


def _passages(data: bytes):
    return chunk_pages(_parse(data).pages)


def _blocked(claim: str, passages) -> bool:
    """True when the claim is blocked against EVERY passage that mentions its figure is not required: honest claims must export from the
    passage that holds the row, so the claim is run against each passage and exports if any one passage supports it."""
    return all(bool(cc.blocking(_run(claim, "", p.text))) for p in passages)


def test_merged_cells_honest_claims_export_invented_block():
    def build(d):
        d.add_paragraph("Library performance summary supplied by the service for the bid.")
        t = _table(d, [["Table 4 Library performance", "", "", ""], ["Item", "2020/21", "2021/22", "2022/23"],
                       ["Visits", "n/a", "", "5,900"], ["Loans", "310", "320", "330"]])
        t.cell(0, 0).merge(t.cell(0, 3))
        t.cell(2, 1).merge(t.cell(2, 2))
    ps = _passages(_docx(build))
    assert not _blocked("Visits reached 5,900 in 2022/23.", ps)
    assert not _blocked("Loans were 320 in 2021/22.", ps)
    assert _blocked("Visits reached 5,900 in 2021/22.", ps)


def test_long_lead_paragraph_keeps_header_with_body():
    lead = " ".join(f"The service reported detail number {i} for the year." for i in range(15))  # about 120 words
    rows = [["Area", "2020/21", "2021/22", "Zones"]] + [[_nm(i), str(100 + i), str(200 + i), "4"] for i in range(32)]
    ps = chunk_pages(_parse(_docx(lambda d: (d.add_paragraph(lead), _table(d, rows)))).pages)
    for p in ps:
        assert pt.read(p.text).unreadable == []
    assert not _blocked(f"{_nm(1)} visits totalled 201 in 2021/22.", ps)
    assert not _blocked(f"{_nm(4)} visits totalled 104 in 2020/21.", ps)
    assert _blocked(f"{_nm(1)} visits totalled 101 in 2021/22.", ps)


def test_long_table_40plus_rows_is_split_between_rows_with_header_repeated():
    rows = [["Ward", "2020/21", "2021/22", "Notes"]] + [[_nm(i), str(300 + i), str(400 + i), "ok"] for i in range(70)]
    ps = _passages(_docx(lambda d: _table(d, rows)))
    assert len(ps) >= 2
    for p in ps:
        assert p.text.startswith("| Ward | 2020/21 | 2021/22 | Notes |\n| --- | --- | --- | --- |")
        assert pt.read(p.text).unreadable == [] and all(len(l.split("|")) == 6 for l in p.text.splitlines())
    for i in (5, 20, 41, 50, 69):
        assert not _blocked(f"{_nm(i)} visits totalled {400 + i} in 2021/22.", ps), i
    assert _blocked(f"{_nm(20)} visits totalled 320 in 2021/22.", ps)


def test_very_long_table_split_in_worker_keeps_whole_rows():
    rows = [["Ward", "2020/21", "2021/22"]] + [[f"Ward number {i} with a long descriptive label", str(300 + i), str(400 + i)] for i in range(400)]
    pages = _parse(_docx(lambda d: _table(d, rows))).pages
    assert len(pages) > 1
    for p in pages:
        for blk in p["text"].split("\n\n"):
            assert blk.startswith("| Ward | 2020/21 | 2021/22 |\n| --- |")


def test_s01_q23_no_false_limit_mismatch_from_next_row():
    """Held-out key item S01 2.3 (true limit 400): the next row (2.4) states 'no more than 100 words'; it must not leak into 2.3's window."""
    import pathlib
    from app.tender.extract import check_item, stated_word_limit
    root = pathlib.Path(__file__).resolve().parents[2].parent
    data = (root / "demo-data" / "packs" / "S01-cleaning-civic-offices-conveniences.docx").read_bytes()
    pages = {i: p["text"] for i, p in enumerate(_parse(data).pages, start=1)}
    page = next(t for t in pages.values() if "TUPE transfer" in t)
    quote = "Explain how you will manage the TUPE transfer"
    assert stated_word_limit(page, quote) in (None, 400)
    item = {"source_page": next(i for i, t in pages.items() if t is page), "source_quote": quote, "word_limit": 400, "page_limit": None}
    assert "limit_mismatch" not in check_item(item, pages)[1]
