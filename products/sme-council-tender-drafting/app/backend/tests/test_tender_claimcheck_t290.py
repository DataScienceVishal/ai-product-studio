"""T-290 (T-286 review S28): names_in reads the sentence-start test from a bounded tail and keeps a set of seen words, so a
long Title-Case span stays linear. Before the fix 'QMS-07 Ab '*n took 0.74 s at 16 KB and 11.3 s at 64 KB. Offline, invented
examples."""
from __future__ import annotations

import random
import re
import time

import pytest

from app.tender import claimcheck as cc


def _best(fn, runs: int = 3) -> float:
    best = 99.0
    for _ in range(runs):
        t = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - t)
    return best


@pytest.mark.parametrize("span", [
    "QMS-07 Ab " * 4800,                          # the review's S28 shape at 48 KB (main: about 5 s)
    "Ab Cd " * 8000,                              # one long capitalised run
    "Ab x " * 9600,                               # many one-word names
    "x. Ab " * 8000,                              # every word starts a sentence
    "".join(" " * 70 + "Q" + "abcdefghij"[i % 10] + "abcdefghij"[i // 10 % 10] + "abcdefghij"[i // 100 % 10] + "abcdefghij"[i // 1000 % 10] + " a" for i in range(1500)),  # review S1: distinct one-word names, 114 KB
])
def test_s28_names_in_linear_on_long_title_case(span):
    assert _best(lambda: cc.names_in(span)) < 1.0


def _old_starts_unit(before: str) -> bool:
    return bool(re.search(r"(?:^|[.!?]|\n)[\s\"'(]*(?:[-*•]\s+|\d+[.)]\s+)?$", before))


def _old_names_in(span: str) -> list[str]:
    s = cc.strip_marks(span)
    out = []
    for m in cc._CAPS_RUN.finditer(s):
        words = m.group(0).split()
        if _old_starts_unit(s[:m.start()]):
            while words and words[0].casefold() in cc._COMMON_FIRST:
                words.pop(0)
        if words:
            out.append(" ".join(words))
    for m in re.finditer(r"\b[A-Z][A-Za-z]+\b", s):
        if _old_starts_unit(s[:m.start()]) or m.group(0).casefold() in cc._STOP \
                or any(m.group(0) in n.split() for n in out):
            continue
        out.append(m.group(0))
    return out


@pytest.mark.parametrize("span", [
    "We hold ISO 9001 with Brindle Assurance.",
    "Our team works with Tesco and the University of Bristol.",
    "- The Halverton depot\n- We serve Harrowmere Council",
    "x" + " " * 200 + "The Halverton depot",           # long whitespace before a word: the cut-edge recheck
    "x." + " " * 200 + "The Halverton depot",          # sentence end beyond the tail
    "x." + " " * 30 + "(\"" + " " * 40 + "12) The Ab",  # bullet and quotes straddling the tail edge
    "Mr Ab said. Ab Cd works with Ab.",
    "Our team:\n12)" + " " * 63 + "The Halverton depot",   # review C1: ')' of a bullet at the old 64-char cut
    "x\n3)" + "\t" * 63 + "Tesco",                         # review C1
])
def test_s28_same_names_as_before(span):
    assert cc.names_in(span) == _old_names_in(span)


def test_s28_same_names_as_before_random():
    rng = random.Random(290)
    toks = ["Ab", "Cd", "We", "The", "x", "y", ".", "!", "\n", "- ", "1) ", "\"", "(", " " * 70, "Tesco", "of", "QMS-07"]
    for _ in range(400):
        span = " ".join(rng.choice(toks) for _ in range(rng.randint(1, 40)))
        assert cc.names_in(span) == _old_names_in(span), span


@pytest.mark.parametrize("s", ["x\n12)" + " " * 63, "x\n3)" + "\t" * 63, "a\n- " + " " * 100, " " * 100, "x." + " " * 100])
def test_s28_starts_unit_at_long_runs(s):
    assert cc._starts_unit_at(s, len(s)) == _old_starts_unit(s) is True


def test_s28_starts_unit_at_matches_full_prefix():
    rng = random.Random(2901)
    chars = ["a", "B", ".", "\n", " ", " ", " ", "\t", "\"", "(", "-", "*", "1", ")", "\u2022", "!", "\u00a0"]
    for _ in range(300):
        s = "".join(rng.choice(chars) for _ in range(rng.randint(0, 200)))
        for pos in range(len(s) + 1):
            assert cc._starts_unit_at(s, pos) == _old_starts_unit(s[:pos]), (s, pos)
