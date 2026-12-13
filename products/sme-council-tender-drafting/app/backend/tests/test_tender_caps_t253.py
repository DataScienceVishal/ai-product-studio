"""T-253 (security L3): per-tenant volume caps and rate limits, plus the T-256 nits. No model calls: ScriptedFakeAI only.
Every cap: under the cap is fine, at the cap is refused with a clear 4xx, another tenant is unaffected."""
import uuid

import pytest
from sqlalchemy import select

from app.tender import cite, gate
from app.tender.scripted_ai import ScriptedFakeAI
from app.tender_models import AITask, Requirement

from . import tender_files as tf
from .conftest import sign_up, verify_email
from .test_tender_draft import client, confirmed_pack, db, latest, run  # noqa: F401
from .test_tender_extract import setup_pack
from .test_tender_ingest import make_pack, tender_url, up


@pytest.fixture
def other(new_client, outbox):
    c = new_client()
    sign_up(c, email="b@other.test", company="Other Ltd")
    verify_email(c, outbox)
    return c


def req(n):
    return {"text": f"Question number {n} about quality", "kind": "question"}


# ---------- requirements per pack ----------
def test_add_requirement_cap(client, other, app, monkeypatch):
    monkeypatch.setattr(app.state.settings, "tender_max_requirements_per_pack", 2)
    pid, pid2 = make_pack(client), make_pack(other)
    assert client.post(f"/api/packs/{pid}/requirements", json=req(1)).status_code == 201
    assert client.post(f"/api/packs/{pid}/requirements", json=req(2)).status_code == 201
    r = client.post(f"/api/packs/{pid}/requirements", json=req(3))
    assert r.status_code == 409 and r.json()["error"] == "requirement_limit" and "limit" in r.json()["message"]
    assert other.post(f"/api/packs/{pid2}/requirements", json=req(1)).status_code == 201     # other tenant
    assert client.post(f"/api/packs/{make_pack(client)}/requirements", json=req(1)).status_code == 201  # other pack


def test_removed_requirements_free_a_slot(client, app, monkeypatch):
    monkeypatch.setattr(app.state.settings, "tender_max_requirements_per_pack", 1)
    pid = make_pack(client)
    rid = client.post(f"/api/packs/{pid}/requirements", json=req(1)).json()["id"]
    assert client.post(f"/api/packs/{pid}/requirements", json=req(2)).status_code == 409
    assert client.patch(f"/api/requirements/{rid}", json={"status": "removed"}).status_code == 200
    assert client.post(f"/api/packs/{pid}/requirements", json=req(2)).status_code == 201


def test_extraction_stops_at_the_cap_and_flags_it(client, app, db, monkeypatch):
    monkeypatch.setattr(app.state.settings, "tender_max_requirements_per_pack", 2)
    pid = setup_pack(client)  # three questions in the document
    client.post(f"/api/packs/{pid}/extract")
    run(app)
    rows = client.get(f"/api/packs/{pid}/requirements").json()["requirements"]
    assert len(rows) == 2 and all("cap_reached" in r["flags"] for r in rows)
    task = db.scalar(select(AITask).where(AITask.kind == "extract"))
    assert task.status == "done", task.error_code


def test_extraction_under_the_cap_has_no_cap_flag(client, app):
    pid = setup_pack(client)
    client.post(f"/api/packs/{pid}/extract")
    run(app)
    rows = client.get(f"/api/packs/{pid}/requirements").json()["requirements"]
    assert len(rows) == 3 and not any("cap_reached" in r["flags"] for r in rows)


def test_extraction_counts_existing_rows_against_the_cap(client, app, monkeypatch):
    monkeypatch.setattr(app.state.settings, "tender_max_requirements_per_pack", 3)
    pid = setup_pack(client)
    for n in (1, 2):
        assert client.post(f"/api/packs/{pid}/requirements", json=req(n)).status_code == 201
    client.post(f"/api/packs/{pid}/extract")
    run(app)
    rows = client.get(f"/api/packs/{pid}/requirements").json()["requirements"]
    assert len(rows) == 3


