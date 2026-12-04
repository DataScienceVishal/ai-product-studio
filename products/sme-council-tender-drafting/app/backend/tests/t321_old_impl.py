"""T-321: verbatim copies of the claimcheck functions as they were before the linear rewrite (taken from main at 34e6ae70, renamed
`_old_*`). They run in a copy of the claimcheck namespace, so they call today's helpers (`_scale_at`, `_NUM`, `_stem` ...) and differ
from the new functions only in the code T-321 replaced. Used by test_tender_claimcheck_t321.py as the differential oracle. Not a test
module (pytest only collects test_*.py)."""
from __future__ import annotations

import re

from app.tender import claimcheck as _cc

globals().update({k: v for k, v in vars(_cc).items() if not k.startswith("__")})


def _old_signed_cells_only(span: str, source: str) -> bool:
    """T-302: an unsigned plain figure of the claim ("employs 30 staff") that the source holds only as signed whole table cells
    ("| -30 |", "| \u2013 30 |", "| +30 |", "| 30- |"). The figure tests read digits and ignore the sign, so a signed cell backed the
    unsigned claim; fail closed. A figure that also occurs unsigned anywhere in the source, or that the claim signs itself
    ("Week -6", "minus 30"), is left to the other tests."""
    for m in _NUM.finditer(strip_marks(span)):
        if m.group(1) or _old_claim_signed(m):
            continue
        same = [x for x in _NUM.finditer(source) if x.group(2) == m.group(2) and x.group(3) == m.group(3) and not x.group(1)]
        if same and all(_old_signed_cell(source, x) for x in same):
            return True
    return False


def _old_covers(text: str) -> list[tuple[int, int, frozenset[str]]]:
    """Cover-type terms of `text` with their span; a compound ("public and products liability") is one term holding both types.
    T-294 C1: a cover type outside the list ("goods in transit insurance", "hirer's liability cover", "third party liability") is
    a generic term named by the 1-3 words before the insurance/cover/liability/indemnity word, so it binds a figure and conflicts
    with another type like a listed one; "insurance of" or "limit of indemnity" alone names nothing."""
    out = []
    for m in re.finditer(_COVER_RX, text):
        a, b = m.span()
        names = {n for n, rx in _COVER_TYPES if re.fullmatch(rx, m.group(0), re.I)} or {m.lastgroup}
        out.append((a, b, frozenset(names)))
    for m in _COVER_KW.finditer(text):
        if any(a <= m.start() < b for a, b, _ in out):
            continue
        words = []
        pos = m.start()
        for w in reversed(list(re.finditer(r"[^\W\d_]+(?:['\u2019][^\W\d_]+)?|\d+|\S", text[:m.start()]))):
            t = w.group(0)
            if len(words) >= 3 or not re.fullmatch(r"[^\W\d_]+(?:['\u2019][^\W\d_]+)?", t) or _COVER_KW.fullmatch(t) \
                    or any(a <= w.start() < b for a, b, _ in out):
                break
            if t.casefold() in _COVER_NOT_NAME:
                if words and t.casefold() in ("in", "of", "for"):
                    words.append(t)   # "goods in transit": a joining word inside the name
                    pos = w.start()
                    continue
                break
            words.append(t)
            pos = w.start()
        while words and words[-1].casefold() in ("in", "of", "for"):
            words.pop()
        if words:
            name = " ".join(re.sub(r"['\u2019]s?$", "", x.casefold()) for x in reversed(words))
            out.append((pos, m.end(), frozenset({"g:" + name})))
    return sorted(out)


def _old_norm_words(text: str, filler: bool = True) -> str:
    for rx, rep in _UNIT_NORM:
        if rx in (_COVER_FILLER, _COVER_WORD) and not filler:   # T-294 R2: "cover" = "insurance" only when the cover binding is verified
            continue
        text = rx.sub(rep, text)
    # a cue word right before a year ("in 2026") stays, so `_is_year` still sees it; so does a function word right after one
    # ("In 2026 we ran 12 vans": "we" is a stop word that shows 2026 is a year, not a count; T-246 S8)
    return _FUNC.sub(lambda m: m.group(0) if re.match(r"\s*(?:19|20)\d\d", text[m.end():])
                     or re.search(r"(?<![\d,.])(?:19|20)\d\d\s*$", text[max(0, m.start() - 12):m.start()]) else " ", text)


