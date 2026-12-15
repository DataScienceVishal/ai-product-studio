"""Tender packs, document upload and the evidence library (DESIGN 4.1, 4.2, 5). Everything is scoped to the caller's
tenant through app.scoped; another tenant's row is a 404 like a missing one."""
from __future__ import annotations

import hashlib
import logging
import re
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, File, Form, Query, Request, Response, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import Current, ai_allowed, current, owner
from ..errors import AppError
from ..scoped import get_scoped, scoped
from ..tender import ingest
from ..tender.chunking import chunk_pages
from ..tender.evidence import next_numbers, search_evidence
from ..tender.service import delete_row
from ..tender import draft as _draft
from ..tender import claimcheck as _check
from ..tender import extract as _extract  # noqa: F401  (registers the extract and draft handlers)
from ..tender import gate
from ..tender import cite as _cite
from ..tender import export as _export
from ..tender.labels import page_label
from ..tender_models import Claim as _Claim, ClaimAttestation, ExportRecord, Signoff as _Signoff, AITask, Draft, DocumentPage, EvidenceItem, Requirement, SourceDocument, TenderPack
from ..textsafe import FreeText, StrippedLine

log = logging.getLogger("app.tender")
router = APIRouter(prefix="/api", tags=["tender"])
CATEGORIES = {"policy", "case_study", "accreditation", "social_value", "company_facts", "past_bid"}


class PackIn(BaseModel):
    title: StrippedLine = Field(min_length=1, max_length=200)
    buyer: StrippedLine = Field(default="", max_length=200)
    deadline: datetime | None = None


def pack_out(p: TenderPack) -> dict:
    return {"id": str(p.id), "title": p.title, "buyer": p.buyer, "status": p.status,
            "deadline": p.deadline.isoformat() if p.deadline else None, "created_at": p.created_at.isoformat(),
            "sample": p.is_sample}


def doc_out(d: SourceDocument) -> dict:
    return {"id": str(d.id), "kind": d.kind, "pack_id": str(d.pack_id) if d.pack_id else None, "filename": d.filename,
            "category": d.category, "mime": d.mime, "page_count": d.page_count, "page_mode": d.page_mode,
            "size_bytes": d.size_bytes, "status": d.status, "created_at": d.created_at.isoformat()}


def _rate(request: Request, me: Current, name: str) -> None:
    """Per-tenant per-minute limit on the routes that do a lot of work per call (T-253 L3). 429 with Retry-After."""
    request.app.state.limiter.check(f"tender_{name}:{me.tenant.id}", request.app.state.settings.tender_heavy_reads_per_minute, 60.0)


def _ai_slot(request: Request, db: Session, tenant_id: uuid.UUID) -> None:
    """Refuse a new AI task when the tenant already has the maximum queued or running (T-253 L3). The tenant lock makes the
    count and the insert one step, so concurrent requests cannot both pass."""
    cap = request.app.state.settings.tender_max_live_ai_tasks
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"), {"k": f"aiq:{tenant_id}"})
    live = db.scalar(select(func.count()).select_from(AITask).where(AITask.tenant_id == tenant_id,
                                                                    AITask.status.in_(("queued", "running"))))
    if live >= cap:
        db.rollback()
        raise AppError(429, "ai_queue_full", "You already have the maximum number of AI jobs waiting or running. "
                       "Wait for one to finish, then try again.", headers={"Retry-After": "30"})


@router.post("/sample-data", status_code=201)
def load_sample_data(request: Request, me: Current = Depends(owner), db: Session = Depends(get_db)):
    """T-381 "Try with sample data": the fictional Harrowmere evidence library and one pack with recorded results, loaded
    into the caller's own tenant. Owner only; refused (409) once the tenant has any evidence. Calls no model."""
    from ..tender import demo_seed
    _rate(request, me, "sample")
    request.app.state.limiter.check(f"tender_sample_hour:{me.tenant.id}", 5, 3600.0)
    try:
        return demo_seed.load_sample_data(db, request.app.state.settings, me.tenant.id, me.user.id)
    except demo_seed.SampleDataError as err:
        status = 409 if err.code == "sample_data_exists" else 503 if err.code in ("busy", "tenant_busy") else 500
        raise AppError(status, err.code, err.message)


@router.post("/packs", status_code=201)
def create_pack(request: Request, body: PackIn, me: Current = Depends(current), db: Session = Depends(get_db)):
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"), {"k": f"packs:{me.tenant.id}"})
    if db.scalar(select(func.count()).select_from(TenderPack).where(TenderPack.tenant_id == me.tenant.id)) \
            >= request.app.state.settings.tender_max_live_packs:
        db.rollback()
        raise AppError(409, "pack_limit", "You've reached the limit on tender packs. Delete packs you no longer need.")
    pack = TenderPack(tenant_id=me.tenant.id, title=body.title, buyer=body.buyer, deadline=body.deadline)
    db.add(pack)
    db.commit()
    return pack_out(pack)


@router.get("/packs")
def list_packs(me: Current = Depends(current), db: Session = Depends(get_db)):
    rows = db.scalars(scoped(TenderPack, me.tenant.id).order_by(TenderPack.created_at.desc())).all()
    return {"packs": [pack_out(p) for p in rows]}


@router.delete("/packs/{pack_id}", status_code=204)
def delete_pack(pack_id: uuid.UUID, me: Current = Depends(current), db: Session = Depends(get_db)):
    """Any member may delete a pack that was never signed off. A pack with any sign-off or export record (voided ones too,
    so a reopen cannot clear the way) carries audit rows that cascade with it, so only the account owner may delete it
    (T-254, security L5). get_scoped runs first, so another tenant's pack is still 404; the pack row is then locked so a
    sign-off committing at the same time is either seen here or waits for the delete."""
    get_scoped(db, TenderPack, me.tenant.id, pack_id, "tender pack")
    pack = _lock_pack(db, me.tenant.id, pack_id)
    if me.user.role != "owner":
        audited = pack.status in ("signed", "exported") or db.scalar(
            select(func.count()).select_from(ClaimAttestation).where(ClaimAttestation.tenant_id == me.tenant.id, ClaimAttestation.pack_id == pack_id)) \
            or db.scalar(
            select(func.count()).select_from(_Signoff).where(_Signoff.tenant_id == me.tenant.id, _Signoff.pack_id == pack_id)) \
            or db.scalar(select(func.count()).select_from(ExportRecord)
                         .where(ExportRecord.tenant_id == me.tenant.id, ExportRecord.pack_id == pack_id))
        if audited:
            raise AppError(403, "forbidden", "Only the account owner can delete a pack that has been signed off or exported, "
                           "or that carries signer attestations, because deleting it also deletes that audit record.")
    delete_row(db, pack)
    return Response(status_code=204)


@router.get("/packs/{pack_id}/documents")
def list_pack_documents(pack_id: uuid.UUID, me: Current = Depends(current), db: Session = Depends(get_db)):
    get_scoped(db, TenderPack, me.tenant.id, pack_id, "tender pack")
    rows = db.scalars(scoped(SourceDocument, me.tenant.id).where(SourceDocument.pack_id == pack_id)
                      .order_by(SourceDocument.created_at)).all()
    return {"documents": [doc_out(d) for d in rows]}


@router.get("/evidence/documents")
def list_evidence_documents(me: Current = Depends(current), db: Session = Depends(get_db)):
    rows = db.scalars(scoped(SourceDocument, me.tenant.id).where(SourceDocument.kind == "evidence",
                                                                 SourceDocument.deleted_at.is_(None))
                      .order_by(SourceDocument.created_at)).all()
    return {"documents": [doc_out(d) for d in rows]}


