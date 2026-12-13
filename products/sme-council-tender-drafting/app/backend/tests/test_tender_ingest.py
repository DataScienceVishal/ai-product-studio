"""S2: upload limits, sniffing, parse worker refusals, evidence chunking, numbering and retrieval (T-186)."""
import io
import os
import sys
import tempfile
import uuid

import re

import pytest
from sqlalchemy import select, text

from app.errors import AppError
from app.models import Tenant
from app.tender import ingest
from app.tender.chunking import chunk_pages
from app.tender.evidence import must_have_tokens, search_evidence
from app.tender.service import ensure_requirement_document
from app.tender_models import (DocumentPage, EvidenceCounter, EvidenceItem, Requirement, SourceDocument, TenderPack)

from . import tender_files as tf
from .conftest import sign_up, verify_email


@pytest.fixture
def client(new_client, outbox):
    c = new_client()
    sign_up(c)
    verify_email(c, outbox)
    return c


@pytest.fixture
def db(app):
    s = app.state.db.sessions()
    yield s
    s.close()


def up(client, url, data, name="f.pdf", **form):
    return client.post(url, files={"file": (name, io.BytesIO(data), "application/octet-stream")}, data=form)


def make_pack(client, title="Cleaning tender"):
    r = client.post("/api/packs", json={"title": title})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def tender_url(pid):
    return f"/api/packs/{pid}/documents"


# ---------- limits and sniffing ----------

def test_upload_routes_get_15mb_and_others_keep_1mb(client, settings):
    pid = make_pack(client)
    big = b"%PDF-" + b"x" * (settings.upload_max_bytes + 10)
    r = up(client, tender_url(pid), big)
    assert r.status_code == 413 and r.json()["error"] == "too_large"
    # a 2 MB upload is past the starter's 1 MB cap but under the upload cap: reaches the parser (refused as unreadable, not 413)
    r = up(client, tender_url(pid), b"%PDF-" + b"x" * 2_000_000)
    assert r.status_code == 422 and r.json()["error"] == "parse_failed"
    # other routes still stop at 1 MB
    r = client.post("/api/packs", json={"title": "x", "buyer": "y" * 1_100_000})
    assert r.status_code == 413
    r = up(client, "/api/evidence/documents", b"x" * (settings.upload_max_bytes + 10), "a.txt")
    assert r.status_code == 413


def test_sniff_by_magic_bytes_not_extension(client):
    pid = make_pack(client)
    # a PDF named .docx parses as a PDF; a text file named .pdf is refused for a tender
    pdf = tf.pdf([["Section One Scope"] + tf.wrap(tf.words(80))])
    r = up(client, tender_url(pid), pdf, "tender.docx")
    assert r.status_code == 201 and r.json()["mime"] == "application/pdf"
    r = up(client, tender_url(pid), b"plain text " * 40, "t.pdf")
    assert r.status_code == 415 and r.json()["error"] == "unsupported_tender_type"
    r = up(client, tender_url(pid), b"\x89PNG\r\n\x1a\n" + b"\x00" * 100, "t.pdf")
    assert r.status_code == 415 and r.json()["error"] == "unsupported_type"


def test_txt_accepted_for_evidence_only_and_strict(client):
    body = ("Quality Policy\n\n" + tf.words(150) + "\n\nEnvironment\n\n" + tf.words(150)).encode()
    r = up(client, "/api/evidence/documents", body, "policy.txt", category="policy")
    assert r.status_code == 201, r.text
    assert r.json()["page_mode"] == "text_block" and r.json()["passages"] >= 1
    r = up(client, "/api/evidence/documents", b"caf\xe9 " * 100, "latin.txt")  # not UTF-8
    assert r.status_code == 415 and r.json()["error"] == "unsupported_type"
    r = up(client, "/api/evidence/documents", b"abc\x00def " * 50, "nul.txt")
    assert r.status_code == 415
    r = up(client, "/api/evidence/documents", body, "p.txt", category="nonsense")
    assert r.status_code == 422


def test_markdown_accepted_for_evidence_like_txt_and_not_for_tenders(client):
    """T-442 F-1: .md is plain UTF-8 text through the same sniff, parse worker and caps as .txt (the type is by bytes, not name)."""
    body = ("# Quality Policy\n\n" + tf.words(150) + "\n\n## Environment\n\n- " + tf.words(100) + "\n").encode()
    r = up(client, "/api/evidence/documents", body, "policy.md", category="policy")
    assert r.status_code == 201, r.text
    assert r.json()["filename"] == "policy.md" and r.json()["page_mode"] == "text_block" and r.json()["passages"] >= 1
    assert r.json()["mime"] == "text/plain"
    r = up(client, "/api/evidence/documents", body, "policy-copy.md")
    assert r.status_code == 409 and r.json()["error"] == "duplicate_document"
    r = up(client, "/api/evidence/documents", b"caf\xe9 " * 100, "latin.md")
    assert r.status_code == 415 and r.json()["error"] == "unsupported_type"
    r = up(client, "/api/evidence/documents", b"# T\n\nabc\x00def " * 50, "nul.md")
    assert r.status_code == 415 and r.json()["error"] == "unsupported_type"
    r = up(client, "/api/evidence/documents", b"\x89PNG\r\n\x1a\n" + b"\x00" * 100, "fake.md")
    assert r.status_code == 415
    r = up(client, "/api/evidence/documents", b"  \n\n  ", "blank.md")
    assert r.status_code == 422 and r.json()["error"] == "no_text"
    pid = make_pack(client)
    r = up(client, tender_url(pid), b"# Tender\n\n" + body, "tender.md")  # tenders stay PDF or Word only
    assert r.status_code == 415 and r.json()["error"] == "unsupported_tender_type"


def test_filename_is_sanitised(client):
    r = up(client, "/api/evidence/documents", ("Policy words here. " * 20).encode(), "../../etc/passwd.txt")
    assert r.status_code == 201 and r.json()["filename"] == "passwd.txt"
    assert ingest.clean_filename("..\\..\\a/pa\x01ss.txt") == "pass.txt" and ingest.clean_filename("\x00") == "document"
    assert "/" not in r.json()["filename"] and ".." not in r.json()["filename"]


# ---------- refusals ----------

@pytest.mark.parametrize("make,code,status", [
    (lambda: tf.encrypted_pdf(), "encrypted", 422),
    (lambda: tf.OLE_BYTES, "encrypted", 422),
    (lambda: tf.docm_bytes(), "macro_file", 422),
    (lambda: tf.zip_bomb_bytes(), "zip_bomb", 422),
    (lambda: tf.many_entries_bytes(), "zip_bomb", 422),
    (lambda: tf.xxe_docx(), "xml_entities", 422),
    (lambda: tf.xxe_utf16_docx(), "xml_entities", 422),
    (lambda: tf.xxe_odd_part_docx(), "xml_entities", 422),
    (lambda: tf.renamed_macro_docx(), "macro_file", 422),
    (lambda: tf.image_only_pdf(), "image_only", 422),
    (lambda: b"%PDF-1.4\nthis is not a real pdf", "parse_failed", 422),
    (lambda: b"PK\x03\x04 not really a zip", "unsupported_type", 415),
])
def test_refusals_for_tender_and_evidence(client, make, code, status):
    data = make()
    pid = make_pack(client)
    for url, form in ((tender_url(pid), {}), ("/api/evidence/documents", {"category": "policy"})):
        r = up(client, url, data, "bad.bin", **form)
        assert r.status_code == status and r.json()["error"] == code, (url, r.text)
    assert client.get("/livez").status_code == 200  # server still up
    assert client.get("/api/evidence/documents").json()["documents"] == []  # nothing stored


def test_tender_with_one_image_only_page_refused_but_not_evidence(client):
    data = tf.pdf([["Scope " + w for w in tf.wrap(tf.words(60), 60)], ["x"]])  # page 2 has under 30 characters
    pid = make_pack(client)
    r = up(client, tender_url(pid), data)
    assert r.status_code == 422 and r.json()["error"] == "image_only"
    r = up(client, "/api/evidence/documents", data, category="policy")
    assert r.status_code == 201


def test_page_cap_per_file(client):
    data = tf.pdf([[f"Page {i} " + "word " * 20] for i in range(61)])
    r = up(client, tender_url(make_pack(client)), data)
    assert r.status_code == 422 and r.json()["error"] == "too_many_pages"


def test_xxe_entity_is_not_expanded_by_python_docx_parser():
    from docx.oxml import parse_xml
    el = parse_xml(b'<?xml version="1.0"?><!DOCTYPE d [<!ENTITY x SYSTEM "file:///etc/hostname">]>'
                   b'<w:t xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">a&x;b</w:t>')
    host = open("/etc/hostname").read().strip() if os.path.exists("/etc/hostname") else "\0none"
    assert host not in (el.text or "")


def test_worker_gets_empty_environment_and_no_path_to_the_upload(monkeypatch):
    seen = {}
    real = ingest.subprocess.Popen

    def spy(cmd, **kw):
        seen["env"], seen["cmd"], seen["cwd"] = kw["env"], cmd, kw["cwd"]
        seen["stdin"] = kw["stdin"]
        return real(cmd, **kw)
    monkeypatch.setattr(ingest.subprocess, "Popen", spy)
    monkeypatch.setenv("DATABASE_URL", "postgresql://secret")
    parsed = ingest.parse_upload(tf.pdf([["Hello tender world, this page has enough text to count."]]),
                                 allow_text=False, max_pages=60)
    assert seen["env"] == {} and seen["cmd"][1] == "-I" and os.path.isabs(seen["cmd"][2])
    # no file path in argv: the only path is the worker script itself, and nothing carries the upload's name
    assert seen["cmd"][2] == ingest.WORKER and all("tender-parse" not in str(a) for a in seen["cmd"][3:])
    assert all(not os.path.isabs(str(a)) for a in seen["cmd"][3:])
    assert seen["cmd"][3:] == ["pdf", "60", "20000", "1500000"]
    assert seen["cwd"] == "/"
    assert parsed.pages[0]["text"].startswith("Hello tender world")


