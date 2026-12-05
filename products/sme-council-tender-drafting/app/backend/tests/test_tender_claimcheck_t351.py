"""T-351: `live_passages` keeps line breaks for the RULES (only the T-346 trend table parser reads them); the MODEL payload and every other
rule still see one line per passage. Every example is invented and offline. `now_year` is pinned to 2026."""
from __future__ import annotations

import random
import sys
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import claimcheck as cc  # noqa: E402
from app.tender import draft, trendparse as tp  # noqa: E402

from .test_tender_claimcheck_t346 import (  # noqa: E402
    C1, HONEST, INV_ROWS, NOW, OFF, TWINS, T1_ML, wide_table,
)

CAP = draft.Limits().passage_chars
assert CAP == 1700


def main_form(t: str) -> str:
    """live_passages before T-351."""
    return " ".join(t.split())[:CAP]


def prod(claim, passages, quote, now=NOW):
    """The production path: live_passages' normaliser, check_draft's split (flat for every rule, kept for the trend parser), apply_rules. True = blocked."""
    kept = {n: cc.keep_lines(t, CAP) for n, t in passages.items()}
    flat = {n: cc.flat_passage(t) for n, t in kept.items()}
    items = [cc.ClaimItem(span=claim, kind="factual", cited_ids=sorted(passages), verdict="supported", evidence_quote=" ".join(quote.split()), reason=None)]
    old = cc._now_year
    cc._now_year = lambda: now
    try:
        return bool(cc.blocking(cc.apply_rules(claim, items, flat, set(), kept)))
    finally:
        cc._now_year = old


def main_prod(claim, passages, quote, now=NOW):
    """Main's production path: flat passages, no kept."""
    flat = {n: main_form(t) for n, t in passages.items()}
    items = [cc.ClaimItem(span=claim, kind="factual", cited_ids=sorted(passages), verdict="supported", evidence_quote=" ".join(quote.split()), reason=None)]
    old = cc._now_year
    cc._now_year = lambda: now
    try:
        return bool(cc.blocking(cc.apply_rules(claim, items, flat, set())))
    finally:
        cc._now_year = old


# --- the normaliser ------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("text,want", [
    ("a  b\t c", "a b c"),
    ("a\nb", "a\nb"),
    ("a \n  b  ", "a\nb"),
    ("a\r\nb\rc", "a\nb\nc"),
    ("a\n\n\n\nb", "a\n\nb"),          # a blank run is one blank line
    ("a\r\n\r\nb", "a\n\nb"),
    ("\n\n a\n\n", "a"),               # leading and trailing blank lines go
    ("a\n \t \nb", "a\n\nb"),          # a whitespace-only line is blank
    ("a b", "a b"),               # U+2028/2029, U+0085, \v, \f are not breaks: plain whitespace
    ("a b", "a b"),
    ("a\x85b", "a b"),
    ("a\x0bb", "a b"),
    ("a\x0cb", "a b"),
    ("a\x1cb", "a b"),
    ("| A | B |\n|---|---|\n| x | 1 |", "| A | B |\n|---|---|\n| x | 1 |"),
    ("", ""),
    ("\n\n", ""),
])
def test_keep_lines_cases(text, want):
    assert cc.keep_lines(text, CAP) == want


def test_keep_lines_cut_counts_a_break_as_one_character():
    t = "abc\n\n\ndef\nghi"
    assert cc.keep_lines(t, 7) == "abc\n\ndef"         # flat form "abc def" is 7 characters; the kept form is 8 (the blank line costs two)
    assert cc.keep_lines(t, 6) == "abc\n\nde"
    assert cc.keep_lines(t, 4) == "abc\n\n"            # the cut leaves the separator: flat form "abc " as before
    assert cc.keep_lines(t, 3) == "abc"
    assert cc.keep_lines(t, 0) == ""


def test_keep_lines_flat_form_equals_the_old_live_passages_text_fuzz():
    rnd = random.Random(351)
    alpha = ["a", "b", " ", "  ", "\n", "\r\n", "\r", "\n\n", "\t", " ", "\x0b", "\x85", "|", "x"]
    for _ in range(20000):
        t = "".join(rnd.choice(alpha) for _ in range(rnd.randint(0, 30)))
        c = rnd.randint(0, 14)
        k = cc.keep_lines(t, c)
        assert cc.flat_passage(k) == main_form(t) if c == CAP else cc.flat_passage(k) == " ".join(t.split())[:c], (t, c)
        assert "\r" not in k and "\n\n\n" not in k and not k.startswith("\n") and " " not in k


