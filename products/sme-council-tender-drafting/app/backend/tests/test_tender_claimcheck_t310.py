"""T-310 (salvaged from T-308 review C4, security M1/L1): the opinion cap counts every occurrence, and the opinion shape checks
normalise (NFKC, NBSP -> space, ASCII fold) so lookalike characters cannot slip a sentence through the allowlist."""
import pytest

from app.tender.claimcheck import ClaimItem, apply_rules, blocking

EV = {4: "We log every complaint within 1 working day and acknowledge it within 1 working day."}
SUP = ClaimItem(span="We log every complaint within 1 working day and acknowledge it within 1 working day [E-4]", kind="factual",
                cited_ids=[4], verdict="supported", evidence_quote="We log every complaint within 1 working day", reason=None)


def _op(s, verdict="unsupported"):
    return ClaimItem(span=s, kind="opinion", cited_ids=[], verdict=verdict, evidence_quote=None, reason=None)


def test_repeated_listed_opinion_counts_every_occurrence():
    rep = "We care about quality."
    d = " ".join([SUP.span + ".", rep, rep, rep, rep, rep])     # 5 opinion sentences in 6, limit 1
    assert blocking(apply_rules(d, [SUP, _op(rep)], EV, set()))


def test_repeated_opinion_mixed_with_other_opinions_blocks():
    rep = "We care about quality."
    d = " ".join([SUP.span + ".", rep, rep, rep, "We take pride in our work.", "We believe in a friendly approach."])
    assert blocking(apply_rules(d, [SUP, _op(rep)], EV, set()))


def test_repeated_unlisted_opinion_blocks():
    rep = "We care about quality."
    d = " ".join([SUP.span + ".", rep, rep, rep, rep, rep])
    assert blocking(apply_rules(d, [SUP], EV, set()))


def test_one_opinion_still_passes():
    out = apply_rules(SUP.span + ". We care about quality. " + SUP.span + ". " + SUP.span + ".", [SUP, _op("We care about quality.")], EV, set())
    assert not blocking(out)


@pytest.mark.parametrize("s", [
    "We care about quality in all we do.",                # NBSP
    "We cаre about quality.",                              # Cyrillic a
    "We care about quаlity.",
    "Ｗe care about quality.",                              # fullwidth W
    "We care about quality​.",                             # zero width space
    "We care about ① quality.",
    "We care about \u017fervice.",
    "We care about \u212aind work.",
])
def test_lookalike_variants_never_become_opinions(s):
    assert blocking(apply_rules(s, [], {}, set()))
    assert blocking(apply_rules(s, [_op(s)], {}, set()))
    assert blocking(apply_rules(SUP.span + ". " + s, [SUP, _op(s)], EV, set()))


def test_mixed_listed_repeats_and_unlisted_opinions_count_every_occurrence():
    """T-308 C4 on main: the second (unlisted) cap pass counted a listed claim once however often it repeats."""
    rep = "We care about quality."
    facts = [SUP.span + "."] * 7
    d = " ".join(facts + [rep, rep, rep, "We take pride in our work.", "We believe in a friendly approach."])
    # 12 sentences, limit 3; 3 listed repeats + 2 unlisted = 5 opinion sentences
    assert blocking(apply_rules(d, [SUP, _op(rep)], EV, set()))