@router.delete("/documents/{document_id}", status_code=204)
def delete_document(document_id: uuid.UUID, me: Current = Depends(current), db: Session = Depends(get_db)):
    doc = get_scoped(db, SourceDocument, me.tenant.id, document_id, "document")
    if doc.deleted_at is not None:
        raise AppError(404, "not_found", "That document doesn't exist.")
    if doc.kind == "evidence":
        # Soft delete (T-186 F10): the passages stay for the claim appendix and the audit trail, but nothing can retrieve or
        # cite them, and the export gate treats them as deleted. Packs that were ready have to be checked again.
        now = datetime.now(timezone.utc)
        numbers = list(db.scalars(select(EvidenceItem.display_no).where(
            EvidenceItem.tenant_id == me.tenant.id, EvidenceItem.document_id == doc.id)))
        doc.deleted_at = now
        db.execute(update(EvidenceItem).where(EvidenceItem.tenant_id == me.tenant.id, EvidenceItem.document_id == doc.id,
                                              EvidenceItem.deleted_at.is_(None)).values(deleted_at=now))
        if numbers:
            db.execute(text(
                "UPDATE tender_packs SET status = 'drafting' WHERE tenant_id = :t AND status = 'ready' AND id IN ("
                "SELECT r.pack_id FROM requirements r JOIN drafts d ON d.tenant_id = r.tenant_id AND d.requirement_id = r.id "
                "WHERE r.tenant_id = :t AND d.cited_ids && CAST(:n AS integer[]))"), {"t": me.tenant.id, "n": numbers})
        db.commit()
        return Response(status_code=204)
    delete_row(db, doc)
    return Response(status_code=204)


@router.get("/evidence/search")
def evidence_search(request: Request, q: str = Query(min_length=1, max_length=2000), me: Current = Depends(current),
                    db: Session = Depends(get_db)):
    _rate(request, me, "search")
    hits = search_evidence(db, me.tenant.id, q)
    return {"results": [{"id": str(h.id), "label": f"E-{h.display_no}", "display_no": h.display_no,
                         "document_id": str(h.document_id), "document": h.document_name, "page_from": h.page_from,
                         "page_to": h.page_to, "page_label": page_label(h.page_mode), "heading": h.heading, "text": h.text,
                         "rank": round(h.rank, 4), "score": round(h.score, 4)} for h in hits]}


@router.post("/packs/{pack_id}/documents", status_code=201)
def upload_tender_document(pack_id: uuid.UUID, request: Request, file: UploadFile = File(...),
                           me: Current = Depends(current), db: Session = Depends(get_db)):
    pack = get_scoped(db, TenderPack, me.tenant.id, pack_id, "tender pack")
    return _ingest(request, db, me, file, kind="tender", pack=pack, category=None)


@router.post("/evidence/documents", status_code=201)
def upload_evidence_document(request: Request, file: UploadFile = File(...), category: str = Form("policy"),
                             me: Current = Depends(current), db: Session = Depends(get_db)):
    if category not in CATEGORIES:
        raise AppError(422, "invalid_input", "Choose a category: " + ", ".join(sorted(CATEGORIES)) + ".")
    return _ingest(request, db, me, file, kind="evidence", pack=None, category=category)


# Refusals that did not spend a parse slot on a bad file: a busy parser, or the parse service itself being down.
UNCHARGED_REFUSALS = ("busy", "tenant_busy", "parse_unavailable")


def _check_daily_caps_before_parse(db: Session, s, tenant_id) -> None:
    """Refuse with the same 429s as the post-parse check when the tenant is already at or over today's caps."""
    since = datetime.now(timezone.utc) - timedelta(days=1)
    pages_today = db.scalar(select(func.coalesce(func.sum(SourceDocument.page_count), 0))
                            .where(SourceDocument.tenant_id == tenant_id, SourceDocument.created_at > since))
    if pages_today >= s.upload_pages_per_day:
        raise AppError(429, "page_limit", "You've reached today's page limit for uploads. Try again tomorrow.")
    chars_today = db.scalar(select(func.coalesce(func.sum(DocumentPage.char_count), 0))
                            .join(SourceDocument, SourceDocument.id == DocumentPage.document_id)
                            .where(DocumentPage.tenant_id == tenant_id, SourceDocument.created_at > since))
    if chars_today >= s.upload_chars_per_day:
        raise AppError(429, "char_limit", "You've reached today's text limit for uploads. Try again tomorrow.")


def _ingest(request: Request, db: Session, me: Current, file: UploadFile, *, kind: str, pack: TenderPack | None,
            category: str | None) -> dict:
    s = request.app.state.settings
    tenant_id, user_id, pack_id = me.tenant.id, me.user.id, pack.id if pack else None  # plain ids: the transaction ends below
    if kind == "evidence":  # own hourly bucket: loading a library must not eat the tender allowance (T-441)
        request.app.state.limiter.check_upload_hourly(f"upload-evidence:{tenant_id}", s.evidence_uploads_per_hour,
                                               "evidence uploads")
    else:
        request.app.state.limiter.check_upload_hourly(f"upload:{tenant_id}", s.uploads_per_hour, "tender uploads")
    # Before any parse: a tenant already over its daily pages or chars, or with too many failed parses this hour,
    # does not get another parse slot (the parser is process-wide and slow files hold it up to 45 s each).
    _check_daily_caps_before_parse(db, s, tenant_id)
    request.app.state.limiter.check_upload_hourly(f"upload-failed:{tenant_id}", s.upload_failures_per_hour,
                                                  "failed uploads", peek=True)
    data = file.file.read(s.upload_max_bytes + 1)
    if len(data) > s.upload_max_bytes:
        raise AppError(413, "too_large", f"That file is over the {s.upload_max_bytes // (1024 * 1024)} MB limit.")
    if not data:
        raise AppError(422, "empty_file", "That file is empty.")
    sha = hashlib.sha256(data).hexdigest()
    if db.scalar(scoped(SourceDocument, tenant_id).where(SourceDocument.sha256 == sha,
                                                         SourceDocument.deleted_at.is_(None))) is not None:
        raise AppError(409, "duplicate_document", "You've already uploaded that file.")
    _check_pack_size(db, s, tenant_id, pack_id, len(data))
    if kind == "evidence":  # a full library does not spend a parse slot (the exact check is repeated under the lock)
        _check_evidence_library(db, s, tenant_id, len(data), 0)
    db.rollback()  # end the read transaction: no pooled connection is held while the parser runs (up to 45 s)
    try:
        parsed = ingest.parse_upload(data, allow_text=kind == "evidence", max_pages=s.upload_max_pages,
                                     tenant_id=tenant_id, filename=file.filename, max_page_chars=s.upload_max_page_chars,
                                     max_file_chars=s.upload_max_file_chars)
    except ingest.Refused as refusal:
        log.info("upload refused", extra={"code": refusal.code, "kind": kind})
        if refusal.code not in UNCHARGED_REFUSALS:  # a refused or timed-out parse spent a parse slot: charge it
            request.app.state.limiter.hit(f"upload-failed:{tenant_id}", s.upload_failures_per_hour, 3600.0)
        raise AppError(refusal.status, refusal.code, refusal.message,
                       headers={"Retry-After": str(refusal.retry_after)} if refusal.retry_after else None)
    try:  # the parse ran: any refusal from here on also spent a parse slot, so it is charged like a failed parse
        if kind == "tender" and any(ingest.is_image_only_page(parsed.kind, p["text"]) for p in parsed.pages):
            raise AppError(*_refusal("image_only"))
        # Serialise this tenant's uploads for the checks and the write, so the size and page caps cannot be overshot by
        # parallel requests (the lock is released at commit or rollback).
        db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"), {"k": f"upload:{tenant_id}"})
        if db.scalar(scoped(SourceDocument, tenant_id).where(SourceDocument.sha256 == sha,
                                                             SourceDocument.deleted_at.is_(None))) is not None:
            raise AppError(409, "duplicate_document", "You've already uploaded that file.")
        _check_pack_size(db, s, tenant_id, pack_id, len(data))
        since = datetime.now(timezone.utc) - timedelta(days=1)
        pages_today = db.scalar(select(func.coalesce(func.sum(SourceDocument.page_count), 0))
                                .where(SourceDocument.tenant_id == tenant_id, SourceDocument.created_at > since))
        if pages_today + parsed.quota_pages > s.upload_pages_per_day:
            raise AppError(429, "page_limit", "You've reached today's page limit for uploads. Try again tomorrow.")
        new_chars = sum(len(p["text"]) for p in parsed.pages)
        chars_today = db.scalar(select(func.coalesce(func.sum(DocumentPage.char_count), 0))
                                .join(SourceDocument, SourceDocument.id == DocumentPage.document_id)
                                .where(DocumentPage.tenant_id == tenant_id, SourceDocument.created_at > since))
        if chars_today + new_chars > s.upload_chars_per_day:
            raise AppError(429, "char_limit", "You've reached today's text limit for uploads. Try again tomorrow.")
        if kind == "evidence":
            _check_evidence_library(db, s, tenant_id, len(data), new_chars)
        doc = SourceDocument(tenant_id=tenant_id, kind=kind, pack_id=pack_id,
                             filename=ingest.clean_filename(file.filename), category=category, sha256=sha, mime=parsed.mime,
                             page_count=parsed.quota_pages, page_mode=parsed.page_mode, size_bytes=len(data),
                             status="parsed", created_by=user_id)
        db.add(doc)
        try:
            db.flush()
            db.add_all(DocumentPage(tenant_id=tenant_id, document_id=doc.id, page_no=i, text=p["text"],
                                    char_count=len(p["text"]), image_only=ingest.is_image_only_page(parsed.kind, p["text"]))
                      for i, p in enumerate(parsed.pages, start=1))
            passages = chunk_pages(parsed.pages) if kind == "evidence" else []
            numbers = next_numbers(db, tenant_id, len(passages))
            db.add_all(EvidenceItem(tenant_id=tenant_id, display_no=no, document_id=doc.id, page_from=p.page_from,
                                    page_to=p.page_to, heading=p.heading, text=p.text)
                       for no, p in zip(numbers, passages))
            db.commit()
        except IntegrityError:  # backstop: the unique (tenant, sha256) decides
            db.rollback()
            raise AppError(409, "duplicate_document", "You've already uploaded that file.")
        log.info("document parsed", extra={"document_id": str(doc.id), "kind": kind, "pages": len(parsed.pages),
                                           "passages": len(passages)})
        return doc_out(doc) | {"passages": len(passages)}
    except AppError:
        request.app.state.limiter.hit(f"upload-failed:{tenant_id}", s.upload_failures_per_hour, 3600.0)
        raise


