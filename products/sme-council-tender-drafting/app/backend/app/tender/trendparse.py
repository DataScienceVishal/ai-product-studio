"""T-346 slice A: trend backing as a structured parse (DESIGN-T-346.md; reviewer PASS, reviews/T-346-design-review.md).

Pure functions, no I/O, no import from claimcheck (claimcheck passes its normaliser in as `prep`). The only caller is
`claimcheck._trend_unbacked`; the only thing this module can do is stop that function returning True (block) for a trend word on a figure.

The rule that makes it safe: every cited passage must be explained by a small grammar, token by token. Any token the grammar cannot place
gives None (no facts), and then nothing is recovered and the block stands. There is no word list of bad words ("forecast", "modelled" ...);
they fail because they are not in the grammar. A trend is backed only by exact equality between parsed facts and the claim.

Slice A grammars: year-column tables only (P0 to P5, M0 to M7). Captions (P8), comparatives (P6), status sentences (P9) and prose pairs (P7)
belong to slices B and C: their blocks stay unconsumed, so P2 gives None.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Callable

from .draft import APP_PASSAGE_CHARS

# A grammar of a slice that is off leaves its blocks unconsumed, and P2 then gives None.
_T346_SLICES = frozenset({"A"})
_GRAMMAR_SLICE = {"T": "A", "B": "B", "ST": "B", "CAP": "B", "C": "C"}

PASSAGE_CUT = APP_PASSAGE_CHARS   # a passage this long may have been cut by live_passages (draft.APP_PASSAGE_CHARS). T-351: the text received keeps its line breaks
#   (a blank line is two characters there, one in the flat form that was cut), so it is never SHORTER than the flat form: P0 can only fire more often, never less.
CLAIM_CAP = 5000                  # a claim longer than this is not read
MAX_TOKENS = 1000
MAX_FACTS = 200
CORNERS = frozenset({"metric", "measure", "indicator", "item", "kpi"})

# the trend vocabulary of claimcheck (_T_UP, _T_DOWN, _T_RATIO); a test keeps the two in step
T_UP = frozenset("rose risen rises grew grown grows climbed climbs jumped surged soared increased increases rising growing climbing increasing".split())
T_DOWN = frozenset("fell fallen falls dropped drops declined declines decreased decreases reduced reduces falling dropping declining decreasing reducing".split())
T_RATIO = {"doubled": ("up", 2.0), "tripled": ("up", 3.0), "trebled": ("up", 3.0), "quadrupled": ("up", 4.0), "halved": ("down", 2.0)}


@dataclass(frozen=True)
class Fact:
    metric: tuple[str, ...]   # lower-case label words, last word plural-folded; never stemmed beyond a trailing "s"
    value: Decimal            # scale applied: 2.41m -> 2410000
    unit: str                 # "£" | "%" | "n"
    period: int               # year; FY2024 -> 2024
    dated: bool               # always True in slice A (the undated current figure of a comparative is slice B)
    qualifier: str            # "actual" | "unknown" (actual is assigned positively, P5; never by the absence of a word)
    shape: str                # "table_cell" in slice A
    group: tuple              # (passage no, block no, row no): X and Y must share it
    fy: bool = False          # the period came from an FY column


@dataclass(frozen=True)
class Tok:
    kind: str
    text: str
    start: int
    end: int


# --- P1 tokenizer: one left-to-right pass, closed token classes ----------------------------------------------------------------------------
_FIG = r"£?(?:[0-9]{1,3}(?:,[0-9]{3})+(?:\.[0-9]+)?|[0-9]+(?:\.[0-9]+)?)(?:bn|m|k)?%?"
_TOK = re.compile(
    r"(?P<WS>[ \t\n]+)"
    r"|(?P<FYY>[Ff][Yy] ?(?:19|20)[0-9]{2})"
    r"|(?P<FIG>" + _FIG + r")"
    r"|(?P<WORD>[A-Za-z]+)"
    r"|(?P<PIPE>\|)|(?P<DASHES>-+)|(?P<LP>\()|(?P<RP>\))|(?P<COLON>:)|(?P<COMMA>,)|(?P<SEMI>;)|(?P<STOP>\.)"
    r"|(?P<OTHER>.)", re.ASCII | re.DOTALL)
_YEAR_RE = re.compile(r"(?:19|20)[0-9]{2}")
_FY_DIGITS = re.compile(r"[0-9]{4}")
_SCALE = {"": Decimal(1), "k": Decimal(1000), "m": Decimal(1000000), "bn": Decimal(1000000000)}


def tokenize(text: str, cap: int = MAX_TOKENS) -> list[Tok] | None:
    """P1. None for anything the grammar cannot place: non-ASCII letters or digits, a bad digit run (`2,97`, `1,2,3`, `2.41.5`, `2026E`,
    `5,2000`), an OTHER character (`*`, `†`, `>`, `/`, a zero-width mark), a Decimal error, or more than `cap` tokens."""
    for c in text:
        if ord(c) > 127 and c != "£" and (c.isalnum() or c.isdigit()):
            return None   # fullwidth digits, Cyrillic look-alikes
    out: list[Tok] = []
    n = len(text)
    pos = 0
    while pos < n:
        m = _TOK.match(text, pos)
        if m is None:
            return None
        kind, s, e = m.lastgroup, m.start(), m.end()
        t = m.group()
        if kind in ("FIG", "FYY"):
            if s and text[s - 1].isascii() and text[s - 1].isalnum():
                return None   # glued to a letter or digit on the left ("Q1", "FY24" is WORD+FIG and lands here)
            nxt = text[e:e + 2]
            if nxt[:1].isascii() and nxt[:1].isalnum():
                return None   # glued on the right ("2026E", "5mm", "2.41million")
            if nxt[:1] in (",", ".") and nxt[1:2].isdigit():
                return None   # "2,97", "2.41.5"
            if kind == "FYY":
                kind = "FY_YEAR"
            elif _YEAR_RE.fullmatch(t):
                kind = "YEAR"
        elif kind == "WORD" and e < n and text[e].isascii() and text[e].isdigit():
            return None   # a letter run glued to a digit run on the right ("Q1", "FY24")
        if kind == "OTHER":
            return None
        out.append(Tok(kind, t, s, e))
        if len(out) > cap:
            return None
        pos = e
    return out


def fig_value(t: str) -> tuple[Decimal, str] | None:
    """(value with scale applied, unit) of one FIG token text; None on an impossible figure."""
    unit = "%" if t.endswith("%") else "n"
    if t.startswith("£"):
        if unit == "%":
            return None
        unit = "£"
    s = t.lstrip("£").rstrip("%")
    scale = ""
    for sc in ("bn", "m", "k"):
        if s.endswith(sc):
            scale, s = sc, s[:-len(sc)]
            break
    try:
        return Decimal(s.replace(",", "")) * _SCALE[scale], unit
    except InvalidOperation:
        return None


def year_of(t: Tok) -> int:
    return int(t.text[-4:])


def fold_label(words: list[str]) -> tuple[str, ...]:
    """M6: lower-case words; the only folding is a trailing "s" on the last word. No stems, no generic-word dropping, no synonyms."""
    w = [x.lower() for x in words]
    if w and len(w[-1]) > 3 and w[-1].endswith("s") and not w[-1].endswith("ss"):
        w[-1] = w[-1][:-1]
    return tuple(w)


# --- P5 period and qualifier ---------------------------------------------------------------------------------------------------------------
def qualifier(period: int, fy: bool, now_year: int) -> str:
    """"actual" only when the period has certainly ended. The current calendar year may be a part year; a UK FY2025 can end in March 2026."""
    return "actual" if (period + 1 < now_year if fy else period < now_year) else "unknown"


# --- P3/P4 table grammar -------------------------------------------------------------------------------------------------------------------
def _nl(t: Tok) -> int:
    return t.text.count("\n") if t.kind == "WS" else 0


def _cell_at(toks: list[Tok], j: int) -> tuple[list[Tok], int] | None:
    """The cell after the PIPE at toks[j]: its tokens with WS trimmed, and the index of the PIPE that closes it. None when there is no closing PIPE
    or the cell holds a newline (a row never spans lines)."""
    k = j + 1
    n = len(toks)
    cell: list[Tok] = []
    while k < n and toks[k].kind != "PIPE":
        if _nl(toks[k]):
            return None
        cell.append(toks[k])
        k += 1
    if k >= n:
        return None
    while cell and cell[0].kind == "WS":
        cell.pop(0)
    while cell and cell[-1].kind == "WS":
        cell.pop()
    return cell, k


def _label(cell: list[Tok]) -> tuple[str, ...] | None:
    """1 to 5 WORD tokens separated by single spaces and nothing else: no digits, brackets or dash."""
    w = [t for t in cell if t.kind == "WORD"]
    if not 1 <= len(w) <= 5 or len(cell) != 2 * len(w) - 1:
        return None
    if any(t.kind == "WS" and t.text != " " for t in cell):
        return None
    if any(i % 2 == 0 and t.kind != "WORD" or i % 2 == 1 and t.kind != "WS" for i, t in enumerate(cell)):
        return None
    return fold_label([t.text for t in w])


def _parse_table(toks: list[Tok], i: int, lines: list[int], no: int, blk: int, now_year: int) -> tuple[list[Fact], int] | None:
    """One table starting at the PIPE toks[i]: (facts, index after the table) or None."""
    n = len(toks)
    # P3 header: corner | YEAR | YEAR [| YEAR ...] |
    c = _cell_at(toks, i)
    if c is None:
        return None
    corner, j = c
    if corner and not (len(corner) == 1 and corner[0].kind == "WORD" and corner[0].text.lower() in CORNERS):
        return None
    years: list[Tok] = []
    while True:
        c = _cell_at(toks, j)
        if c is None or len(c[0]) != 1 or c[0][0].kind not in ("YEAR", "FY_YEAR"):
            break
        years.append(c[0][0])
        j = c[1]
    if len(years) < 2 or len({t.kind for t in years}) != 1:
        return None
    ys = [year_of(t) for t in years]
    if len(set(ys)) != len(ys) or ys != sorted(ys) and ys != sorted(ys, reverse=True):
        return None
    fy = years[0].kind == "FY_YEAR"
    width = 1 + len(years)
    row_lines = [lines[i]]
    k = j + 1
    body: list[tuple[tuple[str, ...], list[Tok]]] = []
    dashes_ok = True
    seen: set[tuple[str, ...]] = set()
    while True:
        m, gap = k, 0
        while m < n and toks[m].kind == "WS":
            gap += _nl(toks[m])
            m += 1
        if m >= n:
            k = m
            break
        if toks[m].kind != "PIPE":
            return None   # a prose or caption line after the table: unconsumed (P2)
        if gap >= 2:
            k = m
            break   # a blank line ends the table; a following pipe row must start a new table with its own year header
        cells: list[list[Tok]] = []
        p = m
        for _ in range(width):
            c = _cell_at(toks, p)
            if c is None:
                return None
            cells.append(c[0])
            p = c[1]
        if dashes_ok and not body and all(len(x) == 1 and x[0].kind == "DASHES" for x in cells):
            dashes_ok = False
            row_lines.append(lines[m])
            k = p + 1
            continue
        dashes_ok = False
        lab = _label(cells[0])
        if lab is None or lab in seen:
            return None   # text row, second header, repeated label
        if any(len(x) != 1 or x[0].kind != "FIG" for x in cells[1:]):
            return None
        seen.add(lab)
        body.append((lab, [x[0] for x in cells[1:]]))
        row_lines.append(lines[m])
        k = p + 1
    if len(set(row_lines)) < len(row_lines) and len(body) > 1:
        return None   # flattened (any two rows share a line): nothing separates a second table from a second row, so one body row only
    facts: list[Fact] = []
    for r, (lab, figs) in enumerate(body):
        for yt, ft in zip(years, figs):
            fv = fig_value(ft.text)
            if fv is None:
                return None
            per = year_of(yt)
            facts.append(Fact(lab, fv[0], fv[1], per, True, qualifier(per, fy, now_year), "table_cell", (no, blk, r), fy))
    return facts, k


def parse_passage(received: str, no: int, now_year: int, prep: Callable[[str], str | None] | None = None) -> list[Fact] | None:
    """P0 to P4 for one cited passage as the checker receives it. None = not fully explained = no recovery."""
    if len(received) >= PASSAGE_CUT:
        return None   # P0, on the text AS RECEIVED, before any normalisation (`£3.41 m` -> `£3.41m` cannot shrink a cut passage under the limit)
    text = prep(received) if prep else received
    if text is None:
        return None
    toks = tokenize(text)
    if toks is None:
        return None
    lines: list[int] = []
    ln = 0
    for t in toks:
        lines.append(ln)
        ln += _nl(t)
    facts: list[Fact] = []
    n, i, blk = len(toks), 0, 0
    while True:
        while i < n and toks[i].kind == "WS":
            i += 1
        if i >= n:
            return facts
        if toks[i].kind != "PIPE" or "T" not in {g for g, s in _GRAMMAR_SLICE.items() if s in _T346_SLICES}:
            return None   # a block no enabled grammar consumes (P2)
        r = _parse_table(toks, i, lines, no, blk, now_year)
        if r is None:
            return None
        facts += r[0]
        if len(facts) > MAX_FACTS:
            return None
        i, blk = r[1], blk + 1


# --- M1 claim grammar ----------------------------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class _Claim:
    label: tuple[str, ...]
    value: Decimal
    unit: str
    year: tuple[int, bool] | None   # (year, is FY) or None


def _verb(w: str) -> tuple[str, float] | None:
    w = w.lower()
    if w in T_UP:
        return "up", 0.0
    if w in T_DOWN:
        return "down", 0.0
    return T_RATIO.get(w)


def _parse_claim(raw: str, d: str, k: float, yft: str, nm: int, wst: int) -> _Claim | None:
    toks = tokenize(raw) if len(raw) <= CLAIM_CAP else None
    if toks is None:
        return None
    t = [x for x in toks if x.kind != "WS"]
    p = 0
    prefix_year: tuple[int, bool] | None = None
    if len(t) >= 3 and t[0].kind == "WORD" and t[0].text.lower() == "in" and t[1].kind == "YEAR" and t[2].kind == "COMMA":
        prefix_year = (year_of(t[1]), False)
        p = 3
    e = p
    while e < len(t) and t[e].kind not in ("COMMA", "SEMI", "STOP"):
        e += 1
    c = t[p:e]
    q = 0
    if q < len(c) and c[q].kind == "WORD" and c[q].text.lower() in ("the", "our"):
        q += 1
    lab: list[str] = []
    while q < len(c) and c[q].kind == "WORD" and _verb(c[q].text) is None:
        lab.append(c[q].text)
        q += 1
    if not 1 <= len(lab) <= 5 or q >= len(c) or c[q].kind != "WORD":
        return None
    vb = _verb(c[q].text)
    if vb is None or c[q].start != wst or vb[0] != d or vb[1] != k:
        return None   # M0: the VERB token must be the caller's trend word
    q += 1
    if q < len(c) and c[q].kind == "WORD" and c[q].text.lower() == "to":
        q += 1
    if q >= len(c) or c[q].kind != "FIG" or c[q].start != nm or c[q].text != yft:
        return None
    fv = fig_value(c[q].text)
    if fv is None:
        return None
    q += 1
    year = None
    if q < len(c) and c[q].kind == "WORD" and c[q].text.lower() == "in":
        if q + 1 >= len(c) or c[q + 1].kind not in ("YEAR", "FY_YEAR"):
            return None
        year = (year_of(c[q + 1]), c[q + 1].kind == "FY_YEAR")
        q += 2
    if q != len(c):
        return None
    rest = t[e:]   # nothing may follow the trend clause except one final full stop (word-only tails carry invented figures or magnitudes)
    if rest and not (len(rest) == 1 and rest[0].kind == "STOP"):
        return None
    if prefix_year is not None:
        if year is not None and year != prefix_year:
            return None
        year = year or prefix_year
    inside = {id(x) for x in t[:p] + c}
    if any(x.kind in ("FIG", "YEAR", "FY_YEAR") and id(x) not in inside for x in t):
        return None   # N1: no digit-bearing token outside the prefix and the trend clause
    return _Claim(fold_label(lab), fv[0], fv[1], year)


# --- M2 to M7 matcher ----------------------------------------------------------------------------------------------------------------------
def _in(quote: str, passage: str) -> bool:
    q = " ".join(quote.split())
    return bool(q) and q in " ".join(passage.split())


def backs(span: str, pool: list[str] | None, quote: str, d: str, k: float, yft: str, nm: int, wst: int, now_year: int,
          cache: dict | None = None, prep: Callable[[str], str | None] | None = None) -> bool:
    """True only when the trend word (d, k) at `wst` bound to the figure `yft` at `nm` of `span` is backed by an exact pair of table facts of the
    claim's metric in the cited passages. `span` is the claim with citation marks stripped; `prep` is claimcheck's normaliser (NBSP and scale gaps),
    returning None when folding (NFKC, zero-width, look-alikes, markdown emphasis) would change the text (M0). False at the first failed check."""
    if not pool or not quote:
        return False
    cache = {} if cache is None else cache
    raw = prep(span) if prep else span
    if raw is None:
        return False
    cl = _parse_claim(raw, d, k, yft, nm, wst)
    if cl is None:
        return False
    facts: list[Fact] = []
    for i, p in enumerate(pool):
        if i not in cache:
            cache[i] = parse_passage(p, i, now_year, prep)
        if cache[i] is None:
            return False   # M2: every cited passage parses (a forecast note in a second passage gives None)
        facts += cache[i]
    mine = [f for f in facts if f.metric == cl.label]
    ys = [f for f in mine if f.qualifier == "actual" and f.value == cl.value and f.unit == cl.unit]
    if len(ys) != 1:
        return False
    y = ys[0]
    if not _in(quote, pool[y.group[0]]):
        return False
    xs = [f for f in mine if f.group == y.group and f.qualifier == "actual" and f.unit == y.unit and f.period < y.period]
    if not xs:
        return False
    x = max(xs, key=lambda f: f.period)
    if sum(f.period == x.period for f in mine) != 1 or sum(f.period == y.period for f in mine) != 1:
        return False   # M3: a second value for either period anywhere in the pool
    if cl.year is not None:
        if (y.period, y.fy) != cl.year:   # M4: the claim year is Y's period and the same kind
            return False
    elif y.period != max(f.period for f in mine):
        return False   # M4: no claim year: Y must be the latest period of any fact of the metric, whatever its qualifier
    if k:
        if x.value <= 0 or y.value <= 0:
            return False
        r = float(y.value / x.value) if d == "up" else float(x.value / y.value)
        if abs(r - k) > 0.12 * k:
            return False
    elif not ((d == "up" and x.value < y.value) or (d == "down" and x.value > y.value)):
        return False   # M5
    # M7: no status sentence (P9, slice B) names the label; slice A has no status grammar, so none can exist
    return True
