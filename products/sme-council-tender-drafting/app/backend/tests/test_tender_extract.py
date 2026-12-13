"""S4: chunking, extraction on ScriptedFakeAI, amber quotes, limit cross-check, merge, checklist API, cost refusal."""
import dataclasses
import json
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.ai import AIResult
from app.models import AIUsage
from app.tender import extract as ex
from app.tender import runner
from app.tender.scripted_ai import ScriptedFakeAI
from app.tender_models import AITask, Requirement, TenderPack

from .conftest import sign_up, verify_email
from .tender_files import pdf
from .test_tender_ingest import make_pack, tender_url, up

LEASE = timedelta(minutes=10)
QUESTIONS = [["1. Describe your quality system (maximum 300 words)."], ["2. State your insurance cover."],
             ["3) Explain your mobilisation plan (maximum 500 words)."]]


@pytest.fixture
def client(new_client, outbox):
    c = new_client()
    sign_up(c)
    verify_email(c, outbox)
    return c


@pytest.fixture
def db(app):
    s = app.state.db.sessions()
    yield s
    s.close()


def setup_pack(client, pages=QUESTIONS):
    pid = make_pack(client)
    r = up(client, tender_url(pid), pdf(pages))
    assert r.status_code == 201, r.text
    return pid


def run(app, provider=None):
    return runner.run_one(app.state.db.sessions, LEASE, provider=provider or ScriptedFakeAI())


def test_chunks_overlap_by_one_page():
    pages = [(n, f"t{n}") for n in range(1, 8)]
    chunks = ex.make_chunks(pages, size=3, overlap=1)
    assert [[n for n, _ in c] for c in chunks] == [[1, 2, 3], [3, 4, 5], [5, 6, 7]]
    assert ex.make_chunks(pages[:2], size=3, overlap=1) == [pages[:2]]
    assert ex.make_chunks([]) == []


def test_extract_on_the_scripted_fake_builds_the_checklist(client, app):
    pid = setup_pack(client)
    r = client.post(f"/api/packs/{pid}/extract")
    assert r.status_code == 202
    assert client.post(f"/api/packs/{pid}/extract").json()["id"] == r.json()["id"]  # idempotent
    assert run(app)
    status = client.get(f"/api/packs/{pid}/status").json()
    assert status["pack"]["status"] == "review" and status["tasks"][0]["status"] == "done"
    reqs = client.get(f"/api/packs/{pid}/requirements").json()["requirements"]
    assert [(q["ref"], q["word_limit"], q["source_page"], q["quote_verified"], q["flags"]) for q in reqs] == [
        ("1", 300, 1, True, []), ("2", None, 2, True, []), ("3", 500, 3, True, [])]


class Tweak(ScriptedFakeAI):
    """The heuristic answer, then changed by a function: stands in for a model that gets things wrong."""
    def __init__(self, fn):
        super().__init__()
        self.fn = fn

    def complete(self, system, user, max_output_tokens=1200, *, json_schema=None, effort=None):
        res = super().complete(system, user, max_output_tokens, json_schema=json_schema, effort=effort)
        data = self.fn(json.loads(res.text))
        return AIResult(json.dumps(data), res.input_tokens, res.output_tokens, res.model)


def reqs_after(client, app, provider):
    pid = setup_pack(client)
    client.post(f"/api/packs/{pid}/extract")
    run(app, provider)
    return pid, client.get(f"/api/packs/{pid}/requirements").json()["requirements"]


def test_a_quote_not_on_the_page_is_amber_but_kept(client, app):
    def bad(d):
        d["items"][0]["source_quote"] = "A sentence the buyer never wrote"
        return d
    _, reqs = reqs_after(client, app, Tweak(bad))
    assert [q["quote_verified"] for q in reqs] == [False, True, True] and len(reqs) == 3


def test_a_limit_that_disagrees_with_the_page_is_flagged(client, app):
    def bad(d):
        d["items"][0]["word_limit"] = 250  # the page says 300
        d["items"][1]["word_limit"] = 100  # the page states none: no flag
        return d
    _, reqs = reqs_after(client, app, Tweak(bad))
    assert [q["flags"] for q in reqs] == [["limit_mismatch"], [], []]


def test_a_duplicate_across_the_overlap_is_merged(client, app, monkeypatch):
    orig = ex.make_chunks
    monkeypatch.setattr(ex, "make_chunks", lambda pages, size=2, overlap=1: orig(pages, 2, 1))
    provider = ScriptedFakeAI()
    _, reqs = reqs_after(client, app, provider)
    assert len(provider.calls) == 2 and [q["ref"] for q in reqs] == ["1", "2", "3"]


def test_merge_by_similarity_when_refs_differ():
    a = {"ref": "", "text": "Describe how you will manage subcontractors.", "source_page": 2}
    b = {"ref": "Q9", "text": "Describe how you will manage subcontractors", "source_page": 3}
    c = {"ref": "", "text": "Provide three references.", "source_page": 3}
    assert ex.merge_items([a, b, c]) == [{**a, "ref": "Q9"}, c]  # contained: the clean ref of the shorter is kept


def test_model_json_is_kept_and_user_edits_do_not_change_it(client, app, db):
    pid, reqs = reqs_after(client, app, None)
    rid = reqs[0]["id"]
    r = client.patch(f"/api/requirements/{rid}", json={"text": "Edited text", "word_limit": 350})
    assert r.status_code == 200 and r.json()["edited"] and r.json()["origin"] == "model"
    row = db.scalar(select(Requirement).where(Requirement.id == rid))
    assert row.model_json["word_limit"] == 300 and row.model_json["text"].startswith("Describe")
    assert client.patch(f"/api/requirements/{rid}", json={"text": None}).status_code == 422


