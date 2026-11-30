"""T-266 (T-265 review suggestions 1-5): the cache-put existence checks lock the rows (FOR KEY SHARE), no cache row for a
tender document deleted mid-extract, maintenance crashes go through the redacting log, handlers forward pack_id."""
import logging
import re
import sys
import threading
import time
import uuid

import pytest
from sqlalchemy import event, func, select

from app import maintenance
from app.logs import setup_logging
from app.models import Tenant
from app.tender import claimcheck as cc
from app.tender import draft as dr
from app.tender import extract as ex
from app.tender import llm
from app.tender.llm import run_task
from app.tender.scripted_ai import ScriptedFakeAI
from app.tender_models import AICache, SourceDocument, TenderPack

from .conftest import sign_up, verify_email
from .test_tender_ai import SPEC, CountingAI, MemBudget
from .test_tender_claimcheck import Judge, honest
from .test_tender_draft import confirmed_pack, draft_now, run
from .test_tender_extract import setup_pack

SECRET = "CONFIDENTIAL staff name Jane Doe salary 90000"


@pytest.fixture
def tenant(database):
    with database.sessions() as db:
        t = Tenant(name="T266")
        db.add(t); db.commit()
        return t.id


@pytest.fixture
def client(new_client, outbox):
    c = new_client()
    sign_up(c)
    verify_email(c, outbox)
    return c


def _count(database, tenant):
    with database.sessions() as db:
        return db.scalar(select(func.count()).select_from(AICache).where(AICache.tenant_id == tenant))


def _pack_and_doc(database, tenant):
    with database.sessions() as db:
        pack = TenderPack(tenant_id=tenant, title="P")
        db.add(pack); db.commit()
        doc = SourceDocument(tenant_id=tenant, pack_id=pack.id, kind="tender", filename="t.pdf", mime="application/pdf", page_mode="pdf_page",
                             size_bytes=1, sha256="0" * 64)
        db.add(doc); db.commit()
        return pack.id, doc.id


def _put(database, tenant, key, **kw):
    llm._cache_put(database.sessions, tenant, key, SPEC.output_model(answer="ok"), 1, 1, **kw)


def test_s1_existence_checks_lock_the_rows_for_key_share(database, tenant):
    pack_id, doc_id = _pack_and_doc(database, tenant)
    seen = []

    @event.listens_for(database.engine, "before_cursor_execute")
    def grab(conn, cursor, statement, *a):
        seen.append(statement)

    try:
        _put(database, tenant, "k1", pack_id=pack_id, document_id=doc_id)
    finally:
        event.remove(database.engine, "before_cursor_execute", grab)
    locks = [q for q in seen if "FROM tender_packs" in q or "FROM source_documents" in q]
    assert len(locks) == 2 and all(q.rstrip().endswith("FOR KEY SHARE") for q in locks), locks
    assert _count(database, tenant) == 1      # the existing behaviour holds


@pytest.mark.parametrize("target", ["pack", "document"])
def test_s1_a_delete_that_commits_first_is_seen_and_one_that_waits_clears_the_new_row(database, tenant, monkeypatch, target):
    pack_id, doc_id = _pack_and_doc(database, tenant)
    model, row_id = (TenderPack, pack_id) if target == "pack" else (SourceDocument, doc_id)
    kw = {"pack_id": pack_id} if target == "pack" else {"document_id": doc_id}
    # real two-session ordering: the put holds the key-share lock; the delete must wait for it, then clear the row.
    from app.tender.service import delete_row
    put_has_lock, release_put, delete_done = threading.Event(), threading.Event(), threading.Event()
    real_insert = llm.pg_insert

    def slow_insert(*a, **k):
        put_has_lock.set()                       # the lock is held; the insert is about to run
        assert release_put.wait(10)
        return real_insert(*a, **k)

    def deleter():
        assert put_has_lock.wait(10)
        with database.sessions() as db:
            delete_row(db, db.get(model, row_id))
        delete_done.set()

    t = threading.Thread(target=deleter)
    t.start()
    monkeypatch.setattr(llm, "pg_insert", slow_insert)
    timer = threading.Timer(1.0, release_put.set)
    timer.start()
    try:
        _put(database, tenant, "k2", **kw)
    finally:
        release_put.set()
        timer.join(5)
        t.join(15)
    monkeypatch.setattr(llm, "pg_insert", real_insert)
    assert delete_done.is_set()
    assert _count(database, tenant) == 0       # the delete waited for the put, then removed its row
    _put(database, tenant, "k3", **kw)         # now the row is gone: seen, no write
    assert _count(database, tenant) == 0


