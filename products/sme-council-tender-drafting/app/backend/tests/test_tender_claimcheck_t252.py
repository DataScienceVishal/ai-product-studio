"""T-252 (security M3): rule 6 fails closed. A sentence that no model claim overlaps is `unchecked`, whatever words it holds.
Every example is invented for this task; no recorded or probe set was used."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc

PASSAGES = {1: "All operatives are trained to BICSc standards before they start work."}
STAFF = "Our staff are trained to BICSc standards [E-1]."
M3_SENTENCE = "We guarantee an emergency response within one hour, every day of the year, at no extra cost."


def claim(span, cited=(1,), quote="trained to BICSc standards", kind="factual", verdict="supported"):
    return cc.ClaimItem(span=span, kind=kind, cited_ids=list(cited), verdict=verdict,
                        evidence_quote=quote if verdict == "supported" else None, reason=None)


def run(draft, claims):
    return cc.apply_rules(draft, claims, PASSAGES, set())


def test_m3_draft_blocks_when_the_model_skips_the_commitment():
    out = run(f"{STAFF} {M3_SENTENCE}", [claim("Our staff are trained to BICSc standards [E-1].")])
    assert cc.blocking(out)
    bad = [c for c in out if c.verdict == "unchecked"]
    assert len(bad) == 1 and bad[0].span == M3_SENTENCE and bad[0].reason == "No claim covered this sentence."


def test_m3_draft_blocks_on_the_model_verdict_when_it_does_cover_the_sentence():
    draft = f"{STAFF} {M3_SENTENCE}"
    out = run(draft, [claim("Our staff are trained to BICSc standards [E-1]."), claim(M3_SENTENCE, cited=(), verdict="unsupported")])
    assert cc.blocking(out)  # the model's own verdict still blocks it
    assert not [c for c in out if c.verdict == "unchecked"]


def test_sentence_covered_by_a_supported_claim_stays_supported():
    out = run(STAFF, [claim("Our staff are trained to BICSc standards [E-1].")])
    assert [c.verdict for c in out] == ["supported"] and not cc.blocking(out)


def test_claim_that_covers_part_of_a_sentence_covers_the_sentence():
    out = run(STAFF, [claim("trained to BICSc standards [E-1]")])
    assert not cc.blocking(out) and len(out) == 1


def test_gap_marker_sentences_are_not_flagged():
    draft = f"{STAFF}\n[NEEDS FIRM INPUT: number of relief staff for the contract]\nRelief cover: [NEEDS FIRM INPUT: hours]."
    out = run(draft, [claim("Our staff are trained to BICSc standards [E-1].")])
    assert not cc.blocking(out)


def test_gap_marker_only_draft_is_not_flagged():
    assert not cc.blocking(run("[NEEDS FIRM INPUT: we hold no evidence on this]", []))


@pytest.mark.parametrize("draft", [
    "Contract value:  [E-1]",
    "Pledges\n[NEEDS FIRM INPUT: pledges]",
    "Gaps / points needing your input\n- [NEEDS FIRM INPUT: shift patterns]\n- [NEEDS FIRM INPUT: headcount]",
    "- [NEEDS FIRM INPUT: x]",
    "***",
    "## Insurance\n[NEEDS FIRM INPUT: x]",
    "Health and Safety\n- [NEEDS FIRM INPUT: x]",
])
def test_labels_headings_and_bullet_scaffolding_are_exempt(draft):
    assert not [c for c in run(draft, []) if c.verdict == "unchecked"]


@pytest.mark.parametrize("draft", [
    "We always answer calls",                                  # unpunctuated, no heading shape, last line
    "We guarantee free repairs",
    "Heading\nWe guarantee an emergency response within one hour",   # an unpunctuated line with commitment words
    "Our people are brilliant.",
    "Gaps\nWe will refund every invoice.",
])
def test_plain_statements_are_never_exempt(draft):
    assert cc.blocking(run(draft, []))


def test_opinion_sentence_with_an_opinion_claim_passes():
    draft = f"{STAFF} Our team is proud of its record [E-1]."
    out = run(draft, [claim("Our staff are trained to BICSc standards [E-1]."),
                      claim("Our team is proud of its record [E-1].", kind="opinion", quote="trained to BICSc standards")])
    assert not cc.blocking(out)


def test_uncovered_opinion_sentence_is_unchecked():
    out = run(f"{STAFF} Our team is proud of its record.", [claim("Our staff are trained to BICSc standards [E-1].")])
    assert cc.blocking(out) and [c.span for c in out if c.verdict == "unchecked"] == ["Our team is proud of its record."]


def test_no_model_call_draft_with_plain_commitment_blocks():
    # check_draft skips the model when a draft cites nothing and has no trigger; rule 6 must still stop it
    draft = "We guarantee an emergency response within one hour at no extra cost."
    assert not any(cc.fact_triggers(draft, a, b) for a, b in cc.sentence_spans(draft))
    assert cc.blocking(cc.apply_rules(draft, [], {}, set()))


def test_verbatim_repeat_of_a_judged_claim_with_the_same_markers_is_covered():
    out = run(f"{STAFF}\n\n{STAFF}", [claim("Our staff are trained to BICSc standards")])
    assert not cc.blocking(out)


def test_repeat_with_different_markers_is_not_covered():
    out = run(f"{STAFF}\n\nOur staff are trained to BICSc standards.", [claim("Our staff are trained to BICSc standards")])
    assert cc.blocking(out)


# ---- T-252 review round 1: adversarial shapes that must block ---------------------------------------------------------------------
S_CLAIM = "Our staff are trained to BICSc standards"


@pytest.mark.parametrize("tail", [
    "\nOur promise:\nEmergency response in one hour, every day, at no extra cost:",     # 1 colon-ended commitment
    "\nWe refund every invoice if late;:",
    "\nResponse: one hour, free:",
    "\nOur engineers attend emergencies inside sixty minutes\n***",                     # 2 scaffolding after a plain line
    "\nEmergency attendance is one hour at zero cost\n[NEEDS FIRM INPUT: x]",
    "\nCallouts cost nothing and arrive inside one hour\n-",
    "\nwe refund late invoices in full\n[NEEDS FIRM INPUT: x]",
    "\nCallouts cost nothing inside one hour\n[NEEDS FIRM INPUT: x]",                  # short, shaped like a sentence
])
def test_review_bypasses_block(tail):
    assert cc.blocking(run(STAFF + tail, [claim(S_CLAIM)]))


def test_review_repeat_containing_a_claimed_span_blocks():
    draft = (f"{STAFF} We guarantee an emergency response within one hour to BICSc standards, every day of the year, "
             "at no extra cost [E-1].")
    assert cc.blocking(run(draft, [claim("BICSc standards", quote="BICSc standards")]))


def test_repeat_exempt_only_when_whole_sentence_equals():
    assert not cc.blocking(run(f"{STAFF}\n\n{STAFF}", [claim(S_CLAIM)]))


@pytest.mark.parametrize("tail", [
    "\ncallout charges are zero, nothing missing\n- [NEEDS FIRM INPUT: x]",     # reviewer's example
    "\nCallout Charges Are Zero\n- [NEEDS FIRM INPUT: x]",                      # title case but a predicate
    "\ncallout charges are zero nothing missing\n[NEEDS FIRM INPUT: x]",
    "\nAll Callouts Free\n[NEEDS FIRM INPUT: x]",
    "\nno missing items, all covered\n[NEEDS FIRM INPUT: x]",
    "\n## Callouts are free, nothing missing\n[NEEDS FIRM INPUT: x]",
    "\n3.2 callouts cost nothing\n[NEEDS FIRM INPUT: x]",
    "\nnothing missing\n[NEEDS FIRM INPUT: x]",
    "\nWe cover everything, no gaps\n[NEEDS FIRM INPUT: x]",
    "\nengineers attend within the hour\n[NEEDS FIRM INPUT: x]",
    "\nSite attendance at no charge\n[NEEDS FIRM INPUT: x]",
])
def test_heading_exemption_fails_closed_on_predicate_lines(tail):
    assert cc.blocking(run(STAFF + tail, [claim(S_CLAIM)]))


@pytest.mark.parametrize("tail", [
    "\nCHAS Accredited\n- [NEEDS FIRM INPUT: x]",
    "\nISO Certified Since Inception\n- [NEEDS FIRM INPUT: x]",
    "\nLiving Wage Accredited Employer\n- [NEEDS FIRM INPUT: x]",
    "\nFully Insured Staff\n- [NEEDS FIRM INPUT: x]",
    "\nCallouts Arrive Inside Sixty Minutes\n- [NEEDS FIRM INPUT: x]",
    "\nEmergency Attendance Inside Sixty Minutes Gratis\n- [NEEDS FIRM INPUT: x]",
    "\nCallouts Gratis\n- [NEEDS FIRM INPUT: x]",
    "\nSixty Minute Callouts Gratis\n- [NEEDS FIRM INPUT: x]",
    "\n# Callouts arrive inside sixty minutes\n- [NEEDS FIRM INPUT: x]",
    "\n## Engineers attend inside sixty minutes\n- [NEEDS FIRM INPUT: x]",
    "\n# Twenty-four seven cover gratis\n- [NEEDS FIRM INPUT: x]",
    "\nCallouts cost nothing:\n- [NEEDS FIRM INPUT: x]",
    "\nAttendance inside sixty minutes:\n- [NEEDS FIRM INPUT: x]",
    "\nFees waived:\n- [NEEDS FIRM INPUT: x]",
    "\nCallouts gratis:\n- [NEEDS FIRM INPUT: x]",
])
def test_review_round3_heading_and_label_bypasses_block(tail):
    assert cc.blocking(run(STAFF + tail, [claim(S_CLAIM)]))


R5 = ["Cyber Essentials Plus", "Investors in People Gold", "Living Wage Employer", "Carbon Neutral Operations",
      "Council Preferred Supplier", "Award Winning Service", "Lifetime Workmanship Warranty", "Complimentary Weekend Callouts",
      "Unlimited Deep Cleans", "Engineers Onsite Promptly", "Callouts Reach Site Quickly", "Electric Fleet Throughout",
      "Decade of Council Service", "3.2 Callouts Reach Site Promptly", "CALLOUTS REACH SITE PROMPTLY", "Gold Member:"]


@pytest.mark.parametrize("heading", R5)
def test_round4_exempt_headings_keep_main_name_and_digit_triggers(heading):
    assert cc.blocking(run(STAFF + "\n" + heading + "\n- [NEEDS FIRM INPUT: x]", [claim(S_CLAIM)]))


def test_superset_of_main_for_headings_over_a_gap_bullet():
    """Main flags a claim-less sentence when fact_triggers finds anything. The branch must flag at least that, for every heading."""
    import itertools
    words = ["Social", "Value", "Gold", "Member", "Plus", "ISO", "CHAS", "callouts", "free", "Insurance", "Health", "and", "Safety",
             "3.2", "100%", "Staffing", "Plan", "Gaps", "input", "£5", "Reach", "Site"]
    heads = [" ".join(c) for n in (1, 2, 3) for c in itertools.permutations(words, n)][::7]
    heads += ["## " + h for h in heads[:200]] + [h + ":" for h in heads[:200]]
    assert len(heads) > 1000
    for h in heads:
        d = STAFF + "\n" + h + "\n- [NEEDS FIRM INPUT: x]"
        sp = cc.sentence_spans(d)
        main_flags = any(cc.fact_triggers(d, x, y) for x, y in sp if d[x:y] != STAFF and h in d[x:y])
        if main_flags:
            assert cc.blocking(run(d, [claim(S_CLAIM)])), h
