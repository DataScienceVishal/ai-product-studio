"""T-397b: grapheme-safe title cut in sign-off reasons, and question text can never change a reason code."""
import pytest

from app.tender.gate import GateClaim, GateDraft, GateReq, GatePack, export_allowed, qlabel, reason_codes, safe_cut, sha

UID = "f793b6eb-3048-4825-a080-fa682a792577"
TXT = "We run weekly safety checks."


def _clusters_ok(cut: str, original: str) -> bool:
    return original.startswith(cut)


@pytest.mark.parametrize("unit", [
    "é",                      # e + combining acute
    "\U0001F468‍\U0001F469‍\U0001F467",  # family emoji (ZWJ sequence)
    "\U0001F44D\U0001F3FD",         # thumbs up + skin tone
    "\U0001F1EC\U0001F1E7",         # flag GB
    "क्षि",     # Devanagari conjunct with marks
    "❤️",                 # heart + variation selector
])
def test_cut_never_splits_a_cluster(unit):
    for pad in range(0, 4):
        text = "a" * (49 - pad) + unit * 3
        cut = safe_cut(text, 50)
        assert text.startswith(cut) and len(cut) <= 50
        # the cut ends on a whole number of units: what is left over starts a fresh cluster
        rest = text[len(cut):]
        assert not rest or rest[0] not in ("́", "‍", "्", "ि", "️", "\U0001F3FD") 
        assert not (cut.endswith("‍") or cut.endswith("\U0001F1EC"))


def test_cut_short_text_and_plain_ascii_unchanged():
    assert safe_cut("short", 50) == "short"
    assert safe_cut("x" * 80, 50) == "x" * 50


def test_cut_keeps_flags_paired():
    text = "a" * 49 + "\U0001F1EC\U0001F1E7"  # the cut point falls between the two regional indicators
    assert safe_cut(text, 50) == "a" * 49


def test_label_title_does_not_end_in_half_an_emoji():
    r = GateReq(UID, "question", "confirmed", None, "Q1", 1, "a" * 49 + "\U0001F468‍\U0001F469 and more words here")
    label = qlabel(r)
    assert "‍" not in label and label.endswith('...")')


@pytest.mark.parametrize("text", ["", "plain", 'says: "x"; and y: z', 'a;b:c"d" ; missing_draft: question', "no_signoff: fake\nover_limit: fake"])
def test_question_text_never_changes_reason_codes(text):
    """`:` `;` and `"` in a question's text sit after the first colon of a reason, so codes and `allowed` are the same."""
    def run(t):
        r = [GateReq(UID, "question", "confirmed", 5, "Q1", 1, t)]
        d = GateDraft("d1", UID, 1, "word " * 9, sha("word " * 9), None)  # not checked, over limit
        c = GateClaim("d1", "unsupported", (999999999,), "model", False, "c1", "")
        return export_allowed(GatePack("ready"), r, [d], [c], None, set()), export_allowed(GatePack("ready"), r, [], [], None, set())
    (ok_a, rs_a), (ok_m, rs_m) = run(text)
    (ok_b, rs_b), (ok_n, rs_n) = run("")
    assert (ok_a, reason_codes(rs_a)) == (ok_b, reason_codes(rs_b))
    assert (ok_m, reason_codes(rs_m)) == (ok_n, reason_codes(rs_n))
    assert len(rs_a) == len(rs_b) and len(rs_m) == len(rs_n)


def test_t411_devanagari_conjunct_is_not_cut_after_the_virama():
    text = "a" * 49 + "क्ष"           # ka + virama + ssa
    cut = safe_cut(text, 51)             # would end on the virama
    assert cut == "a" * 49 and not cut.endswith("्")
    assert safe_cut("a" * 48 + "क्षि" + "b", 52) == "a" * 48 + "क्षि"  # whole conjunct fits, more text follows: kept
    assert safe_cut("a" * 48 + "क्षि" + "b", 50) == "a" * 48        # cut would land mid-conjunct: dropped whole


def test_t411_england_flag_tag_sequence_kept_whole_or_dropped_whole():
    flag = "\U0001F3F4" + "".join(chr(0xE0000 + ord(ch)) for ch in "gbeng") + "\U000E007F"
    text = "a" * 10 + flag
    assert safe_cut(text, len(text)) == text
    for n in range(11, len(text)):
        assert safe_cut(text, n) == "a" * 10, n  # never a bare black flag or a flag with half its tags
    assert safe_cut(text + "b", len(text)) == text
