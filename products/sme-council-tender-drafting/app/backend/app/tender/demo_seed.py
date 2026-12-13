"""Sample data for the private demo (T-381): the fictional firm Harrowmere Facilities Ltd, its 32 evidence files and one
pack (S04, fictional Pellwick Parish Council) with RECORDED extract, draft and claim-check results.

Two entry points share `load_sample_data`:
  * `python -m app.tender.demo_seed` makes (or finds) the demo tenant and its owner login, then loads the sample data.
    Safe to run again: it never adds a second tenant, user, document or pack.
  * the "Try with sample data" button (POST /api/sample-data) loads it into the signed-in owner's own tenant when that
    tenant has no evidence yet.

No model is called. The recorded results come from `sample/recorded_s04.json`, written once offline by
`tests/record_sample_run.py` (the scripted model, not a live run; its `note` says so). Everything is fictional. The
sample loader skips the daily upload quotas (it is our own data) and writes no AI usage rows.

Password: env DEMO_OWNER_PASSWORD, else a random one printed ONCE when the user is created. It is never stored in
plain text, logged or committed.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import secrets
import sys
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import Settings
from ..models import Subscription, Tenant, User
from ..tender_models import (Claim, Draft, DocumentPage, EvidenceCounter, EvidenceItem, Requirement, SourceDocument,
                             TenderPack)
from . import ingest
from .chunking import chunk_pages

log = logging.getLogger("app.tender.demo_seed")
SAMPLE_DIR = Path(__file__).resolve().parent / "sample"
PACK_FILE = "S04-cleaning-halls-and-toilets.docx"
DEMO_COMPANY = "Harrowmere Facilities Ltd (fictional)"
DEMO_EMAIL = "demo.owner@harrowmere.example"


class SampleDataError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message


MODEL_LABEL = "scripted-demo (offline, not a live AI run)"
SAMPLE_BUYER = "Fictional council (sample data)"  # display string only; the sample marker is TenderPack.is_sample (T-393)


def recorded() -> dict:
    return json.loads((SAMPLE_DIR / "recorded_s04.json").read_text(encoding="utf-8"))


def has_evidence(db: Session, tenant_id) -> bool:
    """Any evidence document ever (deleted ones too) or a used E-number counter: the sample's E-numbers start at 1."""
    if db.scalar(select(func.count()).select_from(SourceDocument).where(SourceDocument.tenant_id == tenant_id,
                                                                       SourceDocument.kind == "evidence")):
        return True
    return db.get(EvidenceCounter, tenant_id) is not None


def _parse(data: bytes, settings: Settings, tenant_id, *, text: bool):
    try:
        return ingest.parse_upload(data, allow_text=text, max_pages=settings.upload_max_pages, tenant_id=tenant_id,
                                   max_page_chars=settings.upload_max_page_chars, max_file_chars=settings.upload_max_file_chars)
    except ingest.Refused as refusal:
        raise SampleDataError(refusal.code, refusal.message)


def _document(db: Session, tenant_id, user_id, *, kind, pack_id, filename, category, data: bytes, parsed) -> SourceDocument:
    doc = SourceDocument(tenant_id=tenant_id, kind=kind, pack_id=pack_id, filename=filename, category=category,
                         sha256=hashlib.sha256(data).hexdigest(), mime=parsed.mime, page_count=parsed.quota_pages,
                         page_mode=parsed.page_mode, size_bytes=len(data), status="parsed", created_by=user_id)
    db.add(doc)
    db.flush()
    db.add_all(DocumentPage(tenant_id=tenant_id, document_id=doc.id, page_no=i, text=p["text"], char_count=len(p["text"]),
                            image_only=ingest.is_image_only_page(parsed.kind, p["text"]))
               for i, p in enumerate(parsed.pages, start=1))
    return doc