def _check_evidence_library(db: Session, s, tenant_id: uuid.UUID, size: int, chars: int) -> None:
    """The whole evidence library of a tenant (live documents) has a total size and text limit."""
    used_bytes = db.scalar(select(func.coalesce(func.sum(SourceDocument.size_bytes), 0))
                           .where(SourceDocument.tenant_id == tenant_id, SourceDocument.kind == "evidence",
                                  SourceDocument.deleted_at.is_(None)))
    used_chars = db.scalar(select(func.coalesce(func.sum(DocumentPage.char_count), 0))
                           .join(SourceDocument, SourceDocument.id == DocumentPage.document_id)
                           .where(DocumentPage.tenant_id == tenant_id, SourceDocument.kind == "evidence",
                                  SourceDocument.deleted_at.is_(None)))
    if used_bytes + size > s.upload_max_evidence_bytes or used_chars + chars > s.upload_max_evidence_chars:
        raise AppError(413, "evidence_library_full", "That would take your evidence library over its size limit. Remove documents you no longer need.")


def _check_pack_size(db: Session, s, tenant_id: uuid.UUID, pack_id: uuid.UUID | None, size: int) -> None:
    if pack_id is None:
        return
    used = db.scalar(select(func.coalesce(func.sum(SourceDocument.size_bytes), 0))
                     .where(SourceDocument.tenant_id == tenant_id, SourceDocument.pack_id == pack_id))
    if used + size > s.upload_max_pack_bytes:
        raise AppError(413, "pack_too_large", "That would take this pack over its size limit.")


def _refusal(code: str) -> tuple[int, str, str]:
    status, message = ingest.REFUSALS[code]
    return status, code, message



# ---------- extraction and the checklist (S4) ----------
class RequirementIn(BaseModel):
    ref: StrippedLine = Field(default="", max_length=40)
    kind: str = Field(default="question", pattern="^(question|mandatory|deadline|other)$")
    text: FreeText = Field(min_length=1, max_length=4000)
    word_limit: int | None = Field(default=None, ge=1, le=100000)
    page_limit: int | None = Field(default=None, ge=1, le=1000)
    marks: int | None = Field(default=None, ge=0, le=100000)
    weight_pct: int | None = Field(default=None, ge=0, le=100)
    pass_fail: bool = False


class RequirementPatch(BaseModel):
    ref: StrippedLine | None = Field(default=None, max_length=40)
    kind: str | None = Field(default=None, pattern="^(question|mandatory|deadline|other)$")
    text: FreeText | None = Field(default=None, min_length=1, max_length=4000)
    word_limit: int | None = Field(default=None, ge=1, le=100000)
    page_limit: int | None = Field(default=None, ge=1, le=1000)
    marks: int | None = Field(default=None, ge=0, le=100000)
    weight_pct: int | None = Field(default=None, ge=0, le=100)
    pass_fail: bool | None = None
    status: str | None = Field(default=None, pattern="^(proposed|confirmed|removed)$")


def source_modes(db: Session, tenant_id: uuid.UUID, reqs) -> dict:
    """document id -> page_mode for the source documents of these requirements (one query)."""
    ids = {r.source_document_id for r in reqs if r.source_document_id}
    if not ids:
        return {}
    return dict(db.execute(select(SourceDocument.id, SourceDocument.page_mode).where(
        SourceDocument.tenant_id == tenant_id, SourceDocument.id.in_(ids))).all())


def req_out(r: Requirement, modes: dict | None = None) -> dict:
    """`source_page_label` ("page" or "section") says what source_page counts; modes is source_modes() for this row."""
    return {"source_page_label": page_label((modes or {}).get(r.source_document_id)), "id": str(r.id), "pack_id": str(r.pack_id), "seq": r.seq, "ref": r.ref, "kind": r.kind, "text": r.text,
            "word_limit": r.word_limit, "page_limit": r.page_limit, "marks": r.marks, "weight_pct": r.weight_pct,
            "pass_fail": r.pass_fail, "source_document_id": str(r.source_document_id) if r.source_document_id else None,
            "source_page": r.source_page, "source_quote": r.source_quote, "quote_verified": r.quote_verified,
            "origin": r.origin, "status": r.status, "flags": list(r.flags or []), "edited": r.edited_by is not None}


def task_out(t: AITask) -> dict:
    return {"id": str(t.id), "kind": t.kind, "status": t.status, "error_code": t.error_code, "attempts": t.attempts,
            "updated_at": t.updated_at.isoformat() if t.updated_at else None}  # last claim or heartbeat: the UI says "taking longer" when it is old (B-5)


@router.post("/packs/{pack_id}/extract", status_code=202)
def queue_extract(pack_id: uuid.UUID, request: Request, me: Current = Depends(ai_allowed), db: Session = Depends(get_db)):
    """Idempotent: a queued or running extraction for the pack is returned instead of a second one."""
    pack = get_scoped(db, TenderPack, me.tenant.id, pack_id, "tender pack")
    if pack.status not in ("uploaded", "extracting", "review"):  # drafting and later: the checklist is confirmed
        raise AppError(409, "pack_locked", "The checklist for this pack is already confirmed.")
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"), {"k": f"extract:{pack_id}"})
    live = db.scalar(scoped(AITask, me.tenant.id).where(AITask.pack_id == pack_id, AITask.kind == "extract",
                                                        AITask.status.in_(("queued", "running"))))
    if live is not None:
        return task_out(live)
    if not db.scalar(select(func.count()).select_from(SourceDocument).where(
            SourceDocument.tenant_id == me.tenant.id, SourceDocument.pack_id == pack_id)):
        raise AppError(409, "no_documents", "Upload the tender document first.")
    _ai_slot(request, db, me.tenant.id)
    task = AITask(tenant_id=me.tenant.id, pack_id=pack_id, kind="extract")
    db.add(task)
    pack.status = "extracting"
    db.commit()
    return task_out(task)


@router.get("/packs/{pack_id}/status")
def pack_status(pack_id: uuid.UUID, me: Current = Depends(current), db: Session = Depends(get_db)):
    pack = get_scoped(db, TenderPack, me.tenant.id, pack_id, "tender pack")
    tasks = db.scalars(scoped(AITask, me.tenant.id).where(AITask.pack_id == pack_id).order_by(AITask.created_at.desc()).limit(10))
    # `now` is the server clock: the UI measures how long a task has been silent against it, not a skewed browser clock (T-411, L5)
    return {"pack": pack_out(pack), "tasks": [task_out(t) for t in tasks], "now": datetime.now(timezone.utc).isoformat()}


