"""T-475: the speed guards in claimcheck (_GUARDS) must not change any result. The unguarded path (_GUARDS = False) is the reference."""
import random

import pytest

from app.tender import claimcheck as cc

_PIECES = [
    "Tesco", "Asda", "Tom", "Jones", "Sarah", "O'Brien", "D’Arcy", "Ab", "Cd", "the", "and", "of", "University", "Bristol", "FY2025/26",
    "We", "Our", "x", "José", "José", "Zoë", "Zoë", "Тom", "Аsda", "Αb", "QMS-07", "100%", "£250,000",
    "(TM)", "(R)", "™", "®", "℠", "²", "¹", "①", "½", "​", "­", "͏", "️", "̶", "́",
    "’", "ʼ", ".", ",", ";", "\n", " ", " ", " ", "T", "To", "S", "[NEEDS FIRM INPUT: x]", "ISO 9001", "\U000e0100", "᠋",
]


def _corpus(n, seed=475):
    rnd = random.Random(seed)
    out = ["", "Ab Cd " * 50, "Tom²kins", "Tom² omkins", "Tom̶™kins", "Zoë™ ", "To①O'nes", "Mr™ Smith", "José Smith"]
    for _ in range(n):
        k = rnd.randint(1, 14)
        sep = rnd.choice(["", " ", " ", " "])
        out.append(sep.join(rnd.choice(_PIECES) for _ in range(k)))
    return out


def test_t475_guards_do_not_change_names_in():
    corpus = _corpus(4000)
    cc._GUARDS = True
    guarded = [cc.names_in(s) for s in corpus]
    try:
        cc._GUARDS = False
        ref = [cc.names_in(s) for s in corpus]
    finally:
        cc._GUARDS = True
    bad = [(s, a, b) for s, a, b in zip(corpus, guarded, ref) if a != b]
    assert not bad, bad[:3]
    assert any(any(ord(c) > 127 for c in s) for s in corpus) and any(s.isascii() for s in corpus)


@pytest.mark.parametrize("fn", ["_drop_marks_before_junk", "_cf_context", "_frag_join"])
def test_t475_guarded_helpers_equal_reference(fn):
    f = getattr(cc, fn)
    corpus = _corpus(1500, seed=7)
    cc._GUARDS = True
    guarded = [f(s) for s in corpus]
    try:
        cc._GUARDS = False
        ref = [f(s) for s in corpus]
    finally:
        cc._GUARDS = True
    assert guarded == ref


def test_t475_no_junk_is_exact():
    for s in _corpus(2000, seed=3):
        has = bool(cc._JUNK_CH.search(s))
        assert cc._no_junk(s) == (not has)
