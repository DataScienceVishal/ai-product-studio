"""T-445: one undrafted rule, a stuck draft task is reaped, usage recorded on success (T-455), e2e.sh refuses a CR."""
import hashlib
import subprocess
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import update

from app.models import Tenant
from app.tender import draft as draft_mod
from app.tender import runner as runner_mod
from app.tender.llm import TASK_USAGE
from app.tender_models import AITask, Draft, Requirement, TenderPack

LEASE = timedelta(minutes=10)


@pytest.fixture
def two_tenants(database):
    with database.sessions() as db:
        a, b = Tenant(name="A"), Tenant(name="B")
        db.add_all([a, b]); db.commit()
        return a.id, b.id


def _pack_with_questions(database, tenant, kinds=("question", "question", "question", "mandatory"), status="confirmed"):
    with database.sessions() as db:
        pack = TenderPack(tenant_id=tenant, title="P")
        db.add(pack); db.flush()
        reqs = [Requirement(tenant_id=tenant, pack_id=pack.id, seq=i, kind=k, text=f"q{i}", status=status)
                for i, k in enumerate(kinds, 1)]
        db.add_all(reqs); db.commit()
        return pack.id, [r.id for r in reqs]


def _add_draft(database, tenant, req_id, author="user"):
    with database.sessions() as db:
        text = "an answer"
        db.add(Draft(tenant_id=tenant, requirement_id=req_id, version=1, text=text,
                     text_sha256=hashlib.sha256(text.encode()).hexdigest(), author=author))
        db.commit()


def test_t445_f1_route_count_and_draftable_share_one_rule(database, two_tenants):
    tenant, other = two_tenants
    pack, ids = _pack_with_questions(database, tenant)
    with database.sessions() as db:
        assert draft_mod.count_undrafted(db, tenant, pack) == 3
        assert [r.id for r in draft_mod.draftable(db, tenant, pack, None)] == ids[:3]
    _add_draft(database, tenant, ids[0])
    with database.sessions() as db:
        got = [r.id for r in draft_mod.draftable(db, tenant, pack, None)]
        assert draft_mod.count_undrafted(db, tenant, pack) == len(got) == 2 and got == ids[1:3]


def test_t445_f1_only_confirmed_questions_count(database, two_tenants):
    tenant, _ = two_tenants
    pack, _ids = _pack_with_questions(database, tenant, status="proposed")
    with database.sessions() as db:
        assert draft_mod.count_undrafted(db, tenant, pack) == 0 and draft_mod.draftable(db, tenant, pack, None) == []


def test_t445_f2_another_tenants_drafts_and_questions_do_not_change_the_count(database, two_tenants):
    tenant, other = two_tenants
    pack, ids = _pack_with_questions(database, tenant)
    other_pack, other_ids = _pack_with_questions(database, other)
    _add_draft(database, other, other_ids[0])
    with database.sessions() as db:
        assert draft_mod.count_undrafted(db, tenant, pack) == 3
        assert draft_mod.count_undrafted(db, other, other_pack) == 2
        assert draft_mod.count_undrafted(db, tenant, other_pack) == 0  # a pack of another tenant is not visible


def test_t445_f2_the_query_uses_not_exists(database, two_tenants):
    from sqlalchemy.dialects import postgresql
    sql = str(draft_mod.confirmed_questions(uuid.uuid4(), uuid.uuid4()).where(draft_mod.undrafted_clause(uuid.uuid4()))
              .compile(dialect=postgresql.dialect()))
    assert "NOT (EXISTS" in sql.upper() or "NOT EXISTS" in sql.upper()
    assert " NOT IN " not in sql.upper()


# ---- F-5: a draft task stuck in `running` (a dead worker) is reaped by the lease takeover --------------------------

def _stuck_task(database, tenant, pack_id, attempts=1, expired=True):
    with database.sessions() as db:
        now = datetime.now(timezone.utc)
        task = AITask(tenant_id=tenant, pack_id=pack_id, kind="draft", status="running", attempts=attempts,
                      lease_until=now - timedelta(minutes=1) if expired else now + timedelta(minutes=5))
        db.add(task); db.commit()
        return task.id


def _status(database, task_id):
    with database.sessions() as db:
        row = db.get(AITask, task_id)
        return row.status, row.error_code, row.attempts