@router.get("/packs/{pack_id}/requirements")
def list_requirements(pack_id: uuid.UUID, me: Current = Depends(current), db: Session = Depends(get_db)):
    get_scoped(db, TenderPack, me.tenant.id, pack_id, "tender pack")
    rows = db.scalars(scoped(Requirement, me.tenant.id).where(Requirement.pack_id == pack_id,
                                                              Requirement.status != "removed").order_by(Requirement.seq))
    rows = list(rows)
    modes = source_modes(db, me.tenant.id, rows)
    # T-447 (reviewer S2): `drafted` lets the pack page explain why "Check the claims" waits (the server refuses it with 409 drafting_incomplete)
    drafted = set(db.scalars(select(Draft.requirement_id).where(Draft.tenant_id == me.tenant.id,
                                                                Draft.requirement_id.in_([r.id for r in rows])))) if rows else set()
    return {"requirements": [{**req_out(r, modes), "drafted": r.id in drafted} for r in rows]}


def _lock_pack(db: Session, tenant_id: uuid.UUID, pack_id: uuid.UUID) -> TenderPack:
    """Take the pack row FOR UPDATE and re-read it, so the status checked next is the committed one: a sign-off that commits
    first is seen (pack_locked), and one that comes later waits for this write. FOR UPDATE, not FOR SHARE, because these
    routes then update the row (reopen_pack) and two sharers upgrading at once would deadlock.
    If the pack was deleted after the caller's get_scoped (a concurrent delete won), this is a 404, not a None (T-264 R1)."""
    pack = db.scalar(scoped(TenderPack, tenant_id).where(TenderPack.id == pack_id).with_for_update()
                     .execution_options(populate_existing=True))
    if pack is None:
        raise AppError(404, "not_found", "That tender pack doesn't exist.")
    return pack


@router.post("/packs/{pack_id}/requirements", status_code=201)
def add_requirement(pack_id: uuid.UUID, request: Request, body: RequirementIn, me: Current = Depends(current), db: Session = Depends(get_db)):
    get_scoped(db, TenderPack, me.tenant.id, pack_id, "tender pack")
    # Lock the pack row first so a concurrent add, sign-off or extraction write waits; the unique (tenant, pack, seq) is the backstop.
    pack = _lock_pack(db, me.tenant.id, pack_id)
    if pack.status in ("signed", "exported"):
        raise AppError(409, "pack_locked", "This pack is already signed off.")
    st = request.app.state.settings
    if db.scalar(select(func.count()).select_from(Requirement).where(
            Requirement.tenant_id == me.tenant.id, Requirement.pack_id == pack_id, Requirement.status != "removed")) \
            >= st.tender_max_requirements_per_pack:
        db.rollback()
        raise AppError(409, "requirement_limit", "This pack has reached the limit on checklist items. Remove items you don't need.")
    if db.scalar(select(func.count()).select_from(Requirement).where(
            Requirement.tenant_id == me.tenant.id, Requirement.pack_id == pack_id)) \
            >= st.tender_max_requirements_per_pack * st.tender_requirement_rows_backstop_multiplier:
        db.rollback()
        raise AppError(409, "requirement_limit", "This pack has reached its limit of stored items, including removed ones. Edit or restore a removed item instead, or start a new pack for this tender.")
    seq = (db.scalar(select(func.coalesce(func.max(Requirement.seq), 0)).where(
        Requirement.tenant_id == me.tenant.id, Requirement.pack_id == pack_id)) or 0) + 1
    r = Requirement(tenant_id=me.tenant.id, pack_id=pack_id, seq=seq, origin="user", status="proposed", edited_by=me.user.id,
                    **body.model_dump())
    db.add(r)
    _check.reopen_pack(db, me.tenant.id, pack_id)
    db.commit()
    return req_out(r, source_modes(db, me.tenant.id, [r]))


@router.patch("/requirements/{req_id}")
def edit_requirement(req_id: uuid.UUID, request: Request, body: RequirementPatch, me: Current = Depends(current), db: Session = Depends(get_db)):
    """The model's original item stays in model_json; the row keeps origin=model and records who edited it."""
    r = get_scoped(db, Requirement, me.tenant.id, req_id, "requirement")
    get_scoped(db, TenderPack, me.tenant.id, r.pack_id, "tender pack")
    pack = _lock_pack(db, me.tenant.id, r.pack_id)
    if pack.status in ("signed", "exported"):
        raise AppError(409, "pack_locked", "This pack is already signed off.")
    changes = body.model_dump(exclude_unset=True)
    db.refresh(r)  # the pack lock is held: read the row's committed status
    if r.status == "removed" and changes.get("status") in ("proposed", "confirmed") and db.scalar(
            select(func.count()).select_from(Requirement).where(Requirement.tenant_id == me.tenant.id, Requirement.pack_id == r.pack_id,
                                                                Requirement.status != "removed")) \
            >= request.app.state.settings.tender_max_requirements_per_pack:
        db.rollback()
        raise AppError(409, "requirement_limit", "This pack has reached the limit on checklist items. Remove items you don't need.")
    for k, v in changes.items():
        if v is None and k in ("text", "kind", "status", "pass_fail", "ref"):
            raise AppError(422, "invalid_input", f"{k} cannot be empty.")
        setattr(r, k, v)
    if set(changes) - {"status"}:
        r.edited_by = me.user.id
    _check.reopen_pack(db, me.tenant.id, pack.id)
    db.commit()
    return req_out(r, source_modes(db, me.tenant.id, [r]))


@router.post("/packs/{pack_id}/confirm")
def confirm_checklist(pack_id: uuid.UUID, me: Current = Depends(current), db: Session = Depends(get_db)):
    pack = get_scoped(db, TenderPack, me.tenant.id, pack_id, "tender pack")
    if pack.status not in ("uploaded", "review", "drafting"):  # uploaded: a list written by hand
        raise AppError(409, "not_ready", "Run the extraction and review the list first.")
    rows = list(db.scalars(scoped(Requirement, me.tenant.id).where(Requirement.pack_id == pack_id, Requirement.status == "proposed")))
    if not db.scalar(select(func.count()).select_from(Requirement).where(
            Requirement.tenant_id == me.tenant.id, Requirement.pack_id == pack_id, Requirement.status != "removed")):
        raise AppError(409, "empty_checklist", "There is nothing to confirm yet.")
    for r in rows:
        r.status = "confirmed"
    pack.status, pack.confirmed_by, pack.confirmed_at = "drafting", me.user.id, datetime.now(timezone.utc)
    db.commit()
    return {"confirmed": len(rows), "pack": pack_out(pack)}


# ---------- drafting (S5) ----------
DRAFT_PACK_STATES = _draft.DRAFT_PACK_STATES


class DraftIn(BaseModel):
    text: FreeText = Field(min_length=1, max_length=30000)
    base_version: int | None = Field(default=None, ge=0)  # the version the editor started from; stale is 409


def draft_out(d: Draft) -> dict:
    return {"id": str(d.id), "requirement_id": str(d.requirement_id), "version": d.version, "text": d.text,
            "word_count": d.word_count, "word_limit": d.word_limit_snapshot, "retrieved_ids": list(d.retrieved_ids),
            "cited_ids": list(d.cited_ids), "outside_ids": list(d.outside_ids), "gap_count": d.gap_count,
            "flags": list(d.flags or []), "author": d.author, "status": d.status, "model": d.model,
            "created_at": d.created_at.isoformat()}


def _question(db: Session, me: Current, req_id: uuid.UUID) -> tuple[Requirement, TenderPack]:
    r = get_scoped(db, Requirement, me.tenant.id, req_id, "requirement")
    return r, get_scoped(db, TenderPack, me.tenant.id, r.pack_id, "tender pack")


def _queue_draft(request: Request, db: Session, me: Current, pack: TenderPack, target: uuid.UUID | None) -> dict:
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"), {"k": f"draft:{pack.id}:{target}"})
    live = db.scalar(scoped(AITask, me.tenant.id).where(
        AITask.pack_id == pack.id, AITask.kind == "draft", AITask.status.in_(("queued", "running")),
        AITask.target_id.is_(None) if target is None else AITask.target_id == target))
    if live is not None:
        return task_out(live)
    _ai_slot(request, db, me.tenant.id)
    task = AITask(tenant_id=me.tenant.id, pack_id=pack.id, kind="draft", target_id=target)
    db.add(task)
    db.commit()
    return task_out(task)


