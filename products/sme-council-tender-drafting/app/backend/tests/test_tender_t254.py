"""T-254 (security L5): sign-off is owner-only, the export names the signed-in signer, and signed or exported packs
can be deleted only by the owner."""
from __future__ import annotations

import io

from docx import Document
from sqlalchemy import select

from app.tender_models import Signoff, TenderPack

from .conftest import sign_up
from .test_tender_claimcheck import Judge, check_now, client, db, evidence_doc, honest, pack_status  # noqa: F401
from .test_tender_draft import confirmed_pack
from .test_tender_review import SIGN, ready_pack
from .test_team import _accept, _invite


def member_of(client, new_client, outbox):
    _, token = _invite(client, outbox)
    m = new_client()
    assert _accept(m, token).status_code == 201
    return m


def header_of(resp) -> str:
    return Document(io.BytesIO(resp.content)).sections[0].header.paragraphs[0].text


def test_member_cannot_sign_off_and_no_row_is_written(client, app, new_client, outbox, db):
    pid, _ = ready_pack(client, app)
    m = member_of(client, new_client, outbox)
    r = m.post(f"/api/packs/{pid}/signoff", json=SIGN)
    assert r.status_code == 403 and r.json()["error"] == "forbidden"
    assert db.scalar(select(Signoff)) is None and pack_status(client, pid) == "ready"


def test_owner_can_sign_off_and_cross_tenant_is_404(client, app, new_client, db):
    pid, _ = ready_pack(client, app)
    other = new_client()
    sign_up(other, email="o254@o.test", company="O254")
    assert other.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 404
    assert db.scalar(select(Signoff)) is None
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 201
    assert pack_status(client, pid) == "signed"


def test_export_header_has_typed_name_and_signer_email(client, app, db):
    pid, _ = ready_pack(client, app)
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 201
    h = header_of(client.get(f"/api/packs/{pid}/export"))
    so = db.scalar(select(Signoff))
    assert h == ("Draft prepared with AI assistance; reviewed by Ann Lee (signed off in-app by the account owner, "
                 f"owner@acme.test) on {so.signed_at:%d %B %Y}")


def test_export_header_for_a_removed_signer(client, app, db):
    pid, _ = ready_pack(client, app)
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 201
    so = db.scalar(select(Signoff))
    so.reviewer_user_id = None
    db.commit()
    assert "(signed off in-app by the account owner, a since-removed user)" in header_of(client.get(f"/api/packs/{pid}/export"))


def test_member_cannot_delete_signed_or_exported_pack(client, app, new_client, outbox, db):
    pid, _ = ready_pack(client, app)
    m = member_of(client, new_client, outbox)
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 201
    r = m.delete(f"/api/packs/{pid}")
    assert r.status_code == 403 and r.json()["error"] == "forbidden" and "owner" in r.json()["message"]
    assert client.get(f"/api/packs/{pid}/export").status_code == 200
    assert m.delete(f"/api/packs/{pid}").status_code == 403
    db.expire_all()
    assert db.get(TenderPack, pid) is not None and db.scalar(select(Signoff)) is not None
    assert client.delete(f"/api/packs/{pid}").status_code == 204  # the owner may
    assert client.get(f"/api/packs/{pid}").status_code == 404


def test_member_can_delete_unsigned_pack_and_cross_tenant_is_404(client, app, new_client, outbox):
    pid, _ = confirmed_pack(client, app)
    m = member_of(client, new_client, outbox)
    other = new_client()
    sign_up(other, email="o254b@o.test", company="O254B")
    assert other.delete(f"/api/packs/{pid}").status_code == 404
    assert m.delete(f"/api/packs/{pid}").status_code == 204
