"""T-292b: T-310 S1 (second cap pass counts distinct spans) and S2 (boundary tests), plus the short-clause credential leak."""
import pytest

from app.tender.claimcheck import ClaimItem, apply_rules, blocking

EV = {4: "We log every complaint within 1 working day and acknowledge it within 1 working day."}
SUP = ClaimItem(span="We log every complaint within 1 working day and acknowledge it within 1 working day [E-4]", kind="factual",
                cited_ids=[4], verdict="supported", evidence_quote="We log every complaint within 1 working day", reason=None)
REP = "We care about quality."


def _op(s):
    return ClaimItem(span=s, kind="opinion", cited_ids=[], verdict="unsupported", evidence_quote=None, reason=None)


def _draft(n_facts, ops):
    return " ".join([SUP.span + "."] * n_facts + list(ops))


def test_boundary_same_opinion_listed_twice_plus_unlisted_at_limit_exports():
    """12 sentences, limit 3: 1 listed opinion (listed twice by the model) + 2 unlisted = 3 -> exports. Blocked on main (counted the duplicate twice)."""
    d = _draft(9, [REP, "We take pride in our work.", "We believe in a friendly approach."])
    assert len(d.split(". ")) == 12
    assert not blocking(apply_rules(d, [SUP, _op(REP), _op(REP)], EV, set()))


def test_boundary_same_opinion_listed_twice_over_limit_blocks():
    """One over the limit blocks. Passes on main too: a lock on the over-limit side, not a test of the S1 fix."""
    d = _draft(8, [REP, "We take pride in our work.", "We believe in a friendly approach.", "We value every customer."])
    assert blocking(apply_rules(d, [SUP, _op(REP), _op(REP)], EV, set()))


def test_boundary_repeated_occurrences_of_duplicate_listing_still_count_each_occurrence():
    d = _draft(8, [REP, REP, "We take pride in our work.", "We believe in a friendly approach."])   # 4 opinion sentences, limit 3
    assert blocking(apply_rules(d, [SUP, _op(REP), _op(REP)], EV, set()))
    d = _draft(9, [REP, REP, "We take pride in our work."])                                          # exactly 3
    assert not blocking(apply_rules(d, [SUP, _op(REP), _op(REP)], EV, set()))


# ---- item 3: short uncovered clause carrying a credential ----
ISO_EV = {1: "Our company holds ISO 9001 certification for quality management."}


def _iso(draft, span="We hold ISO 9001 [E-1]"):
    c = ClaimItem(span=span, kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)
    return apply_rules(draft, [c], ISO_EV, set())



@pytest.mark.parametrize("tail", ["and we are insured", "and we are accredited", "and we are certified", "and are fully insured",
                                  "and we are licensed", "and we are members of the trade body", "and we hold public liability cover",
                                  "and we are vetted", "and we won an award"])
def test_short_uncovered_credential_clause_blocks(tail):
    """Leak reproduced on main: 'We hold ISO 9001 [E-1] and we are insured.' exported (a 1-word clause is below _FRAG_MIN_WORDS)."""
    out = _iso(f"We hold ISO 9001 [E-1] {tail}.")
    assert blocking(out)
    assert any(c.verdict == "unchecked" for c in out)


def test_the_probe_sentence_blocks():
    assert blocking(_iso("We hold ISO 9001 [E-1] and we are insured."))


@pytest.mark.parametrize("tail", ["and we are proud", "and we are friendly", "and we are honest"])
def test_short_pure_opinion_clause_stays_exportable(tail):
    """Honest twin: a short uncovered clause with no credential/possession word is scaffolding, as before."""
    assert not blocking(_iso(f"We hold ISO 9001 [E-1] {tail}."))


def test_cited_claim_alone_still_exports():
    assert not blocking(_iso("We hold ISO 9001 [E-1]."))


# review re-check (reviews/T-292b-review.md finding 1): word forms, missing credential words, possession verbs, look-alike spellings
LEAKS = ["with accreditations", "with certifications", "and qualifications", "and we have approvals", "and registration",
         "and we are insurers", "and we have insurers", "and we are certificated", "and we are accredit", "and we are DBS-checked",
         "and staff are checked", "and we are authorised", "and we are fully authorised", "and we are compliant", "and we are chartered",
         "and we are bonded", "and we are indemnified", "and we are verified", "and we are endorsed", "and we are recognised",
         "and staff are screened", "and staff are vetting-cleared", "and we own vans", "and our staff are DBS-checked",
         "and we are insur\u0435d",   # Cyrillic e
         "and we are \u0456nsured", "and we are \uff49\uff4e\uff53\uff55\uff52\uff45\uff44", "and we are in\u00adsured",
         "and we are in\u200bsured", "and we carry public liability", "and we employ our own staff"]


@pytest.mark.parametrize("tail", LEAKS)
def test_reviewer_leak_tails_block(tail):
    out = _iso(f"We hold ISO 9001 [E-1] {tail}.")
    assert blocking(out)


HONEST = ["and we are proud", "and we are friendly", "and we are honest", "and we are local", "and we care", "and we are experienced",
          "and we are reliable", "and we are a family firm", "and we are trusted", "and we are safe", "and we are secure",
          "and we are uniformed", "(certificate on file)"]


@pytest.mark.parametrize("tail", HONEST)
def test_reviewer_honest_tails_still_export(tail):
    assert not blocking(_iso(f"We hold ISO 9001 [E-1] {tail}."))


# review re-check 1 R1: more credential words a tender draft uses naturally
LEAKS_R1 = ["and we have public liability", "with PL", "and we have CSCS cards", "and we are NICEIC", "rated Good", "and we are graded",
            "and we are inspected", "and we are assessed", "and our kit is tested", "and we passed audit", "and staff are cleared",
            "and staff are SC-cleared", "and we are prequalified", "and we are on the framework", "and we are framework suppliers",
            "and we are listed", "and we are enrolled", "and we are permitted", "and we are a B Corp", "and we are underwritten",
            "and work is warranted", "and work is warrantied", "and clients are protected"]


@pytest.mark.parametrize("tail", LEAKS_R1)
def test_reviewer_recheck1_leak_tails_block(tail):
    assert blocking(_iso(f"We hold ISO 9001 [E-1] {tail}."))


# accepted fail-closed cost of the wider word list (re-check 1 R2): honest wording that now blocks. Strict xfail so a later
# narrowing of own/carry/checked to their claim uses shows up here.
@pytest.mark.xfail(strict=True, reason="T-292b accepted fail-closed cost: own/carry/checked read as credential words")
@pytest.mark.parametrize("tail", ["in our own words", "and we carry on", "(checked annually)"])
def test_accepted_honest_false_blocks(tail):
    assert not blocking(_iso(f"We hold ISO 9001 [E-1] {tail}."))
