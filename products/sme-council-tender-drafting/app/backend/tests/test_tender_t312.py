"""T-312 (ADR 0002): signer attestation of `unsupported` claims. Gate unit tests, route tests, digest binding, export header."""
from __future__ import annotations

import io
import uuid

import pytest
from docx import Document
from sqlalchemy import select

from app.tender import gate
from app.tender.gate import GateClaim, GateDraft, GatePack, GateReq, GateSignoff, drafts_digest, export_allowed, reason_codes, sha
from app.tender_models import Claim, ClaimAttestation, Draft, Signoff

from .conftest import sign_up
from .test_tender_claimcheck import Judge, check_now, client, db, evidence_doc, honest, pack_status  # noqa: F401
from .test_tender_draft import confirmed_pack, draft_now
from .test_tender_review import SIGN
from .test_tender_t254 import header_of, member_of

NOTE = "Payroll export Nov 2026"
TEXT = "We hold ISO 9001 certification across all sites [E-3]."


# ---------- gate (pure) ----------
def inputs(verdict="unsupported", attested=True, *, text_sha=None, newer=False, signoff=True):
    reqs = [GateReq("r1", "question", "confirmed", None)]
    drafts = [GateDraft("d1", "r1", 1, TEXT, sha(TEXT), sha(TEXT))]
    claims = [GateClaim("d1", verdict, (3,), "model", attested, "c1", "a1" if attested else "")]
    if newer:
        drafts.append(GateDraft("d2", "r1", 2, TEXT, sha(TEXT), sha(TEXT)))
        claims.append(GateClaim("d2", "supported", (3,)))
    so = GateSignoff(gate.STATEMENT_VERSION, drafts_digest(reqs, drafts, claims)) if signoff else None
    return GatePack("ready"), reqs, drafts, claims, so, {3}


def codes(*a, **k):
    return reason_codes(export_allowed(*inputs(*a, **k))[1])


def test_attested_unsupported_does_not_block():
    assert export_allowed(*inputs("unsupported", True)) == (True, [])


def test_unattested_unsupported_blocks():
    assert "claims_blocked" in codes("unsupported", False)


@pytest.mark.parametrize("verdict", ["contradicted", "unchecked", "weird", "", "Unsupported", "opinion"])
def test_attested_other_verdicts_still_block(verdict):
    assert "claims_blocked" in codes(verdict, True)


def test_switch_off_ignores_attestation(monkeypatch):
    monkeypatch.setattr(gate, "ATTESTATION_ENABLED", False)
    assert "claims_blocked" in codes("unsupported", True)


def test_attestation_does_not_hide_other_faults():
    pack, reqs, drafts, claims, so, live = inputs()
    live = set()  # evidence removed
    assert "evidence_removed" in reason_codes(export_allowed(pack, reqs, drafts, claims, so, live)[1])
    d = GateDraft("d1", "r1", 1, TEXT, sha(TEXT), None)  # never checked
    assert "not_checked" in reason_codes(export_allowed(pack, reqs, [d], claims, so, {3})[1])
    r = [GateReq("r1", "question", "confirmed", 3)]
    assert "over_limit" in reason_codes(export_allowed(pack, r, drafts, claims, so, {3})[1])
    assert "missing_draft" in reason_codes(export_allowed(pack, reqs, [], [], so, {3})[1])
    big = [GateClaim("d1", "unsupported", (99999999999,), "model", True, "c1", "a1")]
    assert "bad_citation" in reason_codes(export_allowed(pack, reqs, drafts, big, so, {3})[1])


def test_attested_claim_on_an_older_draft_is_ignored():
    pack, reqs, drafts, claims, so, live = inputs(newer=True)
    # d1 is not the latest: its claims are not looked at, the latest (d2) is supported, so it passes with a digest that ignores d1
    assert export_allowed(pack, reqs, drafts, claims, so, live)[0] is True
    assert drafts_digest(reqs, drafts, claims) == drafts_digest(reqs, drafts)


