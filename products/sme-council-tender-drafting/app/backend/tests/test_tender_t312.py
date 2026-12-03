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
    hdr = Document(io.BytesIO(resp.content)).sections[0].header
    texts = [p.text for p in hdr.paragraphs]
    assert texts[1] == "Signed as true without evidence by owner@acme.test: 1 sentence(s)"
    t_span = db.scalar(select(ClaimAttestation)).claim_span
    assert t_span in texts[2] and NOTE in texts[2]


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
                                  "Payroll export\nNov 2026", "Payroll\x00export Nov", "​​​​​​​​​​​​​"])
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
