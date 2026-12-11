"""One-off recorder for app/tender/sample/recorded_s04.json (T-381). Not collected by pytest by default; run:
RECORD_SAMPLE=1 pytest tests/record_sample_run.py. It drives the real pipeline on the fictional S04 pack and the 32
fictional evidence files with the OFFLINE scripted model (no network, no spend) and writes what the app stored."""
import io
import json
import os
from datetime import timedelta
from pathlib import Path

import pytest
from sqlalchemy import select

from app.tender import runner
from app.tender.scripted_ai import ScriptedFakeAI
from app.tender_models import Claim, Draft, EvidenceItem, Requirement

from .conftest import sign_up, verify_email
from .test_tender_ingest import make_pack, tender_url, up

def _items():
    """The S04 checklist, read by hand from the pack's question table (the offline scripted extractor is too crude to
    show). Page numbers are filled in by the recorder from the parsed pages."""
    q = lambda ref, text, wl, marks: dict(ref=ref, kind="question", text=text, word_limit=wl, page_limit=None, marks=None,
                                          weight_pct=marks, pass_fail=None, deadline=None)
    Q = [q("4.1", "Describe how you will clean the three halls, including between-hire changeovers, kitchens and the nursery areas at Hollin Green.", None, 10),
         q("4.2(a)", "Describe how you will clean and maintain the four public toilets, including the weekly deep clean and dealing with vandalism and misuse.", None, 5),
         q("4.2(b)", "Describe your 4-hour emergency response arrangements, including out-of-hours and weekend arrangements.", None, 5),
         q("4.3", "Explain who will do the work, how they will be supervised, and what you will do if someone is ill or on holiday.", None, 8),
         q("4.4(a)", "Describe how you will start the contract on 1 April 2028 and manage the possible TUPE transfer of two staff.", 400, 3),
         q("4.4(b)", "Describe the training and induction your staff will receive before they begin work.", 400, 3),
         q("4.5", "Describe how you will manage health and safety and chemicals (COSHH), including working alone and keeping nursery children safe.", 300, 8),
         q("4.6", "Describe how you will check the quality of your work, and how the Parish Clerk and hall hirers can raise issues and be sure they will be dealt with.", 400, 8),
         q("4.8", "Social value: how will your business benefit the Pellwick area through this contract (for example local recruitment, buying locally, supporting community groups, reducing environmental impact)? Please give specific commitments.", 400, 10)]
    M = [dict(ref="4.7", kind="mandatory", text="Will you pay all staff at least the National Living Wage and give every staff member a written statement of terms before they start?",
              word_limit=None, page_limit=None, marks=None, weight_pct=None, pass_fail=True, deadline=None),
         dict(ref="3.1", kind="mandatory", text="Public liability insurance of at least \u00a35 million", word_limit=None, page_limit=None, marks=None,
              weight_pct=None, pass_fail=True, deadline=None),
         dict(ref="3.4", kind="mandatory", text="Annual turnover of at least \u00a3100,000", word_limit=None, page_limit=None, marks=None,
              weight_pct=None, pass_fail=True, deadline=None)]
    return Q + M


class Extractor(ScriptedFakeAI):
    """Scripted model whose extract answer is the hand-read checklist; draft and claim check stay the offline heuristics."""
    def __init__(self, pages):
        super().__init__()
        self.pages = pages

    def complete(self, system, user, max_output_tokens=1200, *, json_schema=None, effort=None):
        if (json_schema or {}).get("title") != "ExtractOutput":
            return super().complete(system, user, max_output_tokens, json_schema=json_schema, effort=effort)
        items = []
        for it in _items():
            quote = it["text"][:70]
            page = next((n for n, t in self.pages if " ".join(quote.split()) in " ".join(t.split())), 1)
            items.append(it | {"source_page": page, "source_quote": quote})
        from app.ai import AIResult
        return AIResult(json.dumps({"items": items}), 100, 100, "fake")


