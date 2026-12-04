"""T-329: M4 (absolute_missing was O(absolutes x evidence)) and the single source of truth for the passive cue.
(1) `old_absolute_missing` is the T-328b/main function copied verbatim (only module names prefixed `cc.`); the new function must
return the identical list on thousands of structured and random inputs. (2) Attack inputs (30 KB repeats) run well under 0.5 s.
(3) `_ADDED_CUES` passive entry is `_PASSIVE_RX`."""
import random
import re
import time

import pytest

from app.tender import claimcheck as cc

SEED = 329


def _best(fn, n=3):
    best = 1e9
    for _ in range(n):
        t = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - t)
    return best


# ---------------------------------------------------------------- old code (main, before T-329)
def old_absolute_missing(text: str, toks: list[str], evidence: str | None = None, level: int = 3) -> list[str]:
    text = cc._QUOTED.sub(" ", text)
    toks = cc._complete_marks(toks, evidence)
    claim_stems = set(cc._content_stems(text)) - {cc._stem(x) for x in cc._POS_EQUIV | cc._NEG_EQUIV}
    out = []
    for m in cc._ABS.finditer(text):
        w = re.sub(r"\s+", " ", m.group("w").casefold())
        if w in ("all", "each", "every") and cc._ABS_SKIP_BEFORE.search(text[max(0, m.start() - 16):m.start()]):
            if not re.match(r"(?i)\s*times\b", text[m.end():m.end() + 12]):
                continue
        raw = cc.match_tokens(text[m.end():m.end() + cc._WIN])[:6]
        if w in ("all", "every", "each"):
            nxt = [x for x in raw if x.casefold() not in cc._FILL]
            if nxt and (re.fullmatch(r"[\d\u00a3%.,]+", nxt[0]) or nxt[0].casefold() in cc._NUM_WORDS):
                if w != "all" or nxt[0].casefold() == "other":   # "every 6 months", "every six months", "each other": no absolute
                    if w != "all":
                        continue
                else:
                    nxt = nxt[1:]
            if not nxt or (nxt[0].casefold() in cc._ABS_TIME and w != "all"):
                continue
            if nxt[0].casefold() in ("times", "time") and w == "all":
                if not (cc._near_positive(toks, None) or "time" in toks or "tim" in toks):
                    out.append(m.group(0).strip() + " times")
                continue
            if nxt[0].casefold() in ("other", "that", "which", "in", "at", "these"):
                continue
            if not cc._near_positive(toks, cc._stem(nxt[0])) and not (evidence and cc._row_backed(claim_stems, evidence, level)):
                out.append(f"{w} {nxt[0]}")
        elif w == "always":
            if not (cc._near_positive(toks, None) and cc._evidence_words(set(toks), ("always", "every", "all", "throughout", "constant"))):
                out.append(w)
        elif w in ("never", "none", "nobody", "no one"):
            if not (cc._evidence_words(set(toks), ("never", "none", "nobody")) or cc._near_negator(toks, cc._stem("one"))):
                out.append(w)
        else:  # no <noun> is/are/left ...
            noun = cc._stem(w.split()[-1])
            if not cc._near_negator(toks, noun):
                out.append(w)
    return out


# ---------------------------------------------------------------- generators
CLAIM_PIECES = [
    "all", "All", "each", "every", "always", "never", "none", "nobody", "no one", "no staff is", "no site are", "no one is", "no complaint will be",
    "staff", "cleaners", "sites", "visits", "audits", "training", "the", "our", "of", "these", "6", "six", "12", "2.5", "\u00a3100", "10%",
    "months", "years", "times", "time", "other", "January", "at all", "after all", "in all", "of all", "not at all", "first of all",
    "every 6 months", "each other", "all times", "all 8", "all six", "every other", "each of the", "every one", "at", "which", "that",
    "inspected", "trained", "screened", "reviewed", "within", "the council", "\"all staff\"", "\u201cevery visit\u201d", "word", "is", "are", "left",
    "goes", "remains", "works", ",", ".", ";", "100%", "16 of 16", "76/78", "|", "\n",
]
EV_PIECES = [
    "all", "All", "each", "every", "always", "never", "none", "nobody", "no", "one", "without", "neither", "nor", "zero", "0", "throughout", "entire",
    "whole", "everyone", "constant", "staff", "cleaners", "sites", "visits", "audits", "training", "inspected", "trained", "screened", "time", "times",
    "month", "january", "other", "100%", "102 / 102", "16 of 16", "76 of 78", "97%", "8/8", "complaint", "is", "are", "the", "of", "and", "word",
    "| Induction | All 102 | 102 / 102 | 100% |", "| COSHH cleaners | All cleaners | 76 / 78 | 97% |", "| Row | staff | 3 |",
    "Staff are screened.", "No staff is left unchecked.", ".", ";", "\n", "|",
]