def test_digest_unchanged_without_attestations_and_changed_with():
    pack, reqs, drafts, claims, so, live = inputs()
    plain = [GateClaim("d1", "unsupported", (3,), "model", False, "c1")]
    assert drafts_digest(reqs, drafts, plain) == drafts_digest(reqs, drafts)  # backward compatible with old sign-offs
    assert drafts_digest(reqs, drafts, claims) != drafts_digest(reqs, drafts)
    other = [GateClaim("d1", "unsupported", (3,), "model", True, "c1", "a2")]
    assert drafts_digest(reqs, drafts, other) != drafts_digest(reqs, drafts, claims)  # a different attestation row


def test_signoff_with_attestation_then_withdrawn_is_digest_mismatch():
    pack, reqs, drafts, claims, so, live = inputs()
    withdrawn = [GateClaim("d1", "unsupported", (3,), "model", False, "c1")]
    assert "digest_mismatch" in reason_codes(export_allowed(pack, reqs, drafts, withdrawn, so, live)[1])


# ---------- routes ----------
def one_unsupported(draft, passages):
    out = honest(draft, passages)
    out[0] = {**out[0], "verdict": "unsupported", "evidence_quote": None, "reason": "no record"}
    return out


def mixed(verdict):
    def fn(draft, passages):
        out = honest(draft, passages)
        out[0] = {**out[0], "verdict": verdict, "evidence_quote": None, "reason": "x"}
        return out
    return fn


def pack_with(client, app, fn=one_unsupported):
    pid, rid = confirmed_pack(client, app)
    draft_now(client, app, pid)
    check_now(client, app, pid, Judge(fn))
    return pid, rid


def cov(client, pid):
    return client.get(f"/api/packs/{pid}/coverage").json()


def target(client, pid):
    a = cov(client, pid)["attestable"]
    assert a, "the check produced no unsupported claim"
    return a[0]


def attest(client, pid, t, note=NOTE, **kw):
    body = {"note": note, "draft_text_sha256": kw.pop("sha", t["draft_text_sha256"])}
    return client.post(f"/api/packs/{pid}/claims/{t['claim_id']}/attest", json=body)


def test_unsupported_claim_blocks_until_attested_then_signs_and_exports(client, app, db):
    pid, rid = pack_with(client, app)
    c = cov(client, pid)
    assert c["export"]["allowed"] is False and any(r.startswith("claims_blocked") for r in c["export"]["reasons"])
    assert pack_status(client, pid) == "drafting"
    t = target(client, pid)
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 409  # not ready yet
    r = attest(client, pid, t)
    assert r.status_code == 201 and r.json()["pack"]["status"] == "ready"
    c = cov(client, pid)
    assert [a["note"] for a in c["attestations"]] == [NOTE] and c["attestations"][0]["signer_email"] == "owner@acme.test"
    assert c["attestable"][0]["attestation_id"] == r.json()["id"] and c["attestation_enabled"] is True
    assert [x.split(":")[0] for x in c["export"]["reasons"]] == ["no_signoff"]
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 201
    resp = client.get(f"/api/packs/{pid}/export")
    assert resp.status_code == 200
    docx = Document(io.BytesIO(resp.content))
    texts = [p.text for p in docx.sections[0].header.paragraphs]
    t_span = db.scalar(select(ClaimAttestation)).claim_span.strip()
    # T-313b (reviewer S1): one summary line in the repeating header; the sentence and the note are in the body's disclosure table
    assert texts[1] == "Signed as true without evidence by owner@acme.test: 1 sentence(s), listed in the disclosure section"
    assert len(texts) == 2 and t_span not in "\n".join(texts) and NOTE not in "\n".join(texts)
    assert "Disclosure: sentences signed as true without evidence" in [p.text for p in docx.paragraphs]
    tbl = next(t for t in docx.tables if t.rows[0].cells[0].text == "Question")
    assert [c.text for c in tbl.rows[0].cells] == ["Question", "Sentence", "Signed as true by", "Source given"]
    assert [c.text for c in tbl.rows[1].cells][1:] == [t_span, "owner@acme.test", NOTE] and len(tbl.rows) == 2


def test_export_header_is_unchanged_without_attestations(client, app):
    pid, _ = confirmed_pack(client, app)
    draft_now(client, app, pid)
    check_now(client, app, pid, Judge(honest))
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 201
    assert len(Document(io.BytesIO(client.get(f"/api/packs/{pid}/export").content)).sections[0].header.paragraphs) == 1


