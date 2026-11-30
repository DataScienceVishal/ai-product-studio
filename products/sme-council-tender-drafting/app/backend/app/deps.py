"""Request dependencies: the signed-in user, CSRF protection, roles and the tenant's subscription."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import get_db
from .errors import AppError
from .logs import bind
from .models import AuthSession, Subscription, Tenant, User
from .security import token_hash

def session_cookie(settings) -> str:
    """__Host- binds the cookie to this exact host over HTTPS (no Domain, Path=/), so a sibling subdomain
    can't plant one. Browsers only accept the prefix on Secure cookies, so plain local http uses "session"."""
    return "__Host-session" if settings.cookie_secure else "session"


@dataclass
class Current:
    user: User
    tenant: Tenant
    session: AuthSession


def current(request: Request, db: Session = Depends(get_db)) -> Current:
    token = request.cookies.get(session_cookie(request.app.state.settings))
    if not token:
        raise AppError(401, "not_signed_in", "Please sign in.")
    row = db.scalar(select(AuthSession).where(AuthSession.token_hash == token_hash(token)))
    if row is None or row.expires_at <= datetime.now(timezone.utc):
        raise AppError(401, "not_signed_in", "Your session has ended. Please sign in again.")
    user = db.get(User, row.user_id)
    tenant = db.get(Tenant, user.tenant_id) if user else None
    if user is None or tenant is None:
        raise AppError(401, "not_signed_in", "Please sign in.")
    bind(tenant_id=str(tenant.id), user_id=str(user.id))
    db.commit()  # end the read transaction; with expire_on_commit=False the objects stay usable
    return Current(user=user, tenant=tenant, session=row)


def owner(me: Current = Depends(current)) -> Current:
    if me.user.role != "owner":
        raise AppError(403, "forbidden", "Only the account owner can do that.")
    return me


def verified_owner(request: Request, me: Current = Depends(owner)) -> Current:
    """Owner actions that send email or take payment need a verified address (stops invite spam)."""
    if request.app.state.settings.require_email_verification and me.user.email_verified_at is None:
        raise AppError(403, "email_not_verified", "Please verify your email address first. Check your inbox, or resend the link.")
    return me


def subscription_of(db: Session, tenant_id) -> Subscription:
    sub = db.scalar(select(Subscription).where(Subscription.tenant_id == tenant_id))
    if sub is None:  # every tenant gets one at sign-up; this guards against bad data
        raise AppError(402, "no_subscription", "Choose a plan to continue.")
    return sub


def ai_unverified(settings, sub, user) -> bool:
    """True when this trial user may not use the AI yet: the starter's rule (notes.py), shared by the tender queue
    routes and the task handlers. Paid and demo plans are not held back."""
    return bool(sub.status == "trialing" and settings.require_email_verification and user.email_verified_at is None)


def tenant_ai_unverified(db: Session, tenant_id, settings, sub) -> bool:
    """The same rule for a task that outlives its request: the tenant's owner must have verified the address.
    A task row records no user, so the handler asks about the owner. That matches the route rule in practice:
    members can only be created by a verified owner's invite and are verified when they accept it."""
    if not (sub.status == "trialing" and settings.require_email_verification):
        return False
    verified = db.scalar(select(User.id).where(User.tenant_id == tenant_id, User.role == "owner",
                                               User.email_verified_at.is_not(None)).limit(1))
    return verified is None


def ai_allowed(request: Request, me: Current = Depends(current), db: Session = Depends(get_db)) -> Current:
    """Dependency for routes that queue AI work: applies the per-tenant per-minute AI limit (429), refuses tenants
    with no plan access (402) and unverified trial users (403), all before anything is queued. Same order as the
    starter's AI routes. Every call counts against the limit, including repeats that return the live task and
    requests that end in 404 or 409."""
    from .billing import ai_access  # local import: billing imports this module
    settings = request.app.state.settings
    tenant_id = me.tenant.id
    request.app.state.limiter.check(f"ai:{tenant_id}", settings.ai_rate_limit_per_minute)
    sub = subscription_of(db, tenant_id)
    if not ai_access(sub, settings):
        db.rollback()
        raise AppError(402, "plan_required", "Your trial or plan has ended. Choose a plan to keep using AI features.")
    if ai_unverified(settings, sub, me.user):
        db.rollback()
        raise AppError(403, "email_not_verified", "Confirm your email address to use the AI during your free trial.")
    return me