def test_t445_f5_a_dead_workers_running_draft_task_is_taken_over_and_finished(database, two_tenants):
    tenant, _ = two_tenants
    pack, _ids = _pack_with_questions(database, tenant)
    tid = _stuck_task(database, tenant, pack)
    assert runner_mod.run_one(database.sessions, LEASE, {"draft": lambda s, t, hb, p: (0, 0)})
    assert _status(database, tid) == ("done", None, 2)


def test_t445_f5_a_stuck_task_past_its_attempts_is_failed_not_left_running(database, two_tenants):
    tenant, _ = two_tenants
    pack, _ids = _pack_with_questions(database, tenant)
    tid = _stuck_task(database, tenant, pack, attempts=runner_mod.MAX_ATTEMPTS)
    runner_mod.run_one(database.sessions, LEASE, {"draft": lambda s, t, hb, p: (0, 0)})
    assert _status(database, tid)[:2] == ("failed", "attempts_exhausted")


def test_t445_f5_a_live_lease_is_not_taken_over(database, two_tenants):
    tenant, _ = two_tenants
    pack, _ids = _pack_with_questions(database, tenant)
    tid = _stuck_task(database, tenant, pack, expired=False)
    assert not runner_mod.run_one(database.sessions, LEASE, {"draft": lambda s, t, hb, p: (0, 0)})
    assert _status(database, tid)[0] == "running"


# ---- T-455: success records the billed usage, like the failure path ---------------------------------------------------

def _queued(database, tenant, pack_id):
    with database.sessions() as db:
        task = AITask(tenant_id=tenant, pack_id=pack_id, kind="draft")
        db.add(task); db.commit()
        return task.id


def _tokens(database, task_id):
    with database.sessions() as db:
        row = db.get(AITask, task_id)
        return row.status, row.input_tokens, row.output_tokens


def test_t455_success_records_billed_usage_not_the_handlers_tally(database, two_tenants, caplog):
    tenant, _ = two_tenants
    pack, _ids = _pack_with_questions(database, tenant)
    tid = _queued(database, tenant, pack)

    def handler(sessions, task, hb, provider):
        TASK_USAGE.get()[0] += 40; TASK_USAGE.get()[1] += 9   # what run_task would note
        return (30, 5)                                        # a handler that under-reports
    with caplog.at_level("WARNING", logger="app.tender.runner"):
        runner_mod.run_one(database.sessions, LEASE, {"draft": handler})
    assert _tokens(database, tid) == ("done", 40, 9)
    assert any("differ from billed usage" in r.getMessage() for r in caplog.records)


def test_t455_success_with_matching_tally_does_not_warn(database, two_tenants, caplog):
    tenant, _ = two_tenants
    pack, _ids = _pack_with_questions(database, tenant)
    tid = _queued(database, tenant, pack)

    def handler(sessions, task, hb, provider):
        TASK_USAGE.get()[0] += 7; TASK_USAGE.get()[1] += 3
        return (7, 3)
    with caplog.at_level("WARNING", logger="app.tender.runner"):
        runner_mod.run_one(database.sessions, LEASE, {"draft": handler})
    assert _tokens(database, tid) == ("done", 7, 3)
    assert not [r for r in caplog.records if "differ from billed usage" in r.getMessage()]


# ---- T-455: e2e.sh refuses a carriage return in E2E_API_EXTRA_ENV -----------------------------------------------------

E2E = Path(__file__).resolve().parents[2] / "scripts" / "e2e.sh"


def _validation_line() -> str:
    line = next((x for x in E2E.read_text().splitlines() if x.startswith('if [[ "${E2E_API_EXTRA_ENV:-}"')), None)
    assert line is not None, f"{E2E} no longer has a line starting with 'if [[ \"${{E2E_API_EXTRA_ENV:-}}\"' (the newline check); update _validation_line"
    return line


@pytest.mark.parametrize("value,rc", [("A=1 B=2", 0), ("", 0), ("A=1\r", 2), ("A=1\nB=2", 2), ("A=1\r\nB=2", 2)])
def test_t455_e2e_sh_refuses_cr_and_lf_in_extra_env(value, rc):
    done = subprocess.run(["bash", "-c", _validation_line()], env={"E2E_API_EXTRA_ENV": value, "PATH": "/usr/bin:/bin"},
                          capture_output=True, text=True, timeout=20)
    assert done.returncode == rc
    if rc:
        assert value.strip() not in done.stderr or value.strip() == ""
