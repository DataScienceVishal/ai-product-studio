"""T-381: the demo seed and the "Try with sample data" endpoint. No model is called anywhere here."""
import json
from pathlib import Path

import pytest
from sqlalchemy import func, select

from app.models import AIUsage, Tenant, User
from app.tender import demo_seed
from app.tender_models import AITask, Claim, Draft, EvidenceItem, Requirement, SourceDocument, TenderPack

from .conftest import PASSWORD, sign_up, verify_email
from .tender_files import words
from .test_tender_ingest import up

DEMO_DATA = Path(__file__).resolve().parents[3] / "demo-data"


@pytest.fixture
def db(app):
    s = app.state.db.sessions()
    yield s
    s.close()


def count(db, model, **where):
    q = select(func.count()).select_from(model)
    for k, v in where.items():
        q = q.where(getattr(model, k) == v)
    return db.scalar(q)


def no_ai(app, ai, db):
    assert ai.calls == []
    assert count(db, AITask) == 0 and count(db, AIUsage) == 0


def test_seed_is_idempotent_and_prints_a_password_once(app, ai, db, settings, monkeypatch):
    monkeypatch.delenv("DEMO_OWNER_PASSWORD", raising=False)
    first = demo_seed.seed_demo(db, settings)
    assert first["user_created"] is True and first["password"] and len(first["password"]) >= 16
    sample = first["sample_data"]
    assert sample["evidence_documents"] == 32 and sample["requirements"] == 12 and sample["drafts"] == 5
    snapshot = {m.__name__: count(db, m) for m in (Tenant, User, SourceDocument, EvidenceItem, TenderPack, Requirement, Draft, Claim)}
    second = demo_seed.seed_demo(db, settings)
    assert second["user_created"] is False and second["password"] is None and second["sample_data"] == "already loaded"
    assert {m.__name__: count(db, m) for m in (Tenant, User, SourceDocument, EvidenceItem, TenderPack, Requirement, Draft, Claim)} == snapshot
    assert snapshot["Tenant"] == 1 and snapshot["TenderPack"] == 1 and snapshot["User"] == 1
    no_ai(app, ai, db)


def test_seed_uses_the_password_from_the_environment(client_login, db, settings, monkeypatch):
    monkeypatch.setenv("DEMO_OWNER_PASSWORD", PASSWORD)
    result = demo_seed.seed_demo(db, settings)
    assert result["password"] is None
    r = client_login.post("/api/auth/login", json={"email": demo_seed.DEMO_EMAIL, "password": PASSWORD})
    assert r.status_code == 200, r.text
    # the demo owner sees the loaded pack, with drafts and recorded claims, through the normal API
    packs = client_login.get("/api/packs").json()["packs"]
    assert len(packs) == 1 and packs[0]["title"].startswith("S04")
    reqs = client_login.get(f"/api/packs/{packs[0]['id']}/requirements").json()["requirements"]
    assert len(reqs) == 12
    q = next(r for r in reqs if r["ref"] == "4.2(a)")
    assert client_login.get(f"/api/requirements/{q['id']}/draft").status_code == 200
    claims = client_login.get(f"/api/requirements/{q['id']}/claims").json()
    assert any(c["verdict"] == "unsupported" for c in claims["claims"])
    assert client_login.get(f"/api/packs/{packs[0]['id']}/coverage").status_code == 200


@pytest.fixture
def client_login(new_client):
    return new_client()


def test_seed_refuses_a_weak_password(db, settings, monkeypatch):
    monkeypatch.setenv("DEMO_OWNER_PASSWORD", "short")
    with pytest.raises(demo_seed.SampleDataError) as err:
        demo_seed.seed_demo(db, settings)
    assert err.value.code == "weak_password" and count(db, Tenant) == 0


@pytest.fixture
def owner_client(new_client, outbox):
    c = new_client()
    sign_up(c)
    verify_email(c, outbox)
    return c


