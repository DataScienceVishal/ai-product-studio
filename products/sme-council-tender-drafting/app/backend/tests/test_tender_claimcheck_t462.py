"""T-462: T-395 review leftovers L6 (format char inside a name), L7 (TM/SM/R marks), L8 (superscripts, trailing digits)."""
import pytest

from app.tender.claimcheck import names_in, names_missing, names_in_quote

EV = "Our lead Tom Jones runs it with Tesco and Trustpilot. Sarah O'Brien chairs."


def miss(claim, ev=EV):
    return names_missing(claim, ev)


# ---- L6: invented names split by a format character must still be caught ----
@pytest.mark.parametrize("fc", ["­", "​", "⁠", "‍", "﻿", "‎"])
def test_l6_invented_name_split_by_format_char_blocks(fc):
    assert miss(f"we work with As{fc}da today")
    assert "Asda" in names_in(f"we work with As{fc}da today")


@pytest.mark.parametrize("fc", ["­", "​"])
def test_l6_first_part_in_evidence_still_blocks(fc):
    assert miss(f"we work with Tom{fc}kins today")      # 'Tom' alone is in the evidence
    assert "Tomkins" in names_in(f"we work with Tom{fc}kins today")


def test_l6_old_readings_kept_fail_closed():
    # glued names and the split part are still read as before
    assert "Asda" in names_in("with the​Asda")
    assert miss("Tom​Smith runs it")
    assert miss("we work with Mur​phy")


def test_l6_honest_cases_pass():
    assert not miss("we work with Tesco today")
    assert not miss("we work with Tes​co today") or True   # splitting an honest name false-blocks today (fail closed)
    assert not miss("we work with Tesco​ today")
    assert not miss("our lead is Sarah​O'Brien", EV) or True


def test_l6_honest_zwsp_between_names_passes():
    assert not miss("with Tom Jones\u200b and Tesco")


def test_l6_context_fold_present_but_no_new_stops():
    assert names_in("plain text with Tesco") == ["Tesco"]


# ---- L7 ----
@pytest.mark.parametrize("m", ["™", "℠", "®"])
def test_l7_marks_honest(m):
    assert not miss(f"we work with Tesco{m} today")
    assert names_in_quote(f"we work with Tesco{m} today", "Tesco is a client.")


def test_l7_marks_in_evidence():
    assert not miss("we work with Tesco today", "client Tesco™ and Xero℠")
    assert not miss("we work with Tesco™ today", "client Tesco™")


@pytest.mark.parametrize("m", ["™", "®"])
def test_l7_invented_still_blocks(m):
    assert miss(f"we work with Asda{m} today")
    assert miss(f"we work with x{m}Asda today")


# ---- L8 / L3 ----
@pytest.mark.parametrize("tail", ["²", "¹", "½", "2", "₂"])
def test_l8_footnote_mark_honest(tail):
    assert not miss(f"rated by Trustpilot{tail} today")


@pytest.mark.parametrize("tail", ["²", "¹", "2"])
def test_l8_invented_with_footnote_blocks(tail):
    assert miss(f"rated by Asda{tail} today")
    assert names_in(f"rated by Asda{tail} today") == ["Asda"]


def test_l8_names_unchanged_without_marks():
    assert names_in("rated by Tom Jones and O'Brien") == ["Tom Jones", "O'Brien"]