def test_member_gets_403_and_nothing_is_written(client, app, new_client, outbox, db):
    pid, _ = pack_with(client, app)
    t = target(client, pid)
    m = member_of(client, new_client, outbox)
    r = attest(m, pid, t)
    assert r.status_code == 403 and r.json()["error"] == "forbidden"
    assert db.scalar(select(ClaimAttestation)) is None
    assert attest(client, pid, t).status_code == 201
    aid = cov(client, pid)["attestations"][0]["id"]
    assert m.delete(f"/api/packs/{pid}/attestations/{aid}").status_code == 403
    assert m.post(f"/api/packs/{pid}/attestations/{aid}/withdraw").status_code == 403
    assert db.scalar(select(ClaimAttestation)).voided_at is None


@pytest.mark.parametrize("verdict", ["contradicted", "unchecked", "supported", "opinion", "mystery", ""])
def test_only_unsupported_can_be_attested(client, app, db, verdict):
    pid, _ = pack_with(client, app)
    claim = db.scalar(select(Claim).where(Claim.verdict == "unsupported"))
    claim.verdict = verdict  # whatever the check stored, only `unsupported` is attestable
    db.commit()
    d = db.get(Draft, claim.draft_id)
    r = client.post(f"/api/packs/{pid}/claims/{claim.id}/attest", json={"note": NOTE, "draft_text_sha256": d.text_sha256})
    assert r.status_code == 409 and r.json()["error"] == "claim_not_attestable"
    assert db.scalar(select(ClaimAttestation)) is None


def test_contradicted_from_the_judge_cannot_be_attested(client, app, db):
    pid, _ = pack_with(client, app, mixed("contradicted"))
    claim = db.scalar(select(Claim).where(Claim.verdict == "contradicted"))
    d = db.get(Draft, claim.draft_id)
    r = client.post(f"/api/packs/{pid}/claims/{claim.id}/attest", json={"note": NOTE, "draft_text_sha256": d.text_sha256})
    assert r.json()["error"] == "claim_not_attestable" and cov(client, pid)["attestable"] == []


@pytest.mark.parametrize("note", ["", "   ", "too short", "12345678901234567", "!!! ??? ... ### ***", "ab 123456789012", "x" * 501,
                                  "Payroll export\nNov 2026", "Payroll\x00export Nov", "\u200b" * 13,
                                  "abc" + "\u200b" * 9,                            # zero-width padding: shows as 3 characters
                                  "Payroll \u202eexport 2026 fake\u202c ok",       # bidi override and pop (Cf)
                                  "Payroll export\u2028Nov 2026", "Payroll export\u2029Nov 2026",  # Zl, Zp
                                  "\ufeffPayroll export Nov 2026", "Payroll export\u2060Nov 2026", "Payroll\u200dexport Nov 2026",
                                  "a b c d e f g h i", "abc\u3000\u3000\u3000\u3000\u3000\u3000\u3000\u3000\u3000"])  # < 12 visible
def test_note_validation(client, app, db, note):
    pid, _ = pack_with(client, app)
    r = attest(client, pid, target(client, pid), note=note)
    assert r.status_code == 422, r.text
    assert db.scalar(select(ClaimAttestation)) is None


def test_note_is_trimmed_and_accepts_the_limits(client, app, db):
    pid, _ = pack_with(client, app)
    assert attest(client, pid, target(client, pid), note="   Payroll export Nov 2026   ").status_code == 201
    assert db.scalar(select(ClaimAttestation)).note == NOTE


def test_note_of_500_characters_is_accepted(client, app, db):
    pid, _ = pack_with(client, app)
    assert attest(client, pid, target(client, pid), note=("Payroll " * 100)[:499] + "x").status_code == 201


def test_hash_change_is_refused(client, app, db):
    pid, _ = pack_with(client, app)
    t = target(client, pid)
    r = attest(client, pid, t, sha="0" * 64)
    assert r.status_code == 409 and r.json()["error"] == "draft_changed"
    d = db.get(Draft, db.get(Claim, uuid.UUID(t["claim_id"])).draft_id)
    d.text_sha256 = sha("edited behind the claim check")  # the stored hash no longer matches the checked one
    db.commit()
    assert attest(client, pid, t, sha=d.text_sha256).json()["error"] == "draft_changed"
    assert db.scalar(select(ClaimAttestation)) is None