# ---------- packs per tenant ----------
def test_pack_cap(client, other, app, monkeypatch):
    monkeypatch.setattr(app.state.settings, "tender_max_live_packs", 2)
    pid = make_pack(client)
    make_pack(client)
    r = client.post("/api/packs", json={"title": "Third"})
    assert r.status_code == 409 and r.json()["error"] == "pack_limit"
    make_pack(other)                                                  # other tenant unaffected
    assert client.delete(f"/api/packs/{pid}").status_code == 204      # a deleted pack frees a slot
    assert client.post("/api/packs", json={"title": "Third"}).status_code == 201


# ---------- queued or running AI tasks per tenant ----------
def test_ai_task_cap_per_tenant(client, other, app, db, monkeypatch):
    monkeypatch.setattr(app.state.settings, "tender_max_live_ai_tasks", 2)
    pids = [setup_pack(client) for _ in range(3)]
    assert client.post(f"/api/packs/{pids[0]}/extract").status_code == 202
    assert client.post(f"/api/packs/{pids[1]}/extract").status_code == 202
    r = client.post(f"/api/packs/{pids[2]}/extract")
    assert r.status_code == 429 and r.json()["error"] == "ai_queue_full" and r.headers["Retry-After"] == "30"
    # the idempotent return of a live task is not a new task, so it is not refused
    assert client.post(f"/api/packs/{pids[0]}/extract").status_code == 202
    # another tenant is unaffected
    assert other.post(f"/api/packs/{setup_pack(other)}/extract").status_code == 202
    run(app)  # one task finishes: a slot is free again
    assert client.post(f"/api/packs/{pids[2]}/extract").status_code == 202


def test_ai_task_cap_covers_draft_redraft_and_check(client, app, monkeypatch):
    pid, rid = confirmed_pack(client, app)
    assert client.put(f"/api/requirements/{rid}/draft", json={"text": "We hold ISO 9001."}).status_code == 201  # unchecked
    assert client.post(f"/api/packs/{pid}/requirements", json=req(2)).status_code == 201
    assert client.post(f"/api/packs/{pid}/confirm").status_code == 200                                         # one to draft
    monkeypatch.setattr(app.state.settings, "tender_max_live_ai_tasks", 1)
    assert client.post(f"/api/packs/{setup_pack(client)}/extract").status_code == 202                          # fills the slot
    # T-443: the check route now refuses (409) while a question has no draft, so only the draft and redraft routes see the cap here
    for url in (f"/api/packs/{pid}/draft", f"/api/requirements/{rid}/redraft"):
        r = client.post(url)
        assert r.status_code == 429 and r.json()["error"] == "ai_queue_full", (url, r.text)
    # the check route reaches the cap once every question has a draft
    second = next(q["id"] for q in client.get(f"/api/packs/{pid}/requirements").json()["requirements"] if q["id"] != rid)
    assert client.put(f"/api/requirements/{second}/draft", json={"text": "We hold ISO 14001."}).status_code == 201
    r = client.post(f"/api/packs/{pid}/check")
    assert r.status_code == 429 and r.json()["error"] == "ai_queue_full", r.text


# ---------- rate limits on the heavy routes ----------
@pytest.mark.parametrize("path,headers", [("/api/evidence/search?q=cleaning", {}), ("/api/packs/{pid}/coverage", {}),
                                          ("/api/packs/{pid}/export-check", {}),
                                          ("/api/packs/{pid}/export", {"X-Requested-With": "x"})])
def test_heavy_route_rate_limit(client, other, app, monkeypatch, path, headers):
    monkeypatch.setattr(app.state.settings, "tender_heavy_reads_per_minute", 3)
    pid, opid = make_pack(client), make_pack(other)
    codes = [client.get(path.format(pid=pid), headers=headers).status_code for _ in range(3)]
    assert 429 not in codes
    r = client.get(path.format(pid=pid), headers=headers)
    assert r.status_code == 429 and r.json()["error"] == "rate_limited" and "Retry-After" in r.headers
    assert other.get(path.format(pid=opid), headers=headers).status_code != 429   # other tenant unaffected


def test_rate_limits_are_per_route(client, app, monkeypatch):
    monkeypatch.setattr(app.state.settings, "tender_heavy_reads_per_minute", 1)
    pid = make_pack(client)
    assert client.get(f"/api/packs/{pid}/coverage").status_code == 200
    assert client.get(f"/api/packs/{pid}/coverage").status_code == 429
    assert client.get(f"/api/packs/{pid}/export-check").status_code == 200


