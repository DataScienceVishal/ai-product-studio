"""Word export (DESIGN 4.5). The rows are read once, the pure gate runs on plain values built from those same objects, and
the document is rendered from them too, so what was checked is what is written. No AI, no network, no fields or hyperlinks.
The output is deterministic for the same rows (fixed core properties and zip timestamps)."""
from __future__ import annotations

import hashlib
import io
import re
import uuid
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone

from docx import Document
from docx.shared import Pt
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Tenant, User
from ..tender_models import Claim, ClaimAttestation, Draft, EvidenceItem, Requirement, Signoff, SourceDocument, TenderPack
from . import gate
from .labels import page_label

from . import cite
_XML_BAD = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f￾￿\ud800-\udfff]")
_FIXED = datetime(2000, 1, 1, tzinfo=timezone.utc)
DOCX_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


class ExportRefused(Exception):
    def __init__(self, reasons: list[str]):
        super().__init__("; ".join(reasons))
        self.reasons = reasons


@dataclass
class Rows:
    pack: TenderPack
    tenant_name: str
    requirements: list[Requirement]
    drafts: list[Draft]
    claims: list[Claim]
    signoff: Signoff | None
    signer_email: str | None                       # account of Signoff.reviewer_user_id; None if that user was since removed
    live: set[int]                                 # display numbers of every live passage (item and document not removed)
    evidence: dict[int, tuple[EvidenceItem, str]]  # only the live passages the claims cite -> (item, document name)
    page_modes: dict[int, str] = field(default_factory=dict)  # display number -> the document's page_mode (pdf_page, docx_break, docx_block)
    attestations: list[tuple[ClaimAttestation, str | None]] = field(default_factory=list)  # T-312: live ones that count, with the signer's email


def location_label(page_mode: str | None, page_from: int, page_to: int) -> str:
    """Where a passage is: a PDF page number, or "section N" for a Word or text file, whose stored pieces are not
    physical pages (the quota counts characters, DESIGN 4.1)."""
    span = str(page_from) if page_from == page_to else f"{page_from}-{page_to}"
    return span if page_label(page_mode) == "page" else f"section {span}"


def clean(text: str) -> str:
    return _XML_BAD.sub("", text or "")


def safe_filename(title: str) -> str:
    stem = re.sub(r"[^A-Za-z0-9]+", "-", title).strip("-")[:60] or "tender-pack"
    return f"{stem}-draft.docx"


def load_rows(db: Session, tenant_id, pack_id) -> Rows:
    """The one reader of the gate's inputs, used by sign-off, claim-check and export, so they cannot drift apart. Liveness is
    a cheap set of display numbers; the full passages (text, tsv) are fetched only for the numbers the claims cite."""
    pack = db.scalar(select(TenderPack).where(TenderPack.tenant_id == tenant_id, TenderPack.id == pack_id))
    tenant = db.get(Tenant, tenant_id)
    reqs = list(db.scalars(select(Requirement).where(Requirement.tenant_id == tenant_id, Requirement.pack_id == pack_id)
                           .order_by(Requirement.seq)))
    drafts = list(db.scalars(select(Draft).where(Draft.tenant_id == tenant_id, Draft.requirement_id.in_([r.id for r in reqs]))))
    claims = list(db.scalars(select(Claim).where(Claim.tenant_id == tenant_id, Claim.draft_id.in_([d.id for d in drafts]))
                             .order_by(Claim.draft_id, Claim.seq)))
    so = db.scalar(select(Signoff).where(Signoff.tenant_id == tenant_id, Signoff.pack_id == pack_id, Signoff.voided_at.is_(None))
                   .order_by(Signoff.signed_at.desc()).limit(1))
    signer = db.scalar(select(User.email).where(User.tenant_id == tenant_id, User.id == so.reviewer_user_id)) if so and so.reviewer_user_id else None
    live_join = (SourceDocument.tenant_id == EvidenceItem.tenant_id) & (SourceDocument.id == EvidenceItem.document_id)
    live_where = (EvidenceItem.tenant_id == tenant_id, EvidenceItem.deleted_at.is_(None), SourceDocument.deleted_at.is_(None))
    live = {n for (n,) in db.execute(select(EvidenceItem.display_no).join(SourceDocument, live_join).where(*live_where))}
    cited = {n for c in claims for n in c.cited_ids} | {n for d in drafts for n in cite.cited_ids(d.text)}
    got = list(db.execute(select(EvidenceItem, SourceDocument.filename, SourceDocument.page_mode).join(SourceDocument, live_join)
                          .where(*live_where, EvidenceItem.display_no.in_(cited & live)))) if cited & live else []
    ev = {e.display_no: (e, name) for e, name, _ in got}
    modes = {e.display_no: mode for e, _, mode in got}
    live -= (cited & live) - set(ev)  # one snapshot: a passage deleted between the two reads counts as not live (gate refuses, 409)
    atts = effective_attestations(db, tenant_id, pack_id, reqs, drafts, claims)
    return Rows(pack, tenant.name if tenant else "", reqs, drafts, claims, so, signer, live, ev, modes, atts)


