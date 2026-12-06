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


def test_merged_cell_written_once_not_by_text():
    def build(d):
        t = _table(d, [["Title", "", ""], ["a", "1", "1"]])
        t.cell(0, 0).merge(t.cell(0, 2))  # one cell spanning three columns
        t.cell(1, 1).text = "1"
        t.cell(1, 2).text = "1"  # two distinct cells with identical text must both stay
    out = _text(_docx(build))
    assert out == "| Title |\n| --- |\n| a | 1 | 1 |"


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