# ---------- T-256 nits ----------
@pytest.mark.parametrize("form", ["[E-2147483648]", "[E-3, E-99999999999]", "E-99999999999999999999",
                                  "[E-3, 99999999999999999999]", "[E-99999999999999999999]"])
def test_gate_bad_citation_reason_names_no_made_up_number(monkeypatch, form):
    from .test_tender_cite import gate_result
    ok, codes = gate_result(monkeypatch, f"Our teams are trained {form}. Our staff are friendly.", {3, 4})
    assert not ok and "bad_citation" in codes and "evidence_removed" not in codes


def test_bad_citation_reason_text_has_no_e_number():
    reasons = _reasons("Our teams are trained [E-99999999999999999999].", {3})
    msg = next(r for r in reasons if r.startswith("bad_citation"))
    assert "E-99999" not in msg and "E-1000000000000" not in msg


def _reasons(text, live):
    d = gate.GateDraft("d1", "q1", 1, text, gate.sha(text), gate.sha(text))
    reqs = [gate.GateReq("q1", "question", "confirmed", None)]
    return gate.export_allowed(gate.GatePack("ready"), reqs, [d], [], None, live)[1]


def test_bad_and_removed_ids_report_separately():
    codes = gate.reason_codes(_reasons("A [E-99] and [E-2147483648].", {3}))
    assert {"bad_citation", "evidence_removed"} <= codes


def test_mentioned_ids_long_tokens_become_one_sentinel():
    assert cite.mentioned_ids("E-99999999999999999999 E-5") == {10**12, 5}


def test_unusable_id_has_its_own_flag_not_outside_set(client, app):
    pid, rid = confirmed_pack(client, app)
    r = client.put(f"/api/requirements/{rid}/draft", json={"text": "We hold ISO 9001 [E-2147483648]."})
    assert r.status_code == 201
    d = latest(client, rid)["draft"]
    assert d["flags"] == ["citation_unusable"] and d["outside_ids"] == []


def test_both_flags_when_both_apply(client, app):
    pid, rid = confirmed_pack(client, app)
    client.put(f"/api/requirements/{rid}/draft", json={"text": "We hold ISO 9001 [E-424242] and [E-2147483648]."})
    d = latest(client, rid)["draft"]
    assert d["flags"] == ["citation_outside_set", "citation_unusable"] and d["outside_ids"] == [424242]


def test_worker_path_flags_unusable_id():
    from app.tender import draft
    assert draft.citation_flags([], "x [E-2147483648]") == ["citation_unusable"]
    assert draft.citation_flags([7], "x [E-7]") == ["citation_outside_set"]
    assert draft.citation_flags([], "x [E-7]") == []


def test_long_question_is_flagged_text_truncated(client, app):
    pid = make_pack(client)
    q = "1. " + "Describe your cleaning quality system. " * 130 + "(maximum 100 words)"
    assert up(client, tender_url(pid), tf.docx_bytes([(q, None)]), "t.docx").status_code == 201
    client.post(f"/api/packs/{pid}/extract")
    run(app)
    r = client.get(f"/api/packs/{pid}/requirements").json()["requirements"][0]
    assert len(r["text"]) == 4000 and "text_truncated" in r["flags"]


def test_short_question_is_not_flagged_text_truncated(client, app):
    pid = setup_pack(client)
    client.post(f"/api/packs/{pid}/extract")
    run(app)
    assert not any("text_truncated" in r["flags"] for r in client.get(f"/api/packs/{pid}/requirements").json()["requirements"])


def test_unremoving_a_requirement_respects_the_cap(client, other, app, monkeypatch):
    monkeypatch.setattr(app.state.settings, "tender_max_requirements_per_pack", 1)
    pid = make_pack(client)
    first = client.post(f"/api/packs/{pid}/requirements", json=req(1)).json()["id"]
    assert client.patch(f"/api/requirements/{first}", json={"status": "removed"}).status_code == 200
    assert client.post(f"/api/packs/{pid}/requirements", json=req(2)).status_code == 201   # fills the slot
    for status in ("proposed", "confirmed"):
        r = client.patch(f"/api/requirements/{first}", json={"status": status})
        assert r.status_code == 409 and r.json()["error"] == "requirement_limit"
    assert client.patch(f"/api/requirements/{first}", json={"text": "edit a removed row"}).status_code == 200  # not an un-remove
    monkeypatch.setattr(app.state.settings, "tender_max_requirements_per_pack", 2)
    assert client.patch(f"/api/requirements/{first}", json={"status": "proposed"}).status_code == 200
    op = make_pack(other)   # other tenant unaffected
    assert other.post(f"/api/packs/{op}/requirements", json=req(1)).status_code == 201