def test_endpoint_loads_the_sample_into_the_callers_tenant_and_makes_no_ai_call(owner_client, app, ai, db):
    r = owner_client.post("/api/sample-data")
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["evidence_documents"] == 32 and body["drafts"] == 5
    docs = owner_client.get("/api/evidence/documents").json()["documents"]
    assert len(docs) == 32
    # every recorded citation points at a passage that exists in this tenant
    numbers = set(db.scalars(select(EvidenceItem.display_no)))
    cited = {n for d in db.scalars(select(Draft)) for n in d.cited_ids}
    models = set(db.scalars(select(Draft.model)))
    assert models == {demo_seed.MODEL_LABEL} and "gpt" not in demo_seed.MODEL_LABEL
    from app.tender_models import Requirement as R
    assert set(db.scalars(select(R.origin))) == {"sample"}
    pk = owner_client.get(f"/api/packs/{body['pack_id']}").json()
    assert pk["sample"] is True
    # four questions are left undrafted on purpose
    reqs = owner_client.get(f"/api/packs/{body['pack_id']}/requirements").json()["requirements"]
    undrafted = [r["ref"] for r in reqs if r["kind"] == "question" and owner_client.get(f"/api/requirements/{r['id']}/draft").json()["draft"] is None]
    assert sorted(undrafted) == ["4.4(b)", "4.5", "4.6", "4.8"]
    assert cited and cited <= numbers and max(numbers) == len(numbers)
    # claim-check rows are present and a draft with an unsupported sentence is blocked from export
    pid = body["pack_id"]
    check = owner_client.get(f"/api/packs/{pid}/export-check")
    assert check.status_code == 200 and check.json()["allowed"] is False
    no_ai(app, ai, db)


def test_endpoint_refuses_when_evidence_exists(owner_client, db):
    assert up(owner_client, "/api/evidence/documents", words(60).encode(), "mine.txt", category="policy").status_code == 201
    r = owner_client.post("/api/sample-data")
    assert r.status_code == 409 and r.json()["error"] == "sample_data_exists"
    assert count(db, TenderPack) == 0 and count(db, SourceDocument) == 1


def test_endpoint_refuses_a_second_load_and_a_deleted_library(owner_client, db):
    assert owner_client.post("/api/sample-data").status_code == 201
    assert owner_client.post("/api/sample-data").status_code == 409
    for d in owner_client.get("/api/evidence/documents").json()["documents"]:
        owner_client.delete(f"/api/documents/{d['id']}")
    # soft-deleted evidence still counts: E-numbers are never reused
    assert owner_client.post("/api/sample-data").status_code == 409
    assert count(db, TenderPack) == 1


def test_another_tenant_sees_nothing_and_cannot_open_the_sample_pack(owner_client, new_client, outbox):
    pid = owner_client.post("/api/sample-data").json()["pack_id"]
    other = new_client()
    sign_up(other, email="other@rival.test", company="Rival Ltd")
    verify_email(other, outbox)
    assert other.get("/api/evidence/documents").json()["documents"] == []
    assert other.get("/api/packs").json()["packs"] == []
    assert other.get(f"/api/packs/{pid}").status_code == 404
    assert other.get(f"/api/packs/{pid}/requirements").status_code == 404
    assert other.get("/api/evidence/search", params={"q": "cleaning"}).json()["results"] == []
    # and the other tenant can load its own copy independently
    assert other.post("/api/sample-data").status_code == 201
    assert len(owner_client.get("/api/packs").json()["packs"]) == 1


def test_endpoint_needs_sign_in_and_the_csrf_header(new_client, owner_client):
    anon = new_client()
    assert anon.post("/api/sample-data").status_code == 401
    nocsrf = new_client(csrf=False)
    assert nocsrf.post("/api/sample-data").status_code in (401, 403)


def test_endpoint_is_owner_only(app, owner_client, db, new_client):
    from app.models import User as U
    from app.security import hash_password
    tid = db.scalar(select(U.tenant_id).where(U.email == "owner@acme.test"))
    db.add(U(tenant_id=tid, email="member@acme.test", password_hash=hash_password(PASSWORD), role="member",
             email_verified_at=db.scalar(select(U.email_verified_at).where(U.email == "owner@acme.test"))))
    db.commit()
    m = new_client()
    assert m.post("/api/auth/login", json={"email": "member@acme.test", "password": PASSWORD}).status_code == 200
    r = m.post("/api/sample-data")
    assert r.status_code == 403
    assert count(db, TenderPack) == 0


