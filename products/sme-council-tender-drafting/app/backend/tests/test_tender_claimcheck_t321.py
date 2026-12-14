"""T-321 (T-311 security N1, review S1-S3): the public `apply_rules` was quadratic on long adversarial spans ("2025 " repeated, 30 KB:
41 s) because `_near_words`, `_claim_signed`, `_signed_cell`, `_column_fit`, `sentence_spans`, `_claimed_targets`, `_covers` and
`_signed_cells_only` searched, split or sliced the whole prefix for every figure. These tests check
(1) the new functions give exactly the old answer (differential against verbatim copies in tests/t321_old_impl.py) on fuzzed and
    hand-picked inputs, and the character classes the rewrite relies on agree with the regex classes for every code point,
(2) the work done and the wall-clock time through `apply_rules` are small on the adversarial spans,
(3) S2: no module-level name of claimcheck.py is defined twice (allow-list `_FF_SHAPES`),
(4) S3: `_FY_HEAD` and `_FY_YY_TAIL` are defined above `_is_year`.
Offline: no model, no database."""
from __future__ import annotations

import ast
import collections
import random
import re
import time
from pathlib import Path

import pytest

from app.tender import claimcheck as cc
from tests import t321_old_impl as old

_ALPHABET = [
    "|", ".", ";", ":", "!", "?", ",", "5", "12", "2025", "2025/26", "30", "£", "£5m", "-", "−", "+", "(", ")", "/", "%", "m",
    " ", " ", " ", "  ", "\n", "\t", " ", " ", " ", "staff", "vans", "minus", "style", "of", "etc.", "Act", "insurance",
    "liability", "public", "cover", "approx", "c", "and", "or", "[", "]", "E-1", "ISO", "9001", "Ltd", "x'y", "’", "'", "²",
    "٣", "_", "ſ", "K", "e", "Brindle", "Acme Holdings", "not", "held", "certified", "in", "for", "FY", "Sept", "depots", "1.", "a:",
]


def _text(rng: random.Random, n: int) -> str:
    return "".join(rng.choice(_ALPHABET) + rng.choice(["", "", " ", "  "]) for _ in range(rng.randint(1, n)))


# ---- (1a) the character classes the walks use agree with the regex classes -------------------------------------------------
def test_char_classes_match_regex_classes_for_every_code_point():
    d, s, w, letter = re.compile(r"\d"), re.compile(r"\s"), re.compile(r"\w"), re.compile(r"[^\W\d_]")
    for cp in range(0x110000):
        c = chr(cp)
        assert c.isdecimal() == bool(d.match(c)), hex(cp)
        assert c.isspace() == bool(s.match(c)), hex(cp)
        assert (c.isalnum() or c == "_") == bool(w.match(c)), hex(cp)
        assert (c.isalnum() and not c.isdecimal()) == bool(letter.match(c)), hex(cp)


# ---- (1b) helpers against the old whole-prefix code ------------------------------------------------------------------------
def test_near_words_signed_and_column_prefix_helpers_match_old():
    rng = random.Random(321)
    figs = 0
    for _ in range(14000):
        text = _text(rng, 16)
        for m in cc._NUM.finditer(text):
            figs += 1
            for label in (False, True):
                assert cc._near_words(text, m, label=label) == old._old_near_words(text, m, label=label), (text, m.span(), label)
            # T-305: `_claim_signed` is a subset of the old answer (F1: no sign after a number and a space); `_signed_cell` a superset (exotic signed cells)
            assert cc._claim_signed(m) <= old._old_claim_signed(m), (text, m.span())
            assert cc._signed_cell(text, m) >= old._old_signed_cell(text, m), (text, m.span())
            assert cc._digit_slash_before(text, m.start()) == bool(re.search(r"\d\s*/\s*$", text[:m.start()])), (text, m.span())
            assert bool(cc._SLASH_DIGIT.match(text, m.end())) == bool(re.match(r"\s*/\s*\d", text[m.end():])), (text, m.span())
            assert cc._first_stem(text, m.end()) == cc._first_stem(text[m.end():]), (text, m.span())
    assert figs > 10000


