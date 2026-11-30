"""T-250 (security M1): the tender AI queue routes mirror the starter's AI controls: unverified trial users get 403
before any task is queued, the per-tenant per-minute limiter gives 429, and handlers re-check verification."""
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import func, select, update

from app.models import Subscription, User
from app.tender import runner
from app.tender.scripted_ai import ScriptedFakeAI
from app.tender_models import AITask, TenderPack

from .conftest import sign_up, verify_email
from .tender_files import pdf
from .test_tender_draft import confirmed_pack, draft_now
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


def _status(app, pid):
    with app.state.db.sessions() as db:
        return db.scalar(select(TenderPack.status).where(TenderPack.id == uuid.UUID(pid)))


def _queue(client, app, kind):
    """Queue one task through the real route (verified owner). Returns the pack id and the status to return to."""
    if kind == "extract":
        pid = make_pack(client)
        assert up(client, tender_url(pid), pdf([["1. Describe your quality system (maximum 300 words)."]])).status_code == 201
        after, url = "uploaded", f"/api/packs/{pid}/extract"
    else:
        pid, _ = confirmed_pack(client, app)
        if kind == "claimcheck":
            draft_now(client, app, pid)
        after, url = "drafting", f"/api/packs/{pid}/{'draft' if kind == 'draft' else 'check'}"
    assert client.post(url).status_code == 202
    return pid, after


def _break(app, how):
    with app.state.db.sessions() as db:
        if how == "email_not_verified":
            db.execute(update(User).values(email_verified_at=None))
        else:
            db.execute(update(Subscription).values(trial_ends_at=datetime.now(timezone.utc) - timedelta(days=30)))
        db.commit()


@pytest.mark.parametrize("how", ["email_not_verified", "plan_required"])
@pytest.mark.parametrize("kind", ["extract", "draft", "claimcheck"])
def test_handlers_recheck_and_fail_the_task_cleanly_and_free_the_pack(new_client, outbox, app, kind, how):
    c = new_client()
    sign_up(c)
    verify_email(c, outbox)
    pid, after = _queue(c, app, kind)
    _break(app, how)
    assert runner.run_one(app.state.db.sessions, LEASE, provider=ScriptedFakeAI()) is True
    with app.state.db.sessions() as db:
        task = db.scalar(select(AITask).where(AITask.kind == kind).order_by(AITask.created_at.desc()))
        assert (task.status, task.error_code) == ("failed", how)
    assert _status(app, pid) == after  # a refused task never leaves the pack in extracting/checking


def test_a_tenant_with_no_plan_access_is_refused_402_at_queue_time(new_client, outbox, app):
    c = new_client()
    sign_up(c)
    verify_email(c, outbox)
    pid = make_pack(c)
    assert up(c, tender_url(pid), pdf([["1. Describe your quality system (maximum 300 words)."]])).status_code == 201
    _break(app, "plan_required")
    for url in queue_routes(pid):
        r = c.post(url)
        assert r.status_code == 402 and r.json()["error"] == "plan_required", (url, r.text)
    assert task_count(app) == 0
