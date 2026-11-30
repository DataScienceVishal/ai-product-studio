"""T-250 (security M1): the tender AI queue routes mirror the starter's AI controls: unverified trial users get 403
before any task is queued, the per-tenant per-minute limiter gives 429, and handlers re-check verification."""
import uuid
from datetime import timedelta

import pytest
from sqlalchemy import func, select, update

from app.models import User
from app.tender import runner
from app.tender.scripted_ai import ScriptedFakeAI
from app.tender_models import AITask

from .conftest import sign_up, verify_email
from .tender_files import pdf
from .test_tender_ingest import make_pack, tender_url, up

LEASE = timedelta(minutes=10)


def task_count(app):
    with app.state.db.sessions() as db:
        return db.scalar(select(func.count()).select_from(AITask))


def queue_routes(pid):
    return [f"/api/packs/{pid}/extract", f"/api/packs/{pid}/draft",
            f"/api/requirements/{uuid.uuid4()}/redraft", f"/api/packs/{pid}/check"]


def test_unverified_trial_is_refused_on_all_four_routes_and_nothing_is_queued(new_client, app):
    c = new_client()
    sign_up(c)  # trialing, email never verified
    pid = make_pack(c)
    assert up(c, tender_url(pid), pdf([["1. Describe your quality system (maximum 300 words)."]])).status_code == 201
    for url in queue_routes(pid):
        r = c.post(url)
        assert r.status_code == 403 and r.json()["error"] == "email_not_verified", (url, r.text)
    assert task_count(app) == 0


def test_verified_trial_user_can_queue(new_client, outbox, app):
    c = new_client()
    sign_up(c)
    verify_email(c, outbox)
    pid = make_pack(c)
    assert up(c, tender_url(pid), pdf([["1. Describe your quality system (maximum 300 words)."]])).status_code == 201
    assert c.post(f"/api/packs/{pid}/extract").status_code == 202
    assert task_count(app) == 1


def test_per_minute_ai_limit_gives_429_before_queueing(new_client, outbox, app):
    app.state.settings.ai_rate_limit_per_minute = 2
    c = new_client()
    sign_up(c)
    verify_email(c, outbox)
    pid = make_pack(c)
    assert up(c, tender_url(pid), pdf([["1. Describe your quality system (maximum 300 words)."]])).status_code == 201
    assert c.post(f"/api/packs/{pid}/extract").status_code == 202
    assert c.post(f"/api/packs/{pid}/extract").status_code == 202  # idempotent, but it still counts
    before = task_count(app)
    r = c.post(f"/api/packs/{pid}/extract")
    assert r.status_code == 429 and r.json()["error"] == "rate_limited"
    assert task_count(app) == before
    for url in queue_routes(pid)[1:]:  # the limit is per tenant, shared by all four routes
        assert c.post(url).status_code == 429


@pytest.mark.parametrize("kind", ["extract", "draft", "claimcheck"])
def test_handlers_recheck_verification_and_fail_the_task_cleanly(new_client, outbox, app, kind):
    c = new_client()
    sign_up(c)
    verify_email(c, outbox)
    pid = make_pack(c)
    with app.state.db.sessions() as db:
        tenant_id = db.scalar(select(User.tenant_id))
        db.add(AITask(tenant_id=tenant_id, pack_id=uuid.UUID(pid), kind=kind))
        db.execute(update(User).values(email_verified_at=None))  # the address is no longer verified when it runs
        db.commit()
    assert runner.run_one(app.state.db.sessions, LEASE, provider=ScriptedFakeAI()) is True
    with app.state.db.sessions() as db:
        task = db.scalar(select(AITask))
        assert (task.status, task.error_code) == ("failed", "email_not_verified")