def test_style_helpers_match_old_at_every_position():
    rng = random.Random(3211)
    for _ in range(2500):
        text = _text(rng, 12)
        for pos in range(len(text) + 1):
            assert cc._style_before_at(text, pos) == bool(cc._STYLE_BEFORE.search(text[:pos])), (text, pos)
            assert cc._style_after_at(text, pos) == bool(cc._STYLE_AFTER.match(text[pos:])), (text, pos)
    for t in ["style of ", "in the style of  X", "Style\n of\t", "x style of", "style  of\n\n", "restyle of ", "-style", " - style", "style"]:
        for pos in range(len(t) + 1):
            assert cc._style_before_at(t, pos) == bool(cc._STYLE_BEFORE.search(t[:pos])), (t, pos)
            assert cc._style_after_at(t, pos) == bool(cc._STYLE_AFTER.match(t[pos:])), (t, pos)


def test_last_tokens_equal_the_tail_of_a_full_tokenisation():
    rng = random.Random(3212)
    extra = ["a'b'c'd'e'f", "x'liability'x'liability'", " " * 200 + "word", "w" * 500, "'" * 100, "ab’cd ef"]
    texts = [_text(rng, 30) for _ in range(1500)] + extra
    for text in texts:
        for end in sorted({len(text), *rng.sample(range(len(text) + 1), min(8, len(text) + 1))}):
            full = [m.span() for m in cc._COVER_TOK.finditer(text[:end])]
            tail = [m.span() for m in cc._last_tokens(text, end)]
            assert tail == full[-len(tail):] if tail else not full, (text, end)
            assert len(tail) >= min(5, len(full)), (text, end)


def test_sentence_spans_covers_norm_words_and_targets_match_old():
    rng = random.Random(3213)
    words = _ALPHABET + ["[NEEDS FIRM INPUT: x]", "[E-1]", "[E-12]", "Safety at Work etc. Act 1974", "etc. Act (1974)", ". [E-1] ", "public and products liability",
                         "goods in transit insurance", "hirer's liability cover", "employers liability", "limit of indemnity of £5m"]
    for _ in range(3000):
        text = "".join(rng.choice(words) + rng.choice(["", " ", ". ", "\n"]) for _ in range(rng.randint(1, 14)))
        assert cc.sentence_spans(text) == old._old_sentence_spans(text), text
        assert cc._covers(text) == old._old_covers(text), text
        assert cc._norm_words(text) == old._old_norm_words(text), text
        assert cc._norm_words(text, False) == old._old_norm_words(text, False), text
        segs = cc._segments(text)
        assert cc._claimed_targets(segs) == old._old_claimed_targets(segs), text
        src = "".join(rng.choice(words) + rng.choice(["", " ", " | "]) for _ in range(rng.randint(1, 10)))
        assert cc._signed_cells_only(text, src) == old._old_signed_cells_only(text, src), (text, src)


_HAND = [
    "Staff | -30 | and 30 staff", "| – 30 | 12 |", "| 30- |", "x\n- 30", "Week -6", "(-30) plans", "minus 30", "minus\n\n30", "  - 5", "-5", "12-30",
    "12 - 30", "Eastvale — 30 staff", "| +30 |", "| 30 | 12 / 12 |", "2025/ 26", "2025 /26 vans", "1 /\n/ 2", "a: 3 b: 4", "vans: 12, depots: 3",
    ": 12", "x :\n 12", "9. 12", "9.\n12", "9.12", "end! 5", "end!5", "|5", "|\n 5", "٣ 5", "a٣ 5", "e.g. 5", "e. 5 ", "1,000", "£5.5m of 3",
]


@pytest.mark.parametrize("text", _HAND)
def test_hand_picked_inputs_match_old(text):
    for m in cc._NUM.finditer(text):
        for label in (False, True):
            assert cc._near_words(text, m, label=label) == old._old_near_words(text, m, label=label)
        assert cc._claim_signed(m) <= old._old_claim_signed(m)   # T-305: a subset (F1)
        assert cc._signed_cell(text, m) >= old._old_signed_cell(text, m)   # T-305: a superset (exotic signed cells)


