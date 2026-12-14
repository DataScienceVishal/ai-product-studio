"""T-313b (reviewer S1, S3; security S4; slice-1 review lows): attestations voided as 'superseded' by a re-check or a newer draft
version (never as 'withdrawn'), the disclosure section of the export, and the note rules for combining marks and Co/Cn."""
from __future__ import annotations

import io
import uuid

import pytest
from docx import Document
from sqlalchemy import select, update

from app.errors import AppError
from app.routes.tender import attest_note
from app.tender import draft as _draft
from app.tender_models import ClaimAttestation, Draft

from .test_tender_claimcheck import Judge, check_now, client, db, honest, pack_status  # noqa: F401
from .test_tender_t312 import NOTE, SIGN, attest, body_text, cov, one_unsupported, pack_with, target


def recheck(client, app, db, pid):
    """Same text, check marked stale (as test_tender_t312 does), then a real check run."""
    from app.tender.gate import sha
    d = db.scalar(select(Draft))
    d.check_sha256 = sha("force a re-check on the same text")
    db.commit()
    check_now(client, app, pid, Judge(one_unsupported))


def rows(db):
    db.expire_all()
    return list(db.scalars(select(ClaimAttestation).order_by(ClaimAttestation.created_at)))


# ---------- S3 / security S4: superseded vs withdrawn ----------
def test_recheck_marks_the_active_attestation_superseded(client, app, db):
    pid, rid = pack_with(client, app)
    assert attest(client, pid, target(client, pid)).status_code == 201
    assert pack_status(client, pid) == "ready"
    recheck(client, app, db, pid)  # a re-check replaces the claim rows
    row, = rows(db)
    assert row.voided_at is not None and row.void_reason == "superseded" and row.voided_by is None
    c = cov(client, pid)
    assert c["attestations"] == [] and c["attestable"][0]["attestation_id"] is None  # gating as before: it needs attesting again
    assert pack_status(client, pid) == "drafting"
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 409
    # the row is no longer active, so the claim can be attested again (the unique index is on active rows only)
    assert attest(client, pid, target(client, pid)).status_code == 201
    old, new = rows(db)
    assert old.void_reason == "superseded" and new.voided_at is None and new.void_reason is None


def test_a_new_draft_version_marks_the_attestation_superseded(client, app, db):
    pid, rid = pack_with(client, app)
    assert attest(client, pid, target(client, pid)).status_code == 201
    latest = db.scalar(select(Draft).where(Draft.requirement_id == uuid.UUID(rid)).order_by(Draft.version.desc()))
    r = client.put(f"/api/requirements/{rid}/draft", json={"text": latest.text + " More detail follows."})
    assert r.status_code == 201, r.text
    row, = rows(db)
    assert row.voided_at is not None and row.void_reason == "superseded" and row.voided_by is None
    assert cov(client, pid)["attestations"] == [] and pack_status(client, pid) == "drafting"


def test_withdrawal_is_recorded_as_withdrawn_by_the_signer(client, app, db):
    pid, _ = pack_with(client, app)
    aid = attest(client, pid, target(client, pid)).json()["id"]
    assert client.delete(f"/api/packs/{pid}/attestations/{aid}").status_code == 200
    row, = rows(db)
    assert row.void_reason == "withdrawn" and row.voided_by is not None
    recheck(client, app, db, pid)  # a later re-check must not rewrite the reason
    assert rows(db)[0].void_reason == "withdrawn"


def test_supersede_touches_only_active_rows_of_the_named_drafts(client, app, db):
    pid, rid = pack_with(client, app)
    assert attest(client, pid, target(client, pid)).status_code == 201
    row, = rows(db)
    assert _draft.supersede_attestations(db, row.tenant_id, []) == 0
    assert _draft.supersede_attestations(db, row.tenant_id, [uuid.uuid4()]) == 0
    assert _draft.supersede_attestations(db, uuid.uuid4(), [row.draft_id]) == 0  # another tenant: nothing
    assert rows(db)[0].voided_at is None
    assert _draft.supersede_attestations(db, row.tenant_id, [row.draft_id]) == 1
    assert _draft.supersede_attestations(db, row.tenant_id, [row.draft_id]) == 0  # already void: unchanged
    db.commit()
    assert rows(db)[0].void_reason == "superseded"


# ---------- S1: the disclosure section ----------
def test_long_notes_stay_out_of_the_header_and_in_the_body(client, app, db):
    pid, _ = pack_with(client, app)
    long_note = "Payroll export Nov 2026 " + "x" * 400
    assert attest(client, pid, target(client, pid), note=long_note).status_code == 201
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 201
    resp = client.get(f"/api/packs/{pid}/export")
    d = Document(io.BytesIO(resp.content))
    header = "\n".join(p.text for p in d.sections[0].header.paragraphs)
    assert long_note not in header and len(header) < 400
    assert long_note in body_text(client, pid)


def test_no_disclosure_section_without_attestations(client, app):
    from .test_tender_claimcheck import confirmed_pack, draft_now  # noqa
    from .test_tender_draft import confirmed_pack, draft_now
    pid, _ = confirmed_pack(client, app)
    draft_now(client, app, pid)
    check_now(client, app, pid, Judge(honest))
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 201
    assert "Disclosure" not in body_text(client, pid)


# ---------- slice-1 review lows: note rules ----------
@pytest.mark.parametrize("note", [
    "บัญชีเงินเดือน",                       # Thai "payroll account": vowel and tone marks are Mn
    "ใบกำกับภาษีเต็มรูป",                   # Thai "full tax invoice"
    "वेतन निर्यात नवंबर",                   # Devanagari with virama and vowel signs
    "சம்பள ஏற்றுமதி நவம்பர்",              # Tamil
    "Payroll export Nov 2026",
])
def test_short_indic_and_thai_notes_are_accepted(note):
    assert attest_note(note) == note


