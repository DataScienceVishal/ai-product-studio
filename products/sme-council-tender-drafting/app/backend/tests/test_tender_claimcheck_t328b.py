"""T-328b: regex slow paths M1, M2, M3, L1, L2 of the T-321 security review. Each fix has (1) an attack-input timing test that is
load-robust (best of three, against a generous 1.0 s bound that the old code missed by 3 to 11 s, and a ratio check against a small
input where noted) and (2) an equivalence test of the old code (copied inline from main before this change) against the new."""
import random
import re
import time

import pytest

from app.tender import claimcheck as cc

SEED = 328


def _best(fn, n=3):
    best = 1e9
    for _ in range(n):
        t = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - t)
    return best


# ---------------------------------------------------------------- old code (main, before T-328b)
_OLD_ELLIPSIS = re.compile(r"\s*(?:…|\.{2,}|\[\s*(?:…|\.{2,})\s*\])\s*")
_OLD_CELL_END = re.compile(r"\s*%?\s*(?:\||$)")
_OLD_CELL_SIGN_R = re.compile(rf"\s*%?\s*{cc._SIGN}\s*(?:\||$)")
_OLD_PASSIVE = re.compile(r"(?i)\b(?P<s>(?:[\w'-]+\s+){1,3}?)(?:are|is|get|gets|be|then)\s+(?:then\s+)?reviewed\b")


def old_quote_fragments(quote):
    parts = [cc.match_tokens(f) for f in _OLD_ELLIPSIS.split(quote)]
    parts = [p for p in parts if p]
    if len(parts) > 1:
        parts = [p for p in parts if len(p) >= cc.MIN_FRAGMENT_WORDS]
    return [cc._text(p) for p in parts]