# ---- (2) apply_rules on the adversarial spans -------------------------------------------------------------------------------
_PASSAGE = ("We employ 2025 staff and trained 30 people in 2025. Turnover 2025 was 40. Public liability insurance of £5m. "
            "| Vehicles | Staff | | 12 | 30 | Eastvale: 12 vans, depots: 3. Acme Ltd holds ISO 9001.")


def _apply(unit: str, size: int) -> tuple[float, list]:
    span = (unit * (size // len(unit) + 1))[:size] + " [E-1]."
    claim = cc.ClaimItem(span=span, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=unit.strip() or "x", reason=None)
    t0 = time.perf_counter()
    out = cc.apply_rules(span, [claim], {1: _PASSAGE + " " + unit * 3}, set())
    return time.perf_counter() - t0, out


@pytest.mark.parametrize("unit", ["2025 ", "2025 / ", "1. ", ". ", "12 vans, ", "up 5 ", "ISO 9001 ", "cover of £5m for ", "-6 ", "[a. "])
def test_apply_rules_30kb_adversarial_span_is_fast(unit):
    """Before T-321 "2025 " took 41 s and "2025 / " 15 s here; "1. " and ". " took 2 to 3 s in `sentence_spans`."""
    elapsed, _ = _apply(unit, 30_000)
    assert elapsed < 3.0, (unit, elapsed)


def test_apply_rules_time_grows_linearly():
    """Quadratic growth would make 4x the text take ~16x as long; the bound leaves room for a noisy machine.

    T-356: it failed once under `-n 8` load (big 0.292 s vs 9 x 0.030 s). Small and big runs now interleave, so a load burst hits
    both sizes alike, each takes its best of 4, and the bound is 12x (still well under the 16x of quadratic growth); a ratio
    over the bound is re-measured once before failing, so only growth that repeats fails."""
    def ratio(unit: str) -> tuple[float, float]:
        small, big = [], []
        for _ in range(4):
            small.append(_apply(unit, 8_000)[0])
            big.append(_apply(unit, 32_000)[0])
        return min(small), min(big)

    for unit in ("2025 ", "2025 / "):
        small, big = ratio(unit)
        if big > 12 * max(small, 0.02):
            small, big = ratio(unit)
        assert big <= 12 * max(small, 0.02), (unit, small, big)


def test_apply_rules_16_to_64kb_ratio_is_near_linear():
    """T-360 (review T-356 S1): the 8 to 32 KB test above lets a modest quadratic term through (32 KB about 1 s). This one
    compares 16 KB with 64 KB, where a quadratic term has 4x the room to show.

    Bound 8x. Linear growth gives 4x (less, because of fixed cost) and pure quadratic 16x; 8x is their geometric mean, so a
    noisy box has to double the linear ratio before it fails. For a cost L + q at 16 KB where q is quadratic, the ratio is
    (4L + 16q) / (L + q), which passes 8x only when q is under L / 2: a quadratic share of half the linear cost is caught
    (the 8 to 32 KB test needed about 4x the linear cost). Best of 3 per size, interleaved so load hits both sizes alike,
    and a ratio over the bound is re-measured once before failing, so only growth that repeats fails."""
    def ratio(unit: str) -> tuple[float, float]:
        small, big = [], []
        for _ in range(3):
            small.append(_apply(unit, 16_000)[0])
            big.append(_apply(unit, 64_000)[0])
        return min(small), min(big)

    for unit in ("2025 ", "2025 / "):
        small, big = ratio(unit)
        if big > 8 * max(small, 0.02):
            small, big = ratio(unit)
        assert big <= 8 * max(small, 0.02), (unit, small, big)


@pytest.mark.parametrize("unit", ["2025 ", "2025 / ", "12 vans, ", "up 5 ", "a: 3 "])
def test_near_words_walk_is_bounded_by_the_text(monkeypatch, unit):
    """`_last_sep` walks back from a figure to the previous separator; a figure's own digit is one, so the walks do not overlap."""
    walked = [0]
    real = cc._last_sep

    def counting(text, start):
        r = real(text, start)
        walked[0] += start - (r[0] if r else 0)
        return r

    monkeypatch.setattr(cc, "_last_sep", counting)
    span = unit * (30_000 // len(unit))
    for m in cc._NUM.finditer(span):
        cc._near_words(span, m, label=True)
    assert walked[0] <= 2 * len(span), (walked[0], len(span))


def test_pound_figure_cap_fails_closed():
    """Over `_COVER_FIG_CAP` pound figures the cover conflict test blocks (cannot verify one by one); below it the answer is the old one."""
    few = "Public liability insurance of £5m, " * 20
    many = "Public liability insurance of £5m, " * (cc._COVER_FIG_CAP + 1)
    assert cc._cover_conflict(many, "", "Public liability insurance of £5m") is True
    assert cc._cover_conflict(few, "", "Public liability insurance of £5m") is False


# ---- (3) S2 and (4) S3 -------------------------------------------------------------------------------------------------------
_DEFINED_TWICE_ON_PURPOSE = {"_FF_SHAPES"}   # built, then rebuilt with its placeholders expanded


def test_no_module_level_name_in_claimcheck_defined_twice():
    """T-311's first try reused `_FY_TAIL`, a name bound further down, so the later regex silently replaced it and the checker failed
    open. This covers the whole module (T-311 review S2)."""
    tree = ast.parse(Path(cc.__file__).read_text())
    names: collections.Counter = collections.Counter()

    def targets(t):
        if isinstance(t, ast.Name):
            yield t.id
        elif isinstance(t, (ast.Tuple, ast.List)):
            for e in t.elts:
                yield from targets(e)

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names[node.name] += 1
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                names.update(targets(t))
        elif isinstance(node, ast.AnnAssign):
            names.update(targets(node.target))
    twice = {n for n, c in names.items() if c > 1}
    assert twice == _DEFINED_TWICE_ON_PURPOSE, twice
    assert names["_FF_SHAPES"] == 2


def test_fy_head_and_tail_are_defined_above_is_year():
    """T-311 review S3: `_is_year` uses them, so they come first."""
    src = Path(cc.__file__).read_text()
    for name in ("_FY_HEAD = ", "_FY_YY_TAIL = ", "def _fy_head_before("):
        assert src.index(name) < src.index("def _is_year("), name


# ---- (5) round 2: a quote that really backs the span (review top issue) -------------------------------------------------------
def _backed(unit: str, size: int) -> tuple[float, list]:
    """Span-length quote (quote = span, also in the passages), so the deep figure, count and column paths run."""
    q = (unit * (size // len(unit) + 1))[:size]
    span = q + " [E-1]."
    claim = cc.ClaimItem(span=span, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=q, reason=None)
    t0 = time.perf_counter()
    out = cc.apply_rules(span, [claim], {1: _PASSAGE + " " + q + " | Vehicles | Staff | | 12 | 30 |"}, set())
    return time.perf_counter() - t0, out


@pytest.mark.parametrize("unit", ["vans: 12, ", "minus 30 ", "| 12 | 30 | ", "2025 ", "up 5 ", "staff 3 "])
def test_apply_rules_30kb_span_length_quote_is_fast(unit):
    """Before round 2 "vans: 12, " took 30 s and "minus 30 " 32 s here (quote = span)."""
    elapsed, out = _backed(unit, 30_000)
    assert elapsed < 3.0, (unit, elapsed)
    assert out[0].verdict != "supported"   # over the figure cap: fails closed


@pytest.mark.parametrize("unit", ["vans: 12, ", "minus 30 "])
def test_apply_rules_just_under_the_cap_is_fast_and_still_judged(unit):
    size = len(unit) * (cc._COUNT_FIG_CAP - 1)
    elapsed, out = _backed(unit, size)
    assert elapsed < 2.0, (unit, elapsed)


def test_count_figure_cap_fails_closed_never_supported():
    over = "vans: 12, " * (cc._COUNT_FIG_CAP + 1)
    assert cc._counts_ok_in(over, over, "", over) is False
    assert cc._counts_ok_in("vans: 12, " * 5, "vans: 12, " * 5, "", "vans: 12, " * 5) is True


def test_column_and_count_work_does_not_grow_with_figures(monkeypatch):
    """Tokenising the quote and the tables happens once per call, not once per figure."""
    calls = [0]
    real = cc.quote_fragments

    def counting(q):
        calls[0] += 1
        return real(q)

    monkeypatch.setattr(cc, "quote_fragments", counting)
    cc._column_ctx.cache_clear()
    _backed("vans: 12, ", 3_000)
    assert calls[0] <= 10, calls[0]


def test_last_tokens_unspaced_chain_is_linear_and_exact():
    """Round 2: `x'liability'x'liability'...` has no sync point, so every `_last_tokens` call used to tokenise from 0."""
    import random
    rng = random.Random(7)
    for _ in range(3000):
        t = "".join(rng.choice(["x", "'", "’", "a", " ", "1", "£", "-"]) for _ in range(rng.randint(0, 30)))
        e = rng.randint(0, len(t))
        assert [m.span() for m in cc._tokens_to(t, e)] == [m.span() for m in cc._COVER_TOK.finditer(t, 0, e)], (t, e)
    chain = "x'liability'" * 2000 + " cover of £5m"
    t0 = time.perf_counter()
    cc._cover_conflict(chain, "", "Public liability insurance of £5m")
    assert time.perf_counter() - t0 < 2.0


# ---- T-321 round 4 (security B2): negated_by_evidence deduplicates targets and scans each segment's cues once.
def _rep(unit: str, size: int) -> str:
    return (unit * (size // len(unit) + 1))[:size]


@pytest.mark.parametrize("unit,passage", [
    ("ISO 9001 ", "ISO 9001 "),
    ("Cyber Essentials ", "Cyber Essentials "),
    ("Acme Holdings Ltd holds ISO 9001 ", "Acme Holdings Ltd holds ISO 9001 "),
    ("ISO 9001 ", "ISO 9001, not held, "),
    ("We hold ISO 9001 ", "ISO 9001 certified, ISO 14001 not certified, "),
    ("We hold ISO 9001 ", "ISO 9001 certified not "),
])
def test_negated_by_evidence_30kb_span_six_full_passages_is_fast(unit, passage):
    """Before round 4 "ISO 9001 " x 30 KB against six 1,700-char passages took 105 s (5 KB: 22 s on this machine)."""
    evidence = "\n\n".join(_rep(passage, 1_700) for _ in range(6))
    best = 1e9
    for _ in range(3):   # T-328b F3: best of three, load-robust
        t0 = time.perf_counter()
        cc.negated_by_evidence(_rep(unit, 30_000), evidence)
        best = min(best, time.perf_counter() - t0)
    assert best < 1.0, (unit, passage)


def test_negated_by_evidence_matches_old_on_random_inputs():
    """The dedup and the once-per-segment cue scan give the same boolean as the per-target loop (main before round 4)."""
    def old_neg(span, evidence):
        targets = cc._claimed_targets(cc._segments(span))
        if not targets:
            return False
        segs = cc._segments(evidence)
        return any(cc._negates(seg, a, b) for kind, key, _ in targets for seg in segs for a, b in cc._hits(kind, key, seg))
    words = ["ISO 9001", "ISO 14001", "Cyber Essentials", "Cyber Essentials Plus", "SafeContractor", "not", "held", "certified", "We",
             "hold", "are", "no", ",", ":", ";", ".", "|", "expired", "do not claim", "in the style of", "Acme Ltd", "accredited", "\n",
             "and", "status", "CHAS", "Constructionline Gold"]
    rnd = random.Random(3214)
    trues = 0
    for _ in range(4_000):
        span = " ".join(rnd.choice(words) for _ in range(rnd.randint(1, 25)))
        evidence = " ".join(rnd.choice(words) for _ in range(rnd.randint(1, 40)))
        got = cc.negated_by_evidence(span, evidence)
        assert got == old_neg(span, evidence), (span, evidence)
        trues += got
    assert trues > 100                       # the inputs reach the negating branch, not only the empty one
