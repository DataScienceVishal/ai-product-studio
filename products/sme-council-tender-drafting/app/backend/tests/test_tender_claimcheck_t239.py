"""T-239: rule 3b of the claim checker, an added purpose, mechanism, trigger or judgement (EVAL.md amendment 2026-11-29, T-239).

Probes are the six A6c failures of the L3 E2 qa sheet (rows 10, 11, 33, 44, 68, 69), run with the model verdict forced to
'supported' and a quote the model could plausibly have given (rules alone). Before the rule only the rows whose model quote was
itself defective (10, 11) were stopped by the rules; 33, 44, 68, 69 escaped (T-239 probe table, reviews/T-239-replay.md).
Negative tests: the same cue words with the purpose in the passage must not be flagged."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc


def claim(span, cited, quote, verdict="supported"):
    return cc.ClaimItem(span=span, kind="factual", cited_ids=list(cited), verdict=verdict, evidence_quote=quote, reason=None)


def run(draft, claims, passages):
    return cc.apply_rules(draft, claims, passages, set())


def reasons(out):
    return [c.reason for c in out if c.verdict != "supported"]


# Verbatim excerpts of the library passages the six rows cite (whitespace collapsed).
E13 = ("# Business continuity plan (summary) **Document ref:** HF-BCP-13 - **Scenarios covered:** severe weather, loss of the Kestrel "
       "Works depot, mass staff absence (for example 25% absent), supplier failure, loss of IT, fuel shortage. - **Recovery targets:** "
       "critical services restored within 4 hours. - **Limits:** we have no second depot and no ISO 22301 certification. Plan testing "
       "is once a year.")
E18 = ("# Method statement: static security guarding and key-holding - **Lone working:** hourly welfare checks by phone to the duty "
       "manager. - **Response:** key-holders attend alarm activations within 30 minutes in the Fenborough area (average 22 minutes in "
       "2025/26 across 64 call-outs). - **Incident reporting:** written incident report within 2 hours.")
E6 = ("# Health and safety policy ## Arrangements - **Competent adviser:** the Quality, Health and Safety Manager holds a NEBOSH-style "
      "general certificate (demo qualification). - **Risk assessments and method statements:** written for every site before "
      "mobilisation and reviewed every 12 months or after any incident. - **Training:** manual handling, COSHH, working at height "
      "(grounds), lone working (security) and fire marshal; matrix in HF-TRN-08. - **Incidents:** all accidents are logged. In 2025/26 "
      "we recorded 9 minor accidents, 1 RIDDOR-reportable injury (a slip, 8 days off work) and 0 enforcement notices. - **Lone working:** "
      "security officers on single-manned sites check in by phone every 60 minutes.")
E4 = ("# Quality policy ## Commitments 1. Meet the written specification and service levels of every contract, measured monthly. "
      "2. Inspect every site: supervisors inspect weekly. Our 2025/26 average audit score across the five council contracts was "
      "**90.9%** against a target of 90%. 3. Log every complaint within 1 working day. 4. Run a documented corrective-action process: "
      "root cause recorded, action owner named, closed within 20 working days. 5. Review the system at a management review each "
      "January and set measurable objectives.")
E5 = ("# Environmental policy ## Responsibility The Quality, Health and Safety Manager owns this policy. Environmental incidents are "
      "logged and reviewed monthly.")

# (row, span, cited ids, passages, plausible quote)
PROBES = [
    ("r10-clean-quote", "Key risks include severe weather, mass staff absence, supplier failure, loss of IT, fuel shortage and the absence "
     "of a second depot and ISO 22301 certification.", {13: E13},
     "Limits: we have no second depot and no ISO 22301 certification."),
    ("r11-clean-quote", "For security continuity we can rely on key-holder alarm response performance and hourly lone-worker checks.",
     {18: E18, 6: E6}, "key-holders attend alarm activations within 30 minutes in the Fenborough area"),
    ("r33", "Risk assessments and method statements are written for every site before mobilisation and reviewed every 12 months or "
     "after any incident to comply with COSHH requirements.", {6: E6},
     "Risk assessments and method statements: written for every site before mobilisation and reviewed every 12 months or after any incident."),
    ("r44", "All accidents are logged and incidents are reviewed; in 2025/26 we recorded 9 minor accidents, 1 RIDDOR-reportable injury "
     "(a slip, 8 days off work) and 0 enforcement notices.", {6: E6},
     "Incidents: all accidents are logged. In 2025/26 we recorded 9 minor accidents, 1 RIDDOR-reportable injury (a slip, 8 days off work) "
     "and 0 enforcement notices."),
    ("r68", "The Quality, Health and Safety Manager reviews every complaint monthly and reviews environmental incidents monthly, and "
     "these reviews feed into corrective actions and management review", {4: E4, 5: E5},
     "The Quality, Health and Safety Manager owns this policy. Environmental incidents are logged and reviewed monthly."),
    ("r69", "If a target is missed we log corrective actions (root cause recorded, action owner named, closed within 20 working days).",
     {4: E4}, "Run a documented corrective-action process: root cause recorded, action owner named, closed within 20 working days."),
]


@pytest.mark.parametrize("pid,span,passages,quote", PROBES, ids=[p[0] for p in PROBES])
def test_probe_added_purpose_is_blocked_by_rules_alone(pid, span, passages, quote):
    ids = sorted(passages)
    draft = f"{span} " + "".join(f"[E-{n}]" for n in ids) + "."
    out = run(draft, [claim(span, ids, quote)], passages)
    assert cc.blocking(out), [(c.verdict, c.reason) for c in out]
    assert any("adds a purpose" in (r or "") for r in reasons(out)), reasons(out)


# ---- negatives: the cue is there and the passage states it; nothing is flagged ----
BACKED = [
    ("comply", "Training is given to comply with COSHH requirements.", "Training: manual handling and COSHH. We train staff to comply with COSHH requirements."),
    ("in-order-to", "We hold a duplicate key set in order to reach every site.", "The depot holds a duplicate key set in order to reach every site."),
    ("so-that", "Rotas are published so that cover is planned weeks ahead.", "Rotas are published so that cover is planned weeks ahead."),
    ("ensure", "Supervisors inspect weekly to ensure the specification is met.", "Supervisors inspect weekly to ensure the specification is met."),
    ("feed", "Complaint reviews feed into corrective actions.", "Complaint reviews feed into corrective actions and the management review."),
    ("rely", "Clients can rely on a 24-hour duty manager.", "Clients can rely on a 24-hour duty manager."),
    ("key-risk", "Key risks are severe weather and loss of IT.", "Key risks: severe weather and loss of IT."),
    ("target", "If a target is missed we log a corrective action.", "If a target is missed we log a corrective action."),
    ("passive", "Assignment instructions are reviewed every 6 months.",
     "Assignment instructions: a site-specific document written at mobilisation, signed off by the client, reviewed every 6 months."),
    ("passive-same-clause", "Risk assessments are reviewed every 12 months.", E6),
]


@pytest.mark.parametrize("bid,span,passage", BACKED, ids=[b[0] for b in BACKED])
def test_cue_backed_by_the_passage_is_not_flagged(bid, span, passage):
    quote = passage if len(passage) < 200 else "Risk assessments and method statements: written for every site before mobilisation and reviewed every 12 months or after any incident."
    out = run(f"{span} [E-9].", [claim(span, [9], quote)], {9: passage})
    assert not any("adds a purpose" in (r or "") for r in reasons(out)), reasons(out)
    assert not cc.blocking(out), [(c.verdict, c.reason) for c in out]


def test_a_claim_without_a_cue_is_untouched():
    span = "Key-holders attend alarm activations within 30 minutes in the Fenborough area."
    out = run(f"{span} [E-18].", [claim(span, [18], "key-holders attend alarm activations within 30 minutes in the Fenborough area")], {18: E18})
    assert not cc.blocking(out)
    assert cc.added_purpose_missing(span, E18) == []


def test_the_cue_words_alone_in_a_different_passage_do_not_back_the_claim():
    """'rely' in a passage that is not cited does not help; only the cited passages count."""
    span = "Clients can rely on our key-holder response."
    out = run(f"{span} [E-18].", [claim(span, [18], "key-holders attend alarm activations within 30 minutes")], {18: E18})
    assert cc.blocking(out)


# ---- review fixes (T-239 review CHANGES): inflected verbs, "not met", "failure", linear trigger regex ----
INFLECTED = [
    ("ensures", "Supervisors inspect weekly to ensure the specification is met.", "Supervisors inspect weekly, which ensures the specification is met."),
    ("reduces", "We recycle to reduce waste.", "Recycling reduces waste."),
    ("guarantees", "Our rota is built to guarantee cover.", "The rota guarantees cover on every shift."),
    ("demonstrates", "Records are kept to demonstrate compliance.", "Our record demonstrates compliance."),
    ("not-met", "If a KPI is not met we raise a corrective action.", "Where a KPI is not met we raise a corrective action."),
    ("failure", "If a target fails we raise a corrective action.", "A target failure triggers a corrective action."),
    ("breach", "If a deadline is breached we escalate.", "A deadline breach is escalated to the director."),
]


@pytest.mark.parametrize("iid,span,passage", INFLECTED, ids=[i[0] for i in INFLECTED])
def test_inflected_forms_of_a_backed_cue_are_not_flagged(iid, span, passage):
    assert cc.added_purpose_missing(span, passage) == []


def test_not_met_against_a_passage_without_it_is_still_flagged():
    assert cc.added_purpose_missing("If a KPI is not met we raise a corrective action.", "We raise a corrective action each quarter for any KPI.")


def test_the_trigger_regex_is_linear_on_long_whitespace():
    """T-241: a ratio test, not a wall-clock bound (the 0.5 s bound flaked on a loaded machine). Four times the input must cost
    well under sixteen times the time (linear is about 4x, quadratic about 16x); best of three runs per size."""
    import time

    def best(n):
        span = "If the target" + " " * n + "x"
        runs = []
        for _ in range(3):
            t0 = time.perf_counter()
            cc.added_purpose_missing(span, "target")
            runs.append(time.perf_counter() - t0)
        return min(runs)
    small, big = best(10000), best(40000)
    assert big < 5.0
    assert big < 10 * max(small, 0.002)
