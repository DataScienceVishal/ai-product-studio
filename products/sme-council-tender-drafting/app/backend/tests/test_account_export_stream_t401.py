"""T-401 (T-389 L1): the account export is rate limited per tenant and streamed in chunks. The streamed JSON must equal
what the old whole-dict builder produced, also when a table has more rows than one chunk."""
import asyncio
import json
import logging
import time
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
            streamed = {k: list(rows) for k, rows in iter_tender_export(database.sessions, a.id, chunk)}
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


# ---- round 2: no pooled connection or transaction is held while the client is slow, caps, NaN ----

def _seed_tenant(app, email, tag, n=40):
    from sqlalchemy import select
    from app.models import User
    db = app.state.db.sessions()
    try:
        tid = db.scalar(select(User.tenant_id).where(User.email == email))
        rows = _chain(db, tid, tag)
        db.add_all([EvidenceItem(tenant_id=tid, display_no=k, document_id=rows["doc"].id, page_from=1, page_to=1,
                                 heading="H", text=f"{tag} item {k} " + "x" * 500) for k in range(2, n)])
        db.commit()
        return tid
    finally:
        db.close()


async def _drive(app, cookies, on_body):
    """Drive the ASGI app by hand; on_body(i) runs after body chunk i and may return 'disconnect' or seconds to stall."""
    disconnect = asyncio.Event()
    sent = []
    first = True

    async def receive():
        nonlocal first
        if first:
            first = False
            return {"type": "http.request", "body": b"", "more_body": False}
        await disconnect.wait()
        return {"type": "http.disconnect"}

    async def send(msg):
        sent.append(msg)
        if msg["type"] == "http.response.body":
            act = on_body(len([m for m in sent if m["type"] == "http.response.body"]))
            if act == "disconnect":
                disconnect.set()
                await asyncio.sleep(0.2)
            elif act:
                await asyncio.sleep(act)

    cookie = "; ".join(f"{k}={v}" for k, v in cookies.items())
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "GET", "scheme": "https",
             "path": "/api/account/export", "raw_path": b"/api/account/export", "query_string": b"", "root_path": "",
             "headers": [(b"host", b"testserver"), (b"cookie", cookie.encode())],
             "client": ("127.0.0.1", 1234), "server": ("testserver", 443), "state": {}}
    try:
        await app(scope, receive, send)
    except BaseException as exc:  # noqa
        return sent, exc
    return sent, None


def _alpha(new_client, app, monkeypatch, chunk=2, **settings):
    monkeypatch.setattr(app.state.settings, "account_export_chunk_rows", chunk)
    for k, v in settings.items():
        monkeypatch.setattr(app.state.settings, k, v)
    a = new_client()
    sign_up(a, email="a@alpha.test", company="Alpha")
    tid = _seed_tenant(app, "a@alpha.test", "a")
    return a, tid


def test_no_pool_connection_held_while_client_stalls_or_after_it_disconnects(new_client, app, monkeypatch):
    a, _ = _alpha(new_client, app, monkeypatch)
    pool = app.state.db.engine.pool
    assert pool.checkedout() == 0
    seen = []

    def stall(i):
        if i >= 3:  # past the head and into the tables: one chunk consumed, now the client stops reading
            seen.append(pool.checkedout())
            time.sleep(0.3)
            seen.append(pool.checkedout())
        return None
    sent, err = asyncio.run(_drive(app, dict(a.cookies), stall))
    assert err is None and seen and set(seen) == {0}, seen  # round 1: 2 while streaming
    assert json.loads(b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body"))
    # a client that goes away mid-stream
    sent, err = asyncio.run(_drive(app, dict(a.cookies), lambda i: "disconnect" if i == 3 else None))
    assert pool.checkedout() == 0
    assert app.state.export_slots._tenants == set()  # released without waiting for the garbage collector


def test_request_session_is_closed_before_the_body_streams(new_client, app, monkeypatch):
    a, _ = _alpha(new_client, app, monkeypatch)
    pool = app.state.db.engine.pool
    at_first_body = []
    sent, err = asyncio.run(_drive(app, dict(a.cookies), lambda i: at_first_body.append(pool.checkedout()) if i == 1 else None))
    assert err is None and at_first_body == [0]  # get_db's teardown only runs after the body, so the handler closed it


def test_client_disconnect_is_not_logged_as_an_error(new_client, app, monkeypatch, caplog):
    a, _ = _alpha(new_client, app, monkeypatch)
    with caplog.at_level(logging.INFO):
        asyncio.run(_drive(app, dict(a.cookies), lambda i: "disconnect" if i == 3 else None))
    assert not [r for r in caplog.records if r.levelno >= logging.ERROR], [r.getMessage() for r in caplog.records]
    assert any("abandoned" in r.getMessage() for r in caplog.records)


def test_one_export_in_flight_per_tenant_and_a_global_cap(new_client, app, monkeypatch):
    a, _ = _alpha(new_client, app, monkeypatch, account_exports_per_hour=50, account_exports_concurrent_global=1)
    b = new_client()
    sign_up(b, email="b@beta.test", company="Beta")
    codes = {}

    def during(i):
        if i == 2:
            codes["same"] = a.get("/api/account/export")
            codes["other"] = b.get("/api/account/export")  # global cap of 1 is full
        return None
    sent, err = asyncio.run(_drive(app, dict(a.cookies), during))
    assert err is None
    for r in codes.values():
        assert r.status_code == 429 and "Retry-After" in r.headers and r.json()["error"] == "export_in_progress"
    assert a.get("/api/account/export").status_code == 200  # released after the first finished
    assert b.get("/api/account/export").status_code == 200


def test_refused_by_the_cap_does_not_use_the_hourly_allowance(new_client, app, monkeypatch):
    a, _ = _alpha(new_client, app, monkeypatch, account_exports_per_hour=2)
    slots = app.state.export_slots if hasattr(app.state, "export_slots") else None
    from app.export_slots import slots_for
    tid = None
    codes = {}

    def during(i):
        if i == 2:
            codes["busy"] = [a.get("/api/account/export").status_code for _ in range(3)]
        return None
    asyncio.run(_drive(app, dict(a.cookies), during))
    assert codes["busy"] == [429, 429, 429]
    assert a.get("/api/account/export").status_code == 200  # the one started export used 1 of 2; the refusals none
    assert a.get("/api/account/export").status_code == 429 and a.get("/api/account/export").json()["error"] == "rate_limited"


def test_nan_is_not_streamed():
    from app.routes.account import _json
    with pytest.raises(ValueError):
        _json({"x": float("nan")})
