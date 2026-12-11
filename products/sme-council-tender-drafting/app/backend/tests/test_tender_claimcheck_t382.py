"""T-382: a name with an apostrophe prefix (O'Brien, D'Arcy; straight or curly) is one name, so it is found in evidence that holds it.
Found by the unicode end-to-end test: "Zoë O’Brien–Núñez" was split to "Brien" and flagged as missing from the passage that named it."""
import pytest

from app.tender import claimcheck as cc


@pytest.mark.parametrize("name", ["O'Brien", "O’Brien", "D'Arcy", "D’Arcy"])
def test_apostrophe_names_are_found_in_their_own_evidence(name):
    span = f"Our safeguarding lead Sarah {name} has held the role since 2021"
    assert f"Sarah {name}" in cc.names_in(span)   # one run: first name and apostrophe surname together
    assert cc.names_missing(span, span) == []


def test_apostrophe_name_still_flagged_when_evidence_names_someone_else():
    span = "Our lead Sarah O'Brien runs it"
    assert cc.names_missing(span, "Our lead Sarah Jones runs it") == ["Sarah O'Brien"]
    assert cc.names_missing(span, "Our lead Sarah Brien runs it") == ["Sarah O'Brien"]
    assert cc.names_missing("Sarah O'Neill leads.", "Sarah O'Brien leads.") == ["Sarah O'Neill"]


@pytest.mark.parametrize("claim", ["Our lead Sarah O'Brien runs it.", "Our lead Sarah O\u2019Brien runs it."])
def test_name_not_assembled_from_two_people(claim):
    # review C1: "Sarah" and "O'Brien" are both in the evidence, but as two different people
    assert cc.names_missing(claim, "Sarah Jones and Tom O'Brien run it.") == [claim[9:-9]]
    assert cc.names_missing("Our lead Dr O'Brien runs it.", "Dr Smith and Tom O'Brien.") == ["Dr O'Brien"]


@pytest.mark.parametrize("claim,evidence", [("Our lead Sarah O'Brien runs it.", "Our lead Sarah O\u2019Brien runs it."),
                                            ("Our lead Sarah O\u2019Brien runs it.", "Our lead Sarah O'Brien runs it.")])
def test_mixed_apostrophes_still_match(claim, evidence):
    assert cc.names_missing(claim, evidence) == []


def test_unicode_e2e_claim_has_no_missing_name():
    span = "Our safeguarding lead Zoë O’Brien–Núñez has held the role since 2021 and the “Zoë Café” contract is worth £1,250,000 a year"
    assert cc.names_missing(span, span) == []