def test_add_confirm_and_cross_tenant_404(client, app, new_client, outbox):
    pid, reqs = reqs_after(client, app, None)
    added = client.post(f"/api/packs/{pid}/requirements", json={"text": "Provide a business continuity plan", "kind": "mandatory"})
    assert added.status_code == 201 and added.json()["origin"] == "user"
    client.patch(f"/api/requirements/{reqs[1]['id']}", json={"status": "removed"})
    done = client.post(f"/api/packs/{pid}/confirm").json()
    assert done["confirmed"] == 3 and done["pack"]["status"] == "drafting"
    listed = client.get(f"/api/packs/{pid}/requirements").json()["requirements"]
    assert len(listed) == 3 and {q["status"] for q in listed} == {"confirmed"}
    other = new_client()
    sign_up(other, email="b@b.test", company="B Ltd")
    verify_email(other, outbox)
    assert other.get(f"/api/packs/{pid}/requirements").status_code == 404
    assert other.patch(f"/api/requirements/{reqs[0]['id']}", json={"text": "x"}).status_code == 404
    assert other.post(f"/api/packs/{pid}/extract").status_code == 404
    assert other.post(f"/api/packs/{pid}/confirm").status_code == 404


def test_extract_needs_a_document_and_confirm_needs_a_list(client):
    pid = make_pack(client)
    assert client.post(f"/api/packs/{pid}/extract").status_code == 409
    assert client.post(f"/api/packs/{pid}/confirm").status_code == 409


def test_with_azure_settings_the_reservation_is_refused_not_sent(client, app, db):
    """R3: a real chunk reserves more than the 30k trial daily cap, so the call is refused before it is sent."""
    pages = [[f"{i}. Question number {i} " + "word " * 40] for i in range(1, 4)]
    pid = setup_pack(client, pages)
    client.post(f"/api/packs/{pid}/extract")
    sent = []

    class AzureLike(ScriptedFakeAI):
        name = "azure"
        output_headroom = 1500

        def complete(self, *a, **k):
            sent.append(1)
            return super().complete(*a, **k)
    # a big page makes the reservation exceed the trial daily cap
    from app.tender_models import DocumentPage
    for p in db.scalars(select(DocumentPage)):
        p.text = p.text + " filler" * 6000
    db.commit()
    run(app, AzureLike())
    t = db.scalar(select(AITask))
    db.refresh(t)
    assert t.status == "failed" and t.error_code in ("ai_daily_cap_reached", "ai_cap_reached")
    # the pack is not stuck in "extracting": the user can add items by hand and confirm
    assert client.get(f"/api/packs/{pid}/status").json()["pack"]["status"] == "uploaded"
    assert client.post(f"/api/packs/{pid}/requirements", json={"text": "Hand-added question"}).status_code == 201
    assert client.post(f"/api/packs/{pid}/confirm").status_code == 200
    assert sent == [] and not list(db.scalars(select(AIUsage).where(AIUsage.feature.like("extract%"))))


def test_a_failed_run_on_a_pack_with_items_goes_back_to_review(client, app, db):
    pid, _ = reqs_after(client, app, None)
    assert client.post(f"/api/packs/{pid}/extract").status_code == 202

    class Boom(ScriptedFakeAI):
        def complete(self, *a, **k):
            raise RuntimeError("down")
    run(app, Boom())
    assert client.get(f"/api/packs/{pid}/status").json()["pack"]["status"] == "review"


@pytest.mark.parametrize("status", ["drafting", "checking", "ready", "signed", "exported"])
def test_extract_is_409_once_the_checklist_is_confirmed_or_later(client, db, status):
    from app.tender_models import TenderPack
    pid = setup_pack(client)
    db.query(TenderPack).update({"status": status})
    db.commit()
    assert client.post(f"/api/packs/{pid}/extract").status_code == 409


def test_a_rerun_replaces_only_unedited_proposed_model_rows(client, app, db):
    pid, reqs = reqs_after(client, app, None)
    edited, removed, confirmed_like = reqs[0]["id"], reqs[1]["id"], reqs[2]["id"]
    client.patch(f"/api/requirements/{edited}", json={"text": "Describe your quality system (maximum 300 words). Edited"})
    client.patch(f"/api/requirements/{removed}", json={"status": "removed"})
    client.patch(f"/api/requirements/{confirmed_like}", json={"status": "confirmed"})
    mine = client.post(f"/api/packs/{pid}/requirements", json={"text": "My own item"}).json()["id"]
    assert client.post(f"/api/packs/{pid}/extract").status_code == 202
    run(app)
    rows = {r.id: r for r in db.scalars(select(Requirement).where(Requirement.pack_id == pid))}
    ids = {str(i) for i in rows}
    assert {edited, removed, confirmed_like, mine} <= ids  # nothing the user touched was deleted
    assert len(rows) == 4  # and the model's items were not added a second time
    assert [r.text for r in rows.values() if str(r.id) == edited][0].endswith("Edited")


def test_a_blank_ref_or_a_far_page_does_not_merge():
    a = {"ref": "", "text": "First thing to do here", "source_page": 1}
    b = {"ref": "", "text": "Second quite different matter", "source_page": 1}
    c = {"ref": "1", "text": "Same ref far away on another page entirely", "source_page": 9}
    d = {"ref": "1", "text": "A different question about pricing", "source_page": 1}
    assert ex.merge_items([a, b, c, d]) == [a, b, c, d]  # blank refs never match; ref 1 on page 9 is not ref 1 on page 1


# ---------- T-198: review leftovers ----------

