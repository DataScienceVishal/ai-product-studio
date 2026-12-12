"""Data export and the delete-my-data path (UK GDPR and India DPDP basics)."""
from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable, Iterator

from fastapi import APIRouter, Depends, Request, Response
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..ai import tokens_this_month
from ..db import get_db
from ..deps import Current, current, owner, session_cookie, subscription_of
from ..errors import AppError
from ..export_slots import ExportResponse, slots_for
from ..models import Invitation, Tenant, User
from ..tender_export import iter_tender_export
from ..security import hash_capacity_after, verify_password

log = logging.getLogger("app.account")
router = APIRouter(prefix="/api/account", tags=["account"])


class DeleteIn(BaseModel):
    password: str = Field(max_length=256)
    confirm: str = Field(max_length=40)


def _json(v) -> str:
    return json.dumps(jsonable_encoder(v), ensure_ascii=False, separators=(",", ":"), allow_nan=False)


_clock: Callable[[], float] = time.monotonic  # module-level so a test can swap it without touching time.monotonic


class ExportDeadline(Exception):
    """The export hit its wall-time cap. Raised inside the body generator so the response is aborted (the connection
    closes without the final chunk) and no client can take the truncated body for a finished download."""


def _truncated(tenant_id, max_seconds) -> None:
    log.warning("account export stopped at its wall-time cap; the body is truncated",
                extra={"export_tenant_id": str(tenant_id), "export_max_seconds": max_seconds})
    raise ExportDeadline(f"account export exceeded {max_seconds} s")


def _export_stream(sessions, tenant_id, head: dict, chunk_rows: int, max_seconds: float | None = None,
                   clock: Callable[[], float] | None = None) -> Iterator[bytes]:
    """The export JSON written piece by piece, so memory does not grow with the tenant. Every database read (each page
    of each table, and the token count) uses its own short session closed before the bytes are yielded: while the
    client is slow or stalled, this holds no pooled connection and no open transaction.

    Wall-time cap (T-413): `max_seconds` is checked between pages. Past it a WARNING is logged (tenant id only, no
    content) and `ExportDeadline` is raised inside the generator, so the response aborts instead of finishing cleanly:
    the connection closes without the terminating chunk (a failure part-way, to the client), and the body is also
    invalid JSON (no closing brackets). The caller retries."""
    clock = clock or _clock
    deadline = None if max_seconds is None else clock() + max_seconds
    yield b"{" + ",".join(f"{_json(k)}:{_json(v)}" for k, v in head.items()).encode() + b","
    for key, rows in iter_tender_export(sessions, tenant_id, chunk_rows):
        if deadline is not None and clock() >= deadline:
            _truncated(tenant_id, max_seconds)
        yield f"{_json(key)}:[".encode()
        first = True
        buf: list[str] = []
        for row in rows:
            buf.append(("" if first else ",") + _json(row))
            first = False
            if len(buf) >= chunk_rows:
                yield "".join(buf).encode()
                buf = []
                if deadline is not None and clock() >= deadline:
                    _truncated(tenant_id, max_seconds)
        yield ("".join(buf) + "],").encode()
    with sessions() as db:
        tokens = tokens_this_month(db, tenant_id)
    yield f'"ai_tokens_this_month":{_json(tokens)}}}'.encode()


@router.get("/export")
def export(request: Request, me: Current = Depends(owner), db: Session = Depends(get_db)):
    """The owner's whole-company export (UK GDPR access), streamed. Limits (T-389 L1): one export in flight per tenant
    and a small process-wide cap (429 + Retry-After), and `account_exports_per_hour` per tenant. A started export counts
    toward the hourly limit even if it fails or the client drops it (accepted: at 3 an hour that is cheap, and it stops
    a client from restarting a heavy export in a loop). Refused requests (401, 403, 429) do not count."""
    settings = request.app.state.settings
    tenant_id = me.tenant.id
    slots = slots_for(request.app)
    token = slots.acquire(tenant_id)
    try:
        request.app.state.limiter.check(f"account_export:{tenant_id}", settings.account_exports_per_hour, 3600.0)
        sub = subscription_of(db, tenant_id)
        users = db.scalars(select(User).where(User.tenant_id == tenant_id)).all()
        head = {
            "tenant": {"id": str(tenant_id), "name": me.tenant.name, "created_at": me.tenant.created_at.isoformat()},
            "users": [{"id": str(u.id), "email": u.email, "role": u.role, "created_at": u.created_at.isoformat()}
                      for u in users],
            "subscription": {"plan": sub.plan, "status": sub.status, "offer": sub.offer},
        }
        db.close()  # the request session holds no connection while the body streams (get_db tears down after it)
        stream = _export_stream(request.app.state.db.sessions, tenant_id, head, settings.account_export_chunk_rows,
                               settings.account_export_max_seconds)
        return ExportResponse(stream, slots, tenant_id, token, media_type="application/json")
    except BaseException:
        slots.release(tenant_id, token)
        raise


