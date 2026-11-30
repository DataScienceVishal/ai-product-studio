"""T-249 bug hunt: each test documents a real bug found on main (fixed in T-256; these are the regression tests).
No model calls: ScriptedFakeAI only."""
import pytest

from . import tender_files as tf
from .test_tender_draft import client, confirmed_pack, db, run, latest  # noqa: F401
from .test_tender_ingest import make_pack, tender_url, up


@pytest.mark.parametrize("ids", ["99999999999", "2147483648", "1,9" + "9" * 30])
def test_bh1_passages_ids_overflow_is_not_a_500(client, ids):
    r = client.get("/api/evidence/passages", params={"ids": ids})
    assert r.status_code in (200, 422), r.text


def test_bh2_search_with_nul_is_not_a_500(client):
    r = client.get("/api/evidence/search", params={"q": "cleaning \x00 policy"})
    assert r.status_code in (200, 422), r.text


@pytest.mark.parametrize("n", ["2147483648", "99999999999999999999"])
def test_bh3_edit_draft_with_huge_citation_number(client, app, n):
    pid, rid = confirmed_pack(client, app)
    r = client.put(f"/api/requirements/{rid}/draft", json={"text": f"We hold ISO 9001 [E-{n}]."})
    assert r.status_code == 201, r.text
    assert latest(client, rid)["draft"]["flags"] == ["citation_outside_set"]


def test_bh4_extracted_long_question_can_be_saved_back(client, app):
    pid = make_pack(client)
    q = "1. " + "Describe your cleaning quality system. " * 130 + "(maximum 100 words)"
    assert up(client, tender_url(pid), tf.docx_bytes([(q, None)]), "t.docx").status_code == 201
    client.post(f"/api/packs/{pid}/extract")
    run(app)
    r = client.get(f"/api/packs/{pid}/requirements").json()["requirements"][0]
    assert len(r["text"]) == 4000
    assert client.patch(f"/api/requirements/{r['id']}", json={"text": r["text"]}).status_code == 200


def test_bh1_passages_zero_and_negative_ignored(client):
    for ids in ("0", "-5", "0,2147483647"):
        r = client.get("/api/evidence/passages", params={"ids": ids})
        assert r.status_code == 200 and r.json() == {"passages": []}, r.text


def test_bh4_extracted_text_is_capped_at_the_patch_limit(client, app):
    pid = make_pack(client)
    q = "1. " + "Describe your cleaning quality system. " * 130 + "(maximum 100 words)"
    assert up(client, tender_url(pid), tf.docx_bytes([(q, None)]), "t.docx").status_code == 201
    client.post(f"/api/packs/{pid}/extract")
    run(app)
    r = client.get(f"/api/packs/{pid}/requirements").json()["requirements"][0]
    assert len(r["text"]) == 4000


# T-253 L1: the citation parser bounds ids at int32
def test_l1_cite_bounds():
    from app.tender import cite
    assert cite.cited_ids("a [E-2147483647] b [E-2147483648] c [E-1, 99999999999999999999]") == [2147483647, 1]
    assert cite.has_unusable_ids("x [E-2147483648].") and cite.has_unusable_ids("x [E-1, 99999999999999999999999].")
    assert not cite.has_unusable_ids("x [E-2147483647].")
    assert cite.mentioned_ids("[E-99999999999999999999] [E-5]") == {10**12, 10**12 - 1, 5}  # kept: the gate must block it


def test_l1_max_id_citation_is_saved(client, app):
    pid, rid = confirmed_pack(client, app)
    r = client.put(f"/api/requirements/{rid}/draft", json={"text": "We hold ISO 9001 [E-2147483647]."})
    assert r.status_code == 201, r.text
    d = latest(client, rid)["draft"]
    assert d["outside_ids"] == [2147483647] and d["flags"] == ["citation_outside_set"]


def test_l1_oversize_citation_blocks_signoff_and_export(client, app):
    """T-256 C1: a pack whose opinion sentence cites [E-2147483648] must not be signed off or exported (fail closed)."""
    from .test_tender_claimcheck import Judge, check_now, honest, pack_status
    from .test_tender_draft import draft_now
    from .test_tender_review import SIGN
    pid, rid = confirmed_pack(client, app)
    draft_now(client, app, pid)
    text = latest(client, rid)["draft"]["text"] + " Our staff are friendly [E-2147483648]."
    assert client.put(f"/api/requirements/{rid}/draft", json={"text": text}).status_code == 201
    check_now(client, app, pid, Judge(lambda d, p: [c for c in honest(d, p) if "friendly" not in c["span"]]))
    assert any(x.startswith("evidence_removed") for x in client.get(f"/api/packs/{pid}/export-check").json()["reasons"])
    assert pack_status(client, pid) != "ready"
    assert client.post(f"/api/packs/{pid}/signoff", json=SIGN).status_code == 409
    assert client.get(f"/api/packs/{pid}/export").status_code == 409


def test_l1_worker_draft_with_oversize_citation_is_flagged(client, app):
    from .test_tender_draft import Tweak, draft_now
    pid, rid = confirmed_pack(client, app)
    draft_now(client, app, pid, Tweak(lambda data, user: {**data, "answer": data["answer"] + " Our staff are friendly [E-2147483648]."}))
    d = latest(client, rid)["draft"]
    assert "citation_outside_set" in d["flags"] and 2147483648 not in d["cited_ids"] + d["outside_ids"]