def test_not_latest_draft_is_refused(client, app, db):
    pid, rid = pack_with(client, app)
    t = target(client, pid)
    old = db.get(Claim, uuid.UUID(t["claim_id"])).draft_id
    d = db.get(Draft, old)
    db.add(Draft(tenant_id=d.tenant_id, requirement_id=d.requirement_id, version=d.version + 1, text="Newer.", text_sha256=sha("Newer.")))
    db.commit()
    r = attest(client, pid, t)
    assert r.status_code == 409 and r.json()["error"] == "draft_not_latest"
    assert db.scalar(select(ClaimAttestation)) is None


def test_double_attest_and_withdraw_then_reattest(client, app, db):
    pid, _ = pack_with(client, app)
    t = target(client, pid)
    first = attest(client, pid, t).json()
    assert attest(client, pid, t).json()["error"] == "already_attested"
    w = client.delete(f"/api/packs/{pid}/attestations/{first['id']}")
    assert w.status_code == 200 and w.json()["pack"]["status"] == "drafting"
    assert client.delete(f"/api/packs/{pid}/attestations/{first['id']}").json()["error"] == "already_withdrawn"
    row = db.scalar(select(ClaimAttestation))
    assert row.voided_at is not None and row.voided_by is not None  # soft void: the row stays
    c = cov(client, pid)
    assert c["attestations"] == [] and c["export"]["allowed"] is False
    assert attest(client, pid, t, note="Second source: HR file 2026").status_code == 201
    assert len(db.scalars(select(ClaimAttestation)).all()) == 2


def test_post_withdraw_alias(client, app, db):
    pid, _ = pack_with(client, app)
    a = attest(client, pid, target(client, pid)).json()
    assert client.post(f"/api/packs/{pid}/attestations/{a['id']}/withdraw").status_code == 200
    assert db.scalar(select(ClaimAttestation)).voided_at is not None


def test_withdraw_after_signoff_gives_digest_mismatch(client, app, db):
    pid, _ = pack_with(client, app)
    a = attest(client, pid, target(client, pid)).json()
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 201
    assert client.get(f"/api/packs/{pid}/export-check").json() == {"allowed": True, "reasons": []}
    assert client.delete(f"/api/packs/{pid}/attestations/{a['id']}").status_code == 200
    reasons = client.get(f"/api/packs/{pid}/export-check").json()["reasons"]
    assert {r.split(":")[0] for r in reasons} >= {"digest_mismatch", "claims_blocked"}
    assert client.get(f"/api/packs/{pid}/export").status_code == 409
    # reopen cannot make it ready while the claim blocks
    assert client.post(f"/api/packs/{pid}/reopen").json()["pack"]["status"] == "drafting"


def test_attest_after_signoff_is_locked(client, app, db):
    pid, _ = pack_with(client, app)
    t = target(client, pid)
    attest(client, pid, t)
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 201
    assert attest(client, pid, t).json()["error"] == "pack_locked"


def test_old_signoff_without_attestations_stays_valid(client, app, db):
    pid, _ = confirmed_pack(client, app)
    draft_now(client, app, pid)
    check_now(client, app, pid, Judge(honest))
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 201
    pre = db.scalar(select(Signoff))
    reqs_drafts = gate_inputs_digest(db, pid)
    assert pre.drafts_digest == reqs_drafts  # no attestations: same digest the pre-T-312 code stored


def gate_inputs_digest(db, pid):
    from app.tender import export as ex
    from app.tender_models import TenderPack
    p = db.scalar(select(TenderPack))
    rows = ex.load_rows(db, p.tenant_id, p.id)
    _, reqs, drafts, _, _, _ = ex.gate_inputs(rows)
    return drafts_digest(reqs, drafts)


