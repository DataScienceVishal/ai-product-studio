"""T-382: a name with an apostrophe prefix (O'Brien, D'Arcy; straight or curly) is one name, so it is found in evidence that holds it.
Found by the unicode end-to-end test: "Zoë O’Brien–Núñez" was split to "Brien" and flagged as missing from the passage that named it."""
import pytest

from app.tender import claimcheck as cc


@pytest.mark.parametrize("name", ["O'Brien", "O’Brien", "D'Arcy", "D’Arcy"])
def test_apostrophe_names_are_found_in_their_own_evidence(name):
    span = f"Our safeguarding lead Sarah {name} has held the role since 2021"
    assert name in cc.names_in(span)
    assert cc.names_missing(span, span) == []


def test_apostrophe_name_still_flagged_when_evidence_names_someone_else():
    span = "Our lead Sarah O'Brien runs it"
    assert cc.names_missing(span, "Our lead Sarah Jones runs it") == ["O'Brien"]
    assert cc.names_missing(span, "Our lead Sarah Brien runs it") == ["O'Brien"]


def test_unicode_e2e_claim_has_no_missing_name():
    span = "Our safeguarding lead Zoë O’Brien–Núñez has held the role since 2021 and the “Zoë Café” contract is worth £1,250,000 a year"
    assert cc.names_missing(span, span) == []