# ---------- T-261: pack-level cap note and the total-rows backstop ----------
def _extract_task(db):
    db.expire_all()
    return db.scalar(select(AITask).where(AITask.kind == "extract").order_by(AITask.created_at.desc()))


def test_cap_note_when_the_pack_is_already_full(client, app, db, monkeypatch):
    monkeypatch.setattr(app.state.settings, "tender_max_requirements_per_pack", 2)
    pid = setup_pack(client)
    for n in (1, 2):
        assert client.post(f"/api/packs/{pid}/requirements", json=req(n)).status_code == 201
    client.post(f"/api/packs/{pid}/extract")
    run(app)
    assert len(client.get(f"/api/packs/{pid}/requirements").json()["requirements"]) == 2   # nothing added
    task = _extract_task(db)
    assert task.status == "done" and task.error_code == "cap_reached"
    tasks = client.get(f"/api/packs/{pid}/status").json()["tasks"]
    assert [t["error_code"] for t in tasks if t["kind"] == "extract"] == ["cap_reached"]


def test_t411_status_payload_carries_the_server_clock(client):
    from datetime import datetime, timezone
    pid = setup_pack(client)
    body = client.get(f"/api/packs/{pid}/status").json()
    sent = datetime.fromisoformat(body["now"])
    assert sent.tzinfo is not None and abs((datetime.now(timezone.utc) - sent).total_seconds()) < 30


def test_cap_note_when_extraction_is_partly_capped(client, app, db, monkeypatch):
    monkeypatch.setattr(app.state.settings, "tender_max_requirements_per_pack", 2)
    pid = setup_pack(client)  # three questions
    client.post(f"/api/packs/{pid}/extract")
    run(app)
    task = _extract_task(db)
    assert task.status == "done" and task.error_code == "cap_reached"


def test_normal_extraction_has_no_cap_note(client, app, db):
    pid = setup_pack(client)
    client.post(f"/api/packs/{pid}/extract")
    run(app)
    task = _extract_task(db)
    assert task.status == "done" and task.error_code is None


def test_rerun_after_making_room_clears_the_note(client, app, db, monkeypatch):
    monkeypatch.setattr(app.state.settings, "tender_max_requirements_per_pack", 2)
    pid = setup_pack(client)
    client.post(f"/api/packs/{pid}/extract")
    run(app)
    assert _extract_task(db).error_code == "cap_reached"
    monkeypatch.setattr(app.state.settings, "tender_max_requirements_per_pack", 10)
    client.post(f"/api/packs/{pid}/extract")
    run(app)
    task = _extract_task(db)
    assert task.status == "done" and task.error_code is None


def test_add_requirement_total_rows_backstop(client, other, app, monkeypatch):
    monkeypatch.setattr(app.state.settings, "tender_max_requirements_per_pack", 1)
    monkeypatch.setattr(app.state.settings, "tender_requirement_rows_backstop_multiplier", 3)
    pid, pid2 = make_pack(client), make_pack(other)
    for n in (1, 2, 3):  # add and remove: live count stays under the cap, total rows grow to 3 x cap
        rid = client.post(f"/api/packs/{pid}/requirements", json=req(n)).json()["id"]
        assert client.patch(f"/api/requirements/{rid}", json={"status": "removed"}).status_code == 200
    r = client.post(f"/api/packs/{pid}/requirements", json=req(4))
    assert r.status_code == 409 and r.json()["error"] == "requirement_limit" and "removed" in r.json()["message"]
    assert other.post(f"/api/packs/{pid2}/requirements", json=req(1)).status_code == 201