@router.post("/packs/{pack_id}/draft", status_code=202)
def queue_draft(pack_id: uuid.UUID, request: Request, me: Current = Depends(ai_allowed), db: Session = Depends(get_db)):
    """Draft every confirmed question that has no draft yet. Idempotent while a pack-wide task is queued or running."""
    pack = get_scoped(db, TenderPack, me.tenant.id, pack_id, "tender pack")
    if pack.status not in DRAFT_PACK_STATES:
        raise AppError(409, "not_ready", "Confirm the checklist first." if pack.status in ("uploaded", "extracting", "review")
                       else "This pack is already signed off.")
    if not _draft.draftable(db, me.tenant.id, pack_id, None):
        raise AppError(409, "nothing_to_draft", "Every question already has a draft. Redraft one if you want a new version.")
    return _queue_draft(request, db, me, pack, None)


@router.post("/requirements/{req_id}/redraft", status_code=202)
def redraft(req_id: uuid.UUID, request: Request, me: Current = Depends(ai_allowed), db: Session = Depends(get_db)):
    r, pack = _question(db, me, req_id)
    if pack.status not in DRAFT_PACK_STATES:
        raise AppError(409, "not_ready", "Confirm the checklist first." if pack.status in ("uploaded", "extracting", "review")
                       else "This pack is already signed off.")
    if r.status != "confirmed" or r.kind != "question":
        raise AppError(409, "not_draftable", "Only a confirmed question can be drafted.")
    # Take the queue lock before counting, so two concurrent redrafts cannot both pass the limit (T-189 nit 5).
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"), {"k": f"draft:{pack.id}:{req_id}"})
    _draft.check_version_room(db, me.tenant.id, req_id, request.app.state.settings.tender_max_draft_versions)  # T-404: 409 before queuing
    since = datetime.now(timezone.utc) - timedelta(days=1)
    made = db.scalar(select(func.count()).select_from(Draft).where(
        Draft.tenant_id == me.tenant.id, Draft.requirement_id == req_id, Draft.author == "ai", Draft.created_at > since))
    queued = db.scalar(select(func.count()).select_from(AITask).where(
        AITask.tenant_id == me.tenant.id, AITask.kind == "draft", AITask.target_id == req_id,
        AITask.status.in_(("queued", "running"))))
    if not queued and made >= _draft.REDRAFTS_PER_REQUIREMENT_PER_DAY:
        raise AppError(429, "redraft_limit", "You've redrafted this question 5 times today. Edit it by hand or try tomorrow.")
    return _queue_draft(request, db, me, pack, req_id)


@router.get("/requirements/{req_id}/evidence")
def requirement_evidence(req_id: uuid.UUID, request: Request, me: Current = Depends(current), db: Session = Depends(get_db)):
    """What retrieval finds for the question, as drafting would see it."""
    _rate(request, me, "search")  # same bucket as /evidence/search (T-389 L3)
    r, _ = _question(db, me, req_id)
    hits = search_evidence(db, me.tenant.id, r.text, limit=_draft.APP_PASSAGES, min_score=_draft.RETRIEVAL_FLOOR)
    return {"results": [{"id": str(h.id), "label": f"E-{h.display_no}", "display_no": h.display_no, "document": h.document_name,
                         "page_from": h.page_from, "page_to": h.page_to, "page_label": page_label(h.page_mode),
                         "heading": h.heading, "text": h.text, "rank": round(h.rank, 4), "score": round(h.score, 4)} for h in hits],
            "message": None if hits else "No evidence found"}


@router.get("/requirements/{req_id}/draft")
def get_draft(req_id: uuid.UUID, version: int | None = Query(default=None, ge=1), me: Current = Depends(current),
              db: Session = Depends(get_db)):
    req, _ = _question(db, me, req_id)
    # Only the small columns for the version list; the text is loaded for the chosen version alone (T-189 nit 8).
    rows = db.execute(select(Draft.version, Draft.author, Draft.word_count, Draft.created_at).where(
        Draft.tenant_id == me.tenant.id, Draft.requirement_id == req_id).order_by(Draft.version.desc())).all()
    want = next((v.version for v in rows if version is None or v.version == version), None)
    if version is not None and want is None:
        raise AppError(404, "not_found", "That version doesn't exist.")
    chosen = db.scalar(scoped(Draft, me.tenant.id).where(Draft.requirement_id == req_id, Draft.version == want)) if want else None
    return {"requirement": req_out(req, source_modes(db, me.tenant.id, [req])), "draft": draft_out(chosen) if chosen else None,
            "versions": [{"version": d.version, "author": d.author, "word_count": d.word_count,
                          "created_at": d.created_at.isoformat()} for d in rows]}


@router.put("/requirements/{req_id}/draft", status_code=201)
def edit_draft(req_id: uuid.UUID, body: DraftIn, request: Request, me: Current = Depends(current), db: Session = Depends(get_db)):
    """A user edit is a new version (author=user). The text is unchecked until re-checked. T-400: rate limited per tenant, and
    versions per question are capped: the oldest ones nothing refers to are pruned, or the save is refused with 409."""
    request.app.state.limiter.check(f"tender_draft_save:{me.tenant.id}", request.app.state.settings.tender_draft_saves_per_minute, 60.0)
    r, pack = _question(db, me, req_id)
    pack = _lock_pack(db, me.tenant.id, pack.id)  # before the status check: a concurrent sign-off is seen or waits
    if pack.status in ("signed", "exported"):
        raise AppError(409, "pack_locked", "This pack is already signed off.")
    if r.status != "confirmed" or r.kind != "question":
        raise AppError(409, "not_draftable", "Only a confirmed question can be drafted.")
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"), {"k": f"draft:{req_id}"})
    latest = db.scalar(scoped(Draft, me.tenant.id).where(Draft.requirement_id == req_id).order_by(Draft.version.desc()).limit(1))
    if body.base_version is not None and body.base_version != (latest.version if latest else 0):
        raise AppError(409, "stale_version", "This answer changed since you opened it. Reload and edit the latest version.")
    retrieved = list(latest.retrieved_ids) if latest else []
    cited, outside, gaps = _draft.analyse(body.text, set(retrieved))
    d = _draft.Drafted(body.text, cited, outside, gaps, _draft.citation_flags(outside, body.text), retrieved)
    _draft.enforce_version_cap(db, me.tenant.id, req_id, request.app.state.settings.tender_max_draft_versions)
    row = _draft.save_version(db, me.tenant.id, req_id, d, author="user", word_limit=r.word_limit)
    _check.reopen_pack(db, me.tenant.id, pack.id)  # an edit does not leave a `ready` pack ready (T-199)
    db.commit()
    return draft_out(row)


# ---------- claim check and the export gate (S6) ----------
@router.post("/packs/{pack_id}/check", status_code=202)
def queue_check(pack_id: uuid.UUID, request: Request, me: Current = Depends(ai_allowed), db: Session = Depends(get_db)):
    """Check every latest draft that has no claim check for its current text. Idempotent while a check task is live."""
    get_scoped(db, TenderPack, me.tenant.id, pack_id, "tender pack")
    # T-201 item 8: the pack row is taken FOR UPDATE and re-read, so a sign-off or an edit that commits first is seen here.
    pack = db.scalar(scoped(TenderPack, me.tenant.id).where(TenderPack.id == pack_id).with_for_update()
                     .execution_options(populate_existing=True))
    if pack.status not in _check.CHECK_PACK_STATES:
        raise AppError(409, "not_ready", "Confirm the checklist first." if pack.status in ("uploaded", "extracting", "review")
                       else "This pack is already signed off.")
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"), {"k": f"check:{pack_id}"})
    live = db.scalar(scoped(AITask, me.tenant.id).where(AITask.pack_id == pack_id, AITask.kind == "claimcheck",
                                                        AITask.status.in_(("queued", "running"))))
    if live is not None:
        return task_out(live)
    # T-443 F-5: never a silent 202 while drafting runs or after it fell short; say so and point back to "Draft the answers".
    drafting = db.scalar(scoped(AITask, me.tenant.id).where(AITask.pack_id == pack_id, AITask.kind == "draft",
                                                            AITask.status.in_(("queued", "running"))))
    if drafting is not None:
        raise AppError(409, "drafting_running", "Drafting has not finished: wait for it to end, then check the claims.")
    undrafted = _draft.count_undrafted(db, me.tenant.id, pack_id)  # T-445 F-1: same rule as draft.draftable
    if undrafted:
        raise AppError(409, "drafting_incomplete", "Drafting has not finished: draft the answers again first. "
                       f"{undrafted} question{'' if undrafted == 1 else 's'} still {'has' if undrafted == 1 else 'have'} no draft.")
    if not _check.to_check(db, me.tenant.id, pack_id, None):
        raise AppError(409, "nothing_to_check", "Every answer has been checked, or nothing has been drafted yet.")
    _ai_slot(request, db, me.tenant.id)
    task = AITask(tenant_id=me.tenant.id, pack_id=pack_id, kind="claimcheck")
    db.add(task)
    pack.status = "checking"
    db.commit()
    return task_out(task)