def test_worker_timeout_is_parse_failed_not_500(monkeypatch, tmp_path):
    sleeper = tmp_path / "sleeper.py"
    sleeper.write_text("import time\ntime.sleep(30)\n")
    monkeypatch.setattr(ingest, "WORKER", str(sleeper))
    monkeypatch.setattr(ingest, "WALL_TIMEOUT_SECONDS", 0.5)
    with pytest.raises(ingest.Refused) as e:
        ingest.parse_upload(tf.pdf([["Hello tender world, this page has enough text to count."]]), allow_text=False, max_pages=60)
    assert e.value.code == "parse_failed"


# ---------- documents, pages ----------

def test_pdf_pages_are_numbered_and_stored(client, db):
    pid = make_pack(client)
    data = tf.pdf([[f"Page {n} unique marker{n} " + "alpha beta gamma delta " * 3] for n in (1, 2, 3)])
    r = up(client, tender_url(pid), data, "Tender.pdf")
    assert r.status_code == 201 and r.json()["page_count"] == 3 and r.json()["page_mode"] == "pdf_page"
    pages = db.scalars(select(DocumentPage).order_by(DocumentPage.page_no)).all()
    assert [p.page_no for p in pages] == [1, 2, 3]
    assert all(f"marker{p.page_no}" in p.text and not p.image_only for p in pages)
    doc = db.scalar(select(SourceDocument))
    assert doc.created_by is not None and doc.size_bytes == len(data) and len(doc.sha256) == 64


def test_docx_with_page_breaks_and_without(client, db):
    pid = make_pack(client)
    paras = [("Section A", "Heading 1"), (tf.words(40, "alpha"), None), ("Section B", "Heading 1"), (tf.words(40, "beta"), None)]
    r = up(client, tender_url(pid), tf.docx_bytes(paras, page_break_after={1}), "a.docx")
    assert r.status_code == 201 and r.json()["page_mode"] == "docx_break" and r.json()["page_count"] == 2
    r = up(client, tender_url(pid), tf.docx_bytes(paras + [("extra", None)]), "b.docx")
    assert r.status_code == 201 and r.json()["page_mode"] == "docx_block" and r.json()["page_count"] == 1


def test_duplicate_sha_refused_per_tenant_but_not_across(client, new_client):
    data = tf.pdf([["A policy page with enough words to count as text. " * 2]])
    assert up(client, "/api/evidence/documents", data, category="policy").status_code == 201
    r = up(client, "/api/evidence/documents", data, category="policy")
    assert r.status_code == 409 and r.json()["error"] == "duplicate_document"
    other = new_client(); sign_up(other, email="b@other.test", company="Other")
    assert up(other, "/api/evidence/documents", data, category="policy").status_code == 201


def test_pack_size_and_rate_and_pages_per_day_limits(new_client, app, settings):
    app.state.settings.upload_max_pack_bytes = 3000
    c = new_client(); sign_up(c)
    pid = make_pack(c)
    d1 = tf.pdf([["First tender document with plenty of selectable text. " * 3]])
    assert up(c, tender_url(pid), d1).status_code == 201
    d2 = tf.pdf([["Second tender document with plenty of selectable text. " * 3]]) + b"\n%" + b"x" * 3000
    r = up(c, tender_url(pid), d2)
    assert r.status_code == 413 and r.json()["error"] == "pack_too_large"
    app.state.settings.upload_max_pack_bytes = 10**8
    app.state.settings.upload_pages_per_day = 2
    d3 = tf.pdf([["Third doc " * 8], ["page two text " * 8]])
    r = up(c, tender_url(pid), d3)
    assert r.status_code == 429 and r.json()["error"] == "page_limit"
    app.state.settings.upload_pages_per_day = 1000
    app.state.settings.uploads_per_hour = 2
    r = up(c, tender_url(pid), tf.pdf([["Fourth doc " * 9]]))  # second upload this hour (first was d1, d2 and d3 counted too)
    assert r.status_code == 429 and r.json()["error"] == "upload_rate_limited"
    assert "2 tender uploads an hour" in r.json()["message"] and "minute" in r.json()["message"]


def _ev(n):
    return ("Heading One\n\n" + tf.words(150, f"evrate{n}")).encode()


def test_evidence_and_tender_upload_buckets_are_separate(new_client, app):
    app.state.settings.uploads_per_hour = 1
    app.state.settings.evidence_uploads_per_hour = 3
    c = new_client(); sign_up(c)
    pid = make_pack(c)
    assert up(c, tender_url(pid), tf.pdf([["First tender document with plenty of selectable text. " * 3]])).status_code == 201
    # tender bucket exhausted, evidence still flows
    for n in range(3):
        assert up(c, "/api/evidence/documents", _ev(n), f"e{n}.txt").status_code == 201
    r = up(c, tender_url(pid), tf.pdf([["Second tender document, different text entirely. " * 3]]))
    assert r.status_code == 429 and r.json()["error"] == "upload_rate_limited"
    # and the other way round: evidence bucket exhausted is its own refusal
    r = up(c, "/api/evidence/documents", _ev(99), "e99.txt")
    assert r.status_code == 429 and r.json()["error"] == "upload_rate_limited"
    assert "limit of 3 evidence uploads an hour" in r.json()["message"]


def test_singular_noun_when_limit_is_one(app):
    app.state.limiter.check_upload_hourly("t441-one", 1, "evidence uploads")
    with pytest.raises(AppError) as ei:
        app.state.limiter.check_upload_hourly("t441-one", 1, "evidence uploads")
    assert "limit of 1 evidence upload an hour" in ei.value.message


def test_failed_parses_are_charged_and_refused_before_parsing(new_client, app, monkeypatch):
    app.state.settings.upload_failures_per_hour = 3
    c = new_client(); sign_up(c)
    parsed = []
    real = ingest.parse_upload
    monkeypatch.setattr(ingest, "parse_upload", lambda *a, **k: (parsed.append(1), real(*a, **k))[1])
    for n in range(3):
        r = up(c, "/api/evidence/documents", b"%PDF-1.4 junk " + str(n).encode(), f"bad{n}.pdf")
        assert r.status_code in (415, 422), r.text
    assert len(parsed) == 3
    r = up(c, "/api/evidence/documents", _ev(1), "good.txt")  # even a good file waits: the failed bucket is full
    assert r.status_code == 429 and r.json()["error"] == "upload_rate_limited"
    assert "3 failed uploads an hour" in r.json()["message"] and "Retry-After" in r.headers
    assert len(parsed) == 3  # refused before a parse slot was used


def test_successful_uploads_do_not_charge_the_failed_bucket(new_client, app):
    app.state.settings.upload_failures_per_hour = 1
    c = new_client(); sign_up(c)
    for n in range(3):
        assert up(c, "/api/evidence/documents", _ev(n), f"ok{n}.txt").status_code == 201


def test_over_daily_caps_refuses_before_parsing(new_client, app, monkeypatch):
    c = new_client(); sign_up(c)
    assert up(c, "/api/evidence/documents", _ev(1), "a.txt").status_code == 201
    parsed = []
    real = ingest.parse_upload
    monkeypatch.setattr(ingest, "parse_upload", lambda *a, **k: (parsed.append(1), real(*a, **k))[1])
    app.state.settings.upload_pages_per_day = 1  # one page already stored today: at the cap
    r = up(c, "/api/evidence/documents", _ev(2), "b.txt")
    assert r.status_code == 429 and r.json()["error"] == "page_limit" and not parsed
    app.state.settings.upload_pages_per_day = 100000
    app.state.settings.upload_chars_per_day = 1
    r = up(c, "/api/evidence/documents", _ev(3), "c.txt")
    assert r.status_code == 429 and r.json()["error"] == "char_limit" and not parsed


def test_evidence_upload_limit_refuses_at_limit_plus_one_with_clear_message(new_client, app):
    app.state.settings.evidence_uploads_per_hour = 2
    c = new_client(); sign_up(c)
    for n in range(2):
        assert up(c, "/api/evidence/documents", _ev(n), f"e{n}.txt").status_code == 201
    r = up(c, "/api/evidence/documents", _ev(5), "e5.txt")
    body = r.json()
    assert r.status_code == 429 and body["error"] == "upload_rate_limited"
    assert int(r.headers["Retry-After"]) >= 1
    m = re.search(r"limit of 2 evidence uploads an hour\. Try again in about (\d+) minutes?\.", body["message"])
    assert m and 1 <= int(m.group(1)) <= 60


def test_other_rate_limited_callers_keep_the_generic_message(app):
    import pytest as _p
    from app.errors import AppError
    lim = app.state.limiter
    lim.check("t441-generic", 1, 60.0)
    with _p.raises(AppError) as ei:
        lim.check("t441-generic", 1, 60.0)
    assert ei.value.code == "rate_limited" and "Too many attempts" in ei.value.message


# ---------- chunking and numbering ----------

def test_chunking_sizes_headings_and_pages():
    pages = [{"text": "Quality Policy\n" + "\n\n".join(tf.words(100, f"q{i}") for i in range(3)), "headings": []},
             {"text": "Environmental Policy\n" + tf.words(150), "headings": []}]
    ps = chunk_pages(pages)
    assert ps and all(len(p.text.split()) <= 410 for p in ps)
    assert ps[0].heading == "Quality Policy" and ps[0].page_from == 1
    assert ps[-1].heading == "Environmental Policy" and ps[-1].page_from == ps[-1].page_to == 2
    assert not any("Quality Policy" in p.text for p in ps if p.page_from == 2)
    big = chunk_pages([{"text": tf.words(1000), "headings": []}])
    assert len(big) >= 3 and all(len(p.text.split()) <= 400 for p in big)