def effective_attestations(db: Session, tenant_id, pack_id, reqs: list[Requirement], drafts: list[Draft], claims: list[Claim]) -> list[tuple[ClaimAttestation, str | None]]:
    """Non-voided attestations that still apply (fail closed): the claim row exists with the same span and is `unsupported`,
    its draft is the latest of a requirement that is currently `confirmed` and a `question` (the set the gate and the export body
    use, so the header cannot count or quote an answer that is not in the file), and the draft's stored hash equals the hash attested and the text's real hash.
    Anything else is ignored here, so the gate never sees it. Empty when ATTESTATION_ENABLED is off."""
    if not gate.ATTESTATION_ENABLED:
        return []
    rows = list(db.scalars(select(ClaimAttestation).where(ClaimAttestation.tenant_id == tenant_id, ClaimAttestation.pack_id == pack_id,
                                                          ClaimAttestation.voided_at.is_(None)).order_by(ClaimAttestation.created_at)))
    if not rows:
        return []
    live_reqs = {r.id for r in reqs if r.status == "confirmed" and r.kind == "question"}
    latest_by_req: dict[uuid.UUID, Draft] = {}
    for d in drafts:
        if d.requirement_id not in live_reqs:
            continue
        if d.requirement_id not in latest_by_req or d.version > latest_by_req[d.requirement_id].version:
            latest_by_req[d.requirement_id] = d
    latest = {d.id: d for d in latest_by_req.values()}
    by_claim = {c.id: c for c in claims}
    emails = {uid: e for uid, e in db.execute(select(User.id, User.email).where(
        User.tenant_id == tenant_id, User.id.in_({a.signer_user_id for a in rows if a.signer_user_id})))}
    out = []
    seen: set[uuid.UUID] = set()
    for a in rows:
        d, c = latest.get(a.draft_id), by_claim.get(a.claim_id)
        if d is None or c is None or c.draft_id != d.id or c.verdict != "unsupported" or c.span != a.claim_span:
            continue
        if a.text_sha256 != d.text_sha256 or d.text_sha256 != gate.sha(d.text) or a.claim_id in seen:
            continue
        seen.add(a.claim_id)
        out.append((a, emails.get(a.signer_user_id)))
    return out


def gate_inputs(rows: Rows):
    reqs = [gate.GateReq(str(r.id), r.kind, r.status, r.word_limit, r.ref, r.seq, r.text) for r in rows.requirements]
    drafts = [gate.GateDraft(str(d.id), str(d.requirement_id), d.version, d.text, d.text_sha256, d.check_sha256) for d in rows.drafts]
    att = {a.claim_id: a for a, _ in rows.attestations}
    claims = [gate.GateClaim(str(c.draft_id), c.verdict, tuple(c.cited_ids), c.decided_by, c.id in att, str(c.id),
                             str(att[c.id].id) if c.id in att else "") for c in rows.claims]
    so = gate.GateSignoff(rows.signoff.statement_version, rows.signoff.drafts_digest) if rows.signoff else None
    return gate.GatePack(rows.pack.status), reqs, drafts, claims, so, set(rows.live)