@router.get("/packs/{pack_id}/export-check")
def export_check(pack_id: uuid.UUID, request: Request, me: Current = Depends(current), db: Session = Depends(get_db)):
    """The gate's verdict for the pack as it is now. The export route calls the same function on the server."""
    _rate(request, me, "export_check")
    get_scoped(db, TenderPack, me.tenant.id, pack_id, "tender pack")
    allowed, reasons = _check.export_check(db, me.tenant.id, pack_id)
    return {"allowed": allowed, "reasons": reasons}


@router.get("/requirements/{req_id}/claims")
def get_claims(req_id: uuid.UUID, me: Current = Depends(current), db: Session = Depends(get_db)):
    _question(db, me, req_id)
    d = db.scalar(scoped(Draft, me.tenant.id).where(Draft.requirement_id == req_id).order_by(Draft.version.desc()).limit(1))
    rows = [] if d is None else list(db.scalars(scoped(_Claim, me.tenant.id).where(_Claim.draft_id == d.id).order_by(_Claim.seq)))
    return {"draft_version": d.version if d else None, "checked": bool(d and d.check_sha256 == d.text_sha256),
            "claims": [{"seq": c.seq, "span": c.span, "kind": c.kind, "cited_ids": list(c.cited_ids), "verdict": c.verdict,
                        "evidence_quote": c.evidence_quote, "reason": c.reason, "decided_by": c.decided_by} for c in rows]}


# ---------- screens: one pack, cited passages, coverage and sign-off (S7) ----------
class AttestIn(BaseModel):
    note: str = Field(max_length=2000)                    # length and content are checked by attest_note (clear error codes)
    draft_text_sha256: str = Field(min_length=64, max_length=64)  # the hash of the draft text the signer was looking at


# Default-ignorable Mn marks that draw nothing and are refused. Mirrored in the frontend `attestNoteProblem` (pages/tender.tsx):
# change both together. Source: Unicode DerivedCoreProperties, Default_Ignorable_Code_Point, category Mn.
_IGNORABLE_MARKS = re.compile("[\u034f\u17b4\u17b5\u180b-\u180d\u180f]")
# Variation selectors (emoji VS16, CJK IVS) are removed from the note before checks and before storing (T-473).
_VARIATION_SELECTORS = re.compile("[\ufe00-\ufe0f\U000e0100-\U000e01ef]")


