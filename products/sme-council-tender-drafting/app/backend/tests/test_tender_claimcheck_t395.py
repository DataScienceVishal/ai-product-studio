"""T-395: names_in follow-ups from the T-382 review (S1, S2) and security review (P1, P5)."""
import pytest

from app.tender import claimcheck as cc


# ---- S1 / P5: a possessive on the evidence side holds the honest name ----
@pytest.mark.parametrize("claim,evidence", [
    ("Our lead Sarah O'Brien runs it.", "Run by O'Brien's team and Sarah O'Brien."),
    ("The service is Run by O'Brien.", "Run by O'Brien's team."),
    ("We supply Tesco stores.", "We supply Tesco's stores."),
    ("We supply Tesco stores.", "We supply Tesco’s stores."),
    ("Run by O’Brien.", "Run by O’Brien’s team."),
])
def test_possessive_evidence_holds_the_honest_name(claim, evidence):
    assert cc.names_missing(claim, evidence) == []


def test_invented_name_still_blocks_against_possessive_evidence():
    assert cc.names_missing("Run by Murphy.", "Run by O'Brien's team.") == ["Murphy"]
    assert cc.names_missing("We supply Asda stores.", "We supply Tesco's stores.") == ["Asda"]
    assert cc.names_missing("Our lead Sarah O'Neill runs it.", "Our lead Sarah O'Brien's team runs it.") == ["Sarah O'Neill"]


def test_claim_side_possessive_unchanged():
    assert cc.names_missing("We supply Tesco's stores.", "We supply Tesco stores.") == []
    assert cc.names_missing("We supply Asda's stores.", "We supply Tesco stores.") == ["Asda"]


# ---- S2 / P1: names with non-ASCII letters are extracted, so an invented one blocks ----
@pytest.mark.parametrize("name", ["Zoë Núñez", "Zoë O'Brien", "L'Oréal", "Sarah OʼBrien", "Émile Zola", "Łukasz Nowak"])
def test_unicode_name_is_extracted_and_found_in_own_evidence(name):
    span = f"Our lead is {name} and the contract runs on"
    assert any(name.replace("ʼ", "'") in n for n in cc.names_in(span))
    assert cc.names_missing(span, span) == []


@pytest.mark.parametrize("claim", ["Our lead Zoë Núñez runs it.", "We supply L'Oréal stores.", "Sarah OʼBrien leads the team.",
                                   "Our lead Sarah O'Вrien runs it."])   # last: Cyrillic capital Ve inside a Latin name
def test_invented_unicode_name_blocks(claim):
    assert cc.names_missing(claim, "Our lead Tom Jones runs it with Tesco.") != []


def test_apostrophe_variants_unified_across_sides():
    assert cc.names_missing("Sarah OʼBrien leads.", "Sarah O'Brien leads.") == []
    assert cc.names_missing("Sarah O'Brien leads.", "Sarah OʼBrien leads.") == []
    assert cc.names_missing("Sarah O’Brien leads.", "Sarah OʼBrien leads.") == []


def test_homoglyph_name_not_in_evidence_blocks_even_with_latin_twin_present():
    # a look-alike letter makes a different token: it must not be read as the honest Latin name
    assert cc.names_missing("Our lead Sarah O'Вrien runs it.", "Our lead Sarah O'Brien runs it.") != []


def test_accent_difference_is_not_a_new_name():
    assert cc.names_missing("Our lead Zoë Núñez runs it.", "Our lead Zoe Nunez runs it.") == []


# ---- round 2 (review C1): a format character must never hide a name or split an honest one ----
@pytest.mark.parametrize("claim", ["We supply the​Asda stores.", "We work with⁠Asda stores.", "We supply 2​Asda stores.",
                                   "We supply x™Asda stores."])
def test_glued_name_is_still_checked(claim):
    assert "Asda" in " ".join(cc.names_in(claim))
    assert cc.names_missing(claim, "We supply Tesco stores.") != []


def test_zwsp_between_names_is_not_a_false_block():
    assert cc.names_missing("Sarah​O'Brien leads.", "Sarah O'Brien leads.") == []


def test_u2018_apostrophe_prefix():
    assert cc.names_missing("Sarah O‘Brien leads.", "Sarah O'Brien leads.") == []