def test_extraction_respects_the_total_rows_backstop(client, app, db, monkeypatch):
    monkeypatch.setattr(app.state.settings, "tender_max_requirements_per_pack", 2)
    monkeypatch.setattr(app.state.settings, "tender_requirement_rows_backstop_multiplier", 2)
    pid = setup_pack(client)  # three questions in the document; total rows may reach 4
    for n in (1, 2, 3):  # three removed rows; the backstop is 2 x 2 = 4 rows in all
        rid = client.post(f"/api/packs/{pid}/requirements", json=req(n)).json()["id"]
        assert client.patch(f"/api/requirements/{rid}", json={"status": "removed"}).status_code == 200
    client.post(f"/api/packs/{pid}/extract")
    run(app)
    db.expire_all()
    all_rows = list(db.scalars(select(Requirement).where(Requirement.pack_id == uuid.UUID(pid))))
    assert len(all_rows) == 4 and len([r for r in all_rows if r.status != "removed"]) == 1   # 3 removed + 1 fresh = the backstop
    assert _extract_task(db).error_code == "backstop_reached"   # the backstop, not the live cap, was the binding limit (T-281)
    fresh = [r for r in all_rows if r.status != "removed"]
    assert fresh and all("backstop_reached" in r.flags for r in fresh)   # row flag matches the pack note (T-282)
    assert not any("cap_reached" in r.flags for r in all_rows)


def test_extraction_tie_between_limits_picks_backstop(client, app, db, monkeypatch):
    # cap 2, backstop 4: two removed rows leave room_live = 2 and room_total = 2. Both bind; removing items frees nothing (T-282).
    monkeypatch.setattr(app.state.settings, "tender_max_requirements_per_pack", 2)
    monkeypatch.setattr(app.state.settings, "tender_requirement_rows_backstop_multiplier", 2)
    pid = setup_pack(client)
    for n in (1, 2):
        rid = client.post(f"/api/packs/{pid}/requirements", json=req(n)).json()["id"]
        assert client.patch(f"/api/requirements/{rid}", json={"status": "removed"}).status_code == 200
    client.post(f"/api/packs/{pid}/extract")
    run(app)
    db.expire_all()
    assert _extract_task(db).error_code == "backstop_reached"
    live = [r for r in db.scalars(select(Requirement).where(Requirement.pack_id == uuid.UUID(pid))) if r.status != "removed"]
    assert len(live) == 2 and all("backstop_reached" in r.flags and "cap_reached" not in r.flags for r in live)


# ---------- T-281: distinct backstop note, shared note codes, takeover clears the note ----------
def _task(db, kind="extract", **kw):
    from app.tender_models import TenderPack
    pack = db.scalar(select(TenderPack))
    t = AITask(tenant_id=pack.tenant_id, pack_id=pack.id, kind=kind, **kw)
    db.add(t); db.commit()
    return t


@pytest.mark.parametrize("start,status,code,expected", [
    ("cap_reached", "done", None, "cap_reached"),
    ("backstop_reached", "done", None, "backstop_reached"),
    ("something_else", "done", None, None),
    (None, "done", None, None),
    ("cap_reached", "failed", "internal", "internal"),
    ("backstop_reached", "failed", "no_handler", "no_handler"),
])
def test_finish_keeps_only_note_codes_on_done(client, app, db, start, status, code, expected):
    from app.tender import runner
    make_pack(client)
    t = _task(db, status="running", attempts=1, error_code=start)
    assert runner._finish(app.state.db.sessions, t, status, code, 1, 2) is True
    db.refresh(t)
    assert t.status == status and t.error_code == expected and t.input_tokens == 1 and t.output_tokens == 2


def test_note_codes_values_are_the_wire_codes():
    # Behaviour of extraction under each limit is covered by the cap/backstop tests above; this pins the wire values.
    from app.tender import runner
    assert (runner.CAP_REACHED, runner.BACKSTOP_REACHED, runner.PACK_MOVED_ON) == ("cap_reached", "backstop_reached",
                                                                                  "pack_moved_on")
    assert runner.NOTE_CODES == {"cap_reached", "backstop_reached", "pack_moved_on"}


def _strip_ts_comments(src):
    """Remove // line and /* */ block comments, leaving "..." / '...' / `...` strings untouched."""
    import re
    return re.sub(
        r'("(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|`(?:\\.|[^`\\])*`)|//[^\n]*|/\*.*?\*/',
        lambda m: m.group(1) or "", src, flags=re.S)


def _flag_text_entries(src):
    import re
    m = re.search(r"const FLAG_TEXT[^=]*=\s*\{(.*?)\n\};", _strip_ts_comments(src), re.S)
    assert m, "FLAG_TEXT block not found in tender.tsx"
    return dict(re.findall(r"\b([a-z_]+):\s*\"([^\"]+)\"", m.group(1)))