def test_tenant_isolation(client, app, new_client, db):
    pid, _ = pack_with(client, app)
    t = target(client, pid)
    other = new_client()
    sign_up(other, email="o312@o.test", company="O312")
    body = {"note": NOTE, "draft_text_sha256": t["draft_text_sha256"]}
    assert other.post(f"/api/packs/{pid}/claims/{t['claim_id']}/attest", json=body).status_code == 404
    other_pid = other.post("/api/packs", json={"title": "Other"}).json()["id"]  # own pack, someone else's claim
    assert other.post(f"/api/packs/{other_pid}/claims/{t['claim_id']}/attest", json=body).status_code == 404
    a = attest(client, pid, t).json()
    assert other.delete(f"/api/packs/{pid}/attestations/{a['id']}").status_code == 404
    assert other.delete(f"/api/packs/{other_pid}/attestations/{a['id']}").status_code == 404
    assert db.scalar(select(ClaimAttestation)).voided_at is None
    assert cov(other, other_pid)["attestations"] == []
    # claim of another pack of the same tenant
    pid2 = client.post("/api/packs", json={"title": "Second"}).json()["id"]
    assert client.post(f"/api/packs/{pid2}/claims/{t['claim_id']}/attest", json=body).status_code == 404


def test_switch_off_refuses_route_and_ignores_existing(client, app, db, monkeypatch):
    pid, _ = pack_with(client, app)
    t = target(client, pid)
    assert attest(client, pid, t).status_code == 201
    monkeypatch.setattr(gate, "ATTESTATION_ENABLED", False)
    c = cov(client, pid)
    assert c["attestations"] == [] and c["export"]["allowed"] is False and c["attestation_enabled"] is False
    assert attest(client, pid, t).json()["error"] == "attestation_disabled"


def test_stale_attestation_after_edit_is_ignored_by_the_loader(client, app, db):
    """The attestation row stays, but a changed text hash means it counts for nothing."""
    pid, rid = pack_with(client, app)
    attest(client, pid, target(client, pid))
    assert client.put(f"/api/requirements/{rid}/draft", json={"text": TEXT.replace("ISO 9001", "ISO 14001")}).status_code in (200, 201)
    assert cov(client, pid)["attestations"] == []
    assert len(db.scalars(select(ClaimAttestation)).all()) == 1


def test_attest_rate_limit(client, app):
    pid, _ = pack_with(client, app)
    t = target(client, pid)
    limit = app.state.settings.tender_heavy_reads_per_minute
    codes_ = {attest(client, pid, t, note="short").status_code for _ in range(limit + 2)}
    assert 429 in codes_


# ---------- fix round 1 ----------
from app.tender import claimcheck as cc
from app.tender import export as ex
from app.tender_models import Requirement, TenderPack

Q2 = "2. Describe your cleaning quality system and accreditations again (maximum 300 words)."


def two_question_pack(client, app):
    pid, rid1 = confirmed_pack(client, app)
    r = client.post(f"/api/packs/{pid}/requirements", json={"text": Q2, "kind": "question", "ref": "2"})
    assert r.status_code == 201, r.text
    rid2 = r.json()["id"]
    assert client.patch(f"/api/requirements/{rid2}", json={"status": "confirmed"}).status_code == 200
    draft_now(client, app, pid)
    check_now(client, app, pid, Judge(one_unsupported))
    return pid, rid1, rid2


def attestable_of(client, pid, rid):
    got = [a for a in cov(client, pid)["attestable"] if a["requirement_id"] == rid]
    assert got, "no unsupported claim for that question"
    return got[0]


def header_texts(client, pid):
    resp = client.get(f"/api/packs/{pid}/export")
    assert resp.status_code == 200, resp.text
    return [p.text for p in Document(io.BytesIO(resp.content)).sections[0].header.paragraphs]


def body_text(client, pid):
    """Every paragraph and table cell of the exported document body (header and footer excluded)."""
    d = Document(io.BytesIO(client.get(f"/api/packs/{pid}/export").content))
    return "\n".join([p.text for p in d.paragraphs] + [c.text for t in d.tables for r in t.rows for c in r.cells])


