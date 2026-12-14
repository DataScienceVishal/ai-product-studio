"""T-365: a block-only reader of `Label: value` pairs on flat text (T-361 review class L2).

A passage such as "2022: £1.4m 2023: £1.9m" or "Motor fleet: £2m Cyber: £1m" binds each value to the label BEFORE it. Raw, the line breaks showed
that binding to the line-based rules; flattened (the form the model and the app path use) it is lost. This module reads the pairs back from the
flat text and blocks a claim whose figure is bound to a different label than the one the claim names.

It can only ADD blocks (`unbacked` returns True or False; nothing here exports a claim). Whenever the reading is ambiguous it returns False:
  - a run needs 2 or more consecutive pairs (one isolated `Label: value` is left to the existing rules), and at most CAP_PAIRS pairs;
  - a value is figure-led ("£1.9m", "98%", "1,200 hours"); `07:30`, `1:8`, `https://` and `Note: ...` are never labels with values;
  - a figure of the claim blocks only when EVERY occurrence of it in the evidence is the value of a pair in a run (a figure that also stands in
    prose, a label or a table backs the claim elsewhere), and every pair holding it is bound to a label that the claim does not name while another pair
    of the same run names it better (year labels: the claim's year has its own pair, which holds another value; other labels: a strictly better
    stem match).
All scans are single left-to-right passes over a text capped at CAP_TEXT; no nested quantifiers. No word lists: only punctuation, digits and the
caller's stemmer decide."""
from __future__ import annotations

import re
from dataclasses import dataclass

CAP_TEXT = 262144       # a longer text is not read (do nothing)
CAP_PAIRS = 64          # a run longer than this is not read
CAP_SPAN = 4000         # the claim is read up to here
LABEL_WORDS = 6         # a label has at most this many words
TAIL_WORDS = 3          # a value may be followed by at most this many words before the next label (a unit, "hours", "per week")

_FIG = re.compile(r"(£)?(\d[\d,]*(?:\.\d+)?)(%|(?:k|m|bn)\b|\s(?:million|thousand)\b)?", re.I)
_YEAR = re.compile(r"(?<![\w/])(?:FY\s?)?((?:19|20)\d\d)(?:\s?[/–-]\s?((?:19|20)?\d\d))?(?![\w/])", re.I)
_YEAR_WORD = re.compile(r"(?:FY\s?)?(?:19|20)\d\d(?:\s?[/–-]\s?(?:19|20)?\d\d)?\Z", re.I)
_BOUNDARY = re.compile(r"[\n|;]|(?<!\d),|,(?!\d)|[.!?](?=\s|\Z)")
_WORD = re.compile(r"[^\W_]+")
_CITE = re.compile(r"\[[A-Za-z]{1,4}-?\d{1,4}\]")
_CLAUSE = re.compile(r"(?<!\d),|,(?!\d)|[;:()\[\]]|[.!?](?=\s|\Z)|\s(?:and|but|while|whereas|from|to|than|against|versus|vs|compared|then)\s", re.I)
_WS = " \t\r\n\f\v"
_TAILWORD = re.compile(r"[ \t]+([^\W\d_][\w'\u2019-]*)")


def _key(m: re.Match) -> str:
    num = m.group(2).replace(",", "")
    if "." in num:
        num = num.rstrip("0").rstrip(".")
    sc = (m.group(3) or "").strip().casefold()
    sc = {"million": "m", "thousand": "k", "%": ""}.get(sc, sc)
    return num + sc


def _composite(text: str, m: re.Match) -> bool:
    """The figure is a part of a time or ratio (`07:30`, `1:8`, `10:30`): digit, colon, digit with no space."""
    a, b = m.start(), m.end()
    return (b + 1 < len(text) and text[b] == ":" and text[b + 1].isdigit()) or (a >= 2 and text[a - 1] == ":" and text[a - 2].isdigit())