def test_flag_text_parser_ignores_commented_out_entries():
    # T-285: a commented-out entry must not count. Without _strip_ts_comments the line and block cases both parse as present.
    src = (
        "const FLAG_TEXT: Record<string, string> = {\n"
        '  cap_reached: "Item limit reached",\n'
        '  // backstop_reached: "Stored item limit reached",\n'
        '  /* page_skip: "Some pages skipped" */\n'
        '  url_note: "See https://example.com/a // not a comment",\n'
        "  /* multi\n     line_code: \"hidden\" */\n"
        "};\n"
    )
    entries = _flag_text_entries(src)
    assert set(entries) == {"cap_reached", "url_note"}
    assert entries["url_note"] == "See https://example.com/a // not a comment"  # // inside a string survives
    import re
    m = re.search(r"const FLAG_TEXT[^=]*=\s*\{(.*?)\n\};", src, re.S)
    naive = dict(re.findall(r"\b([a-z_]+):\s*\"([^\"]+)\"", m.group(1)))
    assert {"backstop_reached", "page_skip", "line_code"} <= set(naive)  # the old parser would have counted them


def test_every_note_code_has_plain_english_flag_text_in_the_frontend(client):
    # T-284: a new NOTE_CODES code without a FLAG_TEXT entry would show users jargon ("backstop reached").
    from pathlib import Path
    from app.tender import runner
    src = (Path(__file__).resolve().parents[2] / "frontend" / "src" / "pages" / "tender.tsx").read_text()
    entries = _flag_text_entries(src)
    assert {"cap_reached", "quote_unverified"} <= set(entries)  # the parser really sees the block
    for code in runner.NOTE_CODES:
        assert entries.get(code, "").strip(), f"{code} has no FLAG_TEXT entry in tender.tsx"
        assert entries[code].replace(" ", "_") != code and "_" not in entries[code]


def test_takeover_clears_a_stale_note(client, app, db):
    from datetime import datetime, timedelta, timezone
    from app.tender import runner
    make_pack(client)
    t = _task(db, status="running", attempts=1, error_code="cap_reached",
              lease_until=datetime.now(timezone.utc) - timedelta(minutes=5))
    got = runner.claim_next(app.state.db.sessions, timedelta(minutes=5))
    assert got is not None and got.id == t.id and got.attempts == 2 and got.error_code is None
    db.refresh(t)
    assert t.error_code is None
    assert runner._finish(app.state.db.sessions, got, "done", None, 0, 0)
    db.refresh(t)
    assert t.error_code is None   # the stale note did not survive


def test_exhausted_task_still_fails_with_attempts_exhausted(client, app, db):
    from datetime import timedelta
    from app.tender import runner
    make_pack(client)
    t = _task(db, status="queued", attempts=runner.MAX_ATTEMPTS, error_code="cap_reached")
    assert runner.claim_next(app.state.db.sessions, timedelta(minutes=5)) is None
    db.refresh(t)
    assert t.status == "failed" and t.error_code == "attempts_exhausted"


# ---------- T-400 (security M1): draft saves are rate limited and versions are capped ----------
def test_draft_save_rate_limit(client, other, app, monkeypatch):
    monkeypatch.setattr(app.state.settings, "tender_draft_saves_per_minute", 3)
    pid, rid = confirmed_pack(client, app)
    codes = [client.put(f"/api/requirements/{rid}/draft", json={"text": f"v{i}"}).status_code for i in range(3)]
    assert codes == [201, 201, 201]
    r = client.put(f"/api/requirements/{rid}/draft", json={"text": "v4"})
    assert r.status_code == 429 and r.json()["error"] == "rate_limited" and "Retry-After" in r.headers
    opid, orid = confirmed_pack(other, app)
    assert other.put(f"/api/requirements/{orid}/draft", json={"text": "x"}).status_code == 201  # other tenant unaffected


def test_draft_default_limits_allow_normal_editing(app):
    s = app.state.settings
    assert s.tender_draft_saves_per_minute >= 30 and s.tender_max_draft_versions >= 20


def _versions(db, rid):
    from app.tender_models import Draft
    return sorted(v for (v,) in db.execute(select(Draft.version).where(Draft.requirement_id == uuid.UUID(rid))))