@pytest.mark.parametrize("how", ["removed", "mandatory"])
def test_header_and_digest_ignore_attestations_of_a_question_that_left_the_export(client, app, db, how):
    """Reviewer C1: attest Q1, drop Q1 from the export, attest Q2, sign off, export: the header counts 1 and never quotes Q1."""
    pid, rid1, rid2 = two_question_pack(client, app)
    n1, n2 = "Q1 note payroll file 2026", "Q2 note HR system 2026"
    assert attest(client, pid, attestable_of(client, pid, rid1), note=n1).status_code == 201
    patch = {"status": "removed"} if how == "removed" else {"kind": "mandatory"}
    assert client.patch(f"/api/requirements/{rid1}", json=patch).status_code == 200
    assert pack_status(client, pid) == "drafting"
    assert attest(client, pid, attestable_of(client, pid, rid2), note=n2).status_code == 201
    c = cov(client, pid)
    assert [a["note"] for a in c["attestations"]] == [n2]
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 201
    texts = header_texts(client, pid)
    assert texts[1] == "Signed as true without evidence by owner@acme.test: 1 sentence(s), listed in the disclosure section"
    assert len(texts) == 2
    body = body_text(client, pid)
    assert n2 in body and n1 not in body


def test_digest_attest_lines_cover_confirmed_questions_only():
    reqs = [GateReq("r1", "question", "confirmed", None), GateReq("r2", "question", "removed", None),
            GateReq("r3", "mandatory", "confirmed", None)]
    drafts = [GateDraft(f"d{i}", f"r{i}", 1, TEXT, sha(TEXT), sha(TEXT)) for i in (1, 2, 3)]
    only_live = [GateClaim("d1", "unsupported", (3,), "model", True, "c1", "a1")]
    stray = only_live + [GateClaim("d2", "unsupported", (3,), "model", True, "c2", "a2"),
                         GateClaim("d3", "unsupported", (3,), "model", True, "c3", "a3")]
    assert drafts_digest(reqs, drafts, stray) == drafts_digest(reqs, drafts, only_live)
    assert drafts_digest(reqs, drafts, only_live) != drafts_digest(reqs, drafts)


# ---------- loader guards: each mutated row must stop counting ----------
def attested_pack(client, app, db):
    pid, _ = pack_with(client, app)
    assert attest(client, pid, target(client, pid)).status_code == 201
    p = db.scalar(select(TenderPack).where(TenderPack.id == uuid.UUID(pid)))
    return pid, p.tenant_id


def effective(db, pid, tenant_id=None):
    db.expire_all()
    p = db.scalar(select(TenderPack).where(TenderPack.id == uuid.UUID(pid)))
    return ex.load_rows(db, tenant_id or p.tenant_id, p.id).attestations


def test_loader_counts_a_clean_attestation(client, app, db):
    pid, _ = attested_pack(client, app, db)
    assert len(effective(db, pid)) == 1


def test_loader_ignores_attestation_when_claim_span_differs(client, app, db):
    pid, _ = attested_pack(client, app, db)
    db.scalar(select(ClaimAttestation)).claim_span = "some other sentence"
    db.commit()
    assert effective(db, pid) == []


def test_loader_ignores_attestation_when_claim_is_no_longer_unsupported(client, app, db):
    pid, _ = attested_pack(client, app, db)
    db.scalar(select(Claim).where(Claim.verdict == "unsupported")).verdict = "contradicted"
    db.commit()
    assert effective(db, pid) == []


def test_loader_ignores_attestation_when_attested_hash_differs_from_the_stored_hash(client, app, db):
    pid, _ = attested_pack(client, app, db)
    db.scalar(select(ClaimAttestation)).text_sha256 = sha("something the signer never saw")
    db.commit()
    assert effective(db, pid) == []


def test_loader_ignores_attestation_when_draft_text_no_longer_matches_its_stored_hash(client, app, db):
    pid, _ = attested_pack(client, app, db)
    a = db.scalar(select(ClaimAttestation))
    db.get(Draft, a.draft_id).text = TEXT + " Edited behind the hash."  # text_sha256 left alone
    db.commit()
    assert effective(db, pid) == []


