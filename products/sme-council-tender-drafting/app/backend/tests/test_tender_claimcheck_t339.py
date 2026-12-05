"""T-339: the added-content rule (coordinated words, narrowed-away qualifiers, absolutes the quote lacks). Fail-safe: only supported -> unsupported by rule."""
import time

from app.tender import claimcheck as cc


def _run(claim: str, quote: str, passage: str | None = None):
    it = cc.ClaimItem(span=claim, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=quote, reason=None)
    return cc.apply_rules(claim, [it], {2: passage or quote}, set())[0]


def test_unbacked_coordinated_noun_flags():
    r = _run("Hazards and vandalism are recorded as incidents [E-2].", "Incident reporting: written incident report within 2 hours; serious incidents by phone.")
    assert r.verdict == "unsupported" and r.decided_by == "rule"


def test_unbacked_conjunct_beside_backed_one_flags():
    r = _run("Training and assignment instructions are prepared at mobilisation [E-2].", "Assignment instructions: a site-specific document written at mobilisation.")
    assert r.verdict == "unsupported" and r.decided_by == "rule"


def test_added_mechanism_pair_flags():
    r = _run("Controls are documented and enforced [E-2].", "Controls: laptops encrypted; access limited to 4 named roles.")
    assert r.verdict == "unsupported"


def test_widened_scope_flags():
    r = _run("Contractors must show insurance before starting [E-2].", "- **Contractors:** any subcontractor must show insurance before starting.")
    assert r.verdict == "unsupported"


def test_honest_paraphrases_stay_supported():
    for claim, quote in [
        ("Staff and supervisors receive induction on joining [E-2].", "Employees and supervisors receive induction on joining."),
        ("Complaints are logged and investigated within 5 days [E-2].", "Complaints are logged and investigated within 5 working days."),
        ("We hold ISO 9001 and ISO 14001 certification [E-2].", "Certified to ISO 9001 and ISO 14001."),
        ("Inspections and audits are monthly [E-2].", "Monthly inspection and audit by the manager."),
        ("Patrols are logged and reported to the client [E-2].", "Patrols are logged and reported to the client within 24 hours."),
    ]:
        assert _run(claim, quote).verdict == "supported", claim


def test_added_absolute_flags_and_backed_absolute_does_not():
    assert _run("Checks are made at all times [E-2].", "Checks are made by the supervisor.").verdict == "unsupported"
    assert _run("Checks are made at all times [E-2].", "Checks are made at all times by the supervisor.").verdict == "supported"


def test_names_and_acronyms_skipped():
    assert cc.added_content_missing("We hold CHAS and SafeContractor accreditation [E-2].", "Accredited by the scheme.") == []


def test_switch_off_restores_previous_verdict(monkeypatch):
    claim, quote = "Controls are documented and enforced [E-2].", "Controls: laptops encrypted; access limited to 4 named roles."
    monkeypatch.setattr(cc, "ADDED_CONTENT_RULE", False)
    assert _run(claim, quote).verdict == "supported"


def test_never_flags_without_scope_or_text():
    assert cc.added_content_missing("", "x y z") == []
    assert cc.added_content_missing("Anything and everything", "") == []


def test_linear_time_on_crafted_30kb_inputs():
    words = " ".join(f"alpha{i} and beta{i}," for i in range(2000))[:30000]
    for span, scope in [(words, "alpha1 beta1"), ("x and " * 5000, "x"), ("training, " * 3000 + "and cleaning", "z"), ("-" * 30000, "a")]:
        t = time.perf_counter()
        cc.added_content_missing(span, scope, scope)
        assert time.perf_counter() - t < 0.1, time.perf_counter() - t
    t = time.perf_counter()
    cc.added_content_missing("entire " * 4000, "q" * 30000, "q")
    assert time.perf_counter() - t < 0.1
