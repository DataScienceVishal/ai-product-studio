"""T-396 B-2: sign-off blockers name the question by its number and a short title, never by its database id."""
from app.tender.gate import GateClaim, GateDraft, GatePack, GateReq, export_allowed, qlabel, sha

UID = "f793b6eb-3048-4825-a080-fa682a792577"
TXT = "We run weekly safety checks."


def _reqs():
    return [GateReq(UID, "question", "confirmed", None, "4.4(b)", 7, "Describe how you manage health and safety on site"),
            GateReq("e8c2facf-c212-409d-b24c-2f04a55a51e4", "question", "confirmed", None, "", 3, "Social value approach")]


def test_missing_draft_names_the_question_not_the_uuid():
    ok, reasons = export_allowed(GatePack("ready"), _reqs(), [], [], None, set())
    text = "\n".join(reasons)
    assert not ok and UID not in text and "e8c2facf" not in text
    assert 'missing_draft: question 4.4(b) ("Describe how you manage health and safety on site") has no draft' in reasons
    assert 'missing_draft: question no. 3 ("Social value approach") has no draft' in reasons


def test_claim_block_uses_the_label():
    r = _reqs()
    d = GateDraft("d1", UID, 1, TXT, sha(TXT), sha(TXT))
    c = GateClaim("d1", "unsupported", (3,), "model", False, "c1", "")
    _, reasons = export_allowed(GatePack("ready"), r[:1], [d], [c], None, {3})
    assert any(x.startswith('claims_blocked: 1 claim(s) in question 4.4(b) ("Describe') for x in reasons)
    assert UID not in "\n".join(reasons)


def test_label_falls_back_and_truncates():
    assert qlabel(GateReq("r1", "question", "confirmed", None)) == "r1"  # old callers with no ref or text
    long = GateReq("r1", "question", "confirmed", None, "Q1", 1, "word " * 40)
    assert qlabel(long).startswith('Q1 ("word word') and qlabel(long).endswith('...")')
