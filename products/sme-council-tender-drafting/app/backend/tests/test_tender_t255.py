"""T-255 (security L6, L7): logs never quote document or model text; deleting a pack or tender document clears the
tenant's ai_cache (and only that tenant's). No model calls."""
import json
import logging
import sys
import uuid

import pytest
from pydantic import BaseModel, ValidationError
from sqlalchemy import func, select

from app.logs import JsonFormatter, safe_exception
from app.models import Tenant
from app.tender_models import AICache, Requirement

from . import tender_files as tf
from .conftest import sign_up, verify_email
from .test_tender_draft import client, db  # noqa: F401
from .test_tender_ingest import make_pack, tender_url, up

SECRET = "CONFIDENTIAL staff name Jane Doe salary 90000"


def _exc_info(exc):
    try:
        raise exc
    except BaseException:
        return sys.exc_info()


class Out(BaseModel):
    count: int
    items: list[int]


def test_validation_error_logs_counts_type_and_loc_never_the_inputs():
    with pytest.raises(ValidationError) as caught:
        Out.model_validate({"count": SECRET, "items": [1, SECRET]})
    assert SECRET in str(caught.value)  # the plain message does leak, which is the bug
    text = safe_exception(_exc_info(caught.value))
    assert SECRET not in text and "input_value" not in text and "Jane" not in text
    assert "2 validation error(s)" in text
    assert "int_parsing@count" in text and "int_parsing@items.1" in text


def test_long_or_quoted_messages_are_hidden_but_short_plain_ones_kept():
    assert SECRET not in safe_exception(_exc_info(ValueError(SECRET * 3)))
    assert "message hidden" in safe_exception(_exc_info(ValueError(f"bad value '{SECRET}'")))
    assert "message hidden" in safe_exception(_exc_info(KeyError(SECRET)))
    assert "message hidden" in safe_exception(_exc_info(ValueError('say "hi"')))
    assert "ValueError: bad length" in safe_exception(_exc_info(ValueError("bad length")))
    assert "message hidden" in safe_exception(_exc_info(ValueError("line\nbreak")))
    assert "timed out waiting" in safe_exception(_exc_info(TimeoutError("timed out waiting " + "x" * 200)))


def test_runner_crash_log_line_is_redacted(caplog):
    log = logging.getLogger("app.tender.runner")
    try:
        Out.model_validate({"count": SECRET, "items": []})
    except ValidationError:
        log.error("ai task crashed", extra={"task": "t"}, exc_info=True)
    line = JsonFormatter().format(caplog.records[-1])
    assert SECRET not in line and "input_value" not in line
    assert "validation error(s)" in json.loads(line)["error"]


# ---------- ai_cache clearing ----------
@pytest.fixture
def other(new_client, outbox):
    c = new_client()
    sign_up(c, email="b@other.test", company="Other Ltd")
    verify_email(c, outbox)
    return c


def _seed(db, tenant_id, n=2):
    for _ in range(n):
        db.add(AICache(tenant_id=tenant_id, key=uuid.uuid4().hex, output_json={"quote": SECRET}))
    db.commit()


def _count(db, tenant_id):
    db.expire_all()
    return db.scalar(select(func.count()).select_from(AICache).where(AICache.tenant_id == tenant_id))


def _two_tenants(db):
    ids = list(db.scalars(select(Tenant.id).order_by(Tenant.created_at)))
    assert len(ids) == 2
    return ids


def test_pack_delete_clears_only_this_tenants_cache(client, other, db):
    pid = make_pack(client)
    make_pack(other)
    mine, theirs = _two_tenants(db)
    _seed(db, mine); _seed(db, theirs, 3)
    assert client.delete(f"/api/packs/{pid}").status_code == 204
    assert _count(db, mine) == 0
    assert _count(db, theirs) == 3


def test_tender_document_delete_clears_only_this_tenants_cache(client, other, db):
    pid = make_pack(client)
    doc = up(client, tender_url(pid), tf.pdf([["Tender questions text that is long enough. " * 3]])).json()
    make_pack(other)
    mine, theirs = _two_tenants(db)
    _seed(db, mine); _seed(db, theirs)
    assert client.delete(f"/api/documents/{doc['id']}").status_code == 204
    assert _count(db, mine) == 0 and _count(db, theirs) == 2


def test_refused_delete_keeps_the_cache(client, db):
    """A 409 (still cited) deletes nothing, so the cache stays."""
    pid = make_pack(client)
    doc = up(client, tender_url(pid), tf.pdf([["Tender questions text that is long enough. " * 3]])).json()
    mine = db.scalar(select(Tenant.id))
    db.add(Requirement(tenant_id=mine, pack_id=uuid.UUID(pid), seq=1, kind="question", text="Q",
                       source_document_id=uuid.UUID(doc["id"]))); db.commit()
    _seed(db, mine)
    assert client.delete(f"/api/documents/{doc['id']}").status_code == 409
    assert _count(db, mine) == 2