def _exhaust(app, db, pid, kind):
    """Queue a task that has already used its attempts and let the runner find it."""
    from datetime import datetime, timezone
    t = db.scalar(select(AITask).where(AITask.kind == kind)) if kind == "extract" else None
    if t is None:
        pack = db.scalar(select(TenderPack).where(TenderPack.id == pid))
        t = AITask(tenant_id=pack.tenant_id, pack_id=pack.id, kind=kind, status="queued", attempts=runner.MAX_ATTEMPTS)
        db.add(t)
    t.status, t.attempts = "queued", runner.MAX_ATTEMPTS
    db.commit()
    runner.run_one(app.state.db.sessions, LEASE, provider=ScriptedFakeAI())  # False: the exhausted task is failed in claim
    db.refresh(t)
    assert t.status == "failed" and t.error_code == "attempts_exhausted"


def test_attempts_exhausted_extract_resets_the_pack(client, app, db):
    pid = setup_pack(client)
    assert client.post(f"/api/packs/{pid}/extract").status_code == 202
    assert client.get(f"/api/packs/{pid}/status").json()["pack"]["status"] == "extracting"
    _exhaust(app, db, pid, "extract")
    assert client.get(f"/api/packs/{pid}/status").json()["pack"]["status"] == "uploaded"
    assert client.post(f"/api/packs/{pid}/requirements", json={"text": "By hand"}).status_code == 201
    assert client.post(f"/api/packs/{pid}/confirm").status_code == 200


def test_attempts_exhausted_draft_resets_a_stuck_checking_pack(client, app, db):
    pid = setup_pack(client)
    client.post(f"/api/packs/{pid}/requirements", json={"text": "Q one", "kind": "question"})
    assert client.post(f"/api/packs/{pid}/confirm").status_code == 200
    pack = db.scalar(select(TenderPack).where(TenderPack.id == pid))
    pack.status = "checking"
    db.commit()
    _exhaust(app, db, pid, "draft")
    db.refresh(pack)
    assert pack.status == "drafting"


def test_a_crashing_failure_hook_does_not_break_the_runner(client, app, db, monkeypatch):
    pid = setup_pack(client)
    client.post(f"/api/packs/{pid}/extract")

    def boom(*a):
        raise RuntimeError("hook down")
    monkeypatch.setitem(runner.FAILURE_HOOKS, "extract", boom)
    _exhaust(app, db, pid, "extract")


