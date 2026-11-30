"""T-249 bug hunt: each test documents a real bug found on main and is xfail(strict=True) so it stays out of the red.
When a bug is fixed its test XPASSes, strict mode fails the suite, and the fix removes the marker (that is the regression test).
No model calls: ScriptedFakeAI only."""
import pytest

from . import tender_files as tf
from .test_tender_draft import client, confirmed_pack, db, run, latest  # noqa: F401
from .test_tender_ingest import make_pack, tender_url, up


@pytest.mark.xfail(strict=True, reason="BH-1: /api/evidence/passages ids above int32 reach Postgres and give a 500")
@pytest.mark.parametrize("ids", ["99999999999", "2147483648", "1,9" + "9" * 30])
def test_bh1_passages_ids_overflow_is_not_a_500(client, ids):
    r = client.get("/api/evidence/passages", params={"ids": ids})
    assert r.status_code in (200, 422), r.text


@pytest.mark.xfail(strict=True, reason="BH-2: /api/evidence/search with a NUL character gives a 500")
def test_bh2_search_with_nul_is_not_a_500(client):
    r = client.get("/api/evidence/search", params={"q": "cleaning \x00 policy"})
    assert r.status_code in (200, 422), r.text


@pytest.mark.xfail(strict=True, reason="BH-3: saving an answer with a citation like [E-2147483648] gives a 500 (cited/outside ids are int32 arrays)")
@pytest.mark.parametrize("n", ["2147483648", "99999999999999999999"])
def test_bh3_edit_draft_with_huge_citation_number(client, app, n):
    pid, rid = confirmed_pack(client, app)
    r = client.put(f"/api/requirements/{rid}/draft", json={"text": f"We hold ISO 9001 [E-{n}]."})
    assert r.status_code == 201, r.text
    assert latest(client, rid)["draft"]["flags"] == ["citation_outside_set"]


@pytest.mark.xfail(strict=True, reason="BH-4: extraction stores question text over 4000 chars that PATCH then refuses to save unchanged")
def test_bh4_extracted_long_question_can_be_saved_back(client, app):
    pid = make_pack(client)
    q = "1. " + "Describe your cleaning quality system. " * 130 + "(maximum 100 words)"
    assert up(client, tender_url(pid), tf.docx_bytes([(q, None)]), "t.docx").status_code == 201
    client.post(f"/api/packs/{pid}/extract")
    run(app)
    r = client.get(f"/api/packs/{pid}/requirements").json()["requirements"][0]
    assert len(r["text"]) > 4000
    assert client.patch(f"/api/requirements/{r['id']}", json={"text": r["text"]}).status_code == 200