def attest_note(raw: str) -> str:
    """The where-the-fact-comes-from note (T-312): variation selectors (U+FE00-FE0F, U+E0100-E01EF) are removed first (T-473, they count
    zero), then the note is trimmed and must have at least 12 visible characters, at most 500, at least 3 letters, and no control or
    format characters (categories Cc, Cf, Zl, Zp; Cc covers the C1 range U+0080-U+009F such as NEL and CSI). The other
    default-ignorable marks (U+034F, U+17B4-17B5, U+180B-180D, U+180F) are refused, and so are more than 3 marks in a row.
    Other combining marks (Mn, Me: accents, vowel signs) are allowed; each base character counts one and at most one mark after
    it counts one more (so a short Thai or Devanagari note is accepted and mark padding is not). Private use (Co), unassigned
    (Cn) and surrogate (Cs) code points are refused too. Returns the cleaned note, which is what is stored and exported."""
    import unicodedata
    from ..textsafe import _FILLERS, LINE_BAD, is_blank
    raw = _VARIATION_SELECTORS.sub("", raw)
    note = "" if is_blank(raw) else raw.strip()
    # T-472 L1: default-ignorable marks (CGJ, Khmer inherent vowels, Mongolian and general variation selectors) draw nothing, so
    # a source note never needs them; refused outright like Cf. L2: at most 3 marks in a row after a base (Vietnamese, Indic).
    # Cf (zero-width, bidi overrides, BOM), Zl and Zp (line and paragraph separators) could reorder or hide text in the
    # buyer's file or get past the one-line rule; the minimum counts visible characters only.
    bad = LINE_BAD.search(note) or _IGNORABLE_MARKS.search(note) or any(unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp") for ch in note)
    visible, has_base, mark_counted, run = 0, False, False, 0
    for ch in note:
        run = run + 1 if unicodedata.category(ch) in ("Mn", "Me") else 0
        if run > 3:
            bad = True
        if ch.isspace() or ch in _FILLERS:
            has_base = False
        elif unicodedata.category(ch) in ("Mn", "Me"):
            if has_base and not mark_counted:
                visible, mark_counted = visible + 1, True
        else:
            visible, has_base, mark_counted = visible + 1, True, False
    if bad or visible < 12 or len(note) > 500 or sum(ch.isalpha() for ch in note) < 3:
        raise AppError(422, "invalid_note", "Say where the fact comes from, in 12 to 500 characters on one line, "
                       "with no hidden characters, for example: Payroll export Nov 2026.")
    return note


class SignoffIn(BaseModel):
    reviewer_name: StrippedLine = Field(min_length=1, max_length=120)
    accept_statement: bool = False
    statement_version: str = Field(default="", max_length=20)


@router.get("/packs/{pack_id}")
def get_pack(pack_id: uuid.UUID, me: Current = Depends(current), db: Session = Depends(get_db)):
    return pack_out(get_scoped(db, TenderPack, me.tenant.id, pack_id, "tender pack"))


@router.get("/evidence/passages")
def evidence_passages(ids: str = Query(min_length=1, max_length=400), me: Current = Depends(current),
                      db: Session = Depends(get_db)):
    """The passages a draft cites, by E-number, with their document and page; soft-deleted ones are listed as removed
    without their text."""
    try:
        numbers = sorted(n for n in {int(x) for x in ids.split(",") if x.strip()} if 0 < n <= _cite.MAX_ID)[:100]  # BH-1
    except ValueError:
        raise AppError(422, "invalid_input", "ids must be numbers separated by commas.")
    rows = db.execute(select(EvidenceItem, SourceDocument.filename, SourceDocument.deleted_at, SourceDocument.page_mode).join(
        SourceDocument, (SourceDocument.tenant_id == EvidenceItem.tenant_id) & (SourceDocument.id == EvidenceItem.document_id))
        .where(EvidenceItem.tenant_id == me.tenant.id, EvidenceItem.display_no.in_(numbers))).all()
    out = []
    for e, filename, doc_deleted, page_mode in rows:
        removed = e.deleted_at is not None or doc_deleted is not None
        out.append({"display_no": e.display_no, "label": f"E-{e.display_no}", "document": filename, "page_from": e.page_from,
                    "page_to": e.page_to, "page_label": page_label(page_mode), "heading": e.heading, "removed": removed, "text": "" if removed else e.text})
    return {"passages": sorted(out, key=lambda p: p["display_no"])}


@router.get("/packs/{pack_id}/coverage")
def coverage(pack_id: uuid.UUID, request: Request, me: Current = Depends(current), db: Session = Depends(get_db)):
    """One row per confirmed requirement, the gate's verdict and the sign-off state. It is a checklist, not a statement that
    the bid is compliant."""
    _rate(request, me, "coverage")
    pack = get_scoped(db, TenderPack, me.tenant.id, pack_id, "tender pack")
    reqs = list(db.scalars(scoped(Requirement, me.tenant.id).where(Requirement.pack_id == pack_id, Requirement.status == "confirmed")
                           .order_by(Requirement.seq)))
    rows = []
    opinions = []   # T-291: every sentence the rules exempted as an opinion, so the signer sees each one
    # T-292: three queries for the whole pack instead of three per requirement. Newest draft per requirement, then its
    # opinion claims and per-verdict counts, each in one query over the draft ids.
    latest: dict[uuid.UUID, Draft] = {}
    if reqs:
        for d_ in db.scalars(scoped(Draft, me.tenant.id).where(Draft.requirement_id.in_([r.id for r in reqs]))
                             .order_by(Draft.requirement_id, Draft.version.desc())):
            latest.setdefault(d_.requirement_id, d_)
    draft_ids = [d_.id for d_ in latest.values()]
    opinion_rows: dict[uuid.UUID, list] = {}
    counts: dict[uuid.UUID, dict[str, int]] = {}
    if draft_ids:
        for oc in db.scalars(scoped(_Claim, me.tenant.id).where(_Claim.draft_id.in_(draft_ids), _Claim.verdict == "opinion")
                             .order_by(_Claim.draft_id, _Claim.seq)):
            opinion_rows.setdefault(oc.draft_id, []).append(oc)
        for did, v, n in db.execute(select(_Claim.draft_id, _Claim.verdict, func.count()).where(
                _Claim.tenant_id == me.tenant.id, _Claim.draft_id.in_(draft_ids)).group_by(_Claim.draft_id, _Claim.verdict)):
            counts.setdefault(did, {})[v] = n
    for r in reqs:
        d = latest.get(r.id)
        verdicts: dict[str, int] = {}
        if d is not None:
            for oc in opinion_rows.get(d.id, []):
                i = d.text.find(oc.span.strip())
                sent = next((d.text[a:b].strip() for a, b in _check.sentence_spans(d.text) if a <= i < b), oc.span) if i >= 0 else oc.span
                opinions.append({"requirement_id": str(r.id), "ref": r.ref, "seq": r.seq, "span": sent, "reason": oc.reason})
            verdicts = counts.get(d.id, {})
        question = r.kind == "question"
        words = d.word_count if d else None
        rows.append({"requirement_id": str(r.id), "seq": r.seq, "ref": r.ref, "kind": r.kind, "text": r.text,
                     "answered": (d is not None) if question else None, "words": words, "word_limit": r.word_limit,
                     "within_limit": None if words is None or r.word_limit is None else words <= r.word_limit,
                     "gaps": d.gap_count if d else 0, "checked": bool(d and d.check_sha256 == d.text_sha256),
                     "claims": verdicts, "covered": (d is not None) if question else True})
    gate_rows = _export.load_rows(db, me.tenant.id, pack_id)  # one read for the verdict and the attestations
    allowed, reasons = gate.export_allowed(*_export.gate_inputs(gate_rows), gate.STATEMENT_VERSION)
    att_rows = gate_rows.attestations
    by_claim = {a.claim_id: (a, email) for a, email in att_rows}
    req_of = {d_.id: r for r in reqs if (d_ := latest.get(r.id)) is not None}
    attestable = []   # T-312: every unsupported claim of a latest draft, so the signer can attest it (or see it is attested)
    if draft_ids and gate.ATTESTATION_ENABLED:  # flag off: nothing to offer, the route would refuse
        for uc in db.scalars(scoped(_Claim, me.tenant.id).where(_Claim.draft_id.in_(draft_ids), _Claim.verdict == "unsupported")
                             .order_by(_Claim.draft_id, _Claim.seq)):
            r_ = req_of.get(uc.draft_id)
            if r_ is None or r_.kind != "question":   # N1: a re-kinded question keeps claims the route would refuse
                continue
            a_ = by_claim.get(uc.id)
            attestable.append({"claim_id": str(uc.id), "requirement_id": str(r_.id), "ref": r_.ref, "seq": uc.seq, "span": uc.span,
                               "draft_text_sha256": latest[r_.id].text_sha256, "attestation_id": str(a_[0].id) if a_ else None})
    attestations = [{"id": str(a.id), "claim_id": str(a.claim_id), "requirement_id": str(req_of[a.draft_id].id) if a.draft_id in req_of else None,
                     "span": a.claim_span, "note": a.note, "signer_email": email, "created_at": a.created_at.isoformat()}
                    for a, email in att_rows]
    so = db.scalar(scoped(_Signoff, me.tenant.id).where(_Signoff.pack_id == pack_id, _Signoff.voided_at.is_(None)).order_by(_Signoff.signed_at.desc()).limit(1))
    return {"pack": pack_out(pack), "rows": rows, "opinions": opinions, "attestations": attestations,
            "attestable": attestable, "attestation_enabled": gate.ATTESTATION_ENABLED, "export": {"allowed": allowed, "reasons": reasons},
            "statement": {"version": gate.STATEMENT_VERSION, "text": gate.STATEMENT_TEXT},
            "signoff": None if so is None else {"reviewer_name": so.reviewer_name, "statement_version": so.statement_version,
                                                "signed_at": so.signed_at.isoformat()},
            "notice": "This is a checklist of what is answered and checked. It does not say the bid is compliant."}


@router.post("/packs/{pack_id}/signoff", status_code=201)
def sign_off(pack_id: uuid.UUID, body: SignoffIn, me: Current = Depends(owner), db: Session = Depends(get_db)):
    """Owner-only (T-254, security L5): 403 `forbidden` for a member. The owner dependency checks the caller's own role
    only, so another tenant's pack id still gets 404 from get_scoped below.
    Record a named sign-off on a digest of the answers. The gate is re-run here on the server with the sign-off the
    request would create; if anything else blocks export, no sign-off is stored (T-201)."""
    get_scoped(db, TenderPack, me.tenant.id, pack_id, "tender pack")
    pack = _lock_pack(db, me.tenant.id, pack_id)  # T-201 item 8: a concurrent edit or check waits or is seen; T-265: 404 if deleted
    if not body.accept_statement or body.statement_version != gate.STATEMENT_VERSION:
        raise AppError(422, "statement_required", "Tick the responsibility statement as shown to sign off.")
    if pack.status in ("signed", "exported"):
        raise AppError(409, "already_signed", "This pack is already signed off.")
    if pack.status != "ready":
        raise AppError(409, "not_ready", "Every answer must be checked and clear before sign-off.")
    gpack, reqs, drafts, claims, _, live = _check.load_gate_inputs(db, me.tenant.id, pack_id)
    digest = gate.drafts_digest(reqs, drafts, claims)
    allowed, reasons = gate.export_allowed(gpack, reqs, drafts, claims, gate.GateSignoff(gate.STATEMENT_VERSION, digest), live,
                                           gate.STATEMENT_VERSION)
    if not allowed:
        raise AppError(409, "export_blocked", gate.reasons_message("Sign-off is not possible yet:", reasons),
                       extra={"codes": sorted(gate.reason_codes(reasons))})
    row = _Signoff(tenant_id=me.tenant.id, pack_id=pack_id, reviewer_user_id=me.user.id, reviewer_name=body.reviewer_name,
                   statement_version=gate.STATEMENT_VERSION, drafts_digest=digest)
    db.add(row)
    pack.status = "signed"
    db.commit()
    log.info("pack signed off", extra={"pack_id": str(pack_id)})
    return {"reviewer_name": row.reviewer_name, "statement_version": row.statement_version,
            "signed_at": row.signed_at.isoformat(), "pack": pack_out(pack)}


def _refresh_pack_status(db: Session, tenant_id: uuid.UUID, pack: TenderPack) -> None:
    """After an attestation changes: a `drafting` or `ready` pack is re-judged by the same test the end of a claim check uses.
    A signed or exported pack is left alone: the gate (digest_mismatch, claims_blocked) refuses its export, and the owner
    reopens it."""
    if pack.status in ("drafting", "ready"):
        db.flush()
        pack.status = "ready" if _check.pack_checked(db, tenant_id, pack.id) else "drafting"


@router.post("/packs/{pack_id}/claims/{claim_id}/attest", status_code=201)
def attest_claim(pack_id: uuid.UUID, claim_id: uuid.UUID, body: AttestIn, request: Request, me: Current = Depends(owner),
                 db: Session = Depends(get_db)):
    """T-312 (ADR 0002). Owner-only like sign-off (403 `forbidden` for a member; another tenant's pack or claim is 404). The
    signer says an `unsupported` sentence is true and where the fact comes from. Fails closed: only `unsupported` verdicts,
    only on the latest draft of a live question, only while the draft text still has the hash the signer saw."""
    get_scoped(db, TenderPack, me.tenant.id, pack_id, "tender pack")
    _rate(request, me, "attest")
    if not gate.ATTESTATION_ENABLED:
        raise AppError(409, "attestation_disabled", "Signer attestation is switched off.")
    note = attest_note(body.note)
    pack = _lock_pack(db, me.tenant.id, pack_id)
    if pack.status in ("signed", "exported"):
        raise AppError(409, "pack_locked", "This pack is already signed off. Reopen it to change attestations.")
    claim = get_scoped(db, _Claim, me.tenant.id, claim_id, "claim")
    draft = db.scalar(scoped(Draft, me.tenant.id).where(Draft.id == claim.draft_id))
    req = db.scalar(scoped(Requirement, me.tenant.id).where(Requirement.id == draft.requirement_id)) if draft else None
    if draft is None or req is None or req.pack_id != pack_id:
        raise AppError(404, "not_found", "That claim doesn't exist.")
    if req.status != "confirmed" or req.kind != "question":
        raise AppError(409, "claim_not_attestable", "That question is no longer on the checklist.")
    if claim.verdict != "unsupported":
        raise AppError(409, "claim_not_attestable", "Only a claim the check found unsupported can be attested; "
                       f"this one is '{claim.verdict}'. Fix or remove the sentence.")
    newest = db.scalar(scoped(Draft, me.tenant.id).where(Draft.requirement_id == req.id).order_by(Draft.version.desc()).limit(1))
    if newest is None or newest.id != draft.id:
        raise AppError(409, "draft_not_latest", "A newer version of this answer exists. Check it and attest there.")
    if (draft.check_sha256 != draft.text_sha256 or draft.text_sha256 != gate.sha(draft.text)
            or body.draft_text_sha256 != draft.text_sha256):
        raise AppError(409, "draft_changed", "The answer changed since you looked at it. Reload and review it again.")
    if db.scalar(select(func.count()).select_from(ClaimAttestation).where(
            ClaimAttestation.tenant_id == me.tenant.id, ClaimAttestation.claim_id == claim.id, ClaimAttestation.voided_at.is_(None))):
        raise AppError(409, "already_attested", "This sentence is already attested.")
    row = ClaimAttestation(tenant_id=me.tenant.id, pack_id=pack_id, claim_id=claim.id, draft_id=draft.id,
                           text_sha256=draft.text_sha256, claim_span=claim.span, signer_user_id=me.user.id, note=note)
    db.add(row)
    try:  # S5: the status refresh flushes the new row, so a unique-index clash can surface there as well as at commit
        _refresh_pack_status(db, me.tenant.id, pack)
        db.commit()
    except IntegrityError as e:
        db.rollback()
        # T-313b: only the active-attestation unique index means "already attested"; any other violation (a composite foreign key
        # when a claim or draft was removed at the same time) is not, so it is logged by name and re-raised as a 500.
        if getattr(getattr(e.orig, "diag", None), "constraint_name", None) != "uq_claim_attestations_active":
            log.error("attest hit an unexpected integrity error", extra={"pack_id": str(pack_id), "claim_id": str(claim.id),
                                                                       "constraint": getattr(getattr(e.orig, "diag", None), "constraint_name", None)})
            raise
        raise AppError(409, "already_attested", "This sentence is already attested.")
    log.info("claim attested", extra={"pack_id": str(pack_id), "claim_id": str(claim.id), "attestation_id": str(row.id),
                                      "user_id": str(me.user.id)})
    return {"id": str(row.id), "claim_id": str(claim.id), "note": row.note, "created_at": row.created_at.isoformat(),
            "pack": pack_out(pack)}


def _withdraw(pack_id: uuid.UUID, attestation_id: uuid.UUID, request: Request, me: Current, db: Session) -> dict:
    get_scoped(db, TenderPack, me.tenant.id, pack_id, "tender pack")
    _rate(request, me, "attest")
    pack = _lock_pack(db, me.tenant.id, pack_id)
    row = db.scalar(scoped(ClaimAttestation, me.tenant.id).where(ClaimAttestation.id == attestation_id, ClaimAttestation.pack_id == pack_id)
                    .with_for_update())
    if row is None:
        raise AppError(404, "not_found", "That attestation doesn't exist.")
    if row.voided_at is not None:
        raise AppError(409, "already_withdrawn", "That attestation was already withdrawn.")
    row.voided_at, row.voided_by, row.void_reason = datetime.now(timezone.utc), me.user.id, "withdrawn"
    _refresh_pack_status(db, me.tenant.id, pack)  # withdrawing is always allowed, also after sign-off: it only blocks more
    db.commit()
    log.info("claim attestation withdrawn", extra={"pack_id": str(pack_id), "attestation_id": str(attestation_id),
                                                   "user_id": str(me.user.id)})
    return {"id": str(row.id), "voided_at": row.voided_at.isoformat(), "pack": pack_out(pack)}


@router.delete("/packs/{pack_id}/attestations/{attestation_id}")
def withdraw_attestation(pack_id: uuid.UUID, attestation_id: uuid.UUID, request: Request, me: Current = Depends(owner),
                         db: Session = Depends(get_db)):
    """Soft void (the row stays for audit). Owner-only. Allowed on a signed pack too: the gate then refuses export
    (digest_mismatch, claims_blocked) until the owner reopens, fixes and signs again."""
    return _withdraw(pack_id, attestation_id, request, me, db)


@router.post("/packs/{pack_id}/attestations/{attestation_id}/withdraw")
def withdraw_attestation_post(pack_id: uuid.UUID, attestation_id: uuid.UUID, request: Request, me: Current = Depends(owner),
                              db: Session = Depends(get_db)):
    return _withdraw(pack_id, attestation_id, request, me, db)


@router.get("/packs/{pack_id}/export")
def export_docx(pack_id: uuid.UUID, request: Request, me: Current = Depends(current), db: Session = Depends(get_db)):
    """The Word file, only if the gate passes on the rows as they are now (and the pack is signed, the sign-off valid and
    its digest current). The pack row is held FOR UPDATE (it is written below: signed becomes exported), so a reopen, an edit
    or a second export waits until the file and its record commit. Re-downloading from `exported` is allowed.
    This GET writes (an audit row and the status), and SameSite=Lax cookies are sent on a cross-site top-level navigation,
    so the global CsrfGuard (unsafe methods only) does not cover it: the route requires X-Requested-With itself. The
    frontend's fetch sends it; a link or form from another site cannot add it."""
    if not request.headers.get("x-requested-with"):
        raise AppError(403, "csrf_check_failed", "Missing request header. Please reload the page and try again.")
    _rate(request, me, "export")
    get_scoped(db, TenderPack, me.tenant.id, pack_id, "tender pack")
    pack = _lock_pack(db, me.tenant.id, pack_id)
    try:
        data, rows = _export.build(db, me.tenant.id, pack_id)
    except _export.ExportRefused as e:
        db.rollback()
        raise AppError(409, "export_blocked", gate.reasons_message("Export is blocked:", e.reasons),
                       extra={"codes": sorted(gate.reason_codes(e.reasons))})
    db.add(ExportRecord(tenant_id=me.tenant.id, pack_id=pack_id, signoff_id=rows.signoff.id,
                        docx_sha256=_export.sha256(data), created_by=me.user.id))
    pack.status = "exported"
    db.commit()
    log.info("pack exported", extra={"pack_id": str(pack_id)})
    return Response(content=data, media_type=_export.DOCX_TYPE, headers={
        "Content-Disposition": f'attachment; filename="{_export.safe_filename(rows.pack.title)}"',
        "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})


@router.post("/packs/{pack_id}/reopen")
def reopen_signed_pack(pack_id: uuid.UUID, me: Current = Depends(owner), db: Session = Depends(get_db)):
    """Owner-only (T-264, matching owner-only sign-off): a member gets 403 `forbidden`, because voiding the
    owner's sign-off is an owner-level act. Void the sign-off so the answers can be edited again. The sign-off
    row is kept (voided_at) for audit; the pack goes back to `ready`, and export is refused until it is
    signed again."""
    get_scoped(db, TenderPack, me.tenant.id, pack_id, "tender pack")
    pack = _lock_pack(db, me.tenant.id, pack_id)
    if pack.status not in ("signed", "exported"):
        raise AppError(409, "not_signed", "Only a signed-off pack can be reopened.")
    db.execute(update(_Signoff).where(_Signoff.tenant_id == me.tenant.id, _Signoff.pack_id == pack_id,
                                      _Signoff.voided_at.is_(None)).values(voided_at=datetime.now(timezone.utc)))
    # S8: not blindly `ready`: if a passage was removed meanwhile, or a claim is blocked, the pack goes to `drafting` (the
    # same test the end of a claim check uses), so the screens do not show "ready" for a pack the gate would block.
    db.flush()
    pack.status = "ready" if _check.pack_checked(db, me.tenant.id, pack_id) else "drafting"
    db.commit()
    log.info("pack reopened", extra={"pack_id": str(pack_id)})
    return {"pack": pack_out(pack)}
