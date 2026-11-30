"""T-229 slice 1: the shared citation parser, and the places that use it (gate, claim check, word count)."""
import pytest

from app.tender import cite, claimcheck as cc, draft as dr, gate
from app.tender.gate import export_allowed, reason_codes

from . import test_tender_gate as tg


@pytest.mark.parametrize("text,ids", [
    ("No citation here.", []),
    ("A fact [E-17].", [17]),
    ("A fact [E-17][E-4].", [17, 4]),
    ("A fact [E-17,E-4].", [17, 4]),
    ("A fact [E-17, E-4].", [17, 4]),
    ("A fact [E-17; E-4].", [17, 4]),
    ("A fact [E-17 ;E-4 , E-9].", [17, 4, 9]),
    ("A fact [E-17, 4].", [17, 4]),            # the E- prefix is optional after the first id
    ("A fact [ E-17 , E-4 ].", [17, 4]),
    ("A [E-3] then [E-1,E-3] then [E-2].", [3, 1, 2]),  # order of first appearance, each id once
    ("A fact [E-]. Another [E-1,]. Another [E-1,,2]. Another [E-1 E-2].", []),  # malformed: not citations
    ("A fact [4]. [E1]. [e-1]. [E-1.", []),
    ("Gap [NEEDS FIRM INPUT: what is missing] [E-5].", [5]),
])
def test_cited_ids(text, ids):
    assert cite.cited_ids(text) == ids


def test_malformed_bracket_is_left_in_place_and_valid_one_is_stripped():
    assert cite.strip_cites("a [E-1,] b [E-1; E-2] c") == "a [E-1,] b   c"
    assert cite.strip_cites("a [E-1, E-2]", "") == "a "


def test_ids_not_in_the_retrieved_set_are_reported_as_outside():
    cited, outside, gaps = dr.analyse("One [E-17,E-4]. Two [E-17; E-99].", {17, 4})
    assert cited == [4, 17] and outside == [99] and gaps == 0


def test_word_count_ignores_every_citation_form():
    base = "We hold ISO 9001 certification"
    n = dr.count_words(base)
    for tail in ("[E-1]", "[E-1,E-2]", "[E-1, E-2]", "[E-1; E-2]"):
        assert dr.count_words(f"{base} {tail}") == n == gate.count_words(f"{base} {tail}")


def test_a_trailing_multi_id_citation_stays_with_its_sentence():
    assert dr.split_sentences("We hold ISO 9001. [E-1,E-2] We deliver 40 schools [E-3].") == [
        "We hold ISO 9001. [E-1,E-2]", "We deliver 40 schools [E-3]."]
    text = "We hold ISO 9001. [E-1; E-2] Next."
    assert [text[a:b] for a, b in cc.sentence_spans(text)] == ["We hold ISO 9001. [E-1; E-2]", "Next."]


# ---------- gate: fail closed on a multi-id bracket ----------

CLEAN = {"verdict": "supported", "limit": None, "old_bad": False, "unchecked_draft": False, "stale_check": False,
         "no_draft": False, "deleted": None, "req_added": False, "digest_bad": False, "no_signoff": False,
         "stale_statement": False, "unconfirmed": False}


def gate_result(monkeypatch, text, live, limit=None):
    monkeypatch.setattr(tg, "TEXT", text)
    pack, reqs, drafts, claims, so, _ = tg.build(dict(CLEAN, limit=limit))
    ok, reasons = export_allowed(pack, reqs, drafts, claims, so, live, gate.STATEMENT_VERSION)
    return ok, reason_codes(reasons)


def answer(form):
    return f"We hold ISO 9001 certification across all sites {form}. Our teams are trained to BICSc standards."


@pytest.mark.parametrize("form", ["[E-3,E-4]", "[E-3, E-4]", "[E-3; E-4]"])
def test_multi_id_bracket_with_all_ids_live_passes(monkeypatch, form):
    ok, codes = gate_result(monkeypatch, answer(form), {3, 4})
    assert ok and codes == set()


@pytest.mark.parametrize("form", ["[E-3,E-99]", "[E-3, E-99]", "[E-3; E-99]", "[E-99,E-3]"])
def test_multi_id_bracket_with_one_unknown_id_blocks(monkeypatch, form):
    ok, codes = gate_result(monkeypatch, answer(form), {3, 4})
    assert not ok and "evidence_removed" in codes


def test_multi_id_bracket_with_a_removed_id_blocks(monkeypatch):
    ok, codes = gate_result(monkeypatch, answer("[E-3,E-4]"), {3})
    assert not ok and "evidence_removed" in codes