def test_evidence_numbers_per_tenant_never_reused(client, new_client, db):
    d = lambda n: ("Heading One\n\n" + tf.words(150, f"doc{n}")).encode()
    r1 = up(client, "/api/evidence/documents", d(1), "a.txt")
    r2 = up(client, "/api/evidence/documents", d(2), "b.txt")
    assert r1.status_code == r2.status_code == 201
    nums = [n for (n,) in db.execute(select(EvidenceItem.display_no).order_by(EvidenceItem.display_no))]
    assert nums == list(range(1, len(nums) + 1)) and len(nums) >= 2
    first_doc = client.get("/api/evidence/documents").json()["documents"][0]["id"]
    assert client.delete(f"/api/documents/{first_doc}").status_code == 204
    r3 = up(client, "/api/evidence/documents", d(3), "c.txt")
    assert r3.status_code == 201
    db.expire_all()
    after = [n for (n,) in db.execute(select(EvidenceItem.display_no).where(EvidenceItem.deleted_at.is_(None))
                                      .order_by(EvidenceItem.display_no))]
    assert set(after).isdisjoint(set(nums[:1])) and max(after) > max(nums)  # numbers of the deleted document are not handed out again
    other = new_client(); sign_up(other, email="o@o.test", company="O")
    up(other, "/api/evidence/documents", d(9), "z.txt")
    db.expire_all()
    other_tenant = db.scalar(select(Tenant.id).where(Tenant.name == "O"))
    assert min(n for (n,) in db.execute(select(EvidenceItem.display_no).where(EvidenceItem.tenant_id == other_tenant))) == 1


def test_failed_upload_gives_numbers_back(client, db, monkeypatch):
    from app.routes import tender
    monkeypatch.setattr(tender, "chunk_pages", lambda pages: (_ for _ in ()).throw(RuntimeError("boom")))
    r = up(client, "/api/evidence/documents", ("Heading\n\n" + tf.words(150)).encode(), "a.txt")
    assert r.status_code == 500
    assert db.scalar(select(EvidenceCounter.next_no)) is None


# ---------- retrieval ----------

ISO9001 = "ISO 9001 Quality Management\n\n" + tf.words(130, "Our quality management system is certified to ISO 9001 and audited annually by an accredited body.")
ISO14001 = "ISO 14001 Environmental Management\n\n" + tf.words(130, "Our environmental management system is certified to ISO 14001 and covers waste, energy and emissions.")


def seed_iso(client):
    assert up(client, "/api/evidence/documents", ISO9001.encode(), "q.txt", category="accreditation").status_code == 201
    assert up(client, "/api/evidence/documents", ISO14001.encode(), "e.txt", category="accreditation").status_code == 201


def test_iso_14001_ranks_over_iso_9001(client):
    seed_iso(client)
    r = client.get("/api/evidence/search", params={"q": "Do you hold ISO 14001 accreditation?"})
    res = r.json()["results"]
    assert r.status_code == 200 and len(res) == 2  # OR query: the ISO 9001 passage still matches on "iso"
    assert "ISO 14001" in res[0]["text"] and res[0]["document"] == "e.txt" and res[0]["label"].startswith("E-")
    assert res[0]["score"] > res[1]["score"] + 0.5
    # a plain-word question still finds both and puts the quality passage first for a quality question
    res = client.get("/api/evidence/search", params={"q": "quality management system audited"}).json()["results"]
    assert "ISO 9001" in res[0]["text"]


def test_must_have_tokens():
    pats = [p.pattern for p, _, _ in must_have_tokens("Hold ISO14001, CHAS, Cyber Essentials and a 2023 audit? GDPR")]
    assert len(pats) >= 5
    kinds = {p.pattern: k for p, _, k in must_have_tokens("ISO14001 and CCTV in 2023")}
    assert sorted(kinds.values()) == ["code", "relative", "relative"]
    assert any(p.search("we hold ISO 14001") for p, _, _ in must_have_tokens("ISO14001"))


def test_top_8_with_at_most_3_per_document(client, db):
    for i in range(3):
        body = "\n\n".join(f"Safety Heading {i}{j}\n\n" + tf.words(125, f"scaffold safety training record{i}{j}") for j in range(5))
        assert up(client, "/api/evidence/documents", body.encode(), f"d{i}.txt").status_code == 201
    tid = db.scalar(select(Tenant.id))
    hits = search_evidence(db, tid, "scaffold safety training")
    assert len(hits) == 8
    from collections import Counter
    assert max(Counter(h.document_id for h in hits).values()) == 3


def test_rare_words_outrank_common_question_words(client, db):
    for i in range(6):
        body = f"Item {i}\n\nOur approach and arrangements for item {i}.".encode()
        assert up(client, "/api/evidence/documents", body, f"common{i}.txt").status_code == 201
    assert up(client, "/api/evidence/documents", b"Lone Heading\n\nGritting and salting of winter roads.", "rare.txt").status_code == 201
    tid = db.scalar(select(Tenant.id))
    hits = search_evidence(db, tid, "Describe your approach and arrangements for gritting", limit=3)
    assert hits and hits[0].document_name == "rare.txt" and 0 < hits[0].rank <= 1


def test_bm25_length_term_uses_distinct_lexemes_on_both_sides():
    from app.tender.evidence import _bm25, BM25_K1, BM25_B
    idf = {"gritt": 2.0}
    tv = "'gritt':1,2,3 'road':4"  # 3 positions of 'gritt', 2 distinct lexemes: length is 2, not 4
    tf, length = 3, 2
    for avg in (2.0, 4.0):
        want = 2.0 * tf * (BM25_K1 + 1) / (tf + BM25_K1 * (1 - BM25_B + BM25_B * length / avg))
        assert _bm25(tv, idf, avg) == pytest.approx(want)
    assert _bm25("'road':1", idf, 2.0) == 0.0


def test_a_passage_without_a_question_word_is_never_a_candidate(client, db):
    assert up(client, "/api/evidence/documents", b"Plan A\n\n" + tf.words(40, "transition handover plan weeks").encode(), "a.txt").status_code == 201
    assert up(client, "/api/evidence/documents", b"Other\n\n" + tf.words(40, "handover keys").encode(), "c.txt").status_code == 201
    tid = db.scalar(select(Tenant.id))
    assert [h.document_name for h in search_evidence(db, tid, "mobilisation plan")] == ["a.txt"]


def test_retrieval_floor_can_reject_a_weakly_related_pack(client, db):
    body = b"Gritting\n\nGritting and salting of winter roads with our fleet of gritters."
    assert up(client, "/api/evidence/documents", body, "g.txt").status_code == 201
    assert up(client, "/api/evidence/documents", b"Other\n\n" + tf.words(40, "catering menus kitchen").encode(), "o.txt").status_code == 201
    tid = db.scalar(select(Tenant.id))
    q = "Describe your gritting fleet, vetting of drivers, subcontractor management, social value and carbon reduction plans"
    weak = search_evidence(db, tid, q)
    assert weak and 0 < weak[0].rank < 0.3                      # one stray word is not a full-confidence hit
    assert search_evidence(db, tid, q, min_score=0.3) == []     # a floor above it gives "No evidence found"
    strong = search_evidence(db, tid, "gritting and salting of winter roads with our fleet of gritters")
    assert strong[0].rank > 0.5 and search_evidence(db, tid, "gritting salting roads fleet", min_score=0.3)


def test_df_is_per_tenant(client, new_client, db):
    for i in range(4):
        assert up(client, "/api/evidence/documents", f"Item {i}\n\nGritting salting plan {i} with extra filler words.".encode(), f"x{i}.txt").status_code == 201
    assert up(client, "/api/evidence/documents", b"Lone\n\nGritting only here. Our depot team runs the winter service from a single yard with its own stores.", "lone.txt").status_code == 201
    tid = db.scalar(select(Tenant.id))
    before = [(h.display_no, round(h.rank, 9)) for h in search_evidence(db, tid, "gritting salting")]
    other = new_client(); sign_up(other, email="b@b.test", company="B")
    for i in range(10):
        assert up(other, "/api/evidence/documents", f"Item {i}\n\nGritting salting plan {i}.".encode(), f"y{i}.txt").status_code == 201
    assert [(h.display_no, round(h.rank, 9)) for h in search_evidence(db, tid, "gritting salting")] == before


def test_no_cross_tenant_retrieval(client, new_client, db):
    seed_iso(client)
    other = new_client(); sign_up(other, email="b@b.test", company="B")
    assert other.get("/api/evidence/search", params={"q": "ISO 14001 environmental"}).json()["results"] == []
    # identical evidence in both tenants: each sees only its own E-numbers and documents
    seed_iso(other)
    mine = {r["id"] for r in client.get("/api/evidence/search", params={"q": "ISO 14001"}).json()["results"]}
    theirs = {r["id"] for r in other.get("/api/evidence/search", params={"q": "ISO 14001"}).json()["results"]}
    assert mine and theirs and not (mine & theirs)
    # the SQL itself carries the tenant: the function with tenant B's id returns none of A's rows
    ids = {str(i) for (i,) in db.execute(text("SELECT id FROM evidence_items"))}
    a = db.scalar(select(Tenant.id).where(Tenant.name == "Acme Ltd"))
    assert {str(h.id) for h in search_evidence(db, a, "ISO 14001")} == mine and mine <= ids


def test_deleted_documents_and_empty_queries_return_nothing(client, db):
    seed_iso(client)
    tid = db.scalar(select(Tenant.id))
    assert search_evidence(db, tid, "the of and") == [] and search_evidence(db, tid, "") == []
    for d in client.get("/api/evidence/documents").json()["documents"]:
        client.delete(f"/api/documents/{d['id']}")
    assert client.get("/api/evidence/search", params={"q": "ISO 14001"}).json()["results"] == []


def test_search_needs_sign_in(new_client):
    assert new_client().get("/api/evidence/search", params={"q": "x"}).status_code == 401


# ---------- T-197 leftovers ----------

def _req(db, tenant_id, pack_id, doc_id):
    r = Requirement(tenant_id=tenant_id, pack_id=pack_id, seq=1, kind="question", text="Q", source_document_id=doc_id)
    db.add(r); db.commit()
    return r


def test_delete_document_cited_by_requirement_is_409_then_works(client, db):
    pid = make_pack(client)
    doc = up(client, tender_url(pid), tf.pdf([["Tender questions text that is long enough. " * 3]])).json()
    tid = db.scalar(select(Tenant.id))
    req = _req(db, tid, uuid.UUID(pid), uuid.UUID(doc["id"]))
    r = client.delete(f"/api/documents/{doc['id']}")
    assert r.status_code == 409 and r.json()["error"] == "document_in_use"
    assert "requirements" in r.json()["message"].lower()
    assert client.get(f"/api/packs/{pid}/documents").json()["documents"][0]["id"] == doc["id"]
    db.delete(req); db.commit()
    assert client.delete(f"/api/documents/{doc['id']}").status_code == 204


