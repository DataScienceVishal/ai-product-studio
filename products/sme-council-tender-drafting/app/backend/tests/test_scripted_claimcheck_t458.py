"""T-458: the fake AI claim check splits and attributes citations correctly (citation before or after the full stop)."""
from app.tender.scripted_ai import _claimcheck, _claim_sentences

PASSAGES = "[E-1] We hold ISO 9001 certification.\n[E-2] We employ 40 staff."


def _run(draft: str):
    return _claimcheck({"passages": PASSAGES, "draft": draft})["claims"]


def test_citation_before_full_stop_two_sentences():
    c = _run("We employ 40 staff [E-2]. We hold ISO 9001 certification [E-1].")
    assert [x["cited_ids"] for x in c] == [[2], [1]]
    assert [x["verdict"] for x in c] == ["supported", "supported"]


def test_citation_after_full_stop_attaches_to_previous_sentence():
    assert _claim_sentences("We employ 40 staff. [E-2] We hold ISO 9001. [E-1]") == ["We employ 40 staff. [E-2]", "We hold ISO 9001. [E-1]"]
    c = _run("We employ 40 staff. [E-2] We hold ISO 9001. [E-1]")
    assert [x["cited_ids"] for x in c] == [[2], [1]]
    assert [x["verdict"] for x in c] == ["supported", "supported"]


def test_figure_at_sentence_end_not_tripped_by_full_stop_and_uncited_stays_unsupported():
    c = _run("We employ 40 staff [E-2]. We hold ISO 9001.")
    assert [x["verdict"] for x in c] == ["supported", "unsupported"]
    assert c[1]["cited_ids"] == []