def _claim(db, d):
    from app.tender_models import Claim
    db.add(Claim(tenant_id=d.tenant_id, draft_id=d.id, seq=1, span="x", kind="factual", cited_ids=[], verdict="supported"))


def _drafts(db, rid):
    from app.tender_models import Draft
    return list(db.scalars(select(Draft).where(Draft.requirement_id == uuid.UUID(rid)).order_by(Draft.version)))


def test_claim_check_after_every_edit_never_gets_stuck(client, app, db, monkeypatch):
    monkeypatch.setattr(app.state.settings, "tender_max_draft_versions", 4)
    monkeypatch.setattr(app.state.settings, "tender_draft_saves_per_minute", 1000)
    pid, rid = confirmed_pack(client, app)
    for i in range(12):
        assert client.put(f"/api/requirements/{rid}/draft", json={"text": f"edit {i}"}).status_code == 201
        _claim(db, _drafts(db, rid)[-1]); db.commit()    # a claim check after every edit
    assert len(_drafts(db, rid)) <= 4


def test_attested_versions_are_kept_and_cap_then_refuses(client, app, db, monkeypatch):
    from app.tender_models import ClaimAttestation
    monkeypatch.setattr(app.state.settings, "tender_max_draft_versions", 3)
    pid, rid = confirmed_pack(client, app)
    for i in range(3):
        client.put(f"/api/requirements/{rid}/draft", json={"text": f"e{i}"})
    ds = _drafts(db, rid)
    for d in ds[:2]:
        db.add(ClaimAttestation(tenant_id=d.tenant_id, pack_id=uuid.UUID(pid), claim_id=uuid.uuid4(), draft_id=d.id,
                                text_sha256=d.text_sha256, claim_span="x", note="n"))
    db.commit()
    r = client.put(f"/api/requirements/{rid}/draft", json={"text": "next"})   # v1, v2 attested and v3 is the latest: nothing can be pruned
    assert r.status_code == 409 and r.json()["error"] == "too_many_versions" and "attestations" in r.json()["message"]
    assert [d.version for d in _drafts(db, rid)][:2] == [ds[0].version, ds[1].version]


def test_exported_pack_versions_are_never_pruned(client, app, db, monkeypatch):
    from app.tender_models import ExportRecord, Signoff
    monkeypatch.setattr(app.state.settings, "tender_max_draft_versions", 3)
    pid, rid = confirmed_pack(client, app)
    for i in range(3):
        client.put(f"/api/requirements/{rid}/draft", json={"text": f"e{i}"})
    d = _drafts(db, rid)[0]
    so = Signoff(tenant_id=d.tenant_id, pack_id=uuid.UUID(pid), reviewer_name="R", statement_version="1", drafts_digest="0" * 64)
    db.add(so); db.flush()
    db.add(ExportRecord(tenant_id=d.tenant_id, pack_id=uuid.UUID(pid), signoff_id=so.id, docx_sha256="0" * 64)); db.commit()
    r = client.put(f"/api/requirements/{rid}/draft", json={"text": "next"})
    assert r.status_code == 409 and "exported" in r.json()["message"] and len(_drafts(db, rid)) == 3
    assert "support" not in r.json()["message"] and "new question" in r.json()["message"]  # no action we cannot offer


def test_draft_text_size_limit_still_applies(client, app):
    pid, rid = confirmed_pack(client, app)
    assert client.put(f"/api/requirements/{rid}/draft", json={"text": "a" * 30001}).status_code == 422


# ---------- T-401 (T-389 L3): the per-requirement evidence route shares the search bucket ----------
def test_requirement_evidence_shares_the_search_bucket(client, other, app, monkeypatch):
    monkeypatch.setattr(app.state.settings, "tender_heavy_reads_per_minute", 3)
    _, rid = confirmed_pack(client, app)
    url = f"/api/requirements/{rid}/evidence"
    assert client.get(url).status_code == 200                       # 1
    assert client.get("/api/evidence/search?q=cleaning").status_code == 200   # 2 (same bucket)
    assert client.get(url).status_code == 200                       # 3
    for u in (url, "/api/evidence/search?q=cleaning"):
        r = client.get(u)
        assert r.status_code == 429 and r.json()["error"] == "rate_limited" and "Retry-After" in r.headers
    assert other.get("/api/evidence/search?q=cleaning").status_code == 200     # other tenant unaffected


