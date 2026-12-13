"""T-458/T-459/T-460: the fake AI claim check and draft split sentences and attribute citations correctly.
Driven through ScriptedFakeAI.complete(), with prompts built by the real llm.build_user."""
import json

from app.tender import llm
from app.tender.scripted_ai import ScriptedFakeAI

PASSAGES = "[E-1] We hold ISO 9001 certification.\n[E-2] We employ 40 staff.\n[E-3] Our Leeds office, e.g. in Ltd. premises, has 12 desks."
SCHEMA = {"title": "ClaimcheckOutput"}


def _run(draft: str, passages: str = PASSAGES) -> list[dict]:
    user = llm.build_user({"passages": passages, "draft": draft}, "ab12cd34")
    return json.loads(ScriptedFakeAI().complete("sys", user, json_schema=SCHEMA).text)["claims"]


def _ids(claims):
    return [c["cited_ids"] for c in claims]


def _verdicts(claims):
    return [c["verdict"] for c in claims]


def test_citation_before_full_stop_two_sentences():
    c = _run("We employ 40 staff [E-2]. We hold ISO 9001 certification [E-1].")
    assert _ids(c) == [[2], [1]]
    assert _verdicts(c) == ["supported", "supported"]


def test_citation_after_full_stop_attaches_to_previous_sentence():
    c = _run("We employ 40 staff. [E-2] We hold ISO 9001. [E-1]")
    assert len(c) == 2
    assert _ids(c) == [[2], [1]]
    assert _verdicts(c) == ["supported", "supported"]
    assert [x["span"] for x in c] == ["We employ 40 staff.", "We hold ISO 9001."]


def test_figure_at_sentence_end_not_tripped_by_full_stop_and_uncited_stays_unsupported():
    c = _run("We employ 40 staff [E-2]. We hold ISO 9001.")
    assert _verdicts(c) == ["supported", "unsupported"]
    assert c[1]["cited_ids"] == []


def test_leading_cite_reattaches_to_previous_sentence_even_when_it_has_its_own_cite():
    """cite.LEAD rule: 'A [E-1]. [E-2] B.' gives A both ids; B is left uncited."""
    c = _run("We employ 40 staff [E-2]. [E-1] We hold ISO 9001.")
    assert len(c) == 2
    assert _ids(c) == [[2, 1], []]
    assert _verdicts(c) == ["supported", "unsupported"]


def test_abbreviations_do_not_split_a_cited_sentence():
    # "e.g." and "Ltd." inside one sentence: previously the first half was uncited and flagged unsupported
    c = _run("Our Leeds office, e.g. in Ltd. premises, has 12 desks [E-3].")
    assert len(c) == 1
    assert _ids(c) == [[3]]
    assert _verdicts(c) == ["supported"]


def test_more_abbreviations_stay_in_one_sentence():
    passages = "[E-1] We employ approx. 40 staff in No. 5 Road, i.e. Leeds."
    c = _run("We employ approx. 40 staff in No. 5 Road, i.e. Leeds [E-1].", passages)
    assert len(c) == 1 and c[0]["verdict"] == "supported"


def test_real_sentence_end_still_splits():
    c = _run("We employ 40 staff [E-2]. Our Leeds office has 12 desks [E-3].")
    assert len(c) == 2
    # a sentence that ends with an abbreviation-free full stop followed by a capital is a boundary; so is "Ltd." before a capital
    c = _run("We trade as Foo Ltd. We employ 40 staff [E-2].")
    assert len(c) == 2


def test_fake_draft_uses_same_sentence_split_and_keeps_abbreviations_intact():
    """_sentences also feeds the fake draft heuristic (_draft takes the first sentence of each passage)."""
    passages = ("[E-1] Our Leeds office, e.g. in Ltd. premises, has 12 desks. We hold ISO 9001.\n"
                "[E-2] We employ approx. 40 staff in the region. We trade as Foo Ltd.")
    user = llm.build_user({"passages": passages}, "ab12cd34")
    out = json.loads(ScriptedFakeAI().complete("sys", user, json_schema={"title": "DraftOutput"}).text)
    assert out["answer"] == ("Our Leeds office, e.g. in Ltd. premises, has 12 desks. [E-1] "
                             "We employ approx. 40 staff in the region. [E-2]")
    assert out["used_ids"] == [1, 2]