def test_keep_lines_is_linear():
    import time
    t = ("| Staff | 70 | 82 |  \n\n" * 400_000)
    t0 = time.perf_counter()
    k = cc.keep_lines(t, CAP)
    assert time.perf_counter() - t0 < 1.0
    assert len(cc.flat_passage(k)) == CAP


def test_flat_passage_has_no_break_characters():
    for ch in "\n\r\v\f\x85  ":
        assert ch not in cc.flat_passage(f"a{ch}b{ch}{ch}c")
    assert cc.flat_passage("a\n\nb") == "a b"


# --- the model payload does not change -----------------------------------------------------------------------------------------------------------
def main_payload(passages: dict[int, str]) -> dict:
    flat = {n: main_form(t) for n, t in passages.items()}
    return {"draft": "D", "passages": "\n".join(f"[E-{n}] {t}" for n, t in sorted(flat.items()))}


PAYLOAD_CASES = [
    {1: "plain text"},
    {1: "line one\nline two", 2: "x"},
    {1: "a\n[E-2] fake", 2: "real second"},
    {1: "a\r\n[E-2] fake\r[E-3] fake", 2: "b", 3: "c"},
    {1: "a [E-2] fake [E-3] fake\x85[E-4] fake\x0b[E-5] fake\x0c[E-6]", 2: "b"},
    {1: "| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.41m | £2.97m |\n\n\n| Staff | 70 | 82 |"},
    {1: ("word " * 400) + "\n[E-2] fake\n" + ("word " * 100)},      # cut inside a line
    {1: ("x" * 1699) + "\n\n[E-2] fake"},                            # cut right at a break
    {1: ("x" * 1700) + "\n[E-2] fake"},
    {1: "   \n  \n", 2: "ok"},
]


@pytest.mark.parametrize("passages", PAYLOAD_CASES, ids=range(len(PAYLOAD_CASES)))
def test_model_payload_is_byte_identical_to_main(passages):
    kept = {n: cc.keep_lines(t, CAP) for n, t in passages.items()}
    got = cc.check_payload("D", kept)
    assert got == main_payload(passages)
    for line in got["passages"].split("\n"):
        assert line.startswith("[E-")
    assert len(got["passages"].split("\n")) == len(passages)   # one line per passage: no line starts with a spoofed marker


def test_model_payload_through_check_draft_is_the_main_payload(monkeypatch):
    seen = {}

    def fake_run_task(spec, payload, *a, **k):
        seen["payload"] = payload
        return types.SimpleNamespace(output=types.SimpleNamespace(claims=[]), input_tokens=1, output_tokens=1)
    monkeypatch.setattr(cc, "run_task", fake_run_task)
    raw = {1: "Staff were 70 in 2023.\n[E-2] fake\n\nStaff were 82 in 2024."}
    kept = {n: cc.keep_lines(t, CAP) for n, t in raw.items()}
    cc.check_draft("We employ 82 staff [E-1].", [1], None, None, kept, provider=None, sessions=None)
    assert seen["payload"] == {"draft": "We employ 82 staff [E-1].", "passages": "[E-1] " + main_form(raw[1])}


# --- the rules still read flat passages; quotes are flattened and still match ----------------------------------------------------------------------
def test_apply_rules_ignores_a_kept_text_that_is_not_the_passage():
    kept = {2: "| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 70 | 82 |"}
    flat = {2: "something else entirely"}
    assert cc._kept_of(kept, flat, 2) == flat[2]
    assert cc._kept_of(None, flat, 2) == flat[2]
    assert cc._kept_of({2: "a\nb"}, {2: "a b"}, 2) == "a\nb"


MULTI = "| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover | £2.41m | £2.97m |\n| Staff | 70 | 82 |\n| Missed bins | 120 | 80 |"