def test_requirement_seq_is_unique_per_pack(client, app, db):
    from sqlalchemy.exc import IntegrityError
    pid = setup_pack(client)
    for i in range(3):
        assert client.post(f"/api/packs/{pid}/requirements", json={"text": f"Item {i}"}).status_code == 201
    seqs = [r["seq"] for r in client.get(f"/api/packs/{pid}/requirements").json()["requirements"]]
    assert seqs == [1, 2, 3]
    first = db.scalar(select(Requirement).where(Requirement.seq == 1))
    db.add(Requirement(tenant_id=first.tenant_id, pack_id=first.pack_id, seq=1, kind="other", text="dup"))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_concurrent_adds_get_distinct_seqs(client, app):
    import threading
    pid = setup_pack(client)
    codes = []

    def add(i):
        codes.append(client.post(f"/api/packs/{pid}/requirements", json={"text": f"Item {i}"}).status_code)
    threads = [threading.Thread(target=add, args=(i,)) for i in range(6)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert codes == [201] * 6
    seqs = sorted(r["seq"] for r in client.get(f"/api/packs/{pid}/requirements").json()["requirements"])
    assert seqs == [1, 2, 3, 4, 5, 6]


def test_source_page_out_of_range_is_clamped_and_flagged():
    pages = {1: "1. Describe X (maximum 300 words).", 2: "2. Describe Y."}
    item = {"ref": "1", "kind": "question", "text": "Describe X", "word_limit": 300, "page_limit": None,
            "source_page": 9, "source_quote": "Describe X"}
    verified, flags = ex.check_item(item, pages)
    assert verified is False and "page_out_of_range" in flags
    assert ex.check_item({**item, "source_page": -3}, pages)[1] == ["page_out_of_range"]
    assert ex.check_item({**item, "source_page": 1}, pages) == (True, [])


def test_limit_check_ignores_a_neighbouring_questions_limit():
    page = ("1. Describe your quality system (maximum 500 words).\n\n2. State your insurance cover.\n\n"
            "3. Explain mobilisation (max 200 words).")
    assert ex.stated_word_limit(page, "State your insurance cover.") is None  # no limit of its own: no fallback guess
    assert ex.stated_word_limit(page, "Describe your quality system") == 500
    assert ex.stated_word_limit(page, "Explain mobilisation") == 200
    assert ex.stated_word_limit(page, "not on this page") == 500  # quote not located: the first limit on the page


def test_limit_check_survives_collapsed_whitespace_in_the_raw_page():
    page = "intro   text\n\n\n   1.   Describe   your   plan\n(maximum   250   words)."
    assert ex.stated_word_limit(page, "Describe your plan") == 250


def test_page_limit_wording_sides_of_a4():
    page = "2. Describe your approach. Answers must be no more than 2 sides of A4.\n3. Another. Max 3 pages."
    assert ex.stated_page_limit(page, "Describe your approach.") == 2
    item = {"ref": "2", "kind": "question", "text": "Describe your approach.", "word_limit": None, "page_limit": 5,
            "source_page": 1, "source_quote": "Describe your approach."}
    assert ex.check_item(item, {1: page}) == (True, ["limit_mismatch"])
    assert ex.check_item({**item, "page_limit": 2}, {1: page}) == (True, [])


# ---------- T-200: the heading limit window and the pack lock ----------

def test_a_limit_in_the_heading_before_the_quote_is_found():
    page = ("1. Quality system\nDescribe your quality system. (maximum 300 words)\n\n"
            "Q3 Social Value (max 500 words, 10%)\nDescribe the social value you will deliver.\n\n"
            "Q4 Mobilisation\nExplain your mobilisation plan. (maximum 200 words)")
    assert ex.stated_word_limit(page, "Describe the social value you will deliver.") == 500   # heading on the line above
    assert ex.stated_word_limit(page, "Explain your mobilisation plan.") == 200
    blank = "Q3 Social Value (max 500 words, 10%)\n\nDescribe the social value you will deliver."
    assert ex.stated_word_limit(blank, "Describe the social value you will deliver.") == 500   # heading block above
    assert ex.stated_word_limit(page, "Describe your quality system.") == 300


def test_the_heading_window_never_borrows_the_previous_questions_limit():
    page = ("Q2 Quality (max 300 words)\nDescribe your quality system.\n\n"
            "Q3 Insurance\nState your insurance cover.\n")
    assert ex.stated_word_limit(page, "State your insurance cover.") is None
    page2 = "2. Quality (maximum 300 words).\n\n3. State your insurance cover."
    assert ex.stated_word_limit(page2, "State your insurance cover.") is None  # previous block ends a sentence: not a heading
    numbered = "2. Quality (maximum 300 words)\nBody two.\n3. Insurance\nState your insurance cover."
    assert ex.stated_word_limit(numbered, "State your insurance cover.") is None


def test_an_unnumbered_one_line_previous_question_is_not_taken_as_the_next_heading():
    """T-201 item 7: the previous question's own limit must not become the next question's window."""
    page = "Describe your approach in no more than 200 words\n\nDescribe your staffing plan."
    assert ex.stated_word_limit(page, "Describe your staffing plan.") is None
    same_block = "Describe your approach in no more than 200 words\nDescribe your staffing plan."
    assert ex.stated_word_limit(same_block, "Describe your staffing plan.") is None
    # a real heading still counts, also one that starts with a question word
    assert ex.stated_word_limit("How we deliver social value (max 300 words)\n\nDescribe the social value you will deliver.",
                                "Describe the social value you will deliver.") == 300
    assert ex.stated_word_limit("Staffing (max 150 words)\n\nDescribe your staffing plan.", "Describe your staffing plan.") == 150


def test_a_wrong_limit_is_flagged_when_the_limit_is_in_the_heading():
    page = {1: "Q3 Social Value (max 500 words, 10%)\nDescribe the social value you will deliver."}
    item = {"ref": "Q3", "kind": "question", "text": "Describe the social value you will deliver.", "word_limit": 300,
            "page_limit": None, "source_page": 1, "source_quote": "Describe the social value you will deliver."}
    assert "limit_mismatch" in ex.check_item(item, page)[1]
    assert "limit_mismatch" not in ex.check_item(item | {"word_limit": 500}, page)[1]


def test_extraction_write_takes_the_pack_lock_first_so_a_concurrent_user_row_is_not_duplicated(client, app, db):
    """T-200 F1: a user row committed while the extraction waits for the pack lock is seen by its dedupe."""
    import threading
    import time
    from app.tender import extract as extract_mod
    pid = setup_pack(client, [["1. Describe your quality system (maximum 300 words)."]])
    assert client.post(f"/api/packs/{pid}/extract").status_code == 202
    sessions = app.state.db.sessions
    holder = sessions()
    tenant_id = holder.scalar(select(TenderPack.tenant_id).where(TenderPack.id == pid))
    holder.execute(select(TenderPack.id).where(TenderPack.id == pid).with_for_update())  # the user's transaction holds the pack
    worker = threading.Thread(target=lambda: run(app))
    worker.start()
    time.sleep(2.0)  # the extraction has made its (instant) model calls and now waits for the pack row
    assert worker.is_alive(), "the extraction write did not wait for the pack lock"
    holder.add(Requirement(tenant_id=tenant_id, pack_id=pid, seq=1, ref="1", kind="question", origin="user",
                           text="Describe your quality system (maximum 300 words).", source_page=1, status="proposed"))
    holder.commit()
    holder.close()
    worker.join(timeout=30)
    assert not worker.is_alive()
    db.expire_all()
    rows = list(db.scalars(select(Requirement).where(Requirement.pack_id == pid)))
    assert len(rows) == 1 and rows[0].origin == "user"  # no duplicate proposal beside the user's row


def test_an_earlier_question_ending_in_a_bracketed_limit_never_lends_it_to_the_next_question():
    """T-207 re-review 3: a bracketed-limit heading rule was tried and removed because it borrowed earlier questions'
    limits. A bidder-addressed heading ("How you will deliver ...") stays a known false negative (KL-1a/1b)."""
    q = "Describe your staffing plan."
    for prev in ("What training will your staff receive (max 200 words)",
                 "What steps will you take to reduce emissions (max 300 words)",
                 "How many staff will you deploy (max 200 words)",
                 "Describe your approach in no more than 200 words",
                 "Tell us about you (max 300 words)."):
        assert ex.stated_word_limit(prev + "\n\n" + q, q) is None, prev
    assert ex.stated_word_limit("How you will deliver social value (max 300 words)\n\n" + q, q) is None  # KL-1a, open


def test_known_limit_cases_hold():
    """The cases in eval/extraction_known_limits.json (EVAL.md "Known limits") say what the rule does today."""
    import json
    from pathlib import Path
    f = Path(__file__).resolve().parents[3] / "eval" / "extraction_known_limits.json"
    cases = json.loads(f.read_text())["cases"]
    assert len(cases) >= 4
    for c in cases:
        assert ex.stated_word_limit(c["page"], c["quote"]) == c["expected_today"], c["id"]
        if c["status"] == "fixed":
            assert c["expected_today"] == c["ideal"], c["id"]


def test_an_instruction_ending_in_a_bracketed_limit_is_not_the_next_questions_heading():
    """T-207 C1 (reviewer probes): the previous question's own limit must not be borrowed or override the next one's."""
    assert ex.stated_word_limit("Describe your approach to social value (max 300 words)\n\nDescribe your staffing plan.",
                                "Describe your staffing plan.") is None
    assert ex.stated_word_limit("Describe your approach to social value (max 300 words)\n\n"
                                "Describe your staffing plan (max 500 words)", "Describe your staffing plan (max 500 words)") == 500
    assert ex.stated_word_limit("Explain how you will mobilise (maximum 250 words)\n\n"
                                "What is your approach to TUPE? Answers should not exceed 600 words.",
                                "What is your approach to TUPE?") == 600
    assert ex.stated_word_limit("1. Describe your approach (max 300 words)\n\n2. Describe your staffing plan.",
                                "Describe your staffing plan.") is None
    assert ex.stated_word_limit("What is your approach? (max 300 words)\n\nDescribe your staffing plan.",
                                "Describe your staffing plan.") is None


def test_the_questions_own_limit_wins_over_a_heading_limit():
    page = "Social value (max 300 words)\n\nDescribe the social value you will deliver. Maximum 500 words."
    assert ex.stated_word_limit(page, "Describe the social value you will deliver.") == 500


# ---------- T-220: kind is an enum; shared limits ----------

def test_extract_schema_kind_is_a_strict_enum():
    from app.tender.llm import strict_schema
    schema = strict_schema(ex.ExtractOutput)
    item = schema["$defs"]["ExtractItem"]
    assert item["properties"]["kind"]["enum"] == ["question", "mandatory", "deadline", "other"]
    assert item["additionalProperties"] is False
    assert item["required"] == list(item["properties"]) and "kind" in item["required"]
    assert schema["additionalProperties"] is False


def test_a_free_text_kind_no_longer_validates_so_an_old_cached_reply_is_a_miss():
    base = {"ref": "1", "text": "t", "word_limit": None, "page_limit": None, "marks": None, "weight_pct": None,
            "pass_fail": None, "deadline": None, "source_page": 1, "source_quote": "q"}
    with pytest.raises(Exception):
        ex.ExtractItem.model_validate({**base, "kind": "Question (Quality)"})
    assert ex.ExtractItem.model_validate({**base, "kind": "mandatory"}).kind == "mandatory"


def test_prompt_is_v3_and_cache_key_changes():
    from app.tender.llm import canonical_key
    assert ex.EXTRACT_SPEC.prompt_version == "v3"
    old = ex.TaskSpec("extract", "v1", ex.EXTRACT_SPEC.system, ex.ExtractOutput, 6000, "low")
    assert canonical_key(old, {"chunk": "x"}) != canonical_key(ex.EXTRACT_SPEC, {"chunk": "x"})
    for word in ("question, mandatory, deadline, other", "pass_fail true", "Shared: 1,000 words in total"):
        assert word in ex.EXTRACT_SPEC.system


@pytest.mark.parametrize("raw,pf,want", [
    ("question", None, "question"), ("Question (Quality)", None, "question"), ("QUESTION / Pricing requirement", False, "question"),
    ("Pass/Fail", None, "mandatory"), ("pass / fail", None, "mandatory"), ("Mandatory requirement", None, "mandatory"),
    ("Deadline", None, "deadline"), ("Submission deadline", None, "deadline"),
    ("other", None, "other"), ("something", None, "other"), ("", None, "other"), (None, None, "other"),
    ("other", True, "mandatory"), ("information", True, "mandatory"), ("deadline", True, "deadline"),
    ("Non-mandatory", None, "other"), ("not mandatory", True, "other"), ("Not pass/fail", None, "other"),
    ("optional question", None, "question"), ("Clarification question deadline", None, "deadline"),
    ("Deadline for questions", None, "deadline"), ("Mandatory question", True, "mandatory"),
    ("Mandatory question", None, "mandatory"), ("Mandatory question", False, "question"),
    ("Question (pass/fail)", None, "mandatory"),
])
def test_normalise_kind(raw, pf, want):
    assert ex.normalise_kind(raw, pf) == want


def test_a_free_text_kind_that_gets_past_validation_is_stored_normalised(client, app, db, monkeypatch):
    real = ex.run_task

    def odd(spec, payload, *a, **k):
        res = real(spec, payload, *a, **k)
        items = [ex.ExtractItem.model_construct(**{**i.model_dump(), "kind": "Question (Quality)"}) for i in res.output.items]
        items.append(ex.ExtractItem.model_construct(**{**items[0].model_dump(), "ref": "PF1", "text": "Insurance",
                                                       "source_quote": "Insurance", "kind": "other", "pass_fail": True}))
        return dataclasses.replace(res, output=ex.ExtractOutput.model_construct(items=items))
    monkeypatch.setattr(ex, "run_task", odd)
    pid = setup_pack(client)
    client.post(f"/api/packs/{pid}/extract")
    run(app)
    rows = list(db.scalars(select(Requirement)))
    assert rows and {r.kind for r in rows if r.ref != "PF1"} == {"question"}
    assert [r.kind for r in rows if r.ref == "PF1"] == ["mandatory"]


SHARED = ("4.1 Describe your approach to quality. Maximum 1,000 words shared across 4.1-4.3.\n\n"
          "4.2 Describe your approach to safeguarding.\n\n4.3 Describe your staffing.\n")


def test_a_shared_limit_with_a_null_word_limit_is_not_flagged():
    item = {"ref": "4.1", "kind": "question", "text": "Describe your approach to quality.", "word_limit": None,
            "page_limit": None, "source_page": 1, "source_quote": "Describe your approach to quality."}
    assert ex.stated_word_limit(SHARED, item["source_quote"]) == 1000    # the regex does see it
    assert ex.check_item(item, {1: SHARED}) == (True, [])
    # a wrong non-null limit on a shared question is still flagged
    assert ex.check_item({**item, "word_limit": 300}, {1: SHARED})[1] == ["limit_mismatch"]


def test_an_unshared_limit_with_a_null_word_limit_is_still_flagged():
    page = "4.1 Describe your approach to quality. Maximum 500 words.\n"
    item = {"ref": "4.1", "kind": "question", "text": "x", "word_limit": None, "page_limit": None, "source_page": 1,
            "source_quote": "Describe your approach to quality."}
    assert ex.check_item(item, {1: page})[1] == ["limit_mismatch"]


def _it(**kw):
    return {"ref": "4.1", "kind": "question", "text": "x", "word_limit": None, "page_limit": None, "source_page": 1,
            "source_quote": "Describe your approach to quality.", **kw}


@pytest.mark.parametrize("tail", [
    "This limit is not shared.", "You may work with our shared services team.", "Include your Shared Lives scheme experience.",
    "Show how you deliver across 3 sites.", "We employ staff in total across the borough.",
    "State the combined total of your turnover.", "Cover the work across the contract.",
])
def test_ordinary_wording_does_not_hide_a_null_limit(tail):
    page = f"4.1 Describe your approach to quality. Maximum 500 words. {tail}\n\n4.2 Next question.\n"
    assert ex.check_item(_it(), {1: page})[1] == ["limit_mismatch"]


@pytest.mark.parametrize("wording", [
    "Maximum 1,000 words in total across 4.1-4.3.", "Shared limit of 1,000 words across questions 4.1 to 4.3.",
    "Maximum 1,000 words shared across questions 4.1-4.3.", "Shared: Maximum 1,000 words across 4.1-4.3.",
    "Maximum 1,000 words combined for 4.1 and 4.2.",
])
def test_shared_wording_next_to_the_limit_suppresses_a_null(wording):
    page = f"4.1 Describe your approach to quality. {wording}\n\n4.2 Next question.\n"
    assert ex.check_item(_it(), {1: page}) == (True, [])
    # the shared total copied onto a member is flagged (reuses limit_mismatch: the checklist already shows it)
    assert ex.check_item(_it(word_limit=1000), {1: page})[1] == ["limit_mismatch"]


def test_a_combined_limit_over_one_questions_own_parts_is_not_shared():
    page = "Q5 Describe (a) your plan and (b) your risks. Maximum 1,000 words combined for parts (a) and (b).\n"
    it = _it(source_quote="Describe (a) your plan and (b) your risks.", word_limit=1000)
    assert ex.check_item(it, {1: page}) == (True, [])
    assert "own limit" in ex.EXTRACT_SPEC.system


def test_page_limit_shared_is_null_ok_but_a_copy_is_flagged():
    page = "3.1 Describe your approach to quality. No more than 4 sides of A4 in total across 3.1-3.3.\n\n3.2 Next.\n"
    assert ex.check_item(_it(), {1: page}) == (True, [])
    assert ex.check_item(_it(page_limit=4), {1: page})[1] == ["limit_mismatch"]
    assert ex.check_item(_it(page_limit=2), {1: page})[1] == ["limit_mismatch"]
    own = "3.1 Describe your approach to quality. No more than 4 sides of A4.\n"
    assert ex.check_item(_it(), {1: own})[1] == ["limit_mismatch"]
    assert ex.check_item(_it(page_limit=4), {1: own}) == (True, [])


def test_prompt_v3_rules_are_in_the_system_text():
    sys_ = ex.EXTRACT_SPEC.system
    for phrase in ("Price lines, rate tables", "use kind other", "A pass/fail question is kind mandatory, never question",
                   "exactly as printed", "never use the tender reference number", "one mandatory item per printed row",
                   "will be excluded or rejected", "service credits", "NOT mandatory",
                   "one deadline item per row", "final submission or tender-return deadline, with its time"):
        assert phrase in sys_, phrase
    assert "even if its heading says Quality or Pricing" not in sys_


def _mi(text, kind="mandatory", ref="", page=1):
    return {"ref": ref, "kind": kind, "text": text, "source_page": page}


def test_merge_contained_text_keeps_the_longer_both_directions():
    short = _mi("Bidders must hold public liability insurance")
    long_ = _mi("Bidders must hold public liability insurance - answer Yes or No")
    assert ex.merge_items([short, long_]) == [long_]
    assert ex.merge_items([long_, short]) == [long_]
    assert ex.merge_items([short], existing=[long_]) == []


def test_merge_contained_needs_same_kind_min_length_and_near_page():
    base = "Bidders must hold public liability insurance"
    assert len(ex.merge_items([_mi(base), _mi(base + " - answer Yes or No", kind="other")])) == 2
    assert len(ex.merge_items([_mi(base), _mi(base + " - answer Yes or No", page=5)])) == 2
    assert len(ex.merge_items([_mi("Insurance"), _mi("Insurance details and cover levels")])) == 2  # shorter < 25 chars
    # near miss: overlapping wording but neither contains the other
    assert len(ex.merge_items([_mi("Bidders must hold public liability insurance of 5m"),
                               _mi("Bidders must hold employers liability insurance of 5m")])) == 2


def test_merge_prefix_rows_with_different_refs_stay_separate():
    q = [_mi("Q1 Describe your approach", kind="question", ref="Q1"),
         _mi("Q1 Describe your approach to social value and carbon reduction", kind="question", ref="Q2")]
    assert ex.merge_items(q) == q and ex.merge_items(q[::-1]) == q[::-1]
    pl = [_mi("Public liability insurance of at least £5m", ref="3.1"),
          _mi("Public liability insurance of at least £5m and EL £10m", ref="3.2")]
    assert ex.merge_items(pl) == pl and ex.merge_items(pl[::-1]) == pl[::-1]
    m = [_mi("The bidder holds Cyber Essentials certification", ref="M3"),
         _mi("The bidder holds Cyber Essentials certification at Plus level", ref="M4")]
    assert len(ex.merge_items(m)) == 2 and len(ex.merge_items(m[::-1])) == 2


def test_merge_contained_tender_number_ref_keeps_the_clean_ref_both_orders():
    short = _mi("Public liability insurance of at least £5 million", ref="3.1")
    long_ = _mi("Public liability insurance of at least £5 million - answer Yes or No and enclose evidence",
                ref="PPC/2027/CLEAN/01 - Declaration 3.1 Public liability")
    for order in ([short, long_], [long_, short]):
        out = ex.merge_items(order)
        assert len(out) == 1 and out[0]["ref"] == "3.1" and out[0]["text"] == long_["text"]
    # token match in the longer row's text rather than its ref
    long2 = _mi("Declaration 3.1: Public liability insurance of at least £5 million - answer Yes or No", ref="PPC/01")
    out = ex.merge_items([long2, short])
    assert len(out) == 1 and out[0]["ref"] == "3.1"
    # a blank short ref keeps the longer item's ref
    out = ex.merge_items([_mi("Public liability insurance of at least £5 million"), long_])
    assert len(out) == 1 and out[0]["ref"] == long_["ref"]


def test_merge_ref_token_is_whole_token_and_length_boundary():
    short = _mi("Public liability insurance of at least £5 million", ref="3.1")
    long_ = _mi("Public liability insurance of at least £5 million - answer Yes or No", ref="Declaration 3.10")
    assert len(ex.merge_items([short, long_])) == 2  # "3.1" is not "3.10"
    assert len(ex.merge_items([long_, short])) == 2
    base24, base25 = "a" * 24, "a" * 25
    assert len(ex.merge_items([_mi(base24), _mi(base24 + " and more")])) == 2
    assert len(ex.merge_items([_mi(base25), _mi(base25 + " and more")])) == 1


def test_equal_ref_of_a_different_kind_is_not_merged():
    """T-227: a numbered pass/fail list ('1'-'7') near the question table ('1'-'11') must not drop a question."""
    sq = _mi("Has the bidder been convicted of an offence listed in Schedule 7?", kind="mandatory", ref="1", page=3)
    q = _mi("Describe your approach to grass cutting across the town's open spaces.", kind="question", ref="1", page=4)
    assert ex.merge_items([sq, q]) == [sq, q]
    assert ex.merge_items([q, sq]) == [q, sq]
    # the same against a stored row of the other kind on a re-run
    stored = {"ref": "1", "text": sq["text"], "source_page": 3, "row_kind": "mandatory"}
    assert ex.merge_items([q], existing=[stored]) == [q]


def test_equal_ref_of_the_same_or_unknown_kind_still_merges():
    a = _mi("Describe your approach to grass cutting.", kind="question", ref="1", page=4)
    b = _mi("Grass cutting: approach and frequency.", kind="question", ref="1", page=5)
    assert ex.merge_items([a, b]) == [a]
    # a stored row with no kind, or the same kind, still dedupes by ref
    assert ex.merge_items([b], existing=[{"ref": "1", "text": "x", "source_page": 4}]) == []
    assert ex.merge_items([b], existing=[{"ref": "1", "text": "x", "source_page": 4, "row_kind": "question"}]) == []
    # model label variants normalise before comparing
    assert ex.merge_items([a, {**b, "kind": "Question"}]) == [a]


def test_equal_ref_kind_check_uses_pass_fail_like_the_write_path():
    """T-227 review: 'other' + pass_fail True is stored as mandatory, so it must still match a mandatory copy by ref."""
    a = {**_mi("Confirm you hold ISO 9001 certification.", kind="other", ref="3", page=2), "pass_fail": True}
    b = {**_mi("ISO 9001 held (Yes/No).", kind="mandatory", ref="3", page=3), "pass_fail": True}
    assert ex.merge_items([a, b]) == [a]
    stored = {"ref": "3", "text": "ISO 9001 held (Yes/No).", "source_page": 2, "row_kind": "mandatory"}
    assert ex.merge_items([a], existing=[stored]) == []


def test_status_tasks_carry_updated_at_for_the_slow_task_message(client, app):  # T-397b (B-5)
    pid = setup_pack(client)
    assert client.post(f"/api/packs/{pid}/extract").status_code == 202
    t = client.get(f"/api/packs/{pid}/status").json()["tasks"][0]
    assert t["updated_at"] and t["updated_at"].startswith("20")


def test_a_timeout_from_the_ai_call_ends_as_code_timeout_not_internal(client, app, db):
    """T-424 F1: a plain TimeoutError raised by the provider on the real extract path reaches task code `timeout`."""
    pid = setup_pack(client)
    assert client.post(f"/api/packs/{pid}/extract").status_code == 202

    class Slow(ScriptedFakeAI):
        def complete(self, *a, **k):
            raise TimeoutError("the model did not answer in time")
    run(app, Slow())
    t = db.scalar(select(AITask))
    db.refresh(t)
    assert t.status == "failed" and t.error_code == "timeout", (t.status, t.error_code)


# ---- T-434: handler-level behaviour of a requeue after a transient database error ----
def _db_down():
    from sqlalchemy.exc import OperationalError
    return OperationalError("INSERT INTO requirements", {}, Exception("server closed the connection unexpectedly"))


def _fail_first_model_call(monkeypatch):
    real, state = ex.run_task, {"n": 0}

    def flaky(*a, **k):
        state["n"] += 1
        if state["n"] == 1:
            raise _db_down()
        return real(*a, **k)
    monkeypatch.setattr(ex, "run_task", flaky)


def _task_row(db, pid):
    db.rollback()
    return db.execute(select(AITask.status, AITask.attempts).where(AITask.pack_id == pid, AITask.kind == "extract")).first()


def _after_delay():
    return datetime.now(timezone.utc) + timedelta(seconds=runner.REQUEUE_DELAY.total_seconds() + 1)


def test_t434_transient_error_on_attempt_1_keeps_the_pack_extracting_and_requeues(client, app, db, monkeypatch):
    monkeypatch.setattr(runner, "FINAL_WRITE_BACKOFF", ())
    _fail_first_model_call(monkeypatch)
    pid = setup_pack(client)
    assert client.post(f"/api/packs/{pid}/extract").status_code == 202
    assert run(app)
    assert tuple(_task_row(db, pid)) == ("queued", 1)
    assert client.get(f"/api/packs/{pid}/status").json()["pack"]["status"] == "extracting"  # not reopened to the user
    assert client.post(f"/api/packs/{pid}/confirm").status_code == 409
    assert not run(app)  # inside the not-before delay: nothing to claim
    assert runner.run_one(app.state.db.sessions, LEASE, provider=ScriptedFakeAI(), now=_after_delay())
    assert tuple(_task_row(db, pid)) == ("done", 2)
    assert client.get(f"/api/packs/{pid}/status").json()["pack"]["status"] == "review"


def test_t434_a_rerun_does_not_move_a_confirmed_pack_back_to_review(client, app, db, monkeypatch):
    """The reviewer's case: whatever state the pack was left in, a rerun that finds it confirmed must change nothing."""
    monkeypatch.setattr(runner, "FINAL_WRITE_BACKOFF", ())
    _fail_first_model_call(monkeypatch)
    pid = setup_pack(client)
    assert client.post(f"/api/packs/{pid}/extract").status_code == 202
    assert run(app)
    assert tuple(_task_row(db, pid)) == ("queued", 1)
    # simulate the pack having been released and confirmed in between (what a lease takeover or a dropped cleanup leaves)
    db.query(TenderPack).update({"status": "review"}); db.commit()
    assert client.post(f"/api/packs/{pid}/requirements", json={"text": "Describe your safeguarding policy.", "kind": "mandatory"}).status_code == 201
    assert client.post(f"/api/packs/{pid}/confirm").status_code == 200
    assert client.get(f"/api/packs/{pid}/status").json()["pack"]["status"] == "drafting"
    assert runner.run_one(app.state.db.sessions, LEASE, provider=ScriptedFakeAI(), now=_after_delay())
    assert tuple(_task_row(db, pid)) == ("done", 2)
    # T-436 (N2): the dropped result leaves a note code instead of a plain "done"
    assert db.scalar(select(AITask.error_code).where(AITask.pack_id == pid, AITask.kind == "extract")) == runner.PACK_MOVED_ON
    assert client.get(f"/api/packs/{pid}/status").json()["pack"]["status"] == "drafting"
    rows = client.get(f"/api/packs/{pid}/requirements").json()["requirements"]
    assert [r["origin"] for r in rows] == ["user"], rows  # no model proposals were added to the confirmed pack


def test_t439_a_lost_pack_moved_on_note_does_not_fail_the_task(client, app, db, monkeypatch):
    """Review S2: the note write is best effort; a database error there leaves a correct drop as plain done."""
    monkeypatch.setattr(runner, "FINAL_WRITE_BACKOFF", ())
    _fail_first_model_call(monkeypatch)
    pid = setup_pack(client)
    assert client.post(f"/api/packs/{pid}/extract").status_code == 202
    assert run(app)
    db.query(TenderPack).update({"status": "review"}); db.commit()
    assert client.post(f"/api/packs/{pid}/requirements", json={"text": "Describe your safeguarding policy.", "kind": "mandatory"}).status_code == 201
    assert client.post(f"/api/packs/{pid}/confirm").status_code == 200
    # a value longer than the 40-character error_code column makes only the note write raise (a DataError)
    monkeypatch.setattr(runner, "PACK_MOVED_ON", "x" * 60)
    assert runner.run_one(app.state.db.sessions, LEASE, provider=ScriptedFakeAI(), now=_after_delay())
    status = tuple(_task_row(db, pid))
    assert status == ("done", 2), status  # not failed/internal, not requeued
    assert db.scalar(select(AITask.error_code).where(AITask.pack_id == pid, AITask.kind == "extract")) is None
    assert client.get(f"/api/packs/{pid}/status").json()["pack"]["status"] == "drafting"


def test_t440_a_failed_second_chunk_keeps_the_first_chunks_tokens_on_the_task(client, app, db, monkeypatch):
    """T-439 review N1: error.task_tokens only holds the failing call; the task row must still carry every billed call."""
    orig = ex.make_chunks
    monkeypatch.setattr(ex, "make_chunks", lambda pages, size=2, overlap=1: orig(pages, 2, 1))
    billed = []

    class SecondChunkFails(ScriptedFakeAI):
        def complete(self, system, user, max_output_tokens=1200, *, json_schema=None, effort=None):
            if not billed:
                res = super().complete(system, user, max_output_tokens, json_schema=json_schema, effort=effort)
            else:
                res = AIResult("not json", 7, 3, "fake")  # billed, but never valid, so the repair try fails too
            billed.append((res.input_tokens, res.output_tokens))
            return res
    pid = setup_pack(client)
    client.post(f"/api/packs/{pid}/extract")
    run(app, SecondChunkFails())
    task = db.execute(select(AITask).where(AITask.pack_id == pid, AITask.kind == "extract")).scalar_one()
    db.refresh(task)
    assert task.status == "failed" and task.error_code == "ai_invalid_output"
    assert len(billed) == 3  # chunk 1, then chunk 2 and its repair try
    assert (task.input_tokens, task.output_tokens) == (sum(b[0] for b in billed), sum(b[1] for b in billed))
    assert task.input_tokens > 14  # more than the failing chunk's own two calls