def old_quote_big_enough(span, quote):
    sw = [w for w in re.findall(r"[\w£%'.,-]*\w", cc.strip_marks(span))]
    content = [w for w in sw if w.casefold() not in cc._STOP]
    need = min(max(3, -(-len(content) // 2)), len(sw))
    return len(re.findall(r"\w+", quote)) >= need


def old_negated_by_evidence(span, evidence):
    targets = cc._claimed_targets(cc._segments(span))
    if not targets:
        return False
    segs = cc._segments(evidence)
    keys = list(dict.fromkeys((kind, key) for kind, key, _ in targets))
    for seg in segs:
        cues = None
        for kind, key in keys:
            hits = cc._hits(kind, key, seg)
            if not hits:
                continue
            if cues is None:
                cues = list(cc._NEG_CUE.finditer(seg))
                if not cues:
                    break
            if any(cc._negates(seg, a, b, cues) for a, b in hits):
                return True
    return False


def _rand_text(rng, alphabet, n):
    return "".join(rng.choice(alphabet) for _ in range(n))


# ---------------------------------------------------------------- M1: _ELLIPSIS
ELL_HAND = ["", "a", "a b c ... d e f", "one two three…four five six", "x [...] y", "x [ … ] y z w", "a..b..c", "  ...  ", "...", "[...]",
            "alpha beta gamma .... delta epsilon zeta ..... eta theta iota", "1,000 ... 2.5 three four", "a b c\n...\nd e f g",
            "…", "x……y", "[..]", "[ ... ", "a b c d […] e f g h", "turnover of 1. 2. 3 ... and 4,5", "| 12" + " " * 50 + "x [E-1]."]


def test_m1_ellipsis_equivalence():
    rng = random.Random(SEED)
    corpus = list(ELL_HAND)
    alpha = ["a", "b", "c", "dd", "ee", " ", " ", " ", "\t", "\n", ".", "..", "...", "…", "[", "]", "[...]", "[ … ]", "1", "2,5", ",", "|", "'", "-", "[E-1]", "x y z"]
    for _ in range(4000):
        corpus.append("".join(rng.choice(alpha) for _ in range(rng.randint(0, 30))))
    for q in corpus:
        assert cc.quote_fragments(q) == old_quote_fragments(q), repr(q)


def test_m1_ellipsis_attack_is_fast():
    q = "| 12" + " " * 29000 + "x [E-1]."
    short = "| 12" + " " * 500 + "x [E-1]."
    assert cc.quote_fragments(short) == old_quote_fragments(short)
    assert _best(lambda: cc.quote_fragments(q)) < 1.0
    span = q
    claim = cc.ClaimItem(span=span, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=span, reason=None)
    assert _best(lambda: cc.apply_rules(span, [claim], {1: "| 12 x"}, set())) < 1.0


# ---------------------------------------------------------------- M2: quote_big_enough
def test_m2_big_enough_equivalence():
    rng = random.Random(SEED + 1)
    alpha = ["a", "b", "the", "of", "1", "_", " ", " ", ".", ",", "-", "'", "%", "£", "[E-1]", "**", "x y", "\n", "é", "5m", "..", "'-"]
    spans = ["", "£", "-", "...", "a", "the of a", "Turnover of £5m, up 10%.", "ab..cd", "ab..", "..ab", "-.,'%£", "£5 - £6", "x-y-z a'b c.d"]
    for _ in range(4000):
        spans.append("".join(rng.choice(alpha) for _ in range(rng.randint(0, 25))))
    quotes = ["", "a b c", "one two three four five six seven eight", "x"]
    for sp in spans:
        for q in quotes:
            assert cc.quote_big_enough(sp, q) == old_quote_big_enough(sp, q), (sp, q)


@pytest.mark.parametrize("unit", ["£", "-", "'", ".", ",", "%", "£-"])
def test_m2_big_enough_attack_is_fast(unit):
    span = unit * 30000
    assert _best(lambda: cc.quote_big_enough(span, "a b c")) < 1.0


# ---------------------------------------------------------------- L1: _CELL_END / _CELL_SIGN_R
def test_l1_cell_regex_equivalence():
    rng = random.Random(SEED + 2)
    alpha = [" ", " ", "\t", "%", "|", "+", "-", "−", "–", "a", "1", "\n", "(", ")", "pp", "x"]
    texts = ["", " ", "%", " % |", "|", " %%|", "% -", " - |", "+ ", "% + |", "−", "  %  -  ", "%-|", "%\n|", "x"]
    for _ in range(6000):
        texts.append("".join(rng.choice(alpha) for _ in range(rng.randint(0, 12))))
    for t in texts:
        for pos in range(0, min(len(t), 4) + 1):
            assert (cc._CELL_END.match(t, pos) is None) == (_OLD_CELL_END.match(t, pos) is None), (t, pos)
            a, b = cc._CELL_SIGN_R.match(t, pos), _OLD_CELL_SIGN_R.match(t, pos)
            assert (a is None) == (b is None) and (a is None or a.span() == b.span()), (t, pos)
            a, b = cc._CELL_END.match(t, pos), _OLD_CELL_END.match(t, pos)
            assert a is None or a.span() == b.span()


def test_l1_cell_attack_is_fast():
    t = " " * 30000 + "x"
    assert _best(lambda: cc._CELL_END.match(t, 0)) < 1.0
    assert _best(lambda: cc._CELL_SIGN_R.match(t, 0)) < 1.0
    for txt in ("| - 12" + " " * 30000 + "x", "| 12-" + " " * 30000 + "x", "| 12" + " " * 30000 + "%" + " " * 30000 + "x"):
        m = re.search(r"\d+", txt)
        assert _best(lambda: cc._signed_cell(txt, m)) < 1.0


# ---------------------------------------------------------------- M3: distinct-code negated_by_evidence
NEG_HAND = [
    ("We hold ISO 9001.", "ISO 9001 not held."), ("We hold ISO 9001.", "We hold ISO 9001 certified."),
    ("ISO 9001 and ISO 14001 certified.", "ISO 9001 certified, ISO 14001 not certified."),
    ("ISO9001 certified", "iso-9001: not held"), ("BS EN 1090 certified", "Do not claim BS EN 1090"),
    ("Cyber Essentials certified", "Cyber Essentials Plus not held"), ("Cyber Essentials Plus status", "Cyber Essentials not held"),
    ("ISO 27001:2022 held", "ISO 27001:2022 | not held"), ("PAS 91 held", "PAS 91, PAS 92: not held"),
    ("OHSAS 18001 held", "no OHSAS 18001 certificate"), ("We hold ISO 9001.", ""), ("", "ISO 9001 not held"),
]


def test_m3_negated_by_evidence_equivalence():
    rng = random.Random(SEED + 3)
    codes = ["ISO 9001", "ISO9001", "iso-9001", "ISO 14001", "ISO 27001:2022", "BS EN 1090", "PAS 91", "OHSAS 18001", "ISO 45001", "ISO 10000"]
    names = ["Cyber Essentials", "Cyber Essentials Plus", "Acme Holdings", "Gold Standard", "Safe Contractor"]
    glue = [" certified", " held", " not held", " not certified", ", ", ": ", " | ", " - ", "; ", ". ", "\n", " but ", " while ", " status ",
            " we hold ", " no ", " style of ", " do not claim ", " never ", " awarded", " Plus", "**", "_"]
    def build(n):
        return "".join(rng.choice(codes + names + glue + glue) for _ in range(n))
    pairs = list(NEG_HAND)
    for _ in range(6000):
        pairs.append((build(rng.randint(1, 8)), build(rng.randint(1, 14))))
    cues = [" not held", " not certified", ": not held", " no certificate", " do not claim", ", not held", " | not held"]
    for _ in range(3000):   # structured pairs so the negating branch is hit often
        k = rng.sample(codes + names, rng.randint(1, 3))
        sp = " and ".join(k) + rng.choice([" certified", " held", " status", ""])
        ev = rng.choice(["", "We are proud. "]) + ", ".join(rng.sample(codes + names, rng.randint(1, 4))) + rng.choice(cues) + rng.choice(["", ".", " but ISO 9001 held."])
        pairs.append((sp, ev))
    true_count = 0
    for sp, ev in pairs:
        new, old = cc.negated_by_evidence(sp, ev), old_negated_by_evidence(sp, ev)
        assert new == old, (sp, ev)
        true_count += new
    assert true_count > 300   # the negating branch is exercised


def _distinct_codes_case(n_codes=3300, per_passage=186):
    codes = [f"ISO{10000 + i}" for i in range(n_codes)]
    span = " ".join(codes) + " certified"
    passages = []
    for k in range(0, n_codes, per_passage):
        passages.append(" ".join(codes[k:k + per_passage]) + " certified not held.")
    return span, "\n\n".join(passages)


def test_m3_distinct_codes_attack_is_fast_and_exact():
    span, ev = _distinct_codes_case()
    assert _best(lambda: cc.negated_by_evidence(span, ev)) < 1.0
    small_s, small_e = _distinct_codes_case(400, 40)
    assert cc.negated_by_evidence(small_s, small_e) == old_negated_by_evidence(small_s, small_e)


# ---------------------------------------------------------------- L2: passive cue
def _old_passive_seq(text):
    return [(m.group(0), m.group("s")) for m in _OLD_PASSIVE.finditer(text)]


def test_l2_passive_equivalence():
    rng = random.Random(SEED + 4)
    alpha = ["is reviewed", "are reviewed", "then reviewed", "get reviewed", "is then reviewed", "reviewed", "is", "be reviewed", "x'y", "a-b", "'", "-", "''",
             " ", " ", " ", "\t", "\n", "word", "the", "reports", "liability'", "'x", ".", ",", "é", "_", "1", "reviewedly", "reviewed-foo", "reviewed'bar",
             "-is reviewed", "'is reviewed", "IS REVIEWED"]
    texts = ["", "is reviewed", "a is reviewed", "a b c d is reviewed", "x'liability'" * 3 + " is reviewed", "the reports are then reviewed monthly",
             "reviewed-foo bar is reviewed", "reviewed'bar is reviewed x is reviewed", "'a is reviewed", "-a is reviewed", "a is reviewed is reviewed",
             "a b is reviewed c d e f is reviewed", "x'liability'x'liability' ", "'' is reviewed", "a''b is reviewed"]
    for _ in range(8000):
        texts.append("".join(rng.choice(alpha) for _ in range(rng.randint(0, 14))))
    n_match = 0
    for t in texts:
        new, old = list(cc._passive_matches(t)), _old_passive_seq(t)
        assert new == old, repr(t)
        n_match += bool(old)
    assert n_match > 500


def test_l2_added_purpose_missing_still_works():
    out = cc.added_purpose_missing("Incident reports are reviewed weekly.", "We run weekly drills.")
    assert any("reviewed" in o for o in out)
    assert cc.added_purpose_missing("Incident reports are reviewed weekly.", "Incident reports are reviewed weekly by the director.") == []


@pytest.mark.parametrize("tail", [" cover of £5m", " is reviewed", ""])
def test_l2_passive_attack_is_fast(tail):
    chain = "x'liability'" * 2500 + tail
    assert _best(lambda: cc.added_purpose_missing(chain, "Liability cover of £5m.")) < 1.0