# Scripted drafts for these came out as raw evidence text (T-381 review): leave them undrafted in the sample.
NOT_DRAFTED = {"4.4(b)", "4.5", "4.6", "4.8"}
MODEL_LABEL = "scripted-demo (offline, not a live AI run)"
SAMPLE = Path(__file__).resolve().parents[1] / "app" / "tender" / "sample"


@pytest.mark.skipif(not os.environ.get("RECORD_SAMPLE"), reason="one-off recorder")
def test_record(new_client, outbox, app):
    c = new_client()
    sign_up(c)
    verify_email(c, outbox)
    pid = make_pack(c, "S04 Cleaning of halls and toilets")
    r = up(c, tender_url(pid), (SAMPLE / "S04-cleaning-halls-and-toilets.docx").read_bytes(), "S04-cleaning-halls-and-toilets.docx")
    assert r.status_code == 201, r.text
    for f in sorted((SAMPLE / "evidence").glob("*.md")):
        r = up(c, "/api/evidence/documents", f.read_bytes(), f.name, category="policy")
        assert r.status_code == 201, (f.name, r.text)
    from app.tender_models import DocumentPage
    with app.state.db.sessions() as db:
        pages = [(p.page_no, p.text) for p in db.scalars(select(DocumentPage).where(DocumentPage.tenant_id.is_not(None)).order_by(DocumentPage.page_no)) if True]
    provider = Extractor(pages)
    run = lambda: runner.run_one(app.state.db.sessions, timedelta(minutes=10), provider=provider)
    assert c.post(f"/api/packs/{pid}/extract").status_code == 202
    while run():
        pass
    assert c.post(f"/api/packs/{pid}/confirm").status_code == 200
    assert c.post(f"/api/packs/{pid}/draft").status_code == 202
    while run():
        pass
    assert c.post(f"/api/packs/{pid}/check").status_code == 202
    while run():
        pass
    with app.state.db.sessions() as db:
        reqs = db.scalars(select(Requirement).where(Requirement.pack_id == pid).order_by(Requirement.seq)).all()
        out = {"note": "Recorded offline from the scripted model on the fictional S04 pack and 32 fictional evidence files; "
                       "no live model call. E-numbers assume a tenant with an empty evidence library (1..N in file order).",
               "pack": {"title": "S04 Cleaning of halls and toilets (sample)", "buyer": "Fictional council (sample data)"},
               "pack_status": c.get(f"/api/packs/{pid}").json()["status"], "requirements": []}
        for q in reqs:
            item = {k: getattr(q, k) for k in ("seq", "ref", "kind", "text", "word_limit", "page_limit", "marks", "weight_pct",
                                                "pass_fail", "source_page", "source_quote", "quote_verified", "origin", "flags")}
            item["flags"] = list(item["flags"] or [])
            item["origin"] = "sample"  # checklist read by hand, not extracted by a model
            item["status"] = q.status
            item["model_json"] = q.model_json
            ds = [] if q.ref in NOT_DRAFTED else db.scalars(select(Draft).where(Draft.requirement_id == q.id).order_by(Draft.version)).all()
            item["drafts"] = []
            for d in ds:
                cl = db.scalars(select(Claim).where(Claim.draft_id == d.id).order_by(Claim.seq)).all()
                item["drafts"].append({
                    **{k: getattr(d, k) for k in ("version", "text", "word_limit_snapshot", "gap_count", "author", "prompt_version", "status")}, "model": MODEL_LABEL,
                    "retrieved_ids": list(d.retrieved_ids), "cited_ids": list(d.cited_ids), "outside_ids": list(d.outside_ids),
                    "flags": list(d.flags), "checked": d.check_sha256 is not None,
                    "claims": [{k: getattr(x, k) for k in ("seq", "span", "kind", "verdict", "evidence_quote", "reason", "decided_by")}
                               | {"cited_ids": list(x.cited_ids)} for x in cl]})
            out["requirements"].append(item)
    (SAMPLE / "recorded_s04.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