def test_pack_delete_cascades_but_cross_pack_citation_gives_409(client, db):
    p1, p2 = make_pack(client, "One"), make_pack(client, "Two")
    d1 = up(client, tender_url(p1), tf.pdf([["Tender pack one text that is long enough. " * 3]])).json()
    tid = db.scalar(select(Tenant.id))
    own = up(client, tender_url(p2), tf.pdf([["Tender pack two text that is long enough. " * 3]])).json()
    _req(db, tid, uuid.UUID(p2), uuid.UUID(own["id"]))
    assert client.delete(f"/api/packs/{p2}").status_code == 204  # own requirements go with the pack
    _req(db, tid, uuid.UUID(p1), uuid.UUID(d1["id"]))
    p3 = make_pack(client, "Three")
    db.add(Requirement(tenant_id=tid, pack_id=uuid.UUID(p3), seq=1, kind="question", text="X",
                       source_document_id=uuid.UUID(d1["id"]))); db.commit()  # schema allows a cross-pack cite
    r = client.delete(f"/api/packs/{p1}")
    assert r.status_code == 409 and r.json()["error"] == "document_in_use"


def test_delete_other_tenants_document_is_404(client, new_client):
    doc = up(client, "/api/evidence/documents", ("Policy text " * 30).encode(), "a.txt").json()
    other = new_client(); sign_up(other, email="x@x.test", company="X")
    assert other.delete(f"/api/documents/{doc['id']}").status_code == 404
    assert other.delete(f"/api/packs/{uuid.uuid4()}").status_code == 404


def test_requirement_must_cite_a_document_of_its_own_pack(client, db):
    p1, p2 = make_pack(client, "One"), make_pack(client, "Two")
    d1 = uuid.UUID(up(client, tender_url(p1), tf.pdf([["Tender pack one text that is long enough. " * 3]])).json()["id"])
    ev = uuid.UUID(up(client, "/api/evidence/documents", ("Policy text " * 30).encode(), "a.txt").json()["id"])
    tid = db.scalar(select(Tenant.id))
    assert ensure_requirement_document(db, tid, uuid.UUID(p1), d1).id == d1
    assert ensure_requirement_document(db, tid, uuid.UUID(p1), None) is None
    for pack, doc in ((p2, d1), (p1, ev), (p1, uuid.uuid4())):
        with pytest.raises(AppError) as e:
            ensure_requirement_document(db, tid, uuid.UUID(pack), doc)
        assert e.value.status == 422 and e.value.code == "document_not_in_pack"


# ---------- T-186 review fixes: concurrency cap, transaction release, caps race ----------

def test_busy_refusal_when_parse_slots_are_full(app, new_client, monkeypatch):
    import threading
    ingest.configure(1)
    monkeypatch.setattr(ingest, "SLOT_WAIT_SECONDS", 0.2)
    entered, release = threading.Event(), threading.Event()
    real = ingest.run_worker

    def slow(kind, data, max_pages, *rest):
        entered.set()
        assert release.wait(20)
        return real(kind, data, max_pages, *rest)
    monkeypatch.setattr(ingest, "run_worker", slow)
    a, b = new_client(), new_client()
    sign_up(a, email="a@a.test", company="A"); sign_up(b, email="b@b.test", company="B")
    result = {}
    doc = ("Policy text here. " * 20).encode()
    t = threading.Thread(target=lambda: result.update(r=up(a, "/api/evidence/documents", doc, "a.txt")))
    t.start()
    assert entered.wait(20)
    r = up(b, "/api/evidence/documents", doc + b"2", "b.txt")  # a different tenant is refused too: the cap is process-wide
    assert r.status_code == 503 and r.json()["error"] == "busy"
    assert r.headers["retry-after"] == "5"
    release.set(); t.join(30)
    assert result["r"].status_code == 201
    assert up(b, "/api/evidence/documents", doc + b"2", "b.txt").status_code == 201  # slot free again


def test_no_connection_idle_in_transaction_while_parsing(client, db, monkeypatch):
    seen = {}
    real = ingest.run_worker

    def spy(kind, data, max_pages, *rest):
        db.rollback()
        seen["n"] = db.execute(text("SELECT count(*) FROM pg_stat_activity WHERE datname = current_database() "
                                    "AND state LIKE 'idle in transaction%' AND pid <> pg_backend_pid()")).scalar()
        db.rollback()
        return real(kind, data, max_pages, *rest)
    monkeypatch.setattr(ingest, "run_worker", spy)
    assert up(client, "/api/evidence/documents", ("Policy text here. " * 20).encode(), "a.txt").status_code == 201
    assert seen["n"] == 0


def test_caps_are_rechecked_under_the_tenant_lock(client, app, monkeypatch):
    """A parallel upload that lands between the early check and the write is still counted."""
    app.state.settings.upload_pages_per_day = 3
    real = ingest.run_worker
    sneaked = {}

    def sneak(kind, data, max_pages, *rest):
        if not sneaked:
            sneaked["r"] = None
            ingest._slots.release()  # the nested request needs the slot this one holds
            held = set(ingest._tenants_parsing)
            ingest._tenants_parsing.clear()  # ... and the per-tenant parse slot
            sneaked["r"] = up(client, "/api/evidence/documents", ("Other policy words. " * 20).encode(), "o.txt")
            ingest._slots.acquire()
            ingest._tenants_parsing.update(held)
        return real(kind, data, max_pages, *rest)
    monkeypatch.setattr(ingest, "run_worker", sneak)
    pages = lambda n: tf.pdf([[f"Page {i} " + "words here " * 8] for i in range(n)])
    r = up(client, "/api/evidence/documents", pages(3), "p.pdf")  # sneaked upload used 1 page, so 1 + 3 > 3
    assert sneaked["r"].status_code == 201 and r.status_code == 429 and r.json()["error"] == "page_limit"


def _seed_boost(client, docs):
    for name, body in docs.items():
        assert up(client, "/api/evidence/documents", body.encode(), name).status_code == 201


def test_an_acronym_passage_outranks_an_otherwise_equal_passage(client, db):
    filler = tf.words(30, "winter roads salting fleet depot")
    _seed_boost(client, {"plain.txt": f"Winter\n\n{filler}", "acr.txt": f"Winter\n\n{filler} Our CCTV monitoring."})
    tid = db.scalar(select(Tenant.id))
    hits = search_evidence(db, tid, "winter roads salting fleet depot CCTV")
    assert [h.document_name for h in hits][0] == "acr.txt"
    assert hits[0].score > hits[1].score


def test_a_strong_match_is_not_overtaken_by_a_weak_acronym_passage(client, db, monkeypatch):
    monkeypatch.setattr("app.tender.evidence.PRF_ENABLED", False)  # boost arithmetic is stated against the first-pass rank
    strong = "Gritting\n\nGritting and salting of winter roads with our fleet of gritters from the depot."
    weak = "Other\n\nThe depot also holds CCTV records for the yard." + " " + tf.words(30, "stores tea")
    _seed_boost(client, {"strong.txt": strong, "weak.txt": weak})
    tid = db.scalar(select(Tenant.id))
    hits = search_evidence(db, tid, "gritting and salting of winter roads with our fleet of gritters depot CCTV")
    by = {h.document_name: h for h in hits}
    assert hits[0].document_name == "strong.txt"
    assert by["weak.txt"].score - by["weak.txt"].rank == pytest.approx(0.25 * hits[0].rank)  # relative, not +0.25


def test_the_code_boost_still_beats_any_rank_and_is_not_scaled(client, db, monkeypatch):
    monkeypatch.setattr("app.tender.evidence.PRF_ENABLED", False)  # boost arithmetic is stated against the first-pass rank
    strong = "Gritting\n\nGritting and salting of winter roads with our fleet of gritters from the depot."
    code = "Cert\n\nWe hold ISO 14001 for the depot. " + tf.words(30, "stores tea")
    _seed_boost(client, {"strong.txt": strong, "code.txt": code})
    tid = db.scalar(select(Tenant.id))
    hits = search_evidence(db, tid, "gritting and salting of winter roads fleet of gritters depot ISO 14001")
    assert hits[0].document_name == "code.txt"
    assert hits[0].score - hits[0].rank == pytest.approx(1.0)


_STRONG = "Gritting\n\nGritting and salting of winter roads with our fleet of gritters from the depot."


def test_four_acronyms_in_a_weak_passage_do_not_overtake_a_clearly_stronger_one(client, db, monkeypatch):
    monkeypatch.setattr("app.tender.evidence.PRF_ENABLED", False)  # boost arithmetic is stated against the first-pass rank
    weak = "Other\n\nThe depot holds CCTV, GPS, RFID and CRM records. " + tf.words(30, "stores tea")
    _seed_boost(client, {"strong.txt": _STRONG, "weak.txt": weak})
    tid = db.scalar(select(Tenant.id))
    hits = search_evidence(db, tid, "gritting and salting of winter roads with our fleet of gritters depot CCTV GPS RFID CRM")
    by = {h.document_name: h for h in hits}
    assert hits[0].document_name == "strong.txt"
    assert by["weak.txt"].score - by["weak.txt"].rank == pytest.approx(0.25 * hits[0].rank)  # capped at one token's worth


def test_the_boost_of_three_tokens_is_exactly_a_quarter_of_the_best_rank(client, db, monkeypatch):
    monkeypatch.setattr("app.tender.evidence.PRF_ENABLED", False)  # boost arithmetic is stated against the first-pass rank
    weak = "Other\n\nThe depot holds CCTV, GPS and RFID records. " + tf.words(30, "stores tea")
    _seed_boost(client, {"strong.txt": _STRONG, "weak.txt": weak})
    tid = db.scalar(select(Tenant.id))
    hits = search_evidence(db, tid, "gritting and salting of winter roads with our fleet of gritters depot CCTV GPS RFID")
    best = max(h.rank for h in hits)
    weak_hit = next(h for h in hits if h.document_name == "weak.txt")
    assert weak_hit.score - weak_hit.rank == pytest.approx(0.25 * best)