def _years(tok: str) -> frozenset[int]:
    m = _YEAR.fullmatch(tok.strip()) or _YEAR.search(tok)
    if not m:
        return frozenset()
    y1 = int(m.group(1))
    out = {y1}
    if m.group(2):
        s = m.group(2)
        y2 = int(s) if len(s) == 4 else y1 // 100 * 100 + int(s)
        if y2 < y1:
            y2 += 100
        out.add(y2)
    return frozenset(out)


@dataclass
class Pair:
    key: str | None          # the value's figure, None for a time or ratio
    vstart: int              # offset of the value figure in the text
    year: frozenset[int] | None   # the label is a year / FY token (its years)
    q_words: list[list[str]]      # label readings used for a pair that HOLDS the claimed figure (most generous: more words, so fewer blocks)
    p_words: list[str]            # the label reading used for a pair the claim names (strict: fewer words)
    unitable: list[str] | None = None   # the label's words when its first word may be the previous value's unit
    heading: list[str] | None = None    # first pair of a run: the gap words in front of the label reading (a heading, a company name)
    hyear: frozenset[int] | None = None  # T-371b F2: the year heading (a line that is only a year, or a year word in front of the label) this pair sits under
    tail: list[str] | None = None        # T-371b F3: the words after the value up to a sentence end ("Note: 6 staff left."): prose, not a unit or a next label


def read(text: str) -> tuple[list[list[Pair]], set[int]] | None:
    """(runs of 2..CAP_PAIRS consecutive pairs, offsets of every figure that is a pair value in such a run), or None when the text is not read."""
    n = len(text)
    if n > CAP_TEXT or ": " not in text and ":\n" not in text and ":\t" not in text:
        return None
    runs: list[list[Pair]] = []
    cur: list[Pair] = []
    start = 0            # start of the gap to read the next label from
    first = True         # no pair of the current run precedes (the label may carry heading words)
    cur_hy: frozenset[int] | None = None   # year heading in effect for the pairs that follow (reset when a run closes)
    i = 0

    def close():
        nonlocal cur, cur_hy
        cur_hy = None
        if 2 <= len(cur) <= CAP_PAIRS:
            seen: dict[str, list[tuple[str, ...]]] = {}
            for pr in cur:
                if pr.unitable:
                    seen.setdefault(pr.unitable[0].casefold(), []).append(tuple(w.casefold() for w in pr.unitable[1:]))
            for pr in cur:    # the same first word in two gaps ("hours" before "Urgent ..." and "Routine ...") is a unit; a label that repeats whole ("Net profit") is not
                rests = seen.get(pr.unitable[0].casefold()) if pr.unitable else None
                if rests and len(rests) >= 2 and len(set(rests)) == len(rests):
                    pr.q_words = [pr.unitable[1:]]
            runs.append(cur)
        cur = []

    while True:
        c = text.find(":", i)
        if c < 0:
            break
        i = c + 1
        if c + 1 >= n or text[c + 1] not in _WS:
            continue                                   # 07:30, 1:8, https://: not a label colon
        vs = c + 1
        while vs < n and text[vs] in _WS:
            vs += 1
        gap = text[start:c]
        m = _FIG.match(text, vs) if vs < n else None
        if m is None:
            close()                                    # `Note: ...`, `Website: https...`: a prose colon ends the run
            start, first = c + 1, True
            continue
        # label: the words after the last boundary of the gap
        cuts = list(_BOUNDARY.finditer(gap))
        bounded = bool(cuts) and (not first or gap[cuts[-1].start()] in "\n|;")   # a comma or sentence end in flat text may close a heading, not a label
        seg = gap[cuts[-1].end():] if cuts else gap
        tail = gap[:cuts[-1].start()] if cuts else ""
        words = seg.split()
        year = None
        if words and _YEAR_WORD.match(words[-1]):
            year = _years(words[-1])           # a year or FY label is the year token alone (words before it are the previous value's unit or prose)
            q, p = [[]], []
        elif (not words or not any(ch.isalpha() for w in words for ch in w) or (not first and (len(words) > LABEL_WORDS or len(tail.split()) > TAIL_WORDS))):
            # empty or numeric label, a label too long to trust, or prose between the value and the label: not a pair; end the run
            close()
            start, first = _value_end(text, m), True
            continue
        elif first and not bounded and len(words) > 1:    # heading words may sit in front of the label
            q, p = [words[-1:]], words[-2:]
        elif not first and not bounded and len(words) > 1:   # the first word may be the unit of the previous value ("hours")
            q, p = [words, words[1:]], words[1:]
        else:
            q, p = [words[-LABEL_WORDS:]], words[-LABEL_WORDS:]
        key = None if _composite(text, m) else _key(m)
        if not year:
            hy = _year_heading(gap, cuts, words)
            if hy is not None:
                cur_hy = hy
        head = None
        if first:      # everything in front of the label reading is heading (company or council name, summary title)
            head = (gap[:cuts[-1].end()].split() if cuts else []) + words[:max(0, len(words) - len(p))] if not year else gap.split()
        cur.append(Pair(key, m.start(), year, q, p, words if (q and len(q) == 2) else None, head, None if year else cur_hy, _prose_tail(text, m)))
        start, first = _value_end(text, m), False
        if len(cur) > CAP_PAIRS:
            cur = []        # too long to trust; the next pairs start a new run (this one is dropped by close's cap check)
    close()
    starts = {p.vstart for r in runs for p in r}
    return (runs, starts) if runs else None