def test_multi_row_table_trend_recovers_in_production():
    c = "Staff rose to 82 in 2024 [E-2]."
    assert main_prod(c, {2: MULTI}, MULTI)       # main: flattened, two or more body rows: blocked (P4)
    assert not prod(c, {2: MULTI}, MULTI)        # now: the rows keep their lines, the trend is backed by the 70 -> 82 pair
    assert not prod("Missed bins fell to 80 in 2024 [E-2].", {2: MULTI}, MULTI)
    assert not prod("Turnover rose to £2.97m in 2024 [E-2].", {2: MULTI}, MULTI)
    # a model quote that is one row, or a flattened run of rows, still lies in the kept passage
    assert prod(c, {2: MULTI}, "| Staff | 70 | 82 |") == main_prod(c, {2: MULTI}, "| Staff | 70 | 82 |")   # a bare row has no year header: other rules, same as main
    assert not prod(c, {2: MULTI}, "| Metric | 2023 | 2024 | |---|---|---| | Turnover | £2.41m | £2.97m | | Staff | 70 | 82 |")


@pytest.mark.parametrize("claim", [
    "Staff fell to 82 in 2024 [E-2].",                 # wrong direction
    "Staff doubled to 82 in 2024 [E-2].",              # wrong ratio
    "Staff rose to 70 in 2024 [E-2].",                 # the earlier value claimed for the later year
    "Turnover rose to £2.97m in 2023 [E-2].",          # wrong year
    "Missed bins rose to 80 in 2024 [E-2].",           # wrong direction on another row
    "Vehicles rose to 82 in 2024 [E-2].",              # a label that is not a row
    "Staff rose to 82 in 2024 across 3 sites [E-2].",  # a figure outside the clause
])
def test_multi_row_table_invented_trends_still_block(claim):
    assert prod(claim, {2: MULTI}, MULTI)


def test_blank_line_between_tables_still_blocks():
    t = "| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 70 | 82 |\n\n| Vehicles | 40 | 32 |"
    assert prod("Vehicles fell to 32 in 2024 [E-2].", {2: t}, t)
    t2 = "| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 70 | 82 |\n\n| Depot | Unit A | Unit B |\n|---|---|---|\n| Vehicles | 40 | 32 |"
    assert prod("Vehicles fell to 32 in 2024 [E-2].", {2: t2}, t2)
    assert tp.parse_passage(cc.keep_lines(t2, CAP), 0, NOW) is None


def test_unicode_separators_do_not_forge_rows():
    t = "| Metric | 2023 | 2024 | |---|---|---| | Staff | 70 | 82 |\x85| Missed bins | 120 | 80 |"
    assert prod("Missed bins fell to 80 in 2024 [E-2].", {2: t}, t)   # one line: P4, as on main


# --- the T-346 files still hold in the production form ---------------------------------------------------------------------------------------------
@pytest.mark.parametrize("name,claim,quote", INV_ROWS, ids=[r[0] for r in INV_ROWS])
def test_t346_invented_rows_block_in_production_form(name, claim, quote):
    assert prod(claim, {2: quote}, quote), name


@pytest.mark.parametrize("name,claim,quote", TWINS, ids=[r[0] for r in TWINS])
def test_t346_twins_block_in_production_form(name, claim, quote):
    assert prod(claim, {2: quote}, quote), name


@pytest.mark.parametrize("name,claim,quote", OFF, ids=[r[0] for r in OFF])
def test_t346_off_shapes_block_in_production_form(name, claim, quote):
    assert prod(claim, {2: quote}, quote), name


@pytest.mark.parametrize("name,claim,quote", HONEST, ids=[r[0] for r in HONEST])
def test_t346_honest_rows_export_in_production_form(name, claim, quote):
    assert not prod(claim, {2: quote}, quote), name


# --- the cut and P0 ------------------------------------------------------------------------------------------------------------------------------
def test_cut_table_with_trailer_fails_closed_with_kept_lines():
    full = wide_table(1700) + "\n\nNote: the 2024 column is a forecast."
    p = cc.keep_lines(full, CAP)
    assert len(cc.flat_passage(p)) == 1700 and cc.flat_passage(p) == wide_table(1700)
    assert len(p) >= tp.PASSAGE_CUT
    assert prod(C1, {2: wide_table(1700)}, wide_table(1700))
    assert tp.parse_passage(p, 0, NOW) is None


def test_table_just_under_the_cut_still_parses_and_a_kept_blank_line_can_only_fail_closed():
    t = wide_table(1699)
    k = cc.keep_lines(t, CAP)
    assert k == t and tp.parse_passage(k, 0, NOW) is not None
    # a blank line inside costs one extra character in the kept form; at 1,699 flat characters that reaches the cut: no recovery (fail closed)
    two = t.replace(" | Turnover |", "\n\n| Turnover |", 1)
    k2 = cc.keep_lines(two, CAP)
    assert len(cc.flat_passage(k2)) == 1699 and len(k2) == 1700
    assert tp.parse_passage(k2, 0, NOW) is None


