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
    assert not miss("we work with Tesco\u200b today")
    assert not miss("our lead is Sarah\u200bO'Brien", EV)


def test_l6_split_honest_name_still_false_blocks_closed():
    assert miss("we work with Tes\u200bco today")      # fails closed, same as main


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


# ---- review M1: No characters and marks INSIDE a name must still block (they block on main) ----
@pytest.mark.parametrize("name", ["Tom\u00b2kins", "As\u00b2da", "Tom\u00bdkins", "Tom\u2460kins", "Tom\u2070kins", "Tom\u2081kins",
                                  "Tom\u2122kins", "As\u2122da", "Tom Jones\u00b2kins", "Tom Jones\u2122kins", "Tom\u00b2son Jones",
                                  "Tom\U00010107kins"])
def test_m1_split_by_no_or_mark_blocks(name):
    assert miss(f"we work with {name} today")


def test_m1_other_caps_run_sites_keep_triggering():
    from app.tender.claimcheck import _CAPS_RUN
    for sent in ("We partner with Tom\u00b2son Jones.", "We value Ab\u00b9c Defg.", "We value Tom\u00bd Jones.", "We partner with Tom Jones\u00b2kins."):
        assert _CAPS_RUN.search(sent), sent


def test_m1_honest_trailing_marks_still_pass():
    assert not miss("we work with Tom Jones\u00b2 today")
    assert not miss("we work with Trustpilot\u00b2 today")
    assert not miss("we work with Tesco\u2122 today")


# ---- review S1 / M2 ----
@pytest.mark.parametrize("seq", ["\u00ad\u200b", "\u200b\u200b\u00ad", "\u200b\u2060\u200d"])
def test_s1_run_of_format_chars_blocks(seq):
    assert miss(f"we work with Tom{seq}kins today")
    assert "Tomkins" in names_in(f"we work with Tom{seq}kins today")


def test_m2_long_runs_are_linear():
    # A guard against quadratic blow-ups, not a speed test: each input takes under 1 s on a dev box and about
    # 3.3 s on a GitHub runner (the old 3 s bound failed CI twice, T-504), while a quadratic scan of these
    # 90-100k-character inputs would take minutes. 15 s keeps that margin on slow runners.
    import time
    for text in ("\u200b" * 100_000, "a" + "\u200b" * 100_000, "Ab\u200b" * 30_000, "Ab\u00b2" * 30_000):
        t = time.perf_counter()
        names_missing(text, EV)
        assert time.perf_counter() - t < 15


# ---- M3 (review re-check 1): No characters / (TM) before an upper-case letter or between capitalised words must not hide an invented name ----
@pytest.mark.parametrize("name", [
    "Tom²Smith", "Tom¹Kins", "Tom½Kins", "Tom①Kins", "Tom\U00010107Kins", "Tom²³Kins",
    "Sarah² Jones", "Sarah²Jones", "Sarah²​Jones", "Tesco² Trustpilot", "Jones² Tesco",
    "Tom™Smith", "Tom ™Kins", "Tom™­Kins",
])
def test_m3_junk_before_capital_still_blocks(name):
    assert miss(f"We work with {name} today.")


def test_m3_honest_fixes_stay_fixed():
    assert not miss("We work with Tom² Jones today.")
    assert not miss("We work with Tesco™ today.")
    assert not miss("We work with Trustpilot² today.")


def test_m3_uncovered_invented_covered_sentence_path():
    from app.tender.claimcheck import _uncovered_invented
    for junk in ("\u00b2", "\u00bd", "\u00b9"):
        c = f"T{junk}\u200bomkins"
        d = f"We partner with Tom Jones {c} now."
        i = d.index(c)
        assert _uncovered_invented(d, 0, len(d), [(i, i + len(c))], EV), junk


def test_m3_fragment_split_by_mark_and_space_blocks():
    for t in ("T² omkins", "S™ arah Jones", "A² sda", "Tom Jones T™ omkins"):
        assert miss(f"We work with {t} today."), t