def load_sample_data(db: Session, settings: Settings, tenant_id, user_id) -> dict:
    """Load the sample evidence library and the recorded S04 pack into a tenant that has no evidence. One transaction:
    on any failure nothing is kept. Raises SampleDataError(code, message)."""
    data = recorded()
    # Not counted against tender_max_live_packs: a tenant with no evidence ever has loaded nothing and can load once
    # (has_evidence), so this adds at most one pack; a full tenant cannot have an empty library by loading again.
    # Serialise with uploads of the same tenant, so two clicks cannot both pass the check below.
    from sqlalchemy import text as sa_text
    db.execute(sa_text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"), {"k": f"upload:{tenant_id}"})
    if has_evidence(db, tenant_id):
        db.rollback()
        raise SampleDataError("sample_data_exists", "Your evidence library already has documents, so sample data was not loaded.")
    db.rollback()  # no transaction is held while the parser runs
    files = sorted((SAMPLE_DIR / "evidence").glob("*.md"))
    parsed_files = [(f, f.read_bytes()) for f in files]
    parsed = [(f, raw, _parse(raw, settings, tenant_id, text=True)) for f, raw in parsed_files]
    pack_bytes = (SAMPLE_DIR / PACK_FILE).read_bytes()
    pack_parsed = _parse(pack_bytes, settings, tenant_id, text=False)
    db.execute(sa_text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"), {"k": f"upload:{tenant_id}"})
    if has_evidence(db, tenant_id):
        db.rollback()
        raise SampleDataError("sample_data_exists", "Your evidence library already has documents, so sample data was not loaded.")
    try:
        passages_total, next_no = 0, 1
        for f, raw, p in parsed:
            doc = _document(db, tenant_id, user_id, kind="evidence", pack_id=None, filename=ingest.clean_filename(f.name),
                            category="policy", data=raw, parsed=p)
            passages = chunk_pages(p.pages)
            db.add_all(EvidenceItem(tenant_id=tenant_id, display_no=next_no + i, document_id=doc.id, page_from=c.page_from,
                                    page_to=c.page_to, heading=c.heading, text=c.text) for i, c in enumerate(passages))
            next_no += len(passages)
            passages_total += len(passages)
        db.add(EvidenceCounter(tenant_id=tenant_id, next_no=next_no))
        pack = TenderPack(tenant_id=tenant_id, title=data["pack"]["title"], buyer=SAMPLE_BUYER, is_sample=True,
                          status=data["pack_status"], confirmed_by=user_id, confirmed_at=datetime.now(timezone.utc))
        db.add(pack)
        db.flush()
        tender_doc = _document(db, tenant_id, user_id, kind="tender", pack_id=pack.id, filename=PACK_FILE, category=None,
                               data=pack_bytes, parsed=pack_parsed)
        drafts = claims = 0
        for item in data["requirements"]:
            req = Requirement(tenant_id=tenant_id, pack_id=pack.id, source_document_id=tender_doc.id, edited_by=None,
                              **{k: item[k] for k in ("seq", "ref", "kind", "text", "word_limit", "page_limit", "marks",
                                                      "weight_pct", "pass_fail", "source_page", "source_quote",
                                                      "quote_verified", "origin", "flags", "status", "model_json")})
            db.add(req)
            db.flush()
            for d in item["drafts"]:
                row = Draft(tenant_id=tenant_id, requirement_id=req.id, text_sha256=hashlib.sha256(d["text"].encode("utf-8")).hexdigest(),
                            word_count=len(d["text"].split()), checked_at=datetime.now(timezone.utc) if d["checked"] else None,
                            **{k: d[k] for k in ("version", "text", "word_limit_snapshot", "gap_count", "author", "prompt_version",
                                                 "model", "status", "retrieved_ids", "cited_ids", "outside_ids", "flags")})
                if d["checked"]:
                    row.check_sha256 = row.text_sha256
                db.add(row)
                db.flush()
                drafts += 1
                db.add_all(Claim(tenant_id=tenant_id, draft_id=row.id, **c) for c in d["claims"])
                claims += len(d["claims"])
        db.commit()
    except SampleDataError:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        log.error("sample data load failed", exc_info=True)
        raise SampleDataError("sample_data_failed", "Sample data could not be loaded. Nothing was changed.")
    log.info("sample data loaded", extra={"documents": len(parsed), "passages": passages_total, "drafts": drafts})
    return {"pack_id": str(pack.id), "evidence_documents": len(parsed), "passages": passages_total,
            "requirements": len(data["requirements"]), "drafts": drafts, "claims": claims}


def seed_demo(db: Session, settings: Settings, password: str | None = None) -> dict:
    """Find or create the demo tenant and its owner, then load the sample data if the library is empty. Idempotent."""
    from ..security import hash_password, password_problem
    from ..billing import PLANS
    from datetime import timedelta
    user = db.scalar(select(User).where(User.email == DEMO_EMAIL))
    created_user = False
    generated: str | None = None
    if user is None:
        pw = password or os.environ.get("DEMO_OWNER_PASSWORD") or ""
        if not pw:
            pw = generated = secrets.token_urlsafe(18)
        problem = password_problem(pw)
        if problem:
            raise SampleDataError("weak_password", f"DEMO_OWNER_PASSWORD: {problem}")
        pw_hash = hash_password(pw)
        db.rollback()
        tenant = Tenant(name=DEMO_COMPANY)
        db.add(tenant)
        db.flush()
        user = User(tenant_id=tenant.id, email=DEMO_EMAIL, password_hash=pw_hash, role="owner",
                    email_verified_at=datetime.now(timezone.utc))
        db.add(user)
        db.add(Subscription(tenant_id=tenant.id, plan=PLANS["trial"].id, status="trialing", provider="none",
                            trial_ends_at=datetime.now(timezone.utc) + timedelta(days=settings.trial_days)))
        db.commit()
        created_user = True
    tenant_id, user_id = user.tenant_id, user.id
    result: dict = {"email": DEMO_EMAIL, "tenant_id": str(tenant_id), "user_created": created_user, "password": generated}
    if has_evidence(db, tenant_id):
        result["sample_data"] = "already loaded"
    else:
        result["sample_data"] = load_sample_data(db, settings, tenant_id, user_id)
    return result


def main() -> None:
    from ..db import Database
    from ..logs import setup_logging
    settings = Settings()
    setup_logging(settings.log_level)
    ingest.configure(settings.parse_workers)
    database = Database(settings.database_url, settings.db_statement_timeout_ms, db_auth=settings.db_auth,
                        client_id=settings.azure_client_id)
    try:
        with database.sessions() as db:
            result = seed_demo(db, settings)
    except SampleDataError as err:
        print(f"demo seed failed: {err.message}", file=sys.stderr)
        sys.exit(1)
    finally:
        database.dispose()
    password = result.pop("password")
    print(json.dumps(result, indent=1))
    if password:
        print(f"Owner login {DEMO_EMAIL}\nGenerated password (shown once, not stored anywhere else): {password}")
    elif result["user_created"]:
        print(f"Owner login {DEMO_EMAIL} (password from DEMO_OWNER_PASSWORD)")
    else:
        print(f"Owner login {DEMO_EMAIL} already existed; its password is unchanged.")


if __name__ == "__main__":
    main()
