"""T-311 (T-309 security S3): strict `_years` was quadratic in span length because the `$`-anchored year cues searched the whole
prefix for every year (30 KB span 11.8 s). The cue helpers now look only at the short tail a match can span. These tests check
(1) the helpers give exactly the old full-prefix answer on a fuzzed grid and on hand-picked edge cases, and (2) the work done
over a span is linear, by counting characters handed to the cue regexes and walk steps, not by wall clock."""
from __future__ import annotations

import random
import re

import pytest

from app.tender import claimcheck as cc


def _old_word(text: str, start: int) -> bool:
    return bool(cc._YEAR_WORD_CUE.search(text[:start]))


def _old_bound(text: str, start: int) -> bool:
    return bool(cc._YEAR_BOUND_CUE.search(text[:start]))


def _old_fy_head(text: str, start: int) -> bool:
    return bool(re.search(r"(?:19|20)\d\d\s*/\s*$", text[:start]))


_ALPHABET = ["in", "for", "fy", "FY", "year", "ended", "september", "Sept", "decemberish", "to", "by", "x", "a", "ſ", "K",
             "é", "_", "1", "20", "2025", "/", " ", "  ", "\n", "\t", " ", " ", ".", ",", ";", "|", "(", "[", "!",
             "?", "-", "£", "'"]

EDGE = [
    "", " ", "   ", "\n", " \n ", "in", "in ", "in.", "in.,", "in,.", "in ,", "xin ", "_in ", "1in ", "éin ", "ſin ", "in.,  \n ",
    "Ended", "ENDING ", "sept.", "Septemberish ", "fy", "fyx ", "| ", "|", "(", "[ ", "; ", "a. ", "a.", "a! ", "a?\n", "abc ",
    "2025/", "2025 / ", "2025/ \t", "1999 /", "2125/", "x2025/ ", "20251/", "2025//", "in 2025/ ", " in ",
]


@pytest.mark.parametrize("prefix", EDGE)
def test_edge_prefixes_match_old(prefix):
    text = prefix + "2025 tail"
    s = len(prefix)
    assert cc._year_word_cue(text, s) == _old_word(text, s)
    assert cc._year_bound_cue(text, s) == _old_bound(text, s)
    assert cc._fy_head_before(text, s) == _old_fy_head(text, s)


def test_fuzz_matches_old_full_prefix_search():
    rng = random.Random(311)
    checked = 0
    for _ in range(4000):
        text = "".join(rng.choice(_ALPHABET) for _ in range(rng.randint(0, 14)))
        for s in range(len(text) + 1):
            assert cc._year_word_cue(text, s) == _old_word(text, s), (text, s)
            assert cc._year_bound_cue(text, s) == _old_bound(text, s), (text, s)
            assert cc._fy_head_before(text, s) == _old_fy_head(text, s), (text, s)
            checked += 1
    assert checked > 20000


def _old_years(text: str) -> list[tuple[int, int]]:
    text = cc._fy_canon(text)
    out = []
    for m in cc._YEAR.finditer(text):
        if m.group(2):
            out.append(m.span())
            continue
        st, en = m.start(), m.end()
        word, bound = _old_word(text, st), _old_bound(text, st)
        if not (word or bound):
            continue
        nxt = re.match(r"\s*([^\W\d_]+)", text[en:])
        if not nxt or (word and nxt.group(1).casefold() in cc._STOP):
            out.append(m.span())
    return out


def test_strict_years_match_old_on_fuzzed_spans():
    rng = random.Random(3111)
    words = _ALPHABET + ["2024", "2026", "2025/26", "1999", "staff", "were", "the", "March", "2000 bins"]
    for _ in range(3000):
        text = "".join(rng.choice(words) + rng.choice(["", " ", ", "]) for _ in range(rng.randint(1, 12)))
        assert [m.span() for m in cc._years(text)] == _old_years(text), text


class _Counter:
    """Wraps a compiled pattern and counts the characters it is asked to look at."""

    def __init__(self, pat: re.Pattern, tally: list[int]):
        self._pat, self._tally = pat, tally

    def search(self, s, *a):
        self._tally[0] += len(s)
        return self._pat.search(s, *a)

    def match(self, s, pos=0, *a):
        self._tally[0] += 1
        return self._pat.match(s, pos, *a)


def _work(monkeypatch, text: str) -> int:
    tally = [0]
    for name in ("_YEAR_WORD_CUE", "_YEAR_BOUND_CUE", "_FY_HEAD", "_WS_CH", "_CUE_LETTER"):
        monkeypatch.setattr(cc, name, _Counter(getattr(cc, name), tally))
    cc._years(text)
    monkeypatch.undo()
    return tally[0]


@pytest.mark.parametrize("unit", ["| 2025 ", "in 2025 we did 1. ", "in 2025 ", "Sept. 2025, ", "2025/26 ", "year\n\n  2025 "])
def test_strict_years_work_is_linear(monkeypatch, unit):
    small, big = unit * (10_000 // len(unit)), unit * (40_000 // len(unit))
    w_small, w_big = _work(monkeypatch, small), _work(monkeypatch, big)
    # linear: 4x the text is about 4x the work (quadratic would be ~16x), and a small constant per character
    assert w_big <= 5 * max(w_small, 1), (w_small, w_big)
    assert w_big <= 20 * len(big), (w_big, len(big))


def test_long_whitespace_and_letter_runs_stay_linear(monkeypatch):
    # walks are bounded by the previous year's digits, so long runs between years do not compound
    for text in ("in" + " " * 30_000 + "2025", ("a" * 50 + " 2025 ") * 600, ("in   \n  2025" * 3000)):
        assert _work(monkeypatch, text) <= 20 * len(text)


def test_no_module_level_name_defined_twice():
    """T-311 first try reused `_FY_TAIL`, a name already bound further down the module, so the later regex silently replaced it."""
    import ast
    import collections
    from pathlib import Path

    tree = ast.parse(Path(cc.__file__).read_text())
    names = collections.Counter()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            names[node.name] += 1
        elif isinstance(node, ast.Assign):
            names.update(t.id for t in node.targets if isinstance(t, ast.Name))
    mine = ["_WS_CH", "_CUE_LETTER", "_NEXT_WORD", "_FY_HEAD", "_FY_YY_TAIL", "_skip_back", "_year_word_cue", "_year_bound_cue",
            "_fy_head_before"]
    assert {n: names[n] for n in mine} == dict.fromkeys(mine, 1)