def test_multi_id_brackets_do_not_count_toward_the_word_limit(monkeypatch):
    text = "We hold ISO 9001 certification across all sites [E-3, E-4]. Our teams are trained to BICSc standards [E-3;E-4]."
    ok, codes = gate_result(monkeypatch, text, {3, 4}, limit=15)  # 15 words without the brackets
    assert ok, codes
    ok, codes = gate_result(monkeypatch, text, {3, 4}, limit=14)
    assert not ok and "over_limit" in codes


# ---------- claim check: multi-id bracket ----------

DRAFT = "We hold ISO 9001 certification and have delivered 40 schools since 2019 [E-1, E-2]."
PASSAGES = {1: "We hold ISO 9001 certification across all sites.", 2: "We have delivered 40 schools since 2019."}
SPAN = "We hold ISO 9001 certification and have delivered 40 schools since 2019"


def _claim(cited, quote="We hold ISO 9001 certification", verdict="supported"):
    return cc.ClaimItem(span=SPAN, kind="factual", cited_ids=cited, verdict=verdict, evidence_quote=quote, reason=None)


def test_claim_in_a_multi_id_sentence_counts_as_cited():
    # rule 5 ("cites no evidence in its own sentence") must not fire: the sentence has a bracket with two ids
    d = "We hold ISO 9001 certification across all sites [E-1, E-2]."
    c = cc.ClaimItem(span="We hold ISO 9001 certification across all sites", kind="factual", cited_ids=[1, 2],
                     verdict="supported", evidence_quote="We hold ISO 9001 certification across all sites", reason=None)
    out = cc.apply_rules(d, [c], PASSAGES, set())
    assert out[0].verdict == "supported" and out[0].cited_ids == [1, 2]


def test_multi_id_sentence_with_an_outside_id_is_unsupported():
    d = "We hold ISO 9001 certification and have delivered 40 schools since 2019 [E-1; E-999]."
    out = cc.apply_rules(d, [_claim([1, 999])], {1: PASSAGES[1]}, {999})
    assert out[0].verdict == "unsupported" and "not retrieved" in out[0].reason


def test_multi_id_sentence_whose_quote_is_in_no_cited_passage_is_unsupported():
    out = cc.apply_rules(DRAFT, [_claim([1, 2], quote="a quote that is nowhere")], PASSAGES, set())
    assert out[0].verdict == "unsupported"


def test_unchecked_sentence_carries_every_id_of_a_multi_id_bracket():
    out = cc.apply_rules(DRAFT, [], PASSAGES, set())
    assert [c.verdict for c in out] == ["unchecked"] and out[0].cited_ids == [1, 2]


def test_fact_triggers_ignore_the_ids_of_a_multi_id_bracket():
    text = "Plain words [E-12, E-34]."
    assert cc.fact_triggers(text, 0, len(text)) == []


@pytest.mark.parametrize("form", ["[E-99, junk]", "[E-3,E-99,]", "[E-3, E-4, and E-99]", "[E-99, [E-3]]", "[E-3, E-99", "E-99"])
def test_gate_blocks_malformed_or_nested_brackets_with_an_unknown_id(monkeypatch, form):
    """T-229 C1: fail closed. Any E-<digits> token in the text must be live, even when the bracket is not well formed."""
    ok, codes = gate_result(monkeypatch, f"Our teams are trained {form}. Our staff are friendly.", {3, 4})
    assert not ok and "evidence_removed" in codes


@pytest.mark.parametrize("form", ["[E-2147483648]", "[E-99999999999, junk]", "[E-3, E-99999999999]", "E-2147483648",
                                  "[E-3, E-99999999999999999999]", "[E-3, 2147483648]"])
def test_gate_blocks_oversize_ids(monkeypatch, form):
    """T-256 C1: an id above int32 names no live passage, so the gate blocks it (it never reaches SQL)."""
    ok, codes = gate_result(monkeypatch, f"Our teams are trained {form}. Our staff are friendly.", {3, 4})
    assert not ok and "bad_citation" in codes  # T-253: its own reason, not evidence_removed with a made-up number


@pytest.mark.parametrize("form", ["[E-3, junk]", "[E-3,E-4,]", "[E-3, E-4, and E-4]", "[E-4, [E-3]]"])
def test_gate_passes_malformed_brackets_whose_ids_are_all_live(monkeypatch, form):
    ok, codes = gate_result(monkeypatch, f"Our teams are trained {form}. Our staff are friendly.", {3, 4})
    assert ok, codes


def test_ids_are_ascii_digits_only():
    assert cite.mentioned_ids("[E-\u0663] [E-12] E-7") == {12, 7}
    assert cite.cited_ids("[E-\u0663]") == []
