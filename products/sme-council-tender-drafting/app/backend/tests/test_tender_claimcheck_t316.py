"""T-316: a sentence no model claim covers, with no citation, no `fact_triggers` hit (and, since T-318, no `t318_hard` hit), is
`unsupported` (the signer can attest it) instead of `unchecked` (hard). Everything else that was `unchecked` stays `unchecked`. Examples are invented for this task."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc, gate
from app.tender.gate import GateClaim

P1 = "The company holds ISO 9001 certification."
CL = cc.ClaimItem(span="We hold ISO 9001 [E-1].", kind="factual", cited_ids=[1], verdict="supported",
                  evidence_quote="holds ISO 9001 certification", reason=None)
BASE = "We hold ISO 9001 [E-1]. "
FREE = [
    "We would welcome an early conversation with the council about how the service should be shaped.",
    "Our approach is to keep reporting plain and regular.",
    "[NEEDS FIRM INPUT: preferred format for sample monthly reports] Our aim is to make our reports short enough to read in one sitting.",
]


def run(sentence, claims=(CL,), draft=None):
    return cc.apply_rules(draft or BASE + sentence, list(claims), {1: P1}, set())


def entry(out, text):
    hit = [c for c in out if text in c.span]
    assert hit, [c.span for c in out]
    return hit[-1]


def attestable(c):
    return gate.counts_as_attested(GateClaim(draft_id="d", verdict=c.verdict, decided_by=c.decided_by, attested=True))


@pytest.mark.parametrize("s", FREE)
def test_fact_free_uncited_uncovered_is_unsupported_and_attestable(s):
    out = run(s)
    c = entry(out, s.split("] ")[-1][:25])
    assert (c.verdict, c.decided_by, c.cited_ids) == ("unsupported", "rule", [])
    assert c.reason == cc.UNCOVERED_FACT_FREE_REASON
    assert "Not checked" in c.reason and "may still state a fact" in c.reason and "name the source" in c.reason
    assert "no figure" not in c.reason   # T-316 security S1: never claim the sentence is fact-free
    assert cc.blocking(out)                       # still blocks until attested
    assert attestable(c)


@pytest.mark.parametrize("s", FREE)
def test_attested_flag_is_what_lifts_the_gate(s):
    c = entry(run(s), s.split("] ")[-1][:25])
    claim = GateClaim(draft_id="d", verdict=c.verdict, decided_by=c.decided_by, attested=True)
    assert gate.counts_as_attested(claim)
    assert not gate.counts_as_attested(GateClaim(draft_id="d", verdict=c.verdict, decided_by=c.decided_by, attested=False))


@pytest.mark.parametrize("s", [
    "We respond within 2 hours.", "Our fee is £500 a month.", "We started trading in 1998.", "We hold ISO 9001 across the firm.",
    "We work with Eastvale Council on this.", "We cover 50% of the area.",
])
def test_fact_trigger_stays_unchecked(s):
    c = entry(run(s), s[:14])
    assert (c.verdict, c.decided_by) == ("unchecked", "rule")
    assert cc.blocking(run(s))
    assert not attestable(c)


def test_cited_uncovered_sentence_stays_unchecked():
    s = "We would welcome an early conversation [E-1]."
    c = entry(run(s), "We would welcome")
    assert c.verdict == "unchecked" and c.reason == "No claim covered this sentence."


def test_t252_example_stays_hard_unchecked_since_t318():
    s = "We guarantee an emergency response within one hour at no extra cost."
    out = run(s)
    c = entry(out, "We guarantee")
    assert c.verdict == "unchecked" and c.decided_by == "rule"      # T-318: "one hour", "guarantee" and "no extra cost" keep it hard
    assert cc.blocking(out)
    assert not attestable(c)


def test_contradicted_claim_stays_hard():
    bad = cc.ClaimItem(span="We hold ISO 14001 [E-1].", kind="factual", cited_ids=[1], verdict="contradicted",
                       evidence_quote=None, reason="no")
    out = run("Our approach is to keep reporting plain and regular.", [bad], draft="We hold ISO 14001 [E-1]. Our approach is to keep reporting plain and regular.")
    c = entry(out, "ISO 14001")
    assert c.verdict == "contradicted" and not attestable(c)
    assert cc.blocking(out)


def test_gap_marker_text_is_not_a_fact():
    # the marker holds capitalised words and a digit-free text; blanked, nothing remains
    out = run("[NEEDS FIRM INPUT: Preferred Report Format] Our aim is to keep reports short.")
    assert entry(out, "Our aim").verdict == "unsupported"


def test_fact_triggers_itself_unchanged_for_other_callers():
    t = "[NEEDS FIRM INPUT: Preferred Report Format] Our aim is short."
    assert cc.fact_triggers(t, 0, len(t)) == []
    t = "We hold ISO 9001."
    assert cc.fact_triggers(t, 0, len(t))


def test_opinion_pass_still_turns_pure_opinion_into_opinion():
    s = "We care about the quality of our work."
    out = run(s, draft=BASE + s)
    c = entry(out, "We care")
    assert c.verdict == "opinion" and c.decided_by == "rule"      # deterministic: within the cap (1 of 2 sentences)
    assert not cc.blocking([c])


def test_over_cap_stays_unsupported_not_unchecked():
    sents = [f"Our approach to {w} is to keep reporting plain." for w in ("mornings", "evenings", "weekends", "holidays", "winter", "summer")]
    out = cc.apply_rules(BASE + " ".join(sents), [CL], {1: P1}, set())
    rest = [c for c in out if c.span != CL.span]
    assert len(rest) == 6 and all(c.verdict == "unsupported" and c.decided_by == "rule" for c in rest)
    assert all(attestable(c) for c in rest)


def test_attestation_switch_off_still_blocks(monkeypatch):
    monkeypatch.setattr(gate, "ATTESTATION_ENABLED", False)
    s = FREE[1]
    c = entry(run(s), "Our approach")
    assert c.verdict == "unsupported"
    assert not attestable(c)
    assert cc.blocking([c])


def test_switch_off_export_gate_blocks_new_unsupported(monkeypatch):
    from .test_tender_t312 import codes
    assert "claims_blocked" not in codes("unsupported", True)
    monkeypatch.setattr(gate, "ATTESTATION_ENABLED", False)
    assert "claims_blocked" in codes("unsupported", True)
