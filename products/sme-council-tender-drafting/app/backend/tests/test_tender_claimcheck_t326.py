"""T-326: purpose phrases the cue lists miss. Cases are written from the failure class, not copied from the L4 rows."""
import pytest

from app.tender import claimcheck as cc

EV = ("# Fleet\n- Spare vans are kept at the depot. The fleet manager inspects vans weekly.\n"
      "- Quality: the Quality Manager attends monthly meetings. A monthly outcomes report is sent to clients.")


def f(span, ev=EV, scope=None):
    return cc.purpose_phrase_missing(span, ev, scope if scope is not None else ev)


@pytest.mark.parametrize("span", [
    "Spare vans are kept at the depot for emergency backup. [E-1]",              # C1: for <purpose>, words in no passage
    "Vans are inspected weekly for compliance audits. [E-1]",
])
def test_for_purpose_with_novel_words_is_flagged(span):
    assert f(span)


def test_to_verb_with_clause_words_only_elsewhere_in_passage_is_flagged():
    # C2: "outcomes" and "report" are in the passage, but not in the sentence the quote came from
    scope = "The Quality Manager attends monthly meetings."
    assert f("The Quality Manager attends monthly meetings to review outcomes. [E-1]", scope=scope)


@pytest.mark.parametrize("span", [
    "Spare vans are kept at the depot for each contract. [E-1]",                  # determiner after for
    "Vans are inspected weekly for the council. [E-1]",
    "Spare vans are kept at the depot for three sites. [E-1]",
    "Spare vans are kept at the depot. [E-1]",                                    # no purpose at all
    "Spare vans are kept at the depot for 5 years. [E-1]",
])
def test_honest_phrases_pass(span):
    assert not f(span)


def test_to_verb_backed_by_the_quote_scope_passes():
    scope = "A monthly outcomes report is sent to clients."
    assert not f("A report is sent to clients to review outcomes. [E-1]", scope=scope)


def test_for_phrase_whose_words_are_in_the_passage_passes():
    assert not f("Spare vans are kept at the depot for clients. [E-1]")


def test_apply_rules_downgrades_added_purpose_and_off_switch_restores(monkeypatch):
    draft = "Spare vans are kept at the depot for emergency backup. [E-1]"
    item = cc.ClaimItem(span=draft, kind="factual", cited_ids=[1], verdict="supported",
                        evidence_quote="Spare vans are kept at the depot.", reason="r")
    out = cc.apply_rules(draft, [item], {1: EV}, set())
    assert [c.verdict for c in out] == ["unsupported"]
    monkeypatch.setattr(cc, "PURPOSE_PHRASE_RULE", False)
    assert [c.verdict for c in cc.apply_rules(draft, [item], {1: EV}, set())] == ["supported"]


def test_long_adversarial_span_is_fast():
    import time
    span = "Vans are kept for " + "x " * 15000 + "."
    t = time.process_time()
    f(span)
    f("to review " * 5000)
    assert time.process_time() - t < 2.0