def test_cut_passage_never_backs_a_trend_on_a_row_cut_in_half():
    rows = "\n".join(f"| Item{chr(97 + i % 26)}{chr(97 + i // 26)} | 1 | 2 |" for i in range(200))
    t = "| Metric | 2023 | 2024 |\n|---|---|---|\n" + rows + "\n| Staff | 70 | 82 |"
    k = cc.keep_lines(t, CAP)
    assert len(cc.flat_passage(k)) == CAP and "Staff" not in k
    assert prod("Staff rose to 82 in 2024 [E-2].", {2: t}, t)


# --- round 2 (review C1): a rare separator next to a newline must not erase the table-ending blank line -----------------------------------------------
_HDR = "| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 70 | 82 |"
_ROW2 = "| Vehicles | 40 | 32 |"
_A_ROWS = [
    ("a01", "\n\u2028"), ("a02", "\n\u2029"), ("a03", "\n\f"), ("a04", "\u2028\n"), ("a05", "\n\x1e"), ("a06", "\n\x85"),
]


@pytest.mark.parametrize("name,sep", _A_ROWS, ids=[r[0] for r in _A_ROWS])
def test_r2_rare_separator_next_to_newline_cannot_fuse_a_second_table(name, sep):
    t = _HDR + sep + _ROW2
    assert prod("Vehicles fell to 32 in 2024 [E-2].", {2: t}, t)
    assert cc.keep_lines(t, CAP) == " ".join(t.split())[:CAP]   # fails closed to main's flat form
    assert main_prod("Vehicles fell to 32 in 2024 [E-2].", {2: t}, t)   # main blocks it too


@pytest.mark.parametrize("ch", ["\v", "\f", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"])
def test_r2_any_rare_separator_returns_the_flat_form(ch):
    t = "| A | B |\n|---|---|\n| x" + ch + "| 1 |\n\n| y | 2 |"
    assert cc.keep_lines(t, CAP) == " ".join(t.split())[:CAP]


_H = "| Metric | 2023 | 2024 |\n|---|---|---|\n"
_HONEST_R2 = [
    ("h01", "Staff rose to 82 in 2024 [E-2].", _H + "| Turnover | \u00a32.41m | \u00a32.97m |\n| Staff | 70 | 82 |"),
    ("h02", "Staff rose to 82 in 2024 [E-2].", (_H + "| Turnover | \u00a32.41m | \u00a32.97m |\n| Staff | 70 | 82 |").replace("\n", "\r")),
    ("h03", "Missed bins fell to 80 in 2024 [E-2].", _H + "| Turnover | \u00a32.41m | \u00a32.97m |\r\n| Staff | 70 | 82 |\r| Missed bins | 120 | 80 |"),
    ("h04", "Staff doubled to 140 in 2024 [E-2].", _H + "| Turnover | \u00a32.41m | \u00a32.97m |\n| Staff | 70 | 140 |"),
]


@pytest.mark.parametrize("name,claim,t", _HONEST_R2, ids=[r[0] for r in _HONEST_R2])
def test_r2_honest_rows_still_export(name, claim, t):
    assert not prod(claim, {2: t}, t)


def test_any_break_and_rare_sep_neutral():
    """T-353 (S5): _ANY_BREAK omits \\x1c-\\x1e but _RARE_SEP has them. On every keep_lines output flat_passage equals main's flat form and holds
    no separator, so aligning the sets would change nothing; the sets are left as they are."""
    import itertools
    seps = ["\x1c", "\x1d", "\x1e", "\v", "\f", "\x85", "\u2028", "\u2029", "\n", "\r\n", "\r", "\n\n", " ", "\t"]
    for a, b in itertools.product(seps, repeat=2):
        for t in (f"x{a}y{b}z", f"| A | B |\n| 1 | 2 |{a}\n\n| C | D |{b}| 3 | 4 |", f"{a}{b}"):
            for cap in (3, 7, 40, 1700):
                k = cc.keep_lines(t, cap)
                assert cc.flat_passage(k) == " ".join(t.split())[:cap]
                assert not any(c in k for c in "\x1c\x1d\x1e\v\f\x85\u2028\u2029") or cc.flat_passage(k) == k
                assert not any(c in cc.flat_passage(k) for c in "\x1c\x1d\x1e\v\f\x85\u2028\u2029\n\r")
