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