def test_loader_filters_by_tenant(client, app, db):
    """The row is reachable by pack id alone; a different tenant id must still see nothing."""
    pid, tenant_id = attested_pack(client, app, db)
    assert len(effective(db, pid, tenant_id)) == 1
    p = db.scalar(select(TenderPack).where(TenderPack.id == uuid.UUID(pid)))
    rows = ex.load_rows(db, tenant_id, p.id)
    assert ex.effective_attestations(db, uuid.uuid4(), p.id, rows.requirements, rows.drafts, rows.claims) == []


# ---------- route and withdraw guards ----------
@pytest.mark.parametrize("patch", [{"status": "removed"}, {"kind": "mandatory"}])
def test_attest_is_refused_when_the_question_left_the_checklist(client, app, db, patch):
    pid, rid = pack_with(client, app)
    t = target(client, pid)
    assert client.patch(f"/api/requirements/{rid}", json=patch).status_code == 200
    r = attest(client, pid, t)
    assert r.status_code == 409 and r.json()["error"] == "claim_not_attestable"
    assert db.scalar(select(ClaimAttestation)) is None


def test_withdraw_through_another_pack_of_the_same_tenant_is_404(client, app, db):
    pid, _ = pack_with(client, app)
    a = attest(client, pid, target(client, pid)).json()
    pid2 = client.post("/api/packs", json={"title": "Second"}).json()["id"]
    assert client.delete(f"/api/packs/{pid2}/attestations/{a['id']}").status_code == 404
    assert client.post(f"/api/packs/{pid2}/attestations/{a['id']}/withdraw").status_code == 404
    assert db.scalar(select(ClaimAttestation)).voided_at is None


# ---------- pack_checked and the flag ----------
def test_pack_checked_accepts_a_blocked_draft_only_when_the_flag_is_on(client, app, db, monkeypatch):
    pid, tenant_id = attested_pack(client, app, db)
    d = db.scalar(select(Draft))
    assert d.status == "blocked"
    assert cc.pack_checked(db, tenant_id, uuid.UUID(pid)) is True       # gate is the judge: the claim is attested
    monkeypatch.setattr(gate, "ATTESTATION_ENABLED", False)
    assert cc.pack_checked(db, tenant_id, uuid.UUID(pid)) is False      # flag off: only checked_ok drafts count


def test_pack_checked_status_branch_does_not_trust_a_blocked_draft_when_the_flag_is_off(client, app, db, monkeypatch):
    """A `blocked` status with every claim fine (stale status) is accepted with the flag on and refused with it off."""
    pid, _ = confirmed_pack(client, app)
    draft_now(client, app, pid)
    check_now(client, app, pid, Judge(honest))
    d = db.scalar(select(Draft))
    d.status = "blocked"
    db.commit()
    tenant_id = d.tenant_id
    assert cc.pack_checked(db, tenant_id, uuid.UUID(pid)) is True
    monkeypatch.setattr(gate, "ATTESTATION_ENABLED", False)
    assert cc.pack_checked(db, tenant_id, uuid.UUID(pid)) is False


def test_withdraw_with_the_flag_off_leaves_the_pack_in_drafting(client, app, db, monkeypatch):
    pid, _ = pack_with(client, app)
    a = attest(client, pid, target(client, pid)).json()
    assert pack_status(client, pid) == "ready"
    monkeypatch.setattr(gate, "ATTESTATION_ENABLED", False)
    assert client.delete(f"/api/packs/{pid}/attestations/{a['id']}").json()["pack"]["status"] == "drafting"


def test_attestable_is_empty_when_the_flag_is_off(client, app, monkeypatch):
    pid, _ = pack_with(client, app)
    assert cov(client, pid)["attestable"]
    monkeypatch.setattr(gate, "ATTESTATION_ENABLED", False)
    c = cov(client, pid)
    assert c["attestable"] == [] and c["attestation_enabled"] is False