@router.get("/usage")
def usage(me: Current = Depends(current), db: Session = Depends(get_db)):
    return {"ai_tokens_this_month": tokens_this_month(db, me.tenant.id)}


def _delete_account_gate(data: DeleteIn, request: Request, me: Current = Depends(owner)) -> Current:
    """Session, role, rate limit and confirmation, all before a hash slot is taken."""
    request.app.state.limiter.check(f"delete-account:{me.user.id}", 5)
    if data.confirm != "DELETE":
        raise AppError(422, "confirm_required", 'Type DELETE to confirm.')
    return me


@router.delete("", status_code=204, dependencies=[Depends(hash_capacity_after(_delete_account_gate))])
def delete_account(data: DeleteIn, request: Request, me: Current = Depends(_delete_account_gate),
                   db: Session = Depends(get_db)) -> Response:
    """Deletes the tenant and, by cascade, every user, session and usage row it owns."""
    if not verify_password(me.user.password_hash, data.password):
        raise AppError(401, "invalid_credentials", "That password isn't right.")
    tenant_id = str(me.tenant.id)
    sub = subscription_of(db, me.tenant.id)
    customer, subscription = sub.provider_customer, sub.provider_ref
    db.commit()  # no transaction open while the payment provider is called
    if customer or subscription:
        try:  # stop billing and remove their details at the provider first; if that fails, delete nothing
            request.app.state.billing.close(customer, subscription)
        except AppError:
            raise AppError(503, "billing_unavailable", "We couldn't cancel your subscription with the payment "
                           "provider, so nothing was deleted. Please try again in a few minutes.") from None
    db.delete(db.get(Tenant, me.tenant.id))  # rows cascade: users, sessions, usage, invitations
    db.commit()
    log.info("tenant deleted", extra={"deleted_tenant_id": tenant_id})
    response = Response(status_code=204)
    response.delete_cookie(session_cookie(request.app.state.settings), path="/", secure=request.app.state.settings.cookie_secure,
                           httponly=True, samesite="lax")
    return response


@router.get("/me/export")
def export_me(me: Current = Depends(current)):
    """Any user's own data (UK GDPR access request): their profile and company. Company records are exported
    by the owner through /account/export."""
    return {"user": {"id": str(me.user.id), "email": me.user.email, "role": me.user.role,
                     "created_at": me.user.created_at.isoformat()},
            "tenant": {"id": str(me.tenant.id), "name": me.tenant.name}}


def _delete_me_gate(data: DeleteIn, request: Request, me: Current = Depends(current)) -> Current:
    """Session, rate limit, role and confirmation, all before a hash slot is taken."""
    request.app.state.limiter.check(f"delete-me:{me.user.id}", 5)
    if me.user.role == "owner":
        raise AppError(422, "owner_cannot_leave", "As the owner, delete the whole account in Settings instead.")
    if data.confirm != "DELETE":
        raise AppError(422, "confirm_required", "Type DELETE to confirm.")
    return me


@router.delete("/me", status_code=204, dependencies=[Depends(hash_capacity_after(_delete_me_gate))])
def delete_me(data: DeleteIn, request: Request, me: Current = Depends(_delete_me_gate),
              db: Session = Depends(get_db)) -> Response:
    """A member removes themselves and their sign-in. Records they created stay with the company (author cleared)."""
    if not verify_password(me.user.password_hash, data.password):
        raise AppError(401, "invalid_credentials", "That password isn't right.")
    db.execute(delete(Invitation).where(Invitation.tenant_id == me.tenant.id, Invitation.email == me.user.email))
    db.delete(db.get(User, me.user.id))
    db.commit()
    log.info("member left", extra={"left_user_id": str(me.user.id)})
    response = Response(status_code=204)
    response.delete_cookie(session_cookie(request.app.state.settings), path="/", secure=request.app.state.settings.cookie_secure,
                           httponly=True, samesite="lax")
    return response

