"""Account export (R7): every customer-content table of the tender product, for one tenant. `ai_tasks` and `ai_cache`
are operational data and left out."""
from __future__ import annotations

import uuid
from collections.abc import Iterator
from datetime import date, datetime

from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from .scoped import scoped
from .tender_models import (Claim, ClaimAttestation, Draft, DocumentPage, EvidenceItem, ExportRecord, Requirement, Signoff,
                            SourceDocument, TenderPack)

# export key -> (model, columns left out). Original file bytes are never stored, so there are none to export.
_TABLES = {"packs": TenderPack, "source_documents": SourceDocument, "document_pages": DocumentPage,
           "requirements": Requirement, "evidence_items": EvidenceItem, "drafts": Draft, "claims": Claim,
           "signoffs": Signoff, "claim_attestations": ClaimAttestation, "export_records": ExportRecord}
_SKIP = {"tsv"}  # generated search column


def _value(v):
    if isinstance(v, uuid.UUID):
        return str(v)
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    return v


def tender_export(db: Session, tenant_id: uuid.UUID) -> dict:
    out = {}
    for key, model in _TABLES.items():
        cols = [c.key for c in inspect(model).column_attrs if c.key not in _SKIP]
        out[key] = [{c: _value(getattr(r, c)) for c in cols} for r in db.scalars(scoped(model, tenant_id)).all()]
    return out


def _pages(sessions, model, cols: list[str], tenant_id: uuid.UUID, chunk_rows: int) -> Iterator[list[dict]]:
    """Keyset paging: `WHERE tenant_id = :t AND id > :last ORDER BY id LIMIT :n`. Each page is read in its own short
    session that is closed (connection back in the pool) before the page is yielded, so a slow or stalled client holds
    no connection and no transaction between pages, and memory is one page."""
    last = None
    while True:
        stmt = select(*[getattr(model, c) for c in cols]).where(model.tenant_id == tenant_id)
        if last is not None:
            stmt = stmt.where(model.id > last)
        with sessions() as db:
            rows = db.execute(stmt.order_by(model.id).limit(chunk_rows)).all()
        if not rows:
            return
        page = [{c: _value(v) for c, v in zip(cols, row)} for row in rows]
        last = rows[-1][cols.index("id")]
        yield page
        if len(rows) < chunk_rows:
            return


def iter_tender_export(sessions, tenant_id: uuid.UUID, chunk_rows: int = 500) -> Iterator[tuple[str, Iterator[dict]]]:
    """Like tender_export (same keys, same order, same values), but each table is a lazy iterator of row dicts read by
    keyset paging with `sessions` (a sessionmaker): no session or connection is held while the caller is between pages.
    Each iterator must be consumed before the next table is requested."""
    for key, model in _TABLES.items():
        cols = [c.key for c in inspect(model).column_attrs if c.key not in _SKIP]

        def rows(model=model, cols=cols):
            for page in _pages(sessions, model, cols, tenant_id, chunk_rows):
                yield from page
        yield key, rows()