def test_endpoint_is_rate_limited(owner_client, app):
    app.state.settings.tender_heavy_reads_per_minute = 1
    codes = [owner_client.post("/api/sample-data").status_code for _ in range(2)]
    assert codes == [201, 429]


def test_bundled_sample_files_match_the_demo_data_folder():
    ev = sorted((demo_seed.SAMPLE_DIR / "evidence").glob("*.md"))
    assert len(ev) == 32
    for f in ev:
        assert f.read_bytes() == (DEMO_DATA / "evidence" / f.name).read_bytes(), f.name
    assert (demo_seed.SAMPLE_DIR / demo_seed.PACK_FILE).read_bytes() == (DEMO_DATA / "packs" / demo_seed.PACK_FILE).read_bytes()


def test_recorded_run_says_it_is_offline_and_fictional():
    rec = demo_seed.recorded()
    assert "no live model call" in rec["note"] and "fictional" in rec["note"]
    text = json.dumps(rec)
    assert "gpt" not in text.lower() and '"fake"' not in text
    assert {d["model"] for r in rec["requirements"] for d in r["drafts"]} == {demo_seed.MODEL_LABEL}
    assert {r["origin"] for r in rec["requirements"]} == {"sample"}
    import re
    emails = set(re.findall(r"[\w.+-]+@[\w.-]+", text))
    assert all(e.endswith(".example") for e in emails), emails
    # no draft is a raw evidence file (markdown heading or document-control line)
    for r in rec["requirements"]:
        for d in r["drafts"]:
            assert not d["text"].lstrip().startswith("#") and "Document ref" not in d["text"], r["ref"]


def test_two_parallel_loads_make_one_pack(owner_client, app, db):
    import threading
    from app.models import User as U
    tid = db.scalar(select(U.tenant_id).where(U.email == "owner@acme.test"))
    uid = db.scalar(select(U.id).where(U.email == "owner@acme.test"))
    out = []

    def go():
        with app.state.db.sessions() as s:
            try:
                out.append(demo_seed.load_sample_data(s, app.state.settings, tid, uid)["pack_id"])
            except demo_seed.SampleDataError as e:
                out.append(e.code)
    ts = [threading.Thread(target=go) for _ in range(2)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert len([o for o in out if len(o) == 36]) == 1, out
    assert {o for o in out if len(o) != 36} <= {"sample_data_exists", "tenant_busy"}
    db.expire_all()
    assert count(db, TenderPack) == 1 and count(db, SourceDocument, kind="evidence") == 32


def test_sample_flag_comes_from_the_column_not_the_buyer(owner_client, db):
    """T-393: the banner marker is TenderPack.is_sample. The seed sets it; the buyer text alone does not."""
    pid = owner_client.post("/api/sample-data").json()["pack_id"]
    row = db.get(TenderPack, pid)
    assert row.is_sample is True and row.buyer == demo_seed.SAMPLE_BUYER
    assert owner_client.get(f"/api/packs/{pid}").json()["sample"] is True
    # a buyer edited away from the marker string keeps the flag; the flag, not the string, decides
    row.buyer = "Someone else"
    db.commit()
    assert owner_client.get(f"/api/packs/{pid}").json()["sample"] is True
    assert not hasattr(__import__("app.routes.tender", fromlist=["x"]), "SAMPLE_BUYER")


def test_user_cannot_set_is_sample_through_the_api(owner_client, db):
    """T-393: a pack created through the API is never a sample, whatever the body says, and the buyer marker string does not make it one."""
    body = {"title": "Mine", "buyer": demo_seed.SAMPLE_BUYER, "is_sample": True, "sample": True}
    r = owner_client.post("/api/packs", json=body)
    assert r.status_code in (200, 201), r.text
    assert r.json()["sample"] is False
    assert db.get(TenderPack, r.json()["id"]).is_sample is False
    assert owner_client.get(f"/api/packs/{r.json()['id']}").json()["sample"] is False
    assert owner_client.get("/api/packs").json()["packs"][0]["sample"] is False
    # no route offers a pack update that could carry the flag
    pid = r.json()["id"]
    for method in ("put", "patch"):
        resp = getattr(owner_client, method)(f"/api/packs/{pid}", json={"is_sample": True})
        assert resp.status_code in (404, 405, 422), (method, resp.status_code)
    assert db.get(TenderPack, pid).is_sample is False
