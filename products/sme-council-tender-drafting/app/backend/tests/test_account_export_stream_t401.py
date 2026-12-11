"""T-401 (T-389 L1): the account export is rate limited per tenant and streamed in chunks. The streamed JSON must equal
what the old whole-dict builder produced, also when a table has more rows than one chunk."""
import json
import uuid

import pytest

from app.models import Tenant
from app.tender_export import iter_tender_export, tender_export
from app.tender_models import EvidenceItem

from .conftest import sign_up
from .test_tender_model import _chain


def test_iter_export_equals_tender_export_across_chunks(database):
    db = database.sessions()
    try:
        a, b = Tenant(name="Alpha"), Tenant(name="Beta")
        db.add_all([a, b]); db.commit()
        rows_a = _chain(db, a.id, "a"); _chain(db, b.id, "b")
        db.add_all([EvidenceItem(tenant_id=a.id, display_no=n, document_id=rows_a["doc"].id, page_from=1, page_to=1,
                                 heading="H", text=f"policy text {n}") for n in range(2, 13)])
        db.commit()
        whole = tender_export(db, a.id)
        assert len(whole["evidence_items"]) == 12
        for chunk in (1, 5, 12, 500):  # smaller than, around and above the table size
            streamed = {k: list(rows) for k, rows in iter_tender_export(db, a.id, chunk)}
            assert list(streamed) == list(whole)
            assert {k: sorted(v, key=lambda r: r["id"]) for k, v in streamed.items()} == \
                   {k: sorted(v, key=lambda r: r["id"]) for k, v in whole.items()}
            assert {r["tenant_id"] for v in streamed.values() for r in v} == {str(a.id)}
    finally:
        db.close()


def test_http_export_streams_valid_json_with_chunking(new_client, app, monkeypatch):
    monkeypatch.setattr(app.state.settings, "account_export_chunk_rows", 2)
    a, b = new_client(), new_client()
    sign_up(a, email="a@alpha.test", company="Alpha")
    sign_up(b, email="b@beta.test", company="Beta")
    db = app.state.db.sessions()
    try:
        for who, tag in (("a@alpha.test", "alpha"), ("b@beta.test", "beta")):
            from app.models import User
            from sqlalchemy import select
            tid = db.scalar(select(User.tenant_id).where(User.email == who))
            rows = _chain(db, tid, tag[0])
            db.add_all([EvidenceItem(tenant_id=tid, display_no=n, document_id=rows["doc"].id, page_from=1, page_to=1,
                                     heading="H", text=f"{tag} item {n}") for n in range(2, 8)])
            db.commit()
            if tag == "alpha":
                alpha_tid = tid
        expected = tender_export(db, alpha_tid)
    finally:
        db.close()
    r = a.get("/api/account/export")
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/json")
    data = json.loads(r.content)
    assert list(data)[:3] == ["tenant", "users", "subscription"] and list(data)[-1] == "ai_tokens_this_month"
    assert data["tenant"]["name"] == "Alpha" and [u["email"] for u in data["users"]] == ["a@alpha.test"]
    for key, rows in expected.items():
        assert sorted(data[key], key=lambda x: x["id"]) == sorted(rows, key=lambda x: x["id"]), key
    assert len(data["evidence_items"]) == 7
    assert "beta" not in r.text.lower().replace("alpha", "")  # no trace of the other tenant


def test_export_is_rate_limited_per_tenant(new_client, app, monkeypatch):
    monkeypatch.setattr(app.state.settings, "account_exports_per_hour", 2)
    a, b = new_client(), new_client()
    sign_up(a, email="a@alpha.test", company="Alpha")
    sign_up(b, email="b@beta.test", company="Beta")
    assert [a.get("/api/account/export").status_code for _ in range(2)] == [200, 200]
    r = a.get("/api/account/export")
    assert r.status_code == 429 and r.json()["error"] == "rate_limited" and "Retry-After" in r.headers
    assert b.get("/api/account/export").status_code == 200  # other tenant unaffected
