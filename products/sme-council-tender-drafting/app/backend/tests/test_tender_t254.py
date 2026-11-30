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
    assert h == ("Draft prepared with AI assistance; reviewed by Ann Lee (signed off in-app by the account "
                 f"owner@acme.test) on {so.signed_at:%d %B %Y}")


def test_export_header_for_a_removed_signer(client, app, db):
    pid, _ = ready_pack(client, app)
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 201
    so = db.scalar(select(Signoff))
    so.reviewer_user_id = None
    db.commit()
    assert "(signed off in-app by an account since removed)" in header_of(client.get(f"/api/packs/{pid}/export"))


def test_export_header_after_the_signer_account_is_really_removed(client, app, new_client, outbox, db):
    """T-264 S4: a pre-T-254 member signer. The owner removes the account, so ON DELETE SET NULL runs on the real FK."""
    from app.models import User
    pid, _ = ready_pack(client, app)
    member_of(client, new_client, outbox)  # called for its side effect: it creates the member account
    member = db.scalar(select(User).where(User.role == "member"))
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 201
    so = db.scalar(select(Signoff))
    so.reviewer_user_id = member.id  # as signed before T-254 made sign-off owner-only
    db.commit()
    assert client.delete(f"/api/team/members/{member.id}").status_code == 204
    db.expire_all()
    so = db.scalar(select(Signoff))
    assert so is not None and so.reviewer_user_id is None
    assert "(signed off in-app by an account since removed)" in header_of(client.get(f"/api/packs/{pid}/export"))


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


def test_reopen_does_not_let_a_member_delete_the_audit(client, app, new_client, outbox, db):
    """Review C1: a member reopened an exported pack (status back to ready) and then deleted it with its records."""
    from app.tender_models import ExportRecord
    pid, _ = ready_pack(client, app)
    m = member_of(client, new_client, outbox)
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 201
    assert client.get(f"/api/packs/{pid}/export", headers={"X-Requested-With": "fetch"}).status_code == 200
    # T-264: a member can no longer reopen at all, so the owner reopens (200). A second reopen is 409: the pack is not signed.
    for who, expected in ((client, 200), (client, 409)):
        assert who.post(f"/api/packs/{pid}/reopen").status_code == expected
        assert pack_status(client, pid) not in ("signed", "exported")
        r = m.delete(f"/api/packs/{pid}")
        assert r.status_code == 403 and r.json()["error"] == "forbidden"
    db.expire_all()
    assert db.get(TenderPack, pid) is not None
    assert db.scalar(select(Signoff)) is not None and db.scalar(select(ExportRecord)) is not None


def test_member_cannot_reopen_a_signed_pack(client, app, new_client, outbox, db):
    """T-264 S3: reopen is owner-only, like sign-off. The member gets 403, nothing changes, and the owner still can."""
    pid, _ = ready_pack(client, app)
    m = member_of(client, new_client, outbox)
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 201
    r = m.post(f"/api/packs/{pid}/reopen")
    assert r.status_code == 403 and r.json()["error"] == "forbidden" and "owner" in r.json()["message"]
    assert pack_status(client, pid) == "signed"
    db.expire_all()
    assert db.scalar(select(Signoff)).voided_at is None
    assert client.post(f"/api/packs/{pid}/reopen").status_code == 200
    assert pack_status(client, pid) != "signed"


def test_pack_deleted_after_scoping_is_404_not_500(client, app, monkeypatch):
    """T-264 R1: a concurrent delete wins between get_scoped and the row lock. _lock_pack must answer 404, not None.
    get_scoped is stubbed out here so the route reaches _lock_pack with a pack id that no longer exists."""
    import uuid
    from app.routes import tender as t
    ready_pack(client, app)  # signs the owner in
    gone = uuid.uuid4()
    monkeypatch.setattr(t, "get_scoped", lambda *a, **k: None)
    for r in (client.post(f"/api/packs/{gone}/reopen"), client.delete(f"/api/packs/{gone}"),
              client.get(f"/api/packs/{gone}/export", headers={"X-Requested-With": "fetch"})):
        assert r.status_code == 404 and r.json()["error"] == "not_found", (r.status_code, r.text)


def test_signoff_on_a_pack_deleted_after_scoping_is_404_not_500(client, app, monkeypatch):
    """T-265: sign_off uses _lock_pack too, so a concurrent delete that wins gives 404, not an AttributeError 500."""
    import uuid
    from app.routes import tender as t
    ready_pack(client, app)
    monkeypatch.setattr(t, "get_scoped", lambda *a, **k: None)
    r = client.post(f"/api/packs/{uuid.uuid4()}/signoff", json=SIGN)
    assert r.status_code == 404 and r.json()["error"] == "not_found", (r.status_code, r.text)


def test_lock_pack_contract(client, app, db):
    """T-265: _lock_pack directly. A missing id raises 404, another tenant's pack is not found either, and a real pack
    comes back."""
    import uuid
    import pytest
    from app.errors import AppError
    from app.routes.tender import _lock_pack
    pid, _ = ready_pack(client, app)
    tenant_id = db.scalar(select(TenderPack.tenant_id).where(TenderPack.id == pid))
    assert _lock_pack(db, tenant_id, uuid.UUID(str(pid))).id == uuid.UUID(str(pid))
    for tid, p in ((tenant_id, uuid.uuid4()), (uuid.uuid4(), uuid.UUID(str(pid)))):
        with pytest.raises(AppError) as e:
            _lock_pack(db, tid, p)
        assert e.value.status == 404 and e.value.code == "not_found"