def test_the_floor_tests_rank_so_a_relative_boost_cannot_lift_a_weak_hit_over_it(client, db):
    weak = "Other\n\nThe depot holds CCTV records. " + tf.words(30, "stores tea")
    _seed_boost(client, {"weak.txt": weak})
    tid = db.scalar(select(Tenant.id))
    q = "Describe your CCTV, vetting of drivers, subcontractor management, social value and carbon reduction plans depot"
    h = search_evidence(db, tid, q)[0]
    floor = (h.rank + h.score) / 2
    assert h.rank < floor < h.score                              # the boost alone would clear this floor
    assert search_evidence(db, tid, q, min_score=floor) == []


def test_a_weak_hit_with_a_code_match_passes_the_floor(client, db):
    weak = "Cert\n\nWe hold ISO 14001 for the depot. " + tf.words(30, "stores tea")
    _seed_boost(client, {"code.txt": weak})
    tid = db.scalar(select(Tenant.id))
    q = "Describe your ISO 14001, vetting of drivers, subcontractor management, social value and carbon reduction plans"
    h = search_evidence(db, tid, q)[0]
    assert h.rank < 0.3
    assert [x.document_name for x in search_evidence(db, tid, q, min_score=0.3)] == ["code.txt"]


# ---- T-216 slice 4: RM3 pseudo-relevance feedback (DESIGN 4.2) ----

def _prf_library(client):
    docs = {
        "top1.txt": "Winter A\n\nGritting of roads uses brine and a spreader fitted to each gritter before the frost.",
        "top2.txt": "Winter B\n\nGritting plan: brine tanks and the spreader calibration are checked before every gritting run.",
        "plain.txt": "Plain\n\nGritting is one of our services. We also run a canteen, a library and a swimming pool for staff.",
        "brine.txt": "Brine\n\nGritting crews fill the brine tank and test the spreader nozzles before frost.",
    }
    for name, body in docs.items():
        assert up(client, "/api/evidence/documents", body.encode(), name).status_code == 201


def _ranked(db, tid, q, **kw):
    return [(h.document_name, round(h.rank, 9), round(h.score, 9)) for h in search_evidence(db, tid, q, **kw)]


def test_prf_off_is_the_first_pass_ranking_exactly(client, db, monkeypatch):
    import app.tender.evidence as ev
    _prf_library(client)
    tid = db.scalar(select(Tenant.id))
    monkeypatch.setattr(ev, "PRF_ENABLED", False)
    off = _ranked(db, tid, "gritting")
    assert off and all(rank == score for _, rank, score in off)       # no boost, no second pass: score is the first-pass rank
    assert [r for _, r, _ in off] == sorted((r for _, r, _ in off), reverse=True)


def test_prf_is_deterministic_and_keeps_rank_as_first_pass(client, db, monkeypatch):
    import app.tender.evidence as ev
    _prf_library(client)
    tid = db.scalar(select(Tenant.id))
    monkeypatch.setattr(ev, "PRF_ENABLED", False)
    off = {n: r for n, r, _ in _ranked(db, tid, "gritting")}
    monkeypatch.setattr(ev, "PRF_ENABLED", True)
    a = _ranked(db, tid, "gritting")
    assert a == _ranked(db, tid, "gritting")
    assert {n: r for n, r, _ in a} == off                              # Hit.rank (what the floor tests) is the first-pass value
    assert all(0 < s < 1 for _, _, s in a)


def test_prf_rewards_passages_that_share_terms_with_the_top_passages(client, db, monkeypatch):
    import app.tender.evidence as ev
    _prf_library(client)
    tid = db.scalar(select(Tenant.id))
    monkeypatch.setattr(ev, "PRF_ENABLED", True)
    names = [n for n, _, _ in _ranked(db, tid, "gritting")]
    assert names.index("plain.txt") == len(names) - 1                  # shares only the query word with the feedback passages


def test_prf_floor_and_code_semantics_unchanged(client, db, monkeypatch):
    import app.tender.evidence as ev
    _prf_library(client)
    seed_iso(client)
    tid = db.scalar(select(Tenant.id))
    for on in (False, True):
        monkeypatch.setattr(ev, "PRF_ENABLED", on)
        assert search_evidence(db, tid, "gritting brine", min_score=0.99) == []        # a floor above every first-pass rank
        hits = search_evidence(db, tid, "ISO 14001 gritting", min_score=0.99)
        assert hits and all(re.search(r"ISO\s?14001", h.heading + " " + h.text) for h in hits)  # only code matches pass the floor
        top = search_evidence(db, tid, "ISO 14001 environmental gritting")
        assert top and re.search(r"ISO\s?14001", top[0].heading + " " + top[0].text)    # code +1.0 still wins


def test_prf_does_not_see_another_tenant(client, new_client, db, monkeypatch):
    import app.tender.evidence as ev
    monkeypatch.setattr(ev, "PRF_ENABLED", True)
    _prf_library(client)
    tid = db.scalar(select(Tenant.id))
    before = _ranked(db, tid, "gritting")
    other = new_client(); sign_up(other, email="c@c.test", company="C")
    for i in range(6):
        assert up(other, "/api/evidence/documents", f"Item {i}\n\nGritting with salt, scrapers, shovels and snow ploughs number {i}.".encode(), f"z{i}.txt").status_code == 201
    assert _ranked(db, tid, "gritting") == before
    other_tid = db.scalar(select(Tenant.id).where(Tenant.name == "C"))
    assert all(n.startswith("z") for n, _, _ in _ranked(db, other_tid, "gritting"))


def test_prf_weights_are_a_normalised_capped_query_model():
    from app.tender.evidence import _prf_weights, PRF_FB_TERMS, PRF_ORIG_WEIGHT
    tvs = [("'gritt':1 " + " ".join(f"'t{i}':2" for i in range(30)), 0.4), ("'gritt':1,3 'brine':2", 0.2)]
    own = ["gritt", "road"]
    idf = {"gritt": 1.0, "road": 2.0}
    calls = []
    def df_of(lexes):
        calls.append(sorted(lexes)); return {t: 1.5 for t in lexes}
    q, idf_all = _prf_weights(tvs, own, idf, df_of, 10.0)
    assert sum(q.values()) == pytest.approx(1.0)
    assert q["road"] >= PRF_ORIG_WEIGHT / 2 and len(q) <= len(own) + PRF_FB_TERMS
    assert all(t in idf_all for t in q) and "gritt" not in calls[0]
    assert (q, idf_all) == _prf_weights(tvs, own, idf, df_of, 10.0)    # deterministic (ties broken by lexeme)
    assert _prf_weights([], own, idf, df_of, 10.0)[0] == {}


def test_prf_parameters_are_the_a_priori_defaults():
    import app.tender.evidence as ev
    assert (ev.PRF_FB_DOCS, ev.PRF_FB_TERMS, ev.PRF_ORIG_WEIGHT) == (10, 10, 0.5)


# ---------- T-251: character caps, evidence library cap, per-tenant slot, worker output, zip names ----------

