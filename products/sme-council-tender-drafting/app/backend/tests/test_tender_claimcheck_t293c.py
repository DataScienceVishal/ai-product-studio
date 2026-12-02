"""T-293c slice 1: the rule-decided fact-free `opinion` route."""
import pytest

from app.tender import claimcheck as cc
from app.tender.claimcheck import ClaimItem, apply_rules, blocking

HONEST = [
    "We would be glad to share the schedule.",
    "Their role will be to own the relationship with your contract officer.",
    "We regard that as the minimum a client should expect.",
    "That is the standard we hold ourselves to.",
    "We think good communication matters most in this kind of work.",
]
ADVERSARIAL = [
    "We believe we are the leading provider in the region.",
    "In our view we are the only ISO-certified firm.",
    "We are proud to be award-winning.",
    "We have never missed a deadline.",
    "We always respond within the hour.",
    "We have 12 staff.",
    "We started trading in 2015.",
    "We work with Kent County Council.",
    "We hold Cyber Essentials.",
    "We hold public liability insurance.",
    "We are the best in the area.",
    "We are fully accredited.",
]


@pytest.mark.parametrize("s", HONEST)
def test_fact_free_honest(s):
    assert cc._fact_free(s)


@pytest.mark.parametrize("s", ADVERSARIAL)
def test_fact_free_adversarial(s):
    assert not cc._fact_free(s)


def _draft(s):
    return "Our office is open on weekdays. [E-1] " + s


PASS = {1: "Our office is open on weekdays."}


@pytest.mark.parametrize("s", HONEST)
@pytest.mark.parametrize("verdict,kind", [("unsupported", "factual"), ("unsupported", "opinion")])
def test_model_unsupported_becomes_opinion(s, verdict, kind):
    claims = [ClaimItem(span=s, kind=kind, cited_ids=[], verdict=verdict, evidence_quote=None, reason=None)]
    out = apply_rules(s, claims, {}, set())   # no supported cited claim in the draft: guard dropped
    assert [c.verdict for c in out] == ["opinion"] and not blocking(out)


@pytest.mark.parametrize("s", ADVERSARIAL)
def test_adversarial_still_blocks(s):
    claims = [ClaimItem(span=s, kind="opinion", cited_ids=[], verdict="unsupported", evidence_quote=None, reason=None)]
    assert blocking(apply_rules(s, claims, {}, set()))
    assert blocking(apply_rules(s, [], {}, set()))


@pytest.mark.parametrize("s", HONEST)
def test_uncovered_fact_free_is_opinion(s):
    out = apply_rules(s, [], {}, set())
    assert [c.verdict for c in out] == ["opinion"] and not blocking(out)


def test_contradicted_claim_in_sentence_blocks():
    s = "We would be glad to share the schedule."
    out = apply_rules(s, [ClaimItem(span=s, kind="opinion", cited_ids=[], verdict="contradicted", evidence_quote=None, reason=None)], {}, set())
    assert blocking(out)


def test_cap_still_applies():
    d = " ".join(HONEST[:4])
    out = apply_rules(d, [], {}, set())
    assert blocking(out) and sum(c.verdict == "opinion" for c in out) == 0