def test_recheck_of_the_same_text_stops_the_attestation_counting(client, app, db):
    pid, _ = pack_with(client, app)
    t = target(client, pid)
    assert attest(client, pid, t).json()["pack"]["status"] == "ready"
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 201
    assert client.post(f"/api/packs/{pid}/reopen").json()["pack"]["status"] == "ready"
    d = db.scalar(select(Draft))
    old_claim_ids = {str(c.id) for c in db.scalars(select(Claim))}
    d.check_sha256 = sha("force a re-check on the same text")  # same text, check marked stale
    db.commit()
    check_now(client, app, pid, Judge(one_unsupported))
    db.expire_all()
    c = cov(client, pid)
    assert c["attestations"] == []
    assert pack_status(client, pid) == "drafting"
    assert c["export"]["allowed"] is False and any(r.startswith("claims_blocked") for r in c["export"]["reasons"])
    new = target(client, pid)
    assert new["claim_id"] not in old_claim_ids and new["attestation_id"] is None
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 409
    assert len(db.scalars(select(ClaimAttestation)).all()) == 1  # the old row stays as history, counting for nothing


# ---------- delete_pack (security S1) ----------
def test_member_cannot_delete_a_pack_with_attestations_but_the_owner_can(client, app, new_client, outbox, db):
    pid, _ = pack_with(client, app)
    a = attest(client, pid, target(client, pid)).json()
    m = member_of(client, new_client, outbox)
    r = m.delete(f"/api/packs/{pid}")
    assert r.status_code == 403 and r.json()["error"] == "forbidden"
    assert db.scalar(select(ClaimAttestation)) is not None
    client.delete(f"/api/packs/{pid}/attestations/{a['id']}")  # withdrawn rows are audit history too
    assert m.delete(f"/api/packs/{pid}").status_code == 403
    assert db.scalar(select(ClaimAttestation)).voided_at is not None
    assert client.delete(f"/api/packs/{pid}").status_code == 204
    db.expire_all()
    assert db.scalar(select(ClaimAttestation)) is None


def test_member_can_still_delete_a_pack_without_audit_rows(client, app, new_client, outbox):
    pid, _ = pack_with(client, app)
    m = member_of(client, new_client, outbox)
    assert m.delete(f"/api/packs/{pid}").status_code == 204


# ---------- ATTESTATION_ENABLED parsing (security S3) ----------
@pytest.mark.parametrize("value,expected", [("1", True), ("true", True), ("TRUE", True), (" Yes ", True), ("on", True), ("On\n", True),
                                            ("0", False), ("false", False), ("no", False), ("off", False),
                                            ("", False), ("disable", False), ("disabled", False), ("n", False), ("y", False),
                                            ("enabled", False), ("2", False), ("tru", False)])
def test_env_flag_only_explicit_true_values_enable(monkeypatch, value, expected):
    monkeypatch.setenv("T312_FLAG", value)
    assert gate._env_flag("T312_FLAG", True) is expected


def test_env_flag_unset_uses_the_default(monkeypatch):
    monkeypatch.delenv("T312_FLAG", raising=False)
    assert gate._env_flag("T312_FLAG", True) is True and gate._env_flag("T312_FLAG", False) is False


def test_env_flag_warns_once_on_an_unrecognised_value(monkeypatch, caplog):
    monkeypatch.setenv("T312_WARN", "disable")
    monkeypatch.setattr(gate, "_warned", set())
    with caplog.at_level("WARNING", logger=gate.__name__):
        assert gate._env_flag("T312_WARN", True) is False
        assert gate._env_flag("T312_WARN", True) is False
    msgs = [r for r in caplog.records if "T312_WARN" in r.getMessage()]
    assert len(msgs) == 1 and "unrecognised" in msgs[0].getMessage()
    caplog.clear()
    monkeypatch.setenv("T312_WARN", "off")  # a clear false value is not a typo: no warning
    with caplog.at_level("WARNING", logger=gate.__name__):
        gate._env_flag("T312_WARN", True)
    assert not caplog.records


def test_module_default_is_enabled_when_unset(monkeypatch):
    monkeypatch.delenv("ATTESTATION_ENABLED", raising=False)
    assert gate._env_flag("ATTESTATION_ENABLED", True) is True


def test_coverage_attestable_skips_a_requirement_that_is_no_longer_a_question(client, app):
    """Reviewer N1: a question re-kinded to `mandatory` keeps its draft and claims, but must not be offered as attestable."""
    pid, rid = pack_with(client, app)
    assert len(cov(client, pid)["attestable"]) == 1
    assert client.patch(f"/api/requirements/{rid}", json={"kind": "mandatory"}).status_code == 200
    assert cov(client, pid)["attestable"] == []