@pytest.mark.parametrize("note", [
    "abcd" + "\u0301" * 12,                     # stacked marks on one base
    "abcd" + "\ufe0f" * 12,
    "abcd" + "\u20dd" * 12,
    "ab" + "\u0301\u0302\u0300" * 8,
    "abcd efgh" + "\u0301" * 30,                 # 8 letters + many marks: below 12
    "Payroll exportNov 2026",              # private use (Co)
    "Payroll export\U000f0000Nov 2026",          # plane 15 private use
    "Payroll export͸Nov 2026",              # unassigned (Cn)
])
def test_mark_padding_and_private_or_unassigned_code_points_are_refused(note):
    with pytest.raises(AppError) as e:
        attest_note(note)
    assert e.value.code == "invalid_note"


def test_one_mark_per_base_counts_and_a_stack_counts_once():
    assert attest_note("abcdefghijk\u0301l") == "abcdefghijk\u0301l"         # 12 bases, one mark
    assert attest_note("abcdefghij\u0301k") == "abcdefghij\u0301k"           # 11 bases + the mark of one of them = 12
    with pytest.raises(AppError):
        attest_note("abcdefghi" + "j\u0301\u0302\u0300")                      # 10 bases, a stack of three marks counts once: 11


def test_disclosure_question_cell_falls_back_to_the_text_for_a_ref_less_question(client, app, db):
    from app.tender_models import Requirement
    pid, rid = pack_with(client, app)
    req = db.get(Requirement, uuid.UUID(rid))
    req.ref = ""
    db.commit()
    text = req.text
    assert attest(client, pid, target(client, pid)).status_code == 201
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 201
    d = Document(io.BytesIO(client.get(f"/api/packs/{pid}/export").content))
    tbl = next(t for t in d.tables if t.rows[0].cells[0].text == "Question")
    assert tbl.rows[1].cells[0].text == text[:300]
    assert text[:300] in [p.text for p in d.paragraphs]  # same wording as the body heading


# ---------- T-472: invisible marks (L1) and mark stacking (L2) ----------
@pytest.mark.parametrize("note", [
    "".join(c + "\u034f" for c in "abcdef"),                 # combining grapheme joiner
    "".join(c + "\ufe0f" * 40 for c in "abcdef"),            # T-473: VS16 padding counts zero, 6 visible < 12
    "".join(c + "\ufe00" * 40 for c in "abcdef"),            # VS1 padding
    "".join(c + "\U000e0100" * 40 for c in "abcdef"),        # VS17 padding
    "\ufe0f" * 30,                                           # only selectors: empty after stripping
    "".join(c + "\u180b" for c in "abcdef"),                 # Mongolian FVS1
    "".join(c + "\u17b4" for c in "abcdef"),                 # Khmer inherent vowel
    "Payroll export\u034f Nov 2026",                          # even one, in an otherwise long note
    "abcdefghijkl" + "\u0301" * 488,                         # L2: 500 code points, 12 letters
    "".join(c + "\u0301" * 40 for c in "abcdefghijkl"),
    "Payroll export Nov 2026" + "\u0301" * 4,                # four in a row
])
def test_t472_invisible_marks_and_mark_stacks_are_refused(note):
    with pytest.raises(AppError) as e:
        attest_note(note)
    assert e.value.code == "invalid_note"


@pytest.mark.parametrize("note", [
    "Café résumé Nov 2026",
    "Payroll export Nov 2026",
    "บัญชีเงินเดือน",
    "वेतन निर्यात नवंबर",
    "Tiếng Việt bảng lương",         # Vietnamese precomposed
    "abcdefghij" + "e\u0323\u0302\u0301",                    # three marks in a row is the limit
])
def test_t472_honest_notes_still_pass(note):
    assert attest_note(note) == note


# ---------- T-473: variation selectors are removed, not refused ----------
@pytest.mark.parametrize("note, expected", [
    ("Payroll export Nov 2026 ✅\ufe0f", "Payroll export Nov 2026 ✅"),
    ("田\U000e0100中太郎 payroll export", "田中太郎 payroll export"),
])
def test_t473_variation_selectors_are_stripped_from_an_honest_note(note, expected):
    assert attest_note(note) == expected
    assert not any(0xfe00 <= ord(c) <= 0xfe0f or 0xe0100 <= ord(c) <= 0xe01ef for c in attest_note(note))


def test_t473_selectors_do_not_pad_the_minimum():
    with pytest.raises(AppError):
        attest_note("abcdef" + "\ufe0f" * 400)         # 6 visible
    with pytest.raises(AppError):
        attest_note("abcdefghi\ufe0f\ufe0f\ufe0f")     # 9 visible


def test_t473_route_stores_the_note_without_selectors(client, app, db):
    from .test_tender_t312 import NOTE, attest, pack_with, target
    from sqlalchemy import select
    from app.tender_models import ClaimAttestation
    pid, _ = pack_with(client, app)
    r = attest(client, pid, target(client, pid), note="Payroll export Nov 2026 ✅\ufe0f")
    assert r.status_code == 201, r.text
    stored = db.scalar(select(ClaimAttestation)).note
    assert stored == "Payroll export Nov 2026 ✅"


def test_t473_invalid_note_message_mentions_hidden_characters():
    with pytest.raises(AppError) as e:
        attest_note("short")
    assert "no hidden characters" in e.value.message