def _gen(rng, pool, lo, hi, sep=" "):
    return sep.join(rng.choice(pool) for _ in range(rng.randint(lo, hi)))


def _evidence(rng):
    r = rng.random()
    if r < 0.12:
        return None
    if r < 0.18:
        return ""
    return _gen(rng, EV_PIECES, 0, 40)


def _both(text, evidence, level, toks=None):
    if toks is None:
        toks = [cc._stem(w) for w in cc.match_tokens(evidence or "")]
    return old_absolute_missing(text, list(toks), evidence, level), cc.absolute_missing(text, list(toks), evidence, level)


HAND = [
    ("All staff are trained.", "Staff are trained."), ("All staff are trained.", "All staff are trained."),
    ("All staff are trained.", "| Induction | All 102 | 102 / 102 | 100% |"), ("All staff are trained.", "| staff | 76 / 78 | 97% |"),
    ("Each site is inspected every 6 months.", "Sites are inspected."), ("We train every six months.", "x"),
    ("Cleaners always arrive on time.", "Cleaners arrive."), ("Cleaners always arrive.", "Cleaners always arrive throughout."),
    ("We never miss a visit.", "We visit."), ("We never miss a visit.", "We never missed."), ("None of the sites failed.", "none failed"),
    ("No one is left behind.", "no one is left"), ("No site is left unchecked.", "The site is left unchecked."),
    ("No site is left unchecked.", "no site is left"), ("We are there at all times.", "x"), ("We are there at all times.", "all time"),
    ("They talk to each other.", "x"), ("After all, it works. In all honesty.", "x"), ('He said "all staff" and "every visit".', "x"),
    ("All 16 staff trained.", "16 of 16 trained"), ("Every other week.", "x"), ("each of the cleaners", "cleaners"), ("", ""), ("all", ""),
]


# ---------------------------------------------------------------- 1. equivalence
def test_equivalence_hand_cases_all_levels():
    n = 0
    for text, ev in HAND:
        for level in (1, 2, 3):
            for e in (ev, None):
                o, nw = _both(text, e, level)
                assert o == nw, (text, e, level, o, nw)
                n += 1
    assert n == len(HAND) * 6


def test_equivalence_random_structured():
    rng = random.Random(SEED)
    n = nonempty = 0
    for _ in range(6000):
        text = _gen(rng, CLAIM_PIECES, 1, 30)
        ev = _evidence(rng)
        level = rng.choice((1, 2, 3))
        o, nw = _both(text, ev, level)
        assert o == nw, (text, ev, level, o, nw)
        n += 1
        nonempty += bool(o)
    assert n == 6000
    assert nonempty > 1500   # the comparison is not vacuous: many flagged cases
    print(f"t329 equivalence random: {n} cases, {nonempty} with flags")