def test_s2_no_cache_row_when_the_tender_document_was_deleted_during_the_call(database, tenant):
    pack_id, doc_id = _pack_and_doc(database, tenant)
    run_task(SPEC, {"q": "alive"}, tenant, MemBudget(), provider=CountingAI(), sessions=database.sessions,
             pack_id=pack_id, document_id=doc_id)
    assert _count(database, tenant) == 1

    class DeletesDocDuringCall(CountingAI):
        def complete(self, *a, **k):
            with database.sessions() as db:
                db.delete(db.get(SourceDocument, doc_id)); db.commit()
            return super().complete(*a, **k)

    result = run_task(SPEC, {"q": "gone"}, tenant, MemBudget(), provider=DeletesDocDuringCall(), sessions=database.sessions,
                      pack_id=pack_id, document_id=doc_id)
    assert result.output.answer == "ok"
    assert _count(database, tenant) == 1      # no new row (the pack still exists)


def test_s2_extract_passes_the_document_id(client, app, monkeypatch):
    pid = setup_pack(client)
    calls = []
    real = ex.run_task
    monkeypatch.setattr(ex, "run_task", lambda *a, **k: (calls.append(k), real(*a, **k))[1])
    client.post(f"/api/packs/{pid}/extract")
    assert run(app)
    assert calls and all(isinstance(c.get("document_id"), uuid.UUID) for c in calls)


def test_s3_a_crash_in_maintenance_main_is_logged_redacted_and_exits_non_zero(monkeypatch, capsys):
    root = logging.getLogger()
    saved, level = list(root.handlers), root.level

    class Boom:
        def __init__(self, *a, **k): pass
        def sessions(self):
            raise RuntimeError(f"password={SECRET} " * 3)
        def dispose(self): pass

    monkeypatch.setattr(maintenance, "Database", Boom)
    monkeypatch.setattr(sys, "argv", ["maintenance", "purge"])
    try:
        with pytest.raises(SystemExit) as exit_:
            maintenance.main()
        out = capsys.readouterr()
    finally:
        root.handlers[:] = saved
        root.setLevel(level)
    assert exit_.value.code == 1
    assert "maintenance failed" in out.err + out.out
    assert "Jane Doe" not in out.err + out.out and SECRET not in out.err + out.out


def _spy(monkeypatch, module, seen):
    real = module.run_task
    monkeypatch.setattr(module, "run_task", lambda *a, **k: (seen.append(k.get("pack_id")), real(*a, **k))[1])


def test_s4_extract_draft_and_claimcheck_handlers_forward_the_pack_id(client, app, monkeypatch):
    seen = {"extract": [], "draft": [], "claimcheck": []}
    _spy(monkeypatch, ex, seen["extract"]); _spy(monkeypatch, dr, seen["draft"]); _spy(monkeypatch, cc, seen["claimcheck"])
    pid, _ = confirmed_pack(client, app)
    draft_now(client, app, pid)
    assert client.post(f"/api/packs/{pid}/check").status_code == 202
    run(app, Judge(honest))
    for kind, ids in seen.items():
        assert ids and set(ids) == {uuid.UUID(pid)}, (kind, ids)


def test_s5_the_safe_loc_alias_is_gone():
    assert not hasattr(llm, "_safe_loc")
    assert llm.safe_loc(("a", 0, "b c")) == "a.0.?"