def _year_heading(gap: str, cuts: list, words: list[str]) -> frozenset[int] | None:
    """T-371b F2: the year a label sits under. Raw text: the line in front of the label is only a year (`2021` or `FY2021/22`). Flat text:
    a year word in front of the label words ("... 2022 Staff: 22", "2022 Net profit: 5"). None when there is none (the previous heading stays)."""
    if cuts and gap[cuts[-1].start()] == "\n":
        a = cuts[-2].end() if len(cuts) > 1 else 0
        line = gap[a:cuts[-1].start()].strip()
        if line and _YEAR_WORD.match(line):
            return _years(line)
    for j in range(len(words) - 2, -1, -1):
        if _YEAR_WORD.match(words[j]):
            return _years(words[j])
    return None


def _prose_tail(text: str, m: re.Match) -> list[str] | None:
    """T-371b F3: the 2 to 4 alphabetic words that follow a value and end in a full stop (`Note: 6 staff left.`), else None. A unit ("hours"),
    a next label or a table cell never ends that way, so such a pair is a sentence that happens to follow a colon."""
    e = _value_end(text, m)
    out: list[str] = []
    while len(out) < 5:
        w = _TAILWORD.match(text, e)
        if not w:
            break
        out.append(w.group(1))
        e = w.end()
    if 2 <= len(out) <= 4 and e < len(text) and text[e] in ".!?" and (e + 1 >= len(text) or text[e + 1] in _WS):
        return out
    return None


def _value_end(text: str, m: re.Match) -> int:
    e = m.end()
    while e + 1 < len(text) and text[e] == ":" and text[e + 1].isdigit():   # the rest of 07:30 / 1:8
        e += 1
        while e < len(text) and (text[e].isdigit()):
            e += 1
    return e


def _clause_of(span: str, pos: int) -> tuple[int, int]:
    a, b = 0, len(span)
    for m in _CLAUSE.finditer(span):
        if m.end() <= pos:
            a = m.end()
        elif m.start() >= pos:
            b = m.start()
            break
    return a, b


def _ymatch(a: frozenset[int], b: frozenset[int]) -> bool:
    """Two FY ranges (2022/23, 2023/24) match only when equal; a plain year matches any range or year that holds it."""
    return a == b if len(a) == 2 and len(b) == 2 else bool(a & b)