def dense_pdf(chars: int) -> bytes:
    """One page whose single FlateDecode content stream draws one `chars`-long string: a few hundred bytes on disk."""
    import zlib
    stream = zlib.compress(b"BT /F1 6 Tf 10 800 Td (" + b"a " * (chars // 2) + b") Tj ET", 9)
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
            b"/Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(stream) + stream + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offsets = b"%PDF-1.4\n", []
    for i, body in enumerate(objs, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    return out + b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)


def test_dense_pdf_is_refused_through_the_real_worker(client):
    data = dense_pdf(400_000)
    assert len(data) < 5000
    pid = make_pack(client)
    r = up(client, tender_url(pid), data)
    assert r.status_code == 422 and r.json()["error"] == "page_too_dense"
    assert "more text than a normal page" in r.json()["message"]


def test_a_normal_dense_page_under_the_cap_is_accepted(client):
    assert up(client, tender_url(make_pack(client)), dense_pdf(10_000)).status_code == 201


def test_file_char_cap(client, app):
    app.state.settings.upload_max_file_chars = 5000
    app.state.settings.upload_max_page_chars = 4000
    data = tf.pdf([[f"Page {i} " + "words here " * 40] for i in range(20)])  # about 450 chars a page, 9000 in all
    r = up(client, "/api/evidence/documents", data, "p.pdf")
    assert r.status_code == 422 and r.json()["error"] == "file_too_dense"


def test_text_file_with_a_huge_paragraph_is_split_not_refused(client):
    r = up(client, "/api/evidence/documents", ("word " * 6000).encode(), "big.txt")
    assert r.status_code == 201 and r.json()["page_count"] > 1


def test_txt_with_single_newlines_and_no_blank_lines_is_accepted(client):
    body = "\n".join(f"Line {i} of our policy statement covering safe working." for i in range(560)).encode()
    assert 30_000 < len(body) < 40_000
    r = up(client, "/api/evidence/documents", body, "lines.txt")
    assert r.status_code == 201 and r.json()["page_count"] >= 2


def test_docx_with_one_cover_break_then_300_paragraphs_is_accepted(client):
    import docx
    d = docx.Document()
    d.add_heading("Invitation to tender", 0)
    d.add_page_break()
    for i in range(300):
        d.add_paragraph(f"Requirement {i}: the supplier shall describe how it delivers the cleaning service safely, "
                        "on time and to the stated specification, with named supervisors and records. " * 2)
    buf = io.BytesIO()
    d.save(buf)
    r = up(client, tender_url(make_pack(client)), buf.getvalue(), "itt.docx")
    assert r.status_code == 201 and r.json()["page_count"] > 2, r.text


def test_evidence_library_total_cap(client, app):
    app.state.settings.upload_max_evidence_chars = 1500
    doc = lambda n: (f"Policy {n} " + "text here " * 60).encode()  # about 600 chars
    assert up(client, "/api/evidence/documents", doc(1), "a.txt").status_code == 201
    assert up(client, "/api/evidence/documents", doc(2), "b.txt").status_code == 201
    r = up(client, "/api/evidence/documents", doc(3), "c.txt")
    assert r.status_code == 413 and r.json()["error"] == "evidence_library_full"
    app.state.settings.upload_max_evidence_chars = 10**7
    app.state.settings.upload_max_evidence_bytes = 1200
    r = up(client, "/api/evidence/documents", doc(4), "d.txt")
    assert r.status_code == 413 and r.json()["error"] == "evidence_library_full"


def test_daily_character_quota(client, app):
    app.state.settings.upload_chars_per_day = 1500
    doc = lambda n: (f"Policy {n} " + "text here " * 60).encode()
    assert up(client, "/api/evidence/documents", doc(1), "a.txt").status_code == 201
    assert up(client, "/api/evidence/documents", doc(2), "b.txt").status_code == 201
    r = up(client, "/api/evidence/documents", doc(3), "c.txt")
    assert r.status_code == 429 and r.json()["error"] == "char_limit"


def test_one_parse_per_tenant_but_other_tenants_queue_briefly(app, new_client, monkeypatch):
    import threading
    ingest.configure(2)
    entered, release = threading.Event(), threading.Event()
    real = ingest.run_worker

    def slow(kind, data, max_pages, *rest):
        entered.set()
        assert release.wait(20)
        return real(kind, data, max_pages, *rest)
    monkeypatch.setattr(ingest, "run_worker", slow)
    a = new_client()
    sign_up(a, email="a@a.test", company="A")
    result = {}
    doc = ("Policy text here. " * 20).encode()
    t = threading.Thread(target=lambda: result.update(r=up(a, "/api/evidence/documents", doc, "a.txt")))
    t.start()
    assert entered.wait(20)
    r = up(a, "/api/evidence/documents", doc + b"2", "b.txt")  # the same tenant, although a global slot is free
    assert r.status_code == 503 and r.json()["error"] == "tenant_busy" and "One of your files" in r.json()["message"]
    assert r.headers["retry-after"] == "30"
    release.set(); t.join(30)
    assert result["r"].status_code == 201
    assert not ingest._tenants_parsing
    ingest.configure(1)


def test_global_slot_wait_is_a_short_queue_not_an_instant_refusal(monkeypatch):
    import threading
    ingest.configure(1)
    monkeypatch.setattr(ingest, "SLOT_WAIT_SECONDS", 3.0)
    ingest._slots.acquire()
    threading.Timer(0.3, ingest._slots.release).start()
    parsed = ingest.parse_upload(("Policy text here. " * 20).encode(), allow_text=True, max_pages=60, tenant_id=uuid.uuid4())
    assert parsed.pages


def test_worker_output_over_the_limit_kills_the_worker(monkeypatch, tmp_path):
    flood = tmp_path / "flood.py"
    flood.write_text("import sys\nwhile True:\n    sys.stdout.write('x' * 1048576)\n    sys.stdout.flush()\n")
    monkeypatch.setattr(ingest, "WORKER", str(flood))
    monkeypatch.setattr(ingest, "MAX_WORKER_OUTPUT", 3 * 1024 * 1024)
    started = {}
    real = ingest.subprocess.Popen

    def spy(*a, **k):
        started["p"] = real(*a, **k)
        return started["p"]
    monkeypatch.setattr(ingest.subprocess, "Popen", spy)
    import time
    t0 = time.time()
    assert ingest.run_worker("txt", b"hello", 60) == {"ok": False, "code": "parse_failed"}
    assert time.time() - t0 < 10 and started["p"].poll() is not None  # killed long before the 45 s wall clock


def _zip_with(entries) -> str:
    import warnings, zipfile
    path = tempfile.mkstemp(suffix=".docx")[1]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # zipfile warns about duplicate names
        with zipfile.ZipFile(path, "w") as zf:
            for name, body in entries:
                zf.writestr(name, body)
    return path


def test_zip_with_duplicate_entry_names_is_refused():
    from app.tender import parse_worker as pw
    clean = ("word/document.xml", b"<w:document/>")
    path = _zip_with([clean, ("word/document.xml", b"<!DOCTYPE x [<!ENTITY a 'b'>]><w:document/>")])
    with pytest.raises(pw.Refuse) as e:
        pw.check_zip(path)
    assert e.value.code == "unsupported_type"
    pw.check_zip(_zip_with([clean]))  # a normal one still passes


# --- T-260: Word and text pages are counted by characters (ceil(chars / 4000)), PDF pages stay physical ---

def test_quota_fallback_by_kind():
    long = [{"text": "x" * 9000, "headings": []}] * 3
    assert ingest._quota("docx", long, None) == 7  # 27000 / 4000 -> 7
    assert ingest._quota("txt", [{"text": "a", "headings": []}], None) == 1
    assert ingest._quota("pdf", long, 99) == 3  # a PDF page is physical: the worker's figure is ignored


def test_long_docx_without_page_breaks_is_not_over_counted(client):
    # 120 paragraphs of ~600 chars = ~72k chars: about 18 real pages, but ~33 blocks of ~2.2k chars
    paras = [(f"Requirement {i}. " + tf.words(95, str(i)), None) for i in range(120)]
    data = tf.docx_bytes(paras)
    pid = make_pack(client)
    r = up(client, tender_url(pid), data, "t.docx")
    assert r.status_code == 201, r.text
    chars = sum(len(t) for t, _ in paras)
    docs = client.get(f"/api/packs/{pid}/documents").json()["documents"]
    assert 17 <= docs[0]["page_count"] <= 25 and docs[0]["page_count"] == -(-chars // 4000)


def test_docx_text_cap_counts_characters_not_blocks(client):
    # ~64 pages of text (256k chars) with no page breaks is over the 60-page cap; 40 pages' worth is not
    big = tf.docx_bytes([(f"P{i}. " + tf.words(95, str(i)), None) for i in range(430)])
    r = up(client, tender_url(make_pack(client)), big, "big.docx")
    assert r.status_code == 422 and r.json()["error"] == "too_many_pages"
    ok = tf.docx_bytes([(f"P{i}. " + tf.words(95, str(i)), None) for i in range(250)])
    assert up(client, tender_url(make_pack(client)), ok, "ok.docx").status_code == 201


def test_stored_page_count_is_the_quota_page_count(client, db):
    txt = ("Policy line with some words in it. " * 20 + "\n\n") * 40  # ~28k chars -> 7 pages
    r = up(client, "/api/evidence/documents", txt.encode(), "p.txt", category="policy")
    assert r.status_code == 201, r.text
    doc = db.scalar(select(SourceDocument).order_by(SourceDocument.created_at.desc()))
    assert doc.page_count == -(-sum(len(x) for x in db.scalars(select(DocumentPage.text).where(DocumentPage.document_id == doc.id))) // 4000)


def test_worker_ids_from_environment(monkeypatch):
    monkeypatch.delenv("PARSE_WORKER_UID", raising=False)
    assert ingest.worker_ids() is None
    monkeypatch.setenv("PARSE_WORKER_UID", "10002")
    assert ingest.worker_ids() == (10002, 10002)
    monkeypatch.setenv("PARSE_WORKER_GID", "10003")
    assert ingest.worker_ids() == (10002, 10003)
    monkeypatch.setenv("PARSE_WORKER_UID", "nope")
    assert ingest.worker_ids() == (-1, -1)


def test_worker_runs_under_the_configured_uid_and_fails_closed(monkeypatch):
    seen = {}
    real = ingest.subprocess.Popen

    def spy(*a, **kw):
        seen.update(kw)
        return real(*a, **{k: v for k, v in kw.items() if k not in ("user", "group", "extra_groups")})
    monkeypatch.setattr(ingest.subprocess, "Popen", spy)
    monkeypatch.setenv("PARSE_WORKER_UID", "10002")
    monkeypatch.setattr(ingest, "_log_worker_process", lambda info, ids: True)  # the spy strips user=, so the worker runs as the test uid
    out = ingest.run_worker("txt", b"Some plain policy text that is long enough to count as text.", 60)
    assert out["ok"] is True
    assert seen["user"] == 10002 and seen["group"] == 10002 and seen["extra_groups"] == [] and seen["env"] == {}
    monkeypatch.delenv("PARSE_WORKER_UID")
    assert ingest.run_worker("txt", b"Some plain policy text that is long enough.", 60)["ok"] is True


def test_worker_uid_switch_refused_fails_closed(monkeypatch):
    def refuse(*a, **kw):
        raise PermissionError("uid switch refused")
    monkeypatch.setattr(ingest.subprocess, "Popen", refuse)
    monkeypatch.setenv("PARSE_WORKER_UID", "10002")
    assert ingest.run_worker("txt", b"Some plain policy text that is long enough.", 60) == {"ok": False, "code": "parse_unavailable"}


@pytest.mark.parametrize("bad", ["nope", "-5", "10002.5"])
def test_invalid_worker_uid_is_parse_unavailable_not_500(monkeypatch, bad):
    monkeypatch.setenv("PARSE_WORKER_UID", bad)
    assert ingest.run_worker("txt", b"Some plain policy text that is long enough.", 60) == {"ok": False, "code": "parse_unavailable"}


def test_quota_is_clamped_to_the_text_returned():
    pages = [{"text": "x" * 9000, "headings": []}] * 3
    assert ingest._quota("docx", pages, 1) == 7
    assert ingest._quota("docx", pages, True) == 7
    assert ingest._quota("docx", pages, 20) == 20


def _worker(kind, data, max_pages=60):
    return ingest.run_worker(kind, data, max_pages)


def test_worker_one_page_per_break_and_q_is_stripped():
    paras = [(f"Para {i} " + tf.words(30, str(i)), None) for i in range(4)]
    r = _worker("docx", tf.docx_bytes(paras, page_break_after={0, 1, 2}))
    assert r["ok"] and r["page_mode"] == "docx_break" and len(r["pages"]) == 4 and r["quota_pages"] == 4
    assert all("q" not in p for p in r["pages"])


def test_worker_long_stretch_between_breaks_counts_by_characters():
    paras = [("Intro " + tf.words(20), None)] + [(tf.words(95, str(i)), None) for i in range(30)]  # ~18k chars after the break
    r = _worker("docx", tf.docx_bytes(paras, page_break_after={0}))
    chars_after = sum(len(p["text"]) for p in r["pages"][1:])
    assert r["ok"] and r["page_mode"] == "docx_break"
    assert r["quota_pages"] == 1 + -(-chars_after // 4000) and len(r["pages"]) > 2
    assert all("q" not in p for p in r["pages"])


def _run_worker_main(monkeypatch, capsys, tmp_path, data, max_pages, factor=None):
    """Run parse_worker.main in-process (no rlimits for the test process) and return its JSON result."""
    import json
    from app.tender import parse_worker as pw
    monkeypatch.setattr(pw, "set_limits", lambda: None)
    if factor is not None:
        monkeypatch.setattr(pw, "MAX_PIECES_FACTOR", factor)
    import io
    capsys.readouterr()
    pw.main(["parse_worker.py", "docx", str(max_pages)], io.BytesIO(data))
    return json.loads(capsys.readouterr().out)


def _long_stretch_docx():
    paras = [("Intro " + tf.words(20), None)] + [(tf.words(95, str(i)), None) for i in range(30)]  # quota 6, 9 pieces
    return tf.docx_bytes(paras, page_break_after={0})


def test_worker_piece_bound_is_what_refuses_many_pieces(monkeypatch, capsys, tmp_path):
    from app.tender import parse_worker as pw
    assert pw.MAX_PIECES_FACTOR == 5  # pinned: a huge factor would remove the only limit on stored pieces per file
    data = _long_stretch_docx()
    ok = _run_worker_main(monkeypatch, capsys, tmp_path, data, 6)  # real factor 5: 9 pieces <= 30, quota 6 <= 6
    assert ok["ok"] and ok["quota_pages"] == 6 and len(ok["pages"]) == 9
    # quota is within the cap, so only the pieces bound (9 > 6 * 1) can refuse this
    assert _run_worker_main(monkeypatch, capsys, tmp_path, data, 6, factor=1) == {"ok": False, "code": "too_many_pages"}


def _exact_page(seed, total):
    """20 paragraphs of varied text whose "\n\n"-joined length is exactly `total` (not compressible, so no zip_bomb)."""
    import random
    rnd = random.Random(seed)
    body = total - 2 * 19
    sizes = [body // 20] * 20
    sizes[-1] += body - sum(sizes)
    paras = []
    for n in sizes:
        # random letters with a space every ~6 chars; first and last char are letters so nothing is stripped
        raw = rnd.choices("abcdefghijklmnopqrstuvwxyz", k=n)
        for i in range(5, n - 1, 6):
            raw[i] = " "
        paras.append(("".join(raw), None))
    assert len("\n\n".join(t for t, _ in paras)) == total
    return paras


def test_worker_counts_joined_text_at_the_exact_page_boundary(monkeypatch, capsys, tmp_path):
    # 60 break-pages of exactly 4,000 chars once joined with "\n\n" (the app's count). Without the joins it is 3,962.
    def doc(total):
        paras = []
        for k in range(60):
            paras += _exact_page(k, total)
        return tf.docx_bytes(paras, page_break_after={20 * k + 19 for k in range(60)})
    r = _run_worker_main(monkeypatch, capsys, tmp_path, doc(4000), 60)
    assert r["ok"] and r["page_mode"] == "docx_break" and len(r["pages"]) == 60
    assert sum(len(p["text"]) for p in r["pages"]) == 60 * 4000
    assert r["quota_pages"] == 60 == ingest._quota("docx", r["pages"], r["quota_pages"])  # the app charges the same
    # one more character per page: the app would charge 61, so the worker must refuse at the 60-page cap
    over = _run_worker_main(monkeypatch, capsys, tmp_path, doc(4001), 60)
    assert over == {"ok": False, "code": "too_many_pages"}


def _tmp_snapshot():
    import tempfile
    d = tempfile.gettempdir()
    return {n for n in os.listdir(d)}


def test_upload_has_no_path_while_the_worker_runs(monkeypatch, tmp_path):
    """T-272: the worker gets an open read-only descriptor as stdin; no file for the upload exists in the temp dir,
    nothing is chowned or chmodded, and the descriptor is read-only and rewound."""
    import stat
    import tempfile
    # T-296: a private temp dir for this test (app and worker), so other xdist workers' files in /tmp cannot fail it
    private = tmp_path / "tmp"
    private.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(private))
    monkeypatch.setenv("TMPDIR", str(private))
    assert tempfile.gettempdir() == str(private)
    seen = {}
    before = _tmp_snapshot()
    monkeypatch.setattr(ingest.os, "chown", lambda *a: seen.setdefault("chown", a), raising=False)
    monkeypatch.setattr(ingest.os, "chmod", lambda *a, **k: seen.setdefault("chmod", a))
    real = ingest._run

    def spy(args, cwd, ids=None, stdin=None):
        fd = stdin.fileno()
        seen["mode"] = stat.S_IMODE(os.fstat(fd).st_mode)
        seen["nlink"] = os.fstat(fd).st_nlink
        seen["pos"] = os.lseek(fd, 0, os.SEEK_CUR)
        seen["rdonly"] = os.O_ACCMODE & __import__("fcntl").fcntl(fd, __import__("fcntl").F_GETFL) == os.O_RDONLY
        seen["new_in_tmp"] = _tmp_snapshot() - before
        seen["args"] = args
        return real(args, cwd, ids, stdin)
    monkeypatch.setattr(ingest, "_run", spy)
    monkeypatch.delenv("PARSE_WORKER_UID", raising=False)
    old = os.umask(0o022)  # a permissive umask must not leak the file
    try:
        assert ingest.run_worker("txt", b"Some plain policy text that is long enough to count as text.", 60)["ok"]
    finally:
        os.umask(old)
    assert seen["mode"] == 0o600 and seen["nlink"] == 0 and seen["pos"] == 0  # private, unlinked, rewound
    if sys.platform.startswith("linux"):
        assert seen["rdonly"]
    assert not seen["new_in_tmp"] and "chown" not in seen and "chmod" not in seen
    assert all("input." not in a and "tender-parse" not in a for a in seen["args"])
    assert _tmp_snapshot() == before


def test_worker_process_sees_no_upload_path(monkeypatch, tmp_path):
    """A stand-in worker lists its own command line, cwd and open descriptors: none names a file holding the upload."""
    probe = tmp_path / "probe.py"
    probe.write_text("import os, sys, json\n"
                     "names = os.listdir('/proc/self/fd')\n"
                     "fds = {}\n"
                     "for n in names:\n"
                     "    try: fds[n] = os.readlink('/proc/self/fd/' + n)\n"
                     "    except OSError: pass\n"
                     "sys.stdout.write(json.dumps({'ok': True, 'argv': sys.argv, 'cwd': os.getcwd(), 'fds': fds,\n"
                     "  'stdin_len': len(sys.stdin.buffer.read()), 'nnames': len(names)}))\n")
    monkeypatch.setattr(ingest, "WORKER", str(probe))
    monkeypatch.delenv("PARSE_WORKER_UID", raising=False)
    out = ingest.run_worker("txt", b"secret tender text " * 10, 60)
    assert out["ok"] and out["stdin_len"] == 190 and out["cwd"] == "/"
    assert not any("tender-parse" in a for a in out["argv"])
    # T-272 S4: exactly stdin, stdout, stderr, plus at most the descriptor listdir itself held (it is closed, so unreadable)
    assert set(out["fds"]) == {"0", "1", "2"} and out["nnames"] - len(out["fds"]) <= 1
    # the descriptor's old name may show in /proc as "<name> (deleted)", but nothing exists at that path to open
    for target in out["fds"].values():
        if "tender-parse" in target:
            assert target.endswith(" (deleted)") and not os.path.exists(target[: -len(" (deleted)")])


@pytest.mark.parametrize("kind,data,expect", [
    ("pdf", tf.pdf([["Hello tender world, this page has enough text to count."]]), "Hello tender world"),
    ("docx", tf.docx_bytes([("Heading text here " + tf.words(20), None)]), "Heading text here"),
    ("txt", b"Plain policy text that is long enough to count as text.", "Plain policy text"),
])
def test_parse_works_for_each_kind_from_the_descriptor(monkeypatch, kind, data, expect):
    monkeypatch.delenv("PARSE_WORKER_UID", raising=False)
    r = ingest.run_worker(kind, data, 60)
    assert r["ok"] and expect in r["pages"][0]["text"]


def test_worker_uid_needs_no_chown(monkeypatch):
    """With PARSE_WORKER_UID the only privileged calls are the uid and gid switch inside Popen: no chown, no chmod."""
    seen = {}
    monkeypatch.setattr(ingest.os, "chown", lambda *a: seen.setdefault("chown", a), raising=False)
    monkeypatch.setattr(ingest.os, "chmod", lambda *a, **k: seen.setdefault("chmod", a))
    real = ingest.subprocess.Popen

    def spy(*a, **kw):
        seen["user"], seen["stdin"] = kw["user"], kw["stdin"]
        return real(*a, **{k: v for k, v in kw.items() if k not in ("user", "group", "extra_groups")})
    monkeypatch.setattr(ingest.subprocess, "Popen", spy)
    monkeypatch.setenv("PARSE_WORKER_UID", "10002")
    monkeypatch.setattr(ingest, "_log_worker_process", lambda info, ids: True)  # the spy strips user=, so the worker runs as the test uid
    assert ingest.run_worker("txt", b"Some plain policy text that is long enough.", 60)["ok"]
    assert seen["user"] == 10002 and seen["stdin"] is not None and "chown" not in seen and "chmod" not in seen


def test_uid_switch_refused_names_setuid_not_chown(monkeypatch, caplog):
    def refuse(*a, **kw):
        raise PermissionError("uid switch refused")
    monkeypatch.setattr(ingest.subprocess, "Popen", refuse)
    monkeypatch.setenv("PARSE_WORKER_UID", "10002")
    assert ingest.run_worker("txt", b"x" * 100, 60) == {"ok": False, "code": "parse_unavailable"}
    assert "CAP_SETUID" in caplog.text and "CAP_CHOWN" not in caplog.text


def test_input_file_creation_failure_is_parse_failed(monkeypatch):
    def boom(*a, **k):
        raise OSError("no space left")
    monkeypatch.setattr(ingest.tempfile, "TemporaryFile", boom)
    assert ingest.run_worker("txt", b"x" * 100, 60) == {"ok": False, "code": "parse_unavailable"}


def test_word_and_text_page_count_is_the_quota_while_citations_use_stored_pieces(client, db):
    # Documented difference (DESIGN 4.1, SECURITY.md): for Word and text, `page_count` is the quota figure
    # ceil(chars / 4000), but a citation's "page N" is the number of the stored piece (page_no), which for a
    # no-break file is a block of about 400 words. So the two scales differ on purpose; a PDF has one scale.
    paras = [(f"Requirement {i}. " + tf.words(95, str(i)), None) for i in range(120)]
    pid = make_pack(client)
    assert up(client, tender_url(pid), tf.docx_bytes(paras), "t.docx").status_code == 201
    doc = db.scalar(select(SourceDocument).order_by(SourceDocument.created_at.desc()))
    nos = sorted(db.scalars(select(DocumentPage.page_no).where(DocumentPage.document_id == doc.id)))
    chars = sum(len(t) for t, _ in paras)
    assert doc.page_mode == "docx_block" and doc.page_count == -(-chars // 4000)
    assert nos == list(range(1, len(nos) + 1))  # citations number the pieces 1..N
    assert len(nos) > doc.page_count  # pieces are smaller than a quota page, so "page 30" can sit in an 18-page file


def test_worker_is_not_dumpable_while_it_reads_the_upload(monkeypatch, tmp_path):
    """T-272 review C1: prctl(PR_SET_DUMPABLE, 0) runs before stdin is read, so a same-uid sibling gets EACCES on /proc/<pid>/mem."""
    if not sys.platform.startswith("linux"):
        pytest.skip("prctl is Linux only")
    probe = tmp_path / "probe.py"
    probe.write_text(PROBE_SRC % os.path.dirname(ingest.WORKER))
    monkeypatch.setattr(ingest, "WORKER", str(probe))
    monkeypatch.delenv("PARSE_WORKER_UID", raising=False)
    out = ingest.run_worker("txt", b"x" * 50, 60)
    assert out["ok"] and out["dumpable"] == 0  # PR_GET_DUMPABLE: holds for any uid, root included
    if os.geteuid() != 0:
        # The real property: a same-uid process (here the probe, an ancestor, so Yama ptrace_scope allows it)
        # is refused read access to the non-dumpable process's memory. Root (CAP_SYS_PTRACE) can always read.
        assert out["mem_open"] == "PermissionError"


PROBE_SRC = """import sys, json, os, ctypes
sys.path.insert(0, %r)
import parse_worker as pw
pw.make_undumpable()
dumpable = ctypes.CDLL(None).prctl(3, 0, 0, 0, 0)
r, w = os.pipe()
pid = os.fork()
if pid == 0:  # child: same uid, makes itself undumpable exactly as the worker does, then waits
    os.close(w)
    pw.make_undumpable()
    os.read(r, 1)
    os._exit(0)
os.close(r)
try:
    import time
    time.sleep(0.2)  # let the child reach make_undumpable()
    try:
        open("/proc/%%d/mem" %% pid, "rb").close()
        mem_open = "opened"
    except PermissionError:
        mem_open = "PermissionError"
    except OSError as e:
        mem_open = "OSError:%%s" %% e
finally:
    os.write(w, b"x")
    os.waitpid(pid, 0)
sys.stdout.write(json.dumps({"ok": True, "dumpable": dumpable, "mem_open": mem_open}))
"""


def test_worker_main_calls_make_undumpable_first_and_fails_closed(monkeypatch, capsys):
    import json
    from app.tender import parse_worker as pw
    monkeypatch.setattr(pw, "set_limits", lambda: None)
    order = []
    monkeypatch.setattr(pw, "make_undumpable", lambda: order.append("dump"))

    class Spy(io.BytesIO):
        def read(self, *a):
            order.append("read")
            return super().read(*a)
    pw.main(["w", "txt", "60"], Spy(b"Some plain policy text that is long enough."))
    assert order[:2] == ["dump", "read"] and json.loads(capsys.readouterr().out)["ok"]

    def refuse():
        raise OSError(1, "refused")
    monkeypatch.setattr(pw, "make_undumpable", refuse)
    pw.main(["w", "txt", "60"], Spy(b"x"))
    assert json.loads(capsys.readouterr().out)["code"] == "parse_failed"


def test_worker_drops_capabilities_and_sets_no_new_privs():
    """T-388: the real worker process ends with no capabilities and no_new_privs, even when it was started with some."""
    import json, subprocess, sys, pathlib
    if not sys.platform.startswith("linux"):
        pytest.skip("Linux only")
    worker = pathlib.Path(__file__).resolve().parent.parent / "app" / "tender" / "parse_worker.py"
    probe = (
        "import sys, json\n"
        "sys.path.insert(0, %r)\n"
        "import parse_worker as pw\n"
        "pw.drop_privileges()\n"
        "st = dict(l.split(':\\t') for l in open('/proc/self/status').read().splitlines() if ':\\t' in l)\n"
        "sys.stdout.write(json.dumps({k: st[k].strip() for k in ('CapInh','CapPrm','CapEff','CapAmb','NoNewPrivs')}))\n"
    ) % str(worker.parent)
    out = subprocess.run([sys.executable, "-I", "-c", probe], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    got = json.loads(out.stdout)
    zero = "0" * 16
    assert got == {"CapInh": zero, "CapPrm": zero, "CapEff": zero, "CapAmb": zero, "NoNewPrivs": "1"}


@pytest.mark.parametrize("uid,gid", [("0", ""), ("10002", "0"), ("-1", ""), ("-5", "10002")])
def test_worker_ids_refuses_root_and_negative(monkeypatch, uid, gid):
    """T-388 gate L2: root and negative ids fail closed (the parse fails, the parse fails)."""
    monkeypatch.setenv("PARSE_WORKER_UID", uid)
    monkeypatch.setenv("PARSE_WORKER_GID", gid)
    assert ingest.worker_ids() == (-1, -1)


def test_worker_ids_refuses_the_apps_own_uid_and_gid(monkeypatch):
    import os
    monkeypatch.setenv("PARSE_WORKER_UID", str(os.getuid()))
    monkeypatch.delenv("PARSE_WORKER_GID", raising=False)
    assert ingest.worker_ids() == (-1, -1)
    monkeypatch.setenv("PARSE_WORKER_UID", "10002")
    monkeypatch.setenv("PARSE_WORKER_GID", str(os.getgid()))
    assert ingest.worker_ids() == (-1, -1)


def test_worker_process_line_logged_once_and_wrong_uid_refused(monkeypatch, caplog):
    """T-388 gate L3: one log line says what the worker ran as; a worker that ran as another uid is refused."""
    import logging
    monkeypatch.setattr(ingest, "_proc_logged", False)
    info = {"uid": 10002, "cap_eff": "0000000000000000", "cap_eff_after": "0000000000000000"}
    with caplog.at_level(logging.INFO, logger=ingest.log.name):
        assert ingest._log_worker_process(dict(info), (10002, 10002)) is True
        assert ingest._log_worker_process(dict(info), (10002, 10002)) is True
        lines = [r.getMessage() for r in caplog.records if "parse_worker_uid" in r.getMessage()]
        assert lines == ["parse_worker_uid=10002 cap_eff_before=0000000000000000 cap_eff_after=0000000000000000 configured_uid=10002"]
        assert ingest._log_worker_process({"uid": 10001, "cap_eff": "0", "cap_eff_after": "0"}, (10002, 10002)) is False
    assert ingest._log_worker_process(None, None) is True
    assert ingest._log_worker_process(None, (10002, 10002)) is False


def test_real_worker_reports_its_uid_and_run_worker_strips_it():
    r = ingest.run_worker("txt", b"A plain sentence that is long enough to keep as a text page of the tender.", 60)
    assert r["ok"] is True and "_proc" not in r


def test_post_parse_refusals_are_charged_to_the_failed_bucket(new_client, app, monkeypatch):
    app.state.settings.upload_failures_per_hour = 2
    c = new_client(); sign_up(c)
    assert up(c, "/api/evidence/documents", _ev(1), "a.txt").status_code == 201  # 1 page stored
    app.state.settings.upload_pages_per_day = 2
    parsed = []
    real = ingest.parse_upload
    monkeypatch.setattr(ingest, "parse_upload", lambda *a, **k: (parsed.append(1), real(*a, **k))[1])
    big = lambda n: ("Heading\n\n" + tf.words(2400, f"big{n}")).encode()
    assert len(big(0)) > 8100  # three pages by the text page count (4000 characters each)
    for n in range(2):  # would go over the daily cap (1 + 3 > 2): parsed, then refused, and charged
        r = up(c, "/api/evidence/documents", big(n), f"big{n}.txt")
        assert r.status_code == 429 and r.json()["error"] == "page_limit", r.text
    assert len(parsed) == 2
    r = up(c, "/api/evidence/documents", big(9), "big9.txt")
    assert r.status_code == 429 and r.json()["error"] == "upload_rate_limited"
    assert "2 failed uploads an hour" in r.json()["message"] and len(parsed) == 2


def test_parse_service_down_is_a_503_and_not_charged(new_client, app, monkeypatch):
    app.state.settings.upload_failures_per_hour = 1
    c = new_client(); sign_up(c)
    monkeypatch.setattr(ingest, "run_worker", lambda *a, **k: {"ok": False, "code": "parse_unavailable"})
    for n in range(3):
        r = up(c, "/api/evidence/documents", _ev(n), f"d{n}.txt")
        assert r.status_code == 503 and r.json()["error"] == "parse_unavailable" and "Retry-After" in r.headers