def test_m3_timing_linear():
    import time
    def run(n):
        t = time.perf_counter()
        miss("Tom² " * (n // 6) + "Smith² " * 0 + "A² " * (n // 3))
        names_missing("T²​" * (n // 3), EV)
        return time.perf_counter() - t
    run(2000)
    a = min(run(16000) for _ in range(3)); b = min(run(64000) for _ in range(3))
    assert b / max(a, 1e-4) < 8


# ---- M4 (review re-check 2): a combining mark after a No/(TM) run must not split an invented name ----
_M4_BLOCK = [
    "Tom²͏kins", "Tom²️kins", "Tom™️kins", "Tom™́kins", "Tom²́kins",
    "Tom²̶kins", "Tom²⃞kins", "Tom²​́kins", "As²́da", "As²͏da", "A²́sda",
    "Tom S²́mith", "Tom S²͏mith", "O'N²́eill", "N²́úñez", "Tesco E²́xtra",
    "S™́arah Jones",
]


@pytest.mark.parametrize("x", _M4_BLOCK)
def test_m4_combining_mark_after_junk_blocks(x):
    assert miss(f"We work with {x} today."), x


def test_m4_uncovered_invented_path():
    from app.tender.claimcheck import _uncovered_invented
    for c in ("T\u00b2\u0301omkins", "T\u00b2\u034fomkins", "T\u00b2\ufe0fomkins"):
        d = f"We work with Tom Jones {c} today."
        i = d.index(c)
        assert _uncovered_invented(d, 0, len(d), [(i, i + len(c))], EV), c
    d = "We work with Tom Jones T²́omkins today."
    i = d.index("T²")
    assert _uncovered_invented(d, 0, len(d), [(i, i + 2)], EV)


def test_m4_honest_cases_still_pass():
    assert not miss("We work with Tesco™ today.")
    assert not miss("We work with Trustpilot² today.")
    ev = "Our lead José and Zoë chair it. Tesco is a client."
    evd = "Our lead José and Zoë chair it. Tesco is a client."
    for e in (ev, evd):
        assert not names_missing("We work with José and Zoë and Tesco™ today.", e)
        assert not names_missing("We work with José and Zoë today.", e)


# ---- M5 (review re-check 3): a combining mark before TM/SM/superscripts splits an invented name; S9: pin the walk-backs ----
_CGJ, _VS16, _VS15, _VS17, _ACUTE = "͏", "️", "︎", "\U000e0100", "́"
_M5_BLOCK = [
    f"Tom{_CGJ}™kins", f"Tom{_VS16}™kins", f"Tom{_VS15}™kins", f"Tom{_VS17}™kins", "Toḿ™kins", "Tom̶™kins",
    "Tom⃞™kins", "Tom̈™kins", "Tom̀™kins", f"Tom{_CGJ}℠kins", f"Tom{_VS16}℠kins", f"Tom{_CGJ}™{_CGJ}kins",
    f"S{_CGJ}™arah Jones", f"Tom{_CGJ}²kins", f"Tom{_CGJ}½kins", f"Tom{_CGJ}¹kins", f"Tom{_CGJ}®kins", "Toḿ²kins",
    "Toḿ®kins", f"Tom{_CGJ}kins",
]


@pytest.mark.parametrize("x", _M5_BLOCK)
def test_m5_mark_before_junk_blocks(x):
    assert miss(f"We work with {x} today."), x


def test_m5_honest_cases_pass():
    for t in ("Tesco™", f"Tesco™{_VS16}", f"Tesco™{_VS15}", "Trustpilot²", f"Trustpilot²{_CGJ}", "Tesco®́", f"Tesco{_VS16}™"):
        assert not miss(f"We work with {t} today."), t
    ev = "Our lead Zoë and Núñez and Sarah O'Brien's team chair it. Tesco is a client."
    evd = ev.replace("ë", "ë")
    for e in (ev, evd):
        for t in ("Zoë", "Núñez", "O'Brien's", "Zoë™"):
            assert not names_missing(f"We work with {t} today.", e), (t, e == evd)
    assert not names_missing("We work with Zoë today.", ev)


_S9 = ["T²͏ omkins", "T²́ omkins", "A²͏ sda"]


@pytest.mark.parametrize("x", _S9)
def test_s9_fragment_plus_mark_blocks_both_paths(x):
    from app.tender.claimcheck import _uncovered_invented
    assert miss(f"We work with {x} today."), x
    d = f"We work with Tom Jones {x} today."
    i = d.index(x)
    assert _uncovered_invented(d, 0, len(d), [(i, i + 2)], EV), x


def test_s9_ends_in_junk_walkback_is_load_bearing(monkeypatch):
    from app.tender import claimcheck as cc
    x = "T²\u0301 omkins"
    d = f"We work with Tom Jones {x} today."
    i = d.index(x)
    assert cc._uncovered_invented(d, 0, len(d), [(i, i + 2)], EV)
    monkeypatch.setattr(cc, "_ends_in_junk", lambda s, i: bool(i > 0 and cc._JUNK_CH.fullmatch(s[i - 1])))
    assert not cc._uncovered_invented(d, 0, len(d), [(i, i + 2)], EV)   # the mutant fails open, so the test above pins the walk-back


def test_m5_timing_linear():
    import time
    def run(n):
        t = time.perf_counter()
        miss("Tom" + _CGJ * n + "™kins")
        miss("Tom²" + _ACUTE * n + "kins")
        miss("Ab" + _ACUTE * n + " ")
        miss("(Tom²" + _CGJ + "kins )" * (n // 8))
        return time.perf_counter() - t
    run(2000)
    a = min(run(16000) for _ in range(3)); b = min(run(64000) for _ in range(3))
    assert b / max(a, 1e-4) < 8


# ---- T-463 (S10): the NFKC readings of the fixed text in names_in are load-bearing ----
def test_s10_nfkc_reading_of_fixed_text_catches_invented_name():
    # "S" + U+0301 + junk + space + "arah Jones": only the NFKC-composed fixed text reads the single word "Śarah"
    for junk in ("²", "¹", "™"):
        x = f"We work with Ś{junk} arah Jones today."
        assert "Śarah Jones" in names_in(x)
        assert names_missing(x, EV)


def test_s10_nfkc_reading_is_what_catches_it(monkeypatch):
    import unicodedata
    import app.tender.claimcheck as cc
    x = "We work with Ś² arah Jones today."
    real = unicodedata.normalize
    # without any composed reading of a text holding a combining mark the invented name is not read
    monkeypatch.setattr(cc.unicodedata, "normalize", lambda form, t: t if form == "NFKC" and "́" in t else real(form, t))
    assert "Śarah Jones" not in cc.names_in(x)