def test_equivalence_random_tokens_independent_of_evidence():
    """toks need not come from `evidence`: also compare with unrelated token lists (long, repeated anchors, windows crossing edges)."""
    rng = random.Random(SEED + 1)
    pool = [cc._stem(x) for x in EV_PIECES if " " not in x and "|" not in x] + ["time", "tim", "one", "staff", "visit", "cleaner", "site", "audit"]
    n = nonempty = 0
    for _ in range(3000):
        text = _gen(rng, CLAIM_PIECES, 1, 25)
        toks = [rng.choice(pool) for _ in range(rng.randint(0, 80))]
        ev = rng.choice((None, "", "Staff 16 of 16 | all", "| staff | 8 / 8 |", "staff 3 of 4"))
        o, nw = _both(text, ev, rng.choice((2, 3)), toks)
        assert o == nw, (text, toks, ev, o, nw)
        n += 1
        nonempty += bool(o)
    assert n == 3000 and nonempty > 500
    print(f"t329 equivalence random toks: {n} cases, {nonempty} with flags")


def test_equivalence_through_added_purpose_missing():
    """The public entry point, levels 1 to 3, with the old function swapped in for the new one."""
    rng = random.Random(SEED + 2)
    n = 0
    for _ in range(1500):
        span = _gen(rng, CLAIM_PIECES + ["to ensure", "in order to", "is reviewed", "so that"], 1, 25)
        ev = _gen(rng, EV_PIECES, 0, 30)
        level = rng.choice((1, 2, 3))
        new = cc.added_purpose_missing(span, ev, level)
        orig = cc.absolute_missing
        try:
            cc.absolute_missing = old_absolute_missing
            old = cc.added_purpose_missing(span, ev, level)
        finally:
            cc.absolute_missing = orig
        assert old == new, (span, ev, level)
        n += 1
    assert n == 1500


# ---------------------------------------------------------------- 2. attack timing and work count
ATTACK_WORDS = ["all ", "each ", "every ", "always ", "never ", "none ", "no one ", "no staff is ", "all times ", "no x is left ", "all staff ", "every visit "]
EVIDENCE_KINDS = ["Staff are screened and trained annually. ", "| staff | 76 / 78 | 97% |\n", ""]


