"""Data export and the delete-my-data path (UK GDPR and India DPDP basics)."""
from __future__ import annotations

import json
import logging
from collections.abc import Iterator

from fastapi import APIRouter, Depends, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..ai import tokens_this_month
from ..db import get_db
from ..deps import Current, current, owner, session_cookie, subscription_of
from ..errors import AppError
from ..models import Invitation, Tenant, User
from ..tender_export import iter_tender_export
from ..security import hash_capacity_after, verify_password

log = logging.getLogger("app.account")
router = APIRouter(prefix="/api/account", tags=["account"])


class DeleteIn(BaseModel):
    password: str = Field(max_length=256)
    confirm: str = Field(max_length=40)


def _json(v) -> str:
    return json.dumps(jsonable_encoder(v), ensure_ascii=False, separators=(",", ":"))


def _export_stream(sessions, tenant_id, head: dict, tail_fn, chunk_rows: int) -> Iterator[bytes]:
    """The export JSON written piece by piece, so memory does not grow with the tenant. It opens its own session
    (the request's one may be closed once the handler returns) and closes it when the body ends or the client goes."""
    db = sessions()
    try:
        yield b"{" + ",".join(f"{_json(k)}:{_json(v)}" for k, v in head.items()).encode() + b","
        for key, rows in iter_tender_export(db, tenant_id, chunk_rows):
            yield f"{_json(key)}:[".encode()
            first = True
            buf: list[str] = []
            for row in rows:
                buf.append(("" if first else ",") + _json(row))
                first = False
                if len(buf) >= chunk_rows:
                    yield "".join(buf).encode()
                    buf = []
            yield ("".join(buf) + "],").encode()
        yield f'"ai_tokens_this_month":{_json(tail_fn(db))}}}'.encode()
    finally:
        db.close()


@router.get("/export")
def export(request: Request, me: Current = Depends(owner), db: Session = Depends(get_db)):
    """The owner's whole-company export (UK GDPR access), streamed. Rate limited per tenant (T-389 L1)."""
    settings = request.app.state.settings
    request.app.state.limiter.check(f"account_export:{me.tenant.id}", settings.account_exports_per_hour, 3600.0)
    sub = subscription_of(db, me.tenant.id)
    users = db.scalars(select(User).where(User.tenant_id == me.tenant.id)).all()
    head = {
        "tenant": {"id": str(me.tenant.id), "name": me.tenant.name, "created_at": me.tenant.created_at.isoformat()},
        "users": [{"id": str(u.id), "email": u.email, "role": u.role, "created_at": u.created_at.isoformat()}
                  for u in users],
        "subscription": {"plan": sub.plan, "status": sub.status, "offer": sub.offer},
    }
    tenant_id = me.tenant.id
    return StreamingResponse(
        _export_stream(request.app.state.db.sessions, tenant_id, head, lambda d: tokens_this_month(d, tenant_id),
                       settings.account_export_chunk_rows),
        media_type="application/json")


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