def _codelike(m: re.Match) -> bool:
    """A number that is not a quantity: 4+ digits, no comma, symbol or scale, and not a year (ISO 9001, 14001)."""
    return len(m.group(2)) >= 4 and not (m.group(1) or m.group(3) or "," in m.group(2) or "." in m.group(2)) and not _YEAR.fullmatch(m.group(2))


def _default_stem(w: str) -> str:
    w = w.casefold()
    for suf in ("ing", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[:-len(suf)]
    return w


def unbacked(span: str, quote: str, pool: list[str] | None = None, stem=None, stop=None) -> bool:
    """True when a figure of the claim is bound, in a `Label: value` run of the evidence, to a label other than the one the claim names."""
    stem = stem or _default_stem
    span = _CITE.sub(" ", span)[:CAP_SPAN]
    texts: list[str] = []
    for t in [quote, *(pool or [])]:
        if isinstance(t, str) and t and t not in texts:
            texts.append(t)
    read_ = [(t, read(t)) for t in texts]
    read_ = [(t, r) for t, r in read_ if r]
    if not read_:
        return False
    # the claim's figures and their clauses
    fy_spans = [(m.start(), m.end()) for m in _YEAR.finditer(span) if m.group(2) or m.group(0).upper().startswith("FY")]
    index = _figure_index(texts, read_)
    for fm in _FIG.finditer(span):
        if _composite(span, fm) or any(a <= fm.start() < b for a, b in fy_spans):
            continue
        if _figure_blocked(span, fm, index, stem, stop):
            return True
    return False


def _figure_index(texts, read_) -> tuple[set[str], dict[str | None, list[tuple[list[Pair], Pair]]]]:
    """One pass over the evidence (T-371 F1): the figure keys with at least one occurrence that is not a pair value in a run (composite,
    prose, or a text that is not read), and for each key the (run, pair) holders in evidence order. Keeps `_figure_blocked` linear in
    text + claim figures instead of rescanning every text per claim figure."""
    # id(t) is safe: `texts` is equality-deduped and `read_` holds those same objects, alive for the whole call. A caller that built `read_` from
    # copies would make every text look unread (all its figures "free"): that only removes blocks, but silently.
    starts_of = {id(t): r[1] for t, r in read_}
    free: set[str] = set()
    for t in texts:
        starts = starts_of.get(id(t), set())
        for m in _FIG.finditer(t):
            if _composite(t, m) or m.start() not in starts:
                free.add(_key(m))
    holders: dict[str | None, list[tuple[list[Pair], Pair]]] = {}
    for _t, (runs, _starts) in read_:
        for run in runs:
            for p in run:
                holders.setdefault(p.key, []).append((run, p))
    return free, holders


def _figure_blocked(span: str, fm: re.Match, index: tuple[set[str], dict[str | None, list[tuple[list[Pair], Pair]]]], stem, stop) -> bool:
    key = _key(fm)
    # 1. every occurrence of the figure in the evidence must be the value of a pair in a run; else it is backed elsewhere
    free, by_key = index
    if key in free:
        return False
    holders = by_key.get(key, [])
    if not holders:
        return False
    a, b = _clause_of(span, fm.start())
    # 2. the claim's year (one year token in the clause, not the figure itself)
    ys = [m for m in _YEAR.finditer(span, a, b) if not (m.start() <= fm.start() < m.end())]
    is_year_fig = bool(_YEAR.fullmatch(fm.group(2)))
    year_set = {frozenset(_years(m.group(0))) for m in ys}
    if len(year_set) == 1 and not is_year_fig and all(p.year is not None for _, p in holders):
        y = next(iter(year_set))
        if all(not _ymatch(p.year, y) for _, p in holders) and all(any(q.year and _ymatch(q.year, y) and q.key != key for q in run) for run, _ in holders):
            return True
    if any(p.year is not None for _, p in holders):
        return False
    # 2b. (T-371b F2) year-block layout: every pair holding the figure sits under a year heading other than the claim's, and the claim's year has its
    # own pair of the same label in the run, holding another value
    if len(year_set) == 1 and not is_year_fig and _year_block_blocked(span, fm, key, next(iter(year_set)), holders, a, b, stem, stop):
        return True
    # 3a. (T-371b F3) a pair that is really a sentence after a colon ("Note: 6 staff left.") next to a pair whose label is the sentence's first word
    # ("Staff: 52"): the claim attaches that word to the figure, so the figure is backed by its own sentence. Runs after the year checks, and only for
    # this shape: any other tail ("last year", "hours of report", "across sites") leaves main's label and year protections in place.
    cwt = None
    for run, h in holders:
        if not h.tail:
            continue
        if cwt is None:
            cwt = _claim_stems(span, fm, a, b, stem, stop)
        u = _lstems(h.tail[:1], stem, stop)
        if u and u <= cwt and any(q is not h and q.year is None and u <= _lstems(q.p_words, stem, stop) for q in run):
            return False
    # 3. a non-year label: the claim words next to the figure name another pair of the run better than the pairs that hold it
    cw0 = _claim_stems(span, fm, a, b, stem, stop)
    if not cw0:
        return False
    for run, h in holders:
        # a heading word (company, council, summary title) is never a label match, unless a label of the run uses it too
        labw = set()
        for q in run:
            labw |= _lstems(q.p_words, stem, stop)
            for ws in q.q_words:
                labw |= _lstems(ws, stem, stop)
        cw = cw0 - (_lstems(run[0].heading or [], stem, stop) - labw)
        if not cw:
            return False
        qs = max(len(cw & _lstems(ws, stem, stop)) for q in run if q.key == key and q.year is None for ws in q.q_words)
        best = max((len(cw & _lstems(q.p_words, stem, stop)) for q in run if q.key != key and q.year is None), default=0)
        if best < 1 or best <= qs:
            return False
    return True


def _no_years(ws: list[str]) -> list[str]:
    return [w for w in ws if not _YEAR_WORD.match(w)]


def _year_block_blocked(span, fm, key, y, holders, a, b, stem, stop) -> bool:
    if not all(p.hyear for _, p in holders) or any(_ymatch(p.hyear, y) for _, p in holders):
        return False
    cw = _claim_stems(span, fm, a, b, stem, stop)
    for run, h in holders:
        hl = _lstems(_no_years(h.p_words), stem, stop)
        if not hl or not (cw & hl):
            return False       # the claim does not name the label of the pair that holds the figure: not read
        if not any(q.hyear and _ymatch(q.hyear, y) and q.key != key and q.year is None and _lstems(_no_years(q.p_words), stem, stop) == hl for q in run):
            return False
    return True


def _lstems(ws, stem, stop) -> set[str]:
    out = set()
    for w in ws:
        for t in _WORD.findall(w):
            s = stem(t)
            if len(t) < 2 or (stop is not None and (t.casefold() in stop or s in stop)) or (t.isdigit() and _YEAR.fullmatch(t)):
                continue
            out.add(s)
    return out


def _claim_stems(span: str, fm: re.Match, a: int, b: int, stem, stop) -> set[str]:
    """Stems of the words of the claim clause next to the figure: from the previous quantity to the next one (so "48 staff in 3 offices" does not
    lend "offices" to the 48), without the figure itself, years and stop words."""
    lo, hi = a, b
    for m in _FIG.finditer(span, a, b):
        if m.start() == fm.start() or _codelike(m):
            continue
        if m.end() <= fm.start():
            lo = max(lo, m.end())
        else:
            hi = min(hi, m.start())
            break
    out = set()
    for w in _WORD.finditer(span, lo, hi):
        t = w.group(0)
        if t.isdigit() and (_YEAR.fullmatch(t) or t == fm.group(2).replace(",", "")):
            continue
        if len(t) < 2 and not t.isdigit():
            continue
        s = stem(t)
        if stop is not None and (t.casefold() in stop or s in stop):
            continue
        out.add(s)
    return out