def _old_near_words(text: str, m: re.Match, k: int = 2, label: bool = False) -> tuple[set[str], set[str], bool]:
    """Stems of up to k words before and after the figure of `m`, not crossing another figure, a table cell or a sentence end; and
    whether the words before it are cut by another figure (they then belong to that figure)."""
    sep = r"(\||[.;:!?](?:\s|$)|\d)"
    sc = _scale_at(m, text)   # "\u00a33.82m": the scale word is part of the figure, not a neighbour (T-246)
    end = sc.end() if sc else m.end()
    after, *nxt = re.split(sep, text[end:], maxsplit=1)
    if label and nxt and re.match(r":\s*£?\d", text[end + len(after):]) and re.search(r":\s*$", text[:m.start()]):
        after = ""   # "vans: 12, depots: 3": the figure is a label's value, so the words after it are the next figure's label
    parts = re.split(sep, text[:m.start()])
    before, cut = parts[-1], len(parts) > 1 and parts[-2].isdigit()
    if label and not before.strip() and re.search(r"[^\W\d_]\s*:\s*$", text[:m.start()]):
        # "depots: 3": the word before the colon is the figure's own label (T-245)
        before = re.split(r"[|;:,.!?\d]", re.sub(r"\s*:\s*$", "", text[:m.start()]))[-1]
    w = lambda t: [_stem(x.casefold()) for x in re.findall(r"[^\W\d_]+", t)]  # noqa: E731
    return set(w(before)[-k:]), set(w(after)[:k]), cut


def _old_claim_signed(m: re.Match) -> bool:
    """T-302: the claim figure of `m` carries its own sign ("Week -6", "(-30)", "minus 30"). A symbol sign counts only when it touches the digits and follows the start, a
    space or "(": "12-30", "12 - 30" and "Eastvale \u2014 30 staff" are unsigned; "minus 30" counts."""
    pre = m.string[:m.start()]
    return re.search(rf"(?:^|[\s(]){_SIGN}$", pre) is not None or re.search(r"(?:^|[\s(])minus\s+$", pre, re.I) is not None


def _old_signed_cell(text: str, m: re.Match) -> bool:
    """T-302: the figure of `m` is a whole table cell of `text` with a sign before or after it ("| -30 |", "| \u2013 30 |", "| 30- |", "| +30 |")."""
    a, b = text[:m.start()], text[m.end():]
    return re.search(rf"(?:^|\|)\s*{_SIGN}\s*$", a) is not None and re.match(r"\s*%?\s*(?:\||$)", b) is not None \
        or re.search(r"(?:^|\|)\s*$", a) is not None and re.match(rf"\s*%?\s*{_SIGN}\s*(?:\||$)", b) is not None


def _old_claimed_targets(segs: list[str]) -> list[tuple[str, str, str]]:
    """(kind, key, segment) of each code and each multi-word name a span segment asserts. A name counts only when the segment
    has an assertion word (certified, hold, status ...) and the name is not its subject; "in the style of X" / "X-style" is
    never an assertion."""
    out = []
    for seg in segs:
        if _ANY_NEG.search(seg):
            continue                         # an honest negative span ("We are not certified to ISO 14001")
        for m in _CODE.finditer(seg):
            if _STYLE_BEFORE.search(seg[:m.start()]) or _STYLE_AFTER.match(seg[m.end():]):
                continue
            out.append(("code", re.sub(r"[\s-]+", "", m.group(0)).lower(), seg))
        if not _ASSERT_WORD.search(seg):
            continue
        for m in _NAMEISH.finditer(seg):
            words = m.group(0).split()
            if m.start() == 0 or _starts_unit(seg[:m.start()]):
                while words and words[0].casefold() in _COMMON_FIRST:
                    words.pop(0)
                if len(words) == len(m.group(0).split()) and m.start() == 0:
                    continue                 # the subject of the segment ("Harrowmere Facilities Ltd holds ...")
            if len(words) < 2 or _CODE.search(m.group(0)) or _STYLE_BEFORE.search(seg[:m.start()]) or _STYLE_AFTER.match(seg[m.end():]):
                continue
            if all(w.casefold() in GENERIC_CAPS or w.casefold().removesuffix("s") in GENERIC_CAPS for w in words):
                continue
            out.append(("name", " ".join(words).casefold(), seg))
    return out


def _old_sentence_spans(text: str) -> list[tuple[int, int]]:
    """(start, end) of each sentence in `text`. A [NEEDS FIRM INPUT: ...] marker stays whole, and a citation that follows a
    full stop stays with the sentence before it."""
    cuts = [0] + [m.end() for m in re.finditer(r"(?<=[.!?])(?:\s+|(?=\[\s*E-))", text)
                  if not (_ETC_END.search(text[:m.start()]) and _ETC_TITLE.match(text[m.end():]))] + [len(text) + 1]
    segs: list[list[int]] = []
    for a, b in zip(cuts, cuts[1:]):
        b = min(b, len(text))
        if a >= b:
            continue
        seg = text[a:b]
        if segs and text[segs[-1][0]:segs[-1][1]].count("[") > text[segs[-1][0]:segs[-1][1]].count("]"):
            segs[-1][1] = b  # inside a [NEEDS FIRM INPUT: ...] marker
            continue
        lead = _cite.LEAD.match(seg)
        if segs and lead:  # a citation that follows the full stop belongs to the sentence before it
            segs[-1][1] = a + lead.end()
            a += lead.end()
            if a >= b:
                continue
        segs.append([a, b])
    out = []
    for a, b in segs:
        while a < b and text[a].isspace():
            a += 1
        while b > a and text[b - 1].isspace():
            b -= 1
        if a < b:
            out.append((a, b))
    return out