def test_ai_redraft_prunes_the_oldest_version_like_a_user_save(client, app, db, monkeypatch):
    """T-404: the AI path no longer bypasses the cap."""
    monkeypatch.setattr(app.state.settings, "tender_max_draft_versions", 3)
    monkeypatch.setattr(app.state.settings, "tender_draft_saves_per_minute", 1000)
    _, rid = confirmed_pack(client, app)
    for i in range(3):
        client.put(f"/api/requirements/{rid}/draft", json={"text": f"e{i}"})
    assert [d.version for d in _drafts(db, rid)] == [1, 2, 3]
    assert client.post(f"/api/requirements/{rid}/redraft").status_code == 202
    run(app)
    db.expire_all()
    assert [(d.version, d.author) for d in _drafts(db, rid)] == [(2, "user"), (3, "user"), (4, "ai")]


def _attest_first_two(db, pid, rid):
    from app.tender_models import ClaimAttestation
    for d in _drafts(db, rid)[:2]:
        db.add(ClaimAttestation(tenant_id=d.tenant_id, pack_id=uuid.UUID(pid), claim_id=uuid.uuid4(), draft_id=d.id,
                                text_sha256=d.text_sha256, claim_span="x", note="n"))
    db.commit()


class _CountingAI(ScriptedFakeAI):
    calls = 0

    def complete(self, *a, **k):
        type(self).calls += 1
        return super().complete(*a, **k)


def _tasks(db, pid):
    return list(db.scalars(select(AITask).where(AITask.pack_id == uuid.UUID(pid), AITask.kind == "draft")))


def test_redraft_at_a_full_attested_cap_is_409_and_queues_nothing(client, app, db, monkeypatch):
    """T-404 S1: refused before any task is queued, so no model call is paid for."""
    monkeypatch.setattr(app.state.settings, "tender_max_draft_versions", 3)
    pid, rid = confirmed_pack(client, app)
    for i in range(3):
        client.put(f"/api/requirements/{rid}/draft", json={"text": f"e{i}"})
    _attest_first_two(db, pid, rid)
    _CountingAI.calls = 0
    r = client.post(f"/api/requirements/{rid}/redraft")
    assert r.status_code == 409 and r.json()["error"] == "too_many_versions" and "support" not in r.json()["message"]
    run(app, _CountingAI())
    assert _tasks(db, pid) == [] and _CountingAI.calls == 0 and len(_drafts(db, rid)) == 3


def test_ai_task_queued_with_room_then_full_makes_no_model_call(client, app, db, monkeypatch):
    """The handler checks again before the model: room can vanish between queuing and running."""
    monkeypatch.setattr(app.state.settings, "tender_max_draft_versions", 3)
    pid, rid = confirmed_pack(client, app)
    for i in range(2):
        client.put(f"/api/requirements/{rid}/draft", json={"text": f"e{i}"})
    assert client.post(f"/api/requirements/{rid}/redraft").status_code == 202
    client.put(f"/api/requirements/{rid}/draft", json={"text": "e2"})
    _attest_first_two(db, pid, rid)
    _CountingAI.calls = 0
    run(app, _CountingAI())
    db.expire_all()
    task = _tasks(db, pid)[0]
    assert task.status == "failed" and task.error_code == "too_many_versions"
    assert _CountingAI.calls == 0 and len(_drafts(db, rid)) == 3


def test_post_draft_cap_check_is_the_backstop_and_reports_tokens(client, app, db, monkeypatch):
    from app.tender import draft as dr
    monkeypatch.setattr(app.state.settings, "tender_max_draft_versions", 3)
    pid, rid = confirmed_pack(client, app)
    for i in range(2):
        client.put(f"/api/requirements/{rid}/draft", json={"text": f"e{i}"})
    assert client.post(f"/api/requirements/{rid}/redraft").status_code == 202
    client.put(f"/api/requirements/{rid}/draft", json={"text": "e2"})
    _attest_first_two(db, pid, rid)
    monkeypatch.setattr(dr, "check_version_room", lambda *a, **k: None)  # simulate losing the race after the early check
    run(app)
    db.expire_all()
    task = _tasks(db, pid)[0]
    assert task.status == "failed" and task.error_code == "too_many_versions"
    assert task.input_tokens > 0 and len(_drafts(db, rid)) == 3 and all(d.author == "user" for d in _drafts(db, rid))
