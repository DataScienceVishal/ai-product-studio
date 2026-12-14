"""T-468 bug hunt on the code changed since T-384: sample pack, flag-first fixes, export gate, other tenants' ids.
Scripted AI only; no model is called."""
import re
import uuid

import pytest
from sqlalchemy import func, select

from app.tender_models import Claim, Draft, ExportRecord, Requirement, TenderPack

from .conftest import sign_up, verify_email
from .test_tender_demo_seed import owner_client  # noqa: F401  (fixture)


@pytest.fixture
def two(owner_client, new_client, outbox):  # noqa: F811
    pid = owner_client.post("/api/sample-data").json()["pack_id"]
    other = new_client()
    sign_up(other, email="other@rival.test", company="Rival Ltd")
    verify_email(other, outbox)
    return owner_client, other, pid


def _ids(c, pid, app):
    reqs = c.get(f"/api/packs/{pid}/requirements").json()["requirements"]
    q = next(r for r in reqs if r["ref"] == "4.2(a)")
    with app.state.db.sessions() as s:
        claim_id = str(s.scalar(select(Claim.id).limit(1)))
    doc = c.get("/api/evidence/documents").json()["documents"][0]
    return {"pack_id": pid, "req_id": q["id"], "claim_id": claim_id, "document_id": doc["id"],
            "attestation_id": str(uuid.uuid4())}


def test_every_id_route_refuses_another_tenants_ids(two, app):
    """Sweep every route with an id in its path: tenant B with tenant A's ids never gets a 2xx and never sees A's text."""
    a, b, pid = two
    ids = _ids(a, pid, app)
    seen = 0
    for path, ops in app.openapi()["paths"].items():
        names = re.findall(r"{(\w+)}", path)
        if not names or not all(n in ids for n in names):
            continue
        url = path.format(**ids)
        for method in sorted(m.upper() for m in ops if m in ("get", "post", "put", "patch", "delete")):
            body = {"json": {}} if method in ("POST", "PUT", "PATCH") else {}
            r = b.request(method, url, **body)
            assert r.status_code in (404, 405, 422), (method, url, r.status_code, r.text[:200])
            assert "Harrowmere" not in r.text, (method, url)
            seen += 1
    assert seen >= 25, seen
    # A's data is unchanged by all of that
    assert a.get(f"/api/packs/{pid}").status_code == 200
    assert len(a.get("/api/evidence/documents").json()["documents"]) == 32


def test_evidence_passages_endpoint_does_not_cross_tenants(two):
    a, b, pid = two
    assert a.get("/api/evidence/passages", params={"ids": "1,2,3"}).json()
    got = b.get("/api/evidence/passages", params={"ids": "1,2,3"})
    assert got.status_code == 200 and "Harrowmere" not in got.text and not got.json().get("passages")


def test_a_real_pack_next_to_the_sample_pack_stays_separate(owner_client):  # noqa: F811
    c = owner_client
    sample = c.post("/api/sample-data").json()["pack_id"]
    real = c.post("/api/packs", json={"title": "Real bid", "buyer": "Real council"}).json()
    assert real["sample"] is False
    assert c.get(f"/api/packs/{real['id']}/requirements").json()["requirements"] == []
    assert c.get(f"/api/packs/{real['id']}/coverage").status_code == 200
    chk = c.get(f"/api/packs/{real['id']}/export-check").json()
    assert chk["allowed"] is False
    # a real pack does not inherit the sample's recorded drafts, and extract needs its own tender document
    assert c.post(f"/api/packs/{real['id']}/extract").status_code == 409
    packs = {p["id"]: p for p in c.get("/api/packs").json()["packs"]}
    assert packs[sample]["sample"] is True and packs[real["id"]]["sample"] is False
    # deleting the real pack leaves the sample pack whole
    assert c.delete(f"/api/packs/{real['id']}").status_code == 204
    assert c.get(f"/api/packs/{sample}").json()["sample"] is True


def test_sample_pack_export_is_refused_and_leaves_no_record(owner_client, app):
    c = owner_client
    pid = c.post("/api/sample-data").json()["pack_id"]
    r = c.get(f"/api/packs/{pid}/export")
    assert r.status_code in (409, 422, 403), r.status_code
    with app.state.db.sessions() as s:
        assert s.scalar(select(func.count()).select_from(ExportRecord)) == 0
    r = c.post(f"/api/packs/{pid}/signoff", json={"statement": True, "reviewer_name": "A Person", "statement_version": 1})
    assert r.status_code in (409, 422), (r.status_code, r.text[:200])


def test_flag_fix_on_a_stale_or_missing_version_is_refused_cleanly(owner_client, app):
    c = owner_client
    pid = c.post("/api/sample-data").json()["pack_id"]
    reqs = c.get(f"/api/packs/{pid}/requirements").json()["requirements"]
    q = next(r for r in reqs if r["ref"] == "4.2(a)")
    d = c.get(f"/api/requirements/{q['id']}/draft").json()["draft"]
    # fix from a version that is no longer the latest
    ok = c.put(f"/api/requirements/{q['id']}/draft", json={"text": d["text"] + " Extra.", "base_version": d["version"]})
    assert ok.status_code == 201
    stale = c.put(f"/api/requirements/{q['id']}/draft", json={"text": "Another fix.", "base_version": d["version"]})
    assert stale.status_code == 409 and stale.json()["error"] == "stale_version"
    # a second click with the same stale base does not create a version
    assert len(c.get(f"/api/requirements/{q['id']}/draft").json()["versions"]) == 2
    # base_version for a question that never had a draft: only 0 is accepted
    undrafted = next(r for r in reqs if r["ref"] == "4.8")
    bad = c.put(f"/api/requirements/{undrafted['id']}/draft", json={"text": "Text.", "base_version": 3})
    assert bad.status_code == 409
    # empty and blank text
    assert c.put(f"/api/requirements/{q['id']}/draft", json={"text": ""}).status_code == 422
    blank = c.put(f"/api/requirements/{q['id']}/draft", json={"text": "   \n  "})
    assert blank.status_code in (422, 201)
    if blank.status_code == 201:  # a blank answer is saved as a draft: report as a finding
        pytest.fail("blank draft text was accepted and saved")
    # claims of the new version are empty until the next check
    assert c.get(f"/api/requirements/{q['id']}/claims").json()["claims"] == []


# ---- T-468 F-1: an exported sample pack must say it is sample data ----
from .test_tender_export import docx_text, signed_pack  # noqa: E402
from .test_tender_claimcheck import client, db  # noqa: E402,F401


def test_f1_export_of_a_sample_pack_says_it_is_fictional_sample_data(client, app, db):
    pid, _ = signed_pack(client, app)
    plain = docx_text(client.get(f"/api/packs/{pid}/export"))
    assert "sample" not in " ".join(plain).lower()  # a real pack carries no sample wording
    db.get(TenderPack, pid).is_sample = True
    db.commit()
    body, header, _footer = docx_text(client.get(f"/api/packs/{pid}/export"))
    assert "SAMPLE DATA" in body and "fictional" in body.lower() and "not live AI" in body
    import io
    from docx import Document
    heads = [p.text for p in Document(io.BytesIO(client.get(f"/api/packs/{pid}/export").content)).sections[0].header.paragraphs]
    assert any("SAMPLE DATA" in t for t in heads), heads
