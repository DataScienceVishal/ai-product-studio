"""T-263 leftovers (S1, S3, S6): log loc never echoes input keys; no cache row for a deleted pack; the maintenance CLI
sets up redacting logs."""
import logging
import sys
import uuid

import pytest
from pydantic import BaseModel, ValidationError
from sqlalchemy import func, select

from app import maintenance
from app.logs import JsonFormatter, safe_exception
from app.models import Tenant
from app.tender.llm import run_task
from app.tender_models import AICache, TenderPack

from .test_tender_ai import SPEC, CountingAI, MemBudget

SECRET = "CONFIDENTIAL staff name Jane Doe salary 90000"


class WithDict(BaseModel):
    m: dict[str, int]


def test_s1_validation_error_log_does_not_echo_dict_keys():
    with pytest.raises(ValidationError) as caught:
        WithDict.model_validate({"m": {SECRET: "x"}})
    try:
        raise caught.value
    except ValidationError:
        text = safe_exception(sys.exc_info())
    assert "Jane" not in text and SECRET not in text
    assert "int_parsing@m.?" in text


@pytest.fixture
def tenant(database):
    with database.sessions() as db:
        t = Tenant(name="T265")
        db.add(t); db.commit()
        return t.id


def _count(database, tenant):
    with database.sessions() as db:
        return db.scalar(select(func.count()).select_from(AICache).where(AICache.tenant_id == tenant))


def test_s3_no_cache_row_when_the_pack_was_deleted_while_the_task_waited(database, tenant):
    with database.sessions() as db:
        pack = TenderPack(tenant_id=tenant, title="P")
        db.add(pack); db.commit()
        pack_id = pack.id
    # the pack still exists: the row is written
    run_task(SPEC, {"q": "alive"}, tenant, MemBudget(), provider=CountingAI(), sessions=database.sessions, pack_id=pack_id)
    assert _count(database, tenant) == 1

    class DeletesPackDuringCall(CountingAI):
        def complete(self, *a, **k):  # the pack is deleted while the model call is in flight
            with database.sessions() as db:
                db.delete(db.get(TenderPack, pack_id)); db.commit()
            return super().complete(*a, **k)

    result = run_task(SPEC, {"q": "gone"}, tenant, MemBudget(), provider=DeletesPackDuringCall(), sessions=database.sessions,
                      pack_id=pack_id)
    assert result.output.answer == "ok"      # the caller still gets its answer
    assert _count(database, tenant) == 1     # but no new cache row
    run_task(SPEC, {"q": "nopack"}, tenant, MemBudget(), provider=CountingAI(), sessions=database.sessions)
    assert _count(database, tenant) == 2     # without a pack_id behaviour is unchanged


def test_s6_maintenance_main_sets_up_redacting_logging(monkeypatch):
    root = logging.getLogger()
    saved, level = list(root.handlers), root.level
    calls = []
    real = maintenance.setup_logging

    class Boom:
        def __init__(self, *a, **k): pass
        def sessions(self):
            raise RuntimeError(SECRET * 3)
        def dispose(self): pass

    monkeypatch.setattr(maintenance, "setup_logging", lambda lvl: (calls.append(lvl), real(lvl)))
    monkeypatch.setattr(maintenance, "Database", Boom)
    monkeypatch.setattr(sys, "argv", ["maintenance", "purge"])
    try:
        with pytest.raises(SystemExit):  # T-266: main() logs the crash and exits 1
            maintenance.main()
        assert calls, "main() must call setup_logging"
        assert any(isinstance(h.formatter, JsonFormatter) for h in root.handlers)
    finally:
        root.handlers[:] = saved
        root.setLevel(level)
