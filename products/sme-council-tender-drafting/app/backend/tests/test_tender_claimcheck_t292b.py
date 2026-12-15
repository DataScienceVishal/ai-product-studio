"""T-292b: T-310 S1 (second cap pass counts distinct spans) and S2 (boundary tests), plus the short-clause credential leak."""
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


import pytest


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