def _fix_zip(data: bytes) -> bytes:
    """python-docx stamps zip entries with the clock; rewrite them with a fixed time so the same rows give the same bytes."""
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            zi = zipfile.ZipInfo(info.filename, date_time=(2000, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = info.external_attr
            zout.writestr(zi, zin.read(info.filename))
    return out.getvalue()


def _question_label(r) -> str:
    """How a question is named in the document: its ref, then the text (the body heading's wording for a ref-less question)."""
    return clean((f"{r.ref}  {r.text}" if r.ref else r.text)[:300])


def _disclosure(doc, rows: Rows) -> None:
    """Every sentence a named signer attested as true without evidence, with who and the source they gave (ADR 0002)."""
    doc.add_heading("Disclosure: sentences signed as true without evidence", 1)
    doc.add_paragraph("The sentences below are not supported by the evidence in this file. The named account signed each one as true "
                      "and gave the source shown.")
    req_of = {d.id: next((r for r in rows.requirements if r.id == d.requirement_id), None) for d in rows.drafts}
    seq = {r.id: r.seq for r in rows.requirements}
    table = doc.add_table(rows=1, cols=4)
    table.style = "Table Grid"
    for cell, h in zip(table.rows[0].cells, ["Question", "Sentence", "Signed as true by", "Source given"]):
        cell.text = h
    ordered = sorted(rows.attestations, key=lambda x: (seq.get(req_of[x[0].draft_id].id, 0) if req_of.get(x[0].draft_id) else 0, x[0].created_at))
    for a, email in ordered:
        r = req_of.get(a.draft_id)
        cells = table.add_row().cells
        cells[0].text = _question_label(r) if r else ""
        cells[1].text = clean(a.claim_span.strip())
        cells[2].text = clean(email or "an account since removed")
        cells[3].text = clean(a.note)


def render(rows: Rows) -> bytes:
    so = rows.signoff
    assert so is not None
    doc = Document()
    cp = doc.core_properties
    cp.author = cp.last_modified_by = "Tender drafting assistant"
    cp.title = clean(rows.pack.title)
    cp.created = cp.modified = _FIXED
    cp.revision = 1
    sec = doc.sections[0]
    sec.header.paragraphs[0].text = clean(
        f"Draft prepared with AI assistance; reviewed by {so.reviewer_name} (signed off in-app by "
        f"{('the account ' + rows.signer_email) if rows.signer_email else 'an account since removed'}) on {so.signed_at:%d %B %Y}")
    # T-312/T-313b: the header (repeated on every page) keeps one summary line per signer; the sentences and the source notes
    # are in the disclosure section of the body, so ten long notes cannot fill each page's header.
    by_signer: dict[str, list[ClaimAttestation]] = {}
    for a, email in rows.attestations:
        by_signer.setdefault(email or "", []).append(a)
    for email, items in sorted(by_signer.items()):
        who = email or "an account since removed"
        sec.header.add_paragraph(clean(f"Signed as true without evidence by {who}: {len(items)} sentence(s), listed in the disclosure section"))
    sec.footer.paragraphs[0].text = clean(gate.STATEMENT_TEXT)
    if rows.pack.is_sample:  # T-468 F-1: the recorded sample pack is fictional and was not written by live AI; say so in the file
        sec.header.add_paragraph("SAMPLE DATA: fictional firm and recorded offline drafts")
    doc.add_heading(clean(rows.pack.title), 0)
    if rows.pack.is_sample:
        doc.add_paragraph("SAMPLE DATA: this pack uses a fictional firm and drafts recorded offline with a scripted stand-in, "
                          "not live AI. Do not submit it.").runs[0].bold = True
    meta = [clean(rows.tenant_name)]
    if rows.pack.buyer:
        meta.append(f"Buyer: {clean(rows.pack.buyer)}")
    doc.add_paragraph(" | ".join(meta))
    doc.add_paragraph("Remove the [E-n] markers and any gap markers before submission.").runs[0].italic = True

    latest = gate.latest_drafts(gate.GateDraft(str(d.id), str(d.requirement_id), d.version, d.text, d.text_sha256, d.check_sha256)
                                for d in rows.drafts)
    for r in sorted((r for r in rows.requirements if r.status == "confirmed" and r.kind == "question"), key=lambda r: r.seq):
        d = latest[str(r.id)]
        doc.add_heading(_question_label(r), 1)
        words = gate.count_words(d.text)
        doc.add_paragraph(f"Word limit: {r.word_limit}; words: {words}" if r.word_limit else f"Words: {words}").runs[0].font.size = Pt(9)
        for para in clean(d.text).split("\n"):
            if para.strip():
                doc.add_paragraph(para)
    if rows.attestations:
        _disclosure(doc, rows)
    doc.add_heading("Appendix: claims and their sources", 1)
    by_draft: dict[str, list[Claim]] = {}
    for c in rows.claims:
        by_draft.setdefault(str(c.draft_id), []).append(c)
    table = doc.add_table(rows=1, cols=5)
    table.style = "Table Grid"
    for cell, h in zip(table.rows[0].cells, ["Claim", "Evidence", "Document", "Page or section", "Supporting quote"]):
        cell.text = h
    for r in sorted((r for r in rows.requirements if r.status == "confirmed" and r.kind == "question"), key=lambda r: r.seq):
        d = latest[str(r.id)]
        for c in sorted(by_draft.get(d.id, []), key=lambda c: c.seq):
            ids = sorted(set(c.cited_ids))
            items = []
            for n in ids:
                # the gate has already refused any cited passage that is not live, so a miss here is a bug, not data
                items.append((n, *rows.evidence[n]))
            cells = table.add_row().cells
            cells[0].text = clean(f"{r.ref + ': ' if r.ref else ''}{c.span}")
            cells[1].text = ", ".join(f"[E-{n}]" for n in ids) or "no citation"
            cells[2].text = clean("; ".join(name for _, _, name in items))
            cells[3].text = "; ".join(location_label(rows.page_modes.get(n), i.page_from, i.page_to) for n, i, _ in items)
            cells[4].text = clean(c.evidence_quote or "")
    buf = io.BytesIO()
    doc.save(buf)
    return _fix_zip(buf.getvalue())


def build(db: Session, tenant_id, pack_id) -> tuple[bytes, Rows]:
    """Load once, gate, render from the same objects. Raises ExportRefused with the gate's reasons."""
    rows = load_rows(db, tenant_id, pack_id)
    allowed, reasons = gate.export_allowed(*gate_inputs(rows), gate.STATEMENT_VERSION)
    if rows.pack.status not in ("signed", "exported"):
        reasons = [*reasons, f"not_signed: the pack is '{rows.pack.status}', not signed off"]
    if reasons or not allowed or rows.signoff is None:
        raise ExportRefused(reasons or ["no_signoff: the pack has not been signed off"])
    data = render(rows)
    return data, rows


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