def _attack(unit, n=30000):
    return (unit * (n // len(unit) + 1))[:n]


@pytest.mark.parametrize("unit", ATTACK_WORDS)
@pytest.mark.parametrize("ev_unit", EVIDENCE_KINDS)
def test_absolute_missing_30kb_attack_is_fast(unit, ev_unit):
    text = _attack(unit)
    ev = _attack(ev_unit, 3000) if ev_unit else None
    toks = [cc._stem(w) for w in cc.match_tokens(ev or "")]
    t = _best(lambda: cc.absolute_missing(text, toks, ev, 3))
    assert t < 0.5, (unit, ev_unit, t)


def test_absolute_missing_30kb_attack_long_evidence():
    """Long evidence too (the old cost was absolutes x evidence)."""
    text = _attack("every ")
    ev = _attack("Staff are screened and trained annually. ")
    toks = [cc._stem(w) for w in cc.match_tokens(ev)]
    assert _best(lambda: cc.absolute_missing(text, toks, ev, 3)) < 0.5
    assert _best(lambda: cc.added_purpose_missing(text, ev, 3)) < 1.0


def test_absolute_missing_work_count(monkeypatch):
    """Work, not wall time: `_stem` calls and `_row_backed` calls do not grow with the number of absolutes."""
    ev = "Staff are screened. " * 50
    toks = [cc._stem(w) for w in cc.match_tokens(ev)]
    counts = {}
    real_stem, real_row = cc._stem, cc._row_backed

    def run(n):
        c = {"stem": 0, "row": 0}
        monkeypatch.setattr(cc, "_stem", lambda w: (c.__setitem__("stem", c["stem"] + 1), real_stem(w))[1])
        monkeypatch.setattr(cc, "_row_backed", lambda *a, **k: (c.__setitem__("row", c["row"] + 1), real_row(*a, **k))[1])
        cc.absolute_missing("every visit " * n, toks, ev, 3)
        counts[n] = c
        monkeypatch.undo()
    run(100)
    run(2000)
    assert counts[2000]["row"] <= 1
    # `_content_stems` of the claim is linear in the claim; per-absolute stemming is of at most a few words
    assert counts[2000]["stem"] < 40 * counts[100]["stem"] + 200
    assert counts[2000]["stem"] < 2000 * 12


# ---------------------------------------------------------------- 3. passive cue single source of truth
def test_added_cues_passive_is_passive_rx():
    passive = [c for c in cc._ADDED_CUES if c[0] == "passive"]
    assert len(passive) == 1 and passive[0][1] is cc._PASSIVE_RX
    assert passive[0][1].pattern == cc._PASSIVE_RX.pattern == r"(?i)\b" + cc._PASSIVE_TAIL


def test_passive_cue_still_flags_through_the_loop():
    assert cc.added_purpose_missing("The rota is then reviewed.", "Staff are screened.", 3) == ["The rota is then reviewed"]
    assert cc.added_purpose_missing("The rota is then reviewed.", "The rota was reviewed weekly.", 3) == []


# ---------------------------------------------------------------- 4. passive subject lookup (same M4 shape: matches x evidence)
# NOTE (T-330): this frozen copy of the pre-T-329 implementation is a regression oracle only; it is replaceable. Once the
# new implementation has enough direct tests of its own, delete it together with the equivalence test that uses it.
def old_added_purpose_missing(span, evidence, level=3):
    """`added_purpose_missing` before T-329 (passive loop rebuilt the "review" positions and rescanned windows per match)."""
    text = cc._cite.strip_cites(cc.strip_marks(span)).replace("*", "").replace("_", " ")
    toks = [cc._stem(w) for w in cc.match_tokens(evidence)]
    have = set(toks)
    out = []
    for kind, rx, *extra in cc._ADDED_CUES + (cc._WIDE_CUES if level >= 2 else ()):
        rxkeys = extra[0] if extra else ()
        if kind == "passive":
            for g0, s in cc._passive_matches(text):
                subj = [x for x in cc._content_stems(s)][-1:]
                pos = [i for i, t in enumerate(toks) if t == "review"]
                if subj and not any(subj[0] in toks[max(0, i - cc.REVIEW_WINDOW):i] for i in pos):
                    out.append(g0.strip())
            continue
        for m in rx.finditer(text):
            if kind == "keyed":
                if not cc._evidence_words(have, rxkeys):
                    out.append(m.group(0).strip())
                continue
            missing = [s for s in cc._cue_stems(m, kind) if not cc._present(s, have)]
            if missing:
                out.append(m.group(0).strip())
    if level >= 2:
        out += old_absolute_missing(text, toks, evidence, level)
    if level >= 3:
        out += cc.partial_count_missing(text, evidence)
    return out


def test_equivalence_added_purpose_missing_with_passive_cues():
    rng = random.Random(SEED + 3)
    sp = ["is reviewed", "are then reviewed", "gets reviewed", "be reviewed", "The rota", "Audits", "x", "staff", "all", "each", "to ensure",
          "in order to", "never", "reviewed", "then", "key risks", "a-b", "it's", "the", "of", "Complaints are reviewed monthly"]
    evp = ["review", "reviewed", "rota", "audits", "staff", "x", "complaints", "monthly", "weekly", "the", "of", "all", "never", "Staff are screened."]
    n = flagged = 0
    for _ in range(3000):
        span = _gen(rng, sp, 1, 14)
        ev = _gen(rng, evp, 0, 70)
        lvl = rng.choice((1, 2, 3))
        o, nw = old_added_purpose_missing(span, ev, lvl), cc.added_purpose_missing(span, ev, lvl)
        assert o == nw, (span, ev, lvl, o, nw)
        n += 1
        flagged += any("review" in x for x in o)
    assert n == 3000 and flagged > 300
    print(f"t329 equivalence passive: {n} cases, {flagged} with passive flags")


def test_passive_many_subjects_review_rich_evidence_is_fast():
    span = (" ".join(f"w{i} is reviewed" for i in range(3000)))[:30000]
    for ev in (("review q " * 3300)[:30000], ("The cleaners were trained. " * 1200)[:30000]):
        assert _best(lambda: cc.added_purpose_missing(span, ev, 3)) < 0.5
