"""T-350 slice 1: three classes of trend claim that must be shown by the cited passage, not just worded.

  1. multiplier words (doubled, halved, tripled, tenfold, "twice as many"): the same row / sentence of a cited passage must hold two figures
     of the same kind whose ratio is within 2% of the claimed one (doubled = [1.96, 2.04]); dated figures must run the claimed way.
  2. "every year", "each year", "year on year", "steadily", "both sites fell", "all three depots improved": a series (table row or dated prose)
     or a set of member rows must be SHOWN, and every step / member must move the claimed way.
  3. "rose from X to Y" / "fell to Y from X": the figures must run that way, and where the passage dates X and Y (year-column table, "X in 2022")
     the dates must agree.

`unbacked(...)` only ever returns True (= block). It adds no export path. Anything it cannot read or place means "unbacked" for the
classes 1 and 2 (allow-list); class 3 blocks only on a shown contradiction or a self-contradicting claim (so unreadable passages keep main's behaviour).
Pure functions, no I/O, linear in the input (every scan is capped).
"""
from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation


def unit_key(word: str) -> str:
    """T-486 (T-485 L1): dictionary key for a word an (?i) pattern matched. Python's case-insensitive matching also accepts the Turkish
    dotless/dotted i ("m\u0131ll\u0131on", "M\u0130LL\u0130ON"), which casefold() does not map back to "i"; without this the lookup raised KeyError
    and the whole draft went unchecked. The Kelvin sign and long s already casefold to "k" and "s"."""
    return word.casefold().replace("i\u0307", "i").replace("\u0131", "i")


CAP = 6000          # characters of any one passage or span read
TOL = Decimal("0.02")   # relative tolerance on a claimed ratio: doubled = [1.96, 2.04]
TOL_K3 = Decimal("0.06")   # T-357: relative tolerance for k >= 3 (quadrupled over 4.2x = 5% off is honest rounding; 3.5x for tripled is 17% off and blocks)
_WORDN = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}

_FIG = r"(?<![\d,.])£?(?:\d{1,3}(?:,\d{3}){1,5}|\d{1,15})(?:\.\d{1,10})?(?:bn|m|k)?%?"
_FIGRE = re.compile(_FIG)
_YEAR = re.compile(r"(?<![\d.,£])(?:19|20)\d\d(?![\d%]|\.\d)")
_MUL_PATTERNS = [   # (regex, direction, ratio)
    (r"\b(?:re)?doubl(?:ed|ing)\b", "up", 2), (r"\btwo[\s-]?fold\b", "up", 2), (r"\btwice\s+(?:as|the|that|those|its|their|our|this|last|(?:19|20)\d\d(?:'s)?)\b", "up", 2),
    (r"\bdouble\s+(?:the|that|those|its|their|our|this|last|(?:19|20)\d\d(?:'s)?)\b", "up", 2), (r"\bby\s+a\s+factor\s+of\s+two\b", "up", 2),
    (r"\b(?:tripl(?:ed|ing)|trebl(?:ed|ing)|three[\s-]?fold)\b", "up", 3), (r"\bby\s+a\s+factor\s+of\s+three\b", "up", 3), (r"\bthree\s+times\s+(?:as|the)\b", "up", 3),
    (r"\b(?:quadrupl(?:ed|ing)|four[\s-]?fold)\b", "up", 4), (r"\bby\s+a\s+factor\s+of\s+four\b", "up", 4), (r"\bfour\s+times\s+(?:as|the)\b", "up", 4),
    (r"\b(?:quintupl(?:ed|ing)|five[\s-]?fold)\b", "up", 5), (r"\bby\s+a\s+factor\s+of\s+five\b", "up", 5), (r"\bfive\s+times\s+(?:as|the)\b", "up", 5),
    (r"\b(?:six[\s-]?fold|by\s+a\s+factor\s+of\s+six)\b", "up", 6), (r"\b(?:seven[\s-]?fold|by\s+a\s+factor\s+of\s+seven)\b", "up", 7),
    (r"\b(?:eight[\s-]?fold|by\s+a\s+factor\s+of\s+eight)\b", "up", 8), (r"\b(?:nine[\s-]?fold|by\s+a\s+factor\s+of\s+nine)\b", "up", 9),
    (r"\b(?:ten[\s-]?fold|by\s+a\s+factor\s+of\s+ten|ten\s+times\s+(?:as|the))\b", "up", 10),
    (r"\bhalv(?:ed|ing)\b", "down", 2), (r"\bhalf\s+(?:as|the)\b", "down", 2), (r"\b(?:in|by)\s+(?:a\s+)?half\b(?![\s-]+(?:an?[\s-]+)?(?:hour|day|term|minute|week|year)s?\b)", "down", 2),
]
_MUL = [(re.compile(p, re.I), d, k) for p, d, k in _MUL_PATTERNS]
_NUMFACTOR = re.compile(r"(?i)\bby\s+a\s+factor\s+of\s+(\d+(?:\.\d+)?)\b")
_NUMTIMES = re.compile(r"(?i)\b(\d+(?:\.\d+)?)\s*(?:times|x)\s+(?:as|the|more|higher|larger|greater)\b")
_UP = frozenset("rise grow climb jump surge soar increase rose risen rises grew grown grows climbed climbs jumped surged soared increased increases rising growing climbing increasing higher greater up expand expands expanded expanding widen widens widened widening lengthen lengthens lengthened lengthening leapt leaped rocketed enlarged enlarge".split())
_DOWN = frozenset("fall drop decline decrease reduce shrink fell fallen falls dropped drops declined declines decreased decreases reduced reduces falling dropping declining decreasing reducing lower fewer shrank shrinking shrinks shrunk dip dips dipped dipping slip slips slipped slipping ease eases eased easing shorten shortens shortened shortening narrow narrows narrowed narrowing sank sunk slump slumped plunge plunged tumble tumbled slid down cut".split())
# T-357: verbs that only the from-to check reads (used when the listed _UP/_DOWN words give no direction, so they can only add blocks)
_UP2 = frozenset("spiked spike spikes spiking".split())
_DOWN2 = frozenset("plummeted plummet plummets plummeting contracted trimmed trim trims trimming lowered lowers lowering tailed slashed halved".split())
_NEUTRAL = frozenset("improve improved improving improves improvement better".split())   # direction depends on the metric: any ONE uniform direction
_SERIES = re.compile(r"(?i)\b(?:every|each)\s+(?:single\s+)?(?:financial\s+|calendar\s+)?(?:year|quarter|month|term|period|week)\b|\byear[\s-]+(?:on|after|over)[\s-]+year\b|\byear[\s-]+by[\s-]+year\b|\bannually\b|\buninterrupted(?:ly)?\b|\bunbroken\b|\b(?:steadily|consistently|continuously|successive(?:ly)?|consecutive(?:ly)?|without\s+exception)\b")
_MEMBER = r"(?:site|depot|branch|location|office|school|centre|center|region|team|contract|ward|property|store|venue|service)s?"
_COLL = re.compile(r"(?i)\b(both|across\s+the\s+board|(?:every|each)\s+" + _MEMBER + r"|the\s+(?:two|three|four|five|six|seven|eight|nine|ten|\d+)\s+(?!(?:year|month|week|day|quarter|period|term)s\b)[a-z]+s|all(?:\s+(?:of\s+)?(?:the\s+)?(?:two|three|four|five|six|seven|eight|nine|ten|\d+))?|every\s+one\s+of|each\s+of(?:\s+the)?(?:\s+(?:two|three|four|five|six|seven|eight|nine|ten|\d+))?)\b")
_GENERIC_CORNER = frozenset({"", "metric", "measure", "indicator", "item", "kpi"})
_STOP = frozenset("the a an of in and to for at on by with our we was were is are from year years total number numbers rate rates".split())
_MONTHS = frozenset("january february march april may june july august september october november december".split())


def _val(tok: str) -> tuple[Decimal, str] | None:
    t = tok.strip()
    wm = re.fullmatch(r"(?i)(.+?)\s*(million|thousand|billion)", t)
    if wm:
        base = _val(wm.group(1))
        if base:
            return base[0] * {"million": Decimal(10) ** 6, "thousand": Decimal(1000), "billion": Decimal(10) ** 9}[unit_key(wm.group(2))], base[1]
    unit = "%" if t.endswith("%") else "£" if t.startswith("£") else "n"
    t = t.rstrip("%").lstrip("£")
    mult = Decimal(1)
    for suf, m in (("bn", Decimal(10) ** 9), ("m", Decimal(10) ** 6), ("k", Decimal(1000))):
        if t.endswith(suf):
            t, mult = t[:-len(suf)], m
            break
    try:
        return Decimal(t.replace(",", "")) * mult, unit
    except InvalidOperation:
        return None


def _is_year_tok(tok: str) -> bool:
    return bool(re.fullmatch(r"(?:19|20)\d\d", tok))


def _figs(text: str) -> list[tuple[Decimal, str, int, int]]:
    """(value, unit, start, end) of each figure; a bare year is not one."""
    out = []
    for m in _FIGRE.finditer(text[:CAP]):
        if _is_year_tok(m.group(0)):
            continue
        if m.start() and text[m.start() - 1] in "-/." or text[m.end():m.end() + 1] in ("/",):
            continue
        v = _val(m.group(0))
        if v:
            out.append((v[0], v[1], m.start(), m.end()))
        if len(out) >= 200:
            break
    return out


def _ratio_ok(small: Decimal, big: Decimal, k: Decimal, at_least: bool = False) -> bool:
    """big/small within TOL of k; "more than doubled" (at_least) needs ratio >= k itself (no cap)."""
    if small <= 0:
        return False
    r = big / small
    if at_least:
        return r >= k   # "more than doubled": any ratio of at least k, no upper cap
    # T-366: the wider band is for whole-number multipliers k=3..10 only; a decimal factor (3.4) keeps the strict tolerance
    wide = 3 <= k <= 10 and k == k.to_integral_value() and k.as_tuple().exponent >= 0   # T-366b: '4.0' is written as a decimal factor
    return abs(r - k) <= (TOL_K3 if wide else TOL) * k


_ATLEAST = re.compile(r"(?i)\b(?:more\s+than|over|at\s+least|upwards?\s+of|exceeded)\s+(?:(?:re)?(?:doubl|tripl|trebl|quadrupl|quintupl)(?:ed|ing)|halv(?:ed|ing)|twice|double|half|(?:[a-z]+[\s-]?fold)|(?:[a-z]+|\d+(?:\.\d+)?)\s+times)\b")


# ---- passage structure -----------------------------------------------------------------------------------------------------------------------
class Table:
    def __init__(self, corner: str, years: list[int], rows: list[tuple[str, list[Decimal | None], list[str]]]):
        self.corner, self.years, self.rows = corner, years, rows


def _cells(line: str) -> list[str]:
    s = line.strip()
    if not s.startswith("|"):
        return []
    s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def _row_vals(cells: list[str]) -> list[Decimal | None]:
    out = []
    for x in cells:
        v = _val(x) if _FIGRE.fullmatch(x) and not _is_year_tok(x) else None
        out.append(v[0] if v else None)
    return out


def _flat_table(text: str) -> list[Table]:
    """A one-line table (rows joined by `| |`, as the production rules see it): `corner | YEAR ... | label | FIG ...` with exactly ONE body row, or the
    transposed `Year | Name | | YEAR | FIG | | YEAR | FIG ...`. Anything else is not read."""
    t = text.strip()
    if not (t.startswith("|") and t.endswith("|")):
        return []
    cells = [c.strip() for c in t[1:-1].split("|")]
    cells = [c for c in cells if not re.fullmatch(r":?-{2,}:?", c)]
    if len(cells) > 400:
        return []
    corner = cells[0]
    i = 1
    ys = []
    while i < len(cells) and _is_year_tok(cells[i]):
        ys.append(int(cells[i]))
        i += 1
    if len(ys) >= 2 and len(set(ys)) == len(ys) and (ys == sorted(ys) or ys == sorted(ys, reverse=True)):
        rest = cells[i:]
        while rest and rest[0] == "":
            rest = rest[1:]
        if len(rest) == len(ys) + 1 and rest[0] and "" not in rest:
            return [Table(corner.casefold(), ys, [(rest[0], _row_vals(rest[1:]), rest[1:])])]
        return []
    # transposed: header `Year | Name`, then `YEAR | FIG` rows split by empty cells
    if corner and len(cells) >= 2 and cells[1] and not _is_year_tok(cells[1]) and (len(cells) < 3 or cells[2] == ""):
        name, rows, j = cells[1], [], 2
        while j < len(cells):
            while j < len(cells) and cells[j] == "":
                j += 1
            if j + 1 < len(cells) and _is_year_tok(cells[j]) and cells[j + 1] != "" and (j + 2 >= len(cells) or cells[j + 2] == ""):
                rows.append((int(cells[j]), cells[j + 1]))
                j += 2
            else:
                return []
        yrs = [y for y, _ in rows]
        if len(yrs) >= 2 and len(set(yrs)) == len(yrs) and (yrs == sorted(yrs) or yrs == sorted(yrs, reverse=True)):
            return [Table(corner.casefold(), yrs, [(name, _row_vals([x for _, x in rows]), [x for _, x in rows])])]
    return []


def tables_of(text: str) -> list[Table]:
    """Year-column tables of a passage. Line-keeping text: consecutive pipe lines whose first row is `corner | YEAR | YEAR ...` (years distinct,
    strictly monotone); a body row is `label | FIG ...` of the header's width, any other row is skipped. A one-line text: `_flat_table`."""
    if "\n" not in text.strip():
        return _flat_table(text)
    out: list[Table] = []
    block: list[list[str]] = []
    for line in text[:CAP * 2].split("\n") + [""]:
        c = _cells(line)
        if c:
            block.append(c)
            continue
        if block:
            h = block[0]
            ys = [int(x) for x in h[1:] if _is_year_tok(x)] if len(h) >= 3 else []
            if len(ys) == len(h) - 1 and len(set(ys)) == len(ys) and (ys == sorted(ys) or ys == sorted(ys, reverse=True)):
                rows = []
                for r in block[1:]:
                    if all(re.fullmatch(r":?-{2,}:?|", x) for x in r):
                        continue
                    if len(r) != len(h) or not r[0]:
                        continue
                    rows.append((r[0], _row_vals(r[1:]), r[1:]))
                out.append(Table(h[0].casefold(), ys, rows))
            block = []
    return out


def _prose_units(text: str) -> list[str]:
    """Non-table text split into sentences."""
    lines = [ln for ln in text[:CAP * 2].split("\n") if not ln.strip().startswith("|")]
    return [s for ln in lines for s in re.split(r"(?<=[.!?;])\s+", ln) if s.strip()][:400]


def _dated_prose(sent: str) -> list[tuple[Decimal, str, int]]:
    """`FIG in YEAR` / `FIG (YEAR)` / `YEAR: FIG` pairs of one sentence (value, unit, year)."""
    out = []
    for m in re.finditer(r"(" + _FIGU + r")\s*(?:\(\s*|\s+(?:in|for)\s+(?:FY\s?)?)((?:19|20)\d\d)\b(?!\s*:)", sent):   # "70 (2023: 64)": 2023 dates the 64, not the 70
        v = _figu_val(m.group(1))
        if v and not _is_year_tok(m.group(1).split()[0]):
            out.append((v[0], v[1], int(m.group(2))))
    for m in re.finditer(r"\b((?:19|20)\d\d)\s*:\s*(" + _FIGU + r")", sent):
        v = _figu_val(m.group(2))
        if v and not _is_year_tok(m.group(2).split()[0]):
            out.append((v[0], v[1], int(m.group(1))))
    return out[:40]


def _toks(t: str) -> str:
    """Words of a text, cell bars and `---` separator cells dropped, casefolded: how a quote is found in a passage."""
    return " ".join(w for w in re.split(r"[\s|]+", t.casefold()) if w and not re.fullmatch(r":?-+:?", w))


def _evidence(quote: str, pool: list[str]) -> list[str]:
    """The cited passages that contain the quote (bars, separator cells and whitespace ignored); none -> nothing is read (fail closed)."""
    q = _toks(quote)
    return [p for p in pool if q and q in _toks(p)][:6]


# ---- span reading ----------------------------------------------------------------------------------------------------------------------------
def _direction(span: str) -> str | None:
    """'up' / 'down' / 'neutral' / None (none or conflicting)."""
    ws = set(re.findall(r"[a-z]+", span.casefold()))
    u, d, n = bool(ws & _UP), bool(ws & _DOWN), bool(ws & _NEUTRAL)
    if u + d + n != 1:
        return None
    return "up" if u else "down" if d else "neutral"


def multipliers(span: str) -> list[tuple[str, Decimal]]:
    out = []
    s = span[:CAP]
    for rx, d, k in _MUL:
        if rx.search(s):
            out.append((d, Decimal(k)))
    for m in _NUMTIMES.finditer(s):
        out.append(("up", Decimal(m.group(1))))
    for m in _NUMFACTOR.finditer(s):
        out.append(("up", Decimal(m.group(1))))
    for m in re.finditer(r"(?i)\b(two|three|four|five|six|seven|eight|nine|ten)\s+times\s+(?:as|the|more|higher|larger|greater)\b", s):
        out.append(("up", Decimal(_WORDN[unit_key(m.group(1))])))
    return list(dict.fromkeys(out))[:6]


_SINCE = re.compile(r"(?i)\b(?:since|compared\s+(?:with|to)|versus|vs\.?|on|from)\s+(?:the\s+)?(?:(?:financial\s+|calendar\s+)?year\s+)?(?:FY\s?)?((?:19|20)\d\d)(?![\d,.]\d)")
_YEARSTO = re.compile(r"(?i)\b(\d{1,2}|two|three|four|five|six|seven|eight|nine|ten)[\s-]+years?\s+(?:to|ending|up\s+to)\s+(?:the\s+end\s+of\s+)?(?:FY\s?)?((?:19|20)\d\d)(?![\d,.]\d)")


def _anchor(span: str):
    """How a single year in a multiplier claim anchors the pair: ("since", Y) = (Y, latest shown); ("span", lo, hi) = "N years to Y"; None = (Y-1, Y)."""
    s = span[:CAP]
    m = _YEARSTO.search(s)
    if m:
        n = m.group(1).casefold()
        n = int(n) if n.isdigit() else _WORDN[n]
        return ("span", int(m.group(2)) - n, int(m.group(2)))
    m = _SINCE.search(s)
    if m:
        return ("since", int(m.group(1)))
    return None


_SUBJ_STOP = _STOP | frozenset(
    "has have had been being be more than over at least about around roughly nearly almost just also then again now which that this these those it its their "
    "number numbers total totals rate rates level levels figure figures count counts amount amounts overall average annual per between since during within across "
    "up down by as many much times time twice double double half our out into from there here who what some any each every all both only still have".split())


def _stem(w: str) -> str:
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("es") and w[-3] in "sxz":
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def _content(text: str) -> set[str]:
    return {_stem(w) for w in re.findall(r"[a-z]+", text.casefold()) if len(w) >= 3 and w not in _SUBJ_STOP and w not in _MONTHS}


_PREP = frozenset("for of in on at by per with within across among between from to into over under during against about after before following since despite via through towards toward amid and or but while whereas than as thanks due owing".split())
_VERBS = _UP | _DOWN | _UP2 | _DOWN2 | _NEUTRAL | frozenset("stood stands stand remained remain remains reached reach reaches totalled totaled came went saw seen got get gets became become".split())
_BRACKETS = re.compile(r"\([^()]{0,200}\)|\[[^\[\]]{0,200}\]|[()\[\]]")


_DASH = re.compile(r"\s[-\u2013\u2014]+\s|[\u2013\u2014]+|--+")
_TIMEADJ = re.compile(r"(?i)\b(?:" + "|".join(sorted(_PREP - {"and", "or", "but", "while", "whereas", "than", "as"}, key=len, reverse=True)) + r")\s+(?:the\s+)?(?:(?:financial|calendar)\s+)?(?:year\s+)?(?:FY\s?)?(?:19|20)\d\d\b")
_REL = re.compile(r"(?i)\b(?:that|which|who|whom|whose)\b")
_OPEN = _PREP | frozenset("that which who whom whose where when whereas although though if unless like unlike not except plus minus versus vs including excluding notwithstanding regardless allowing permitting".split())
_TRAIL = frozenset("aside excepted included excluded too also apart permitting allowing willing wise notwithstanding".split())   # "Budget aside,", "the budget too,": a set-off adjunct
_AUX = frozenset("was were is are be been being has have had do does did will would can could may might must shall should".split()) | _VERBS


def _cut_rel(clause: str) -> str:
    """T-366c: a relative clause ("staff numbers that the budget paid for") modifies the noun before it; its words are never the subject."""
    m = _REL.search(clause)
    if m and _heads(clause[:m.start()]):
        return clause[:m.start()]
    return clause


def _norm_head(head: str) -> list[str]:
    """T-366c: dashes set off a parenthetical exactly as commas do; 'since 2021' style time adjuncts are not subject words."""
    h = _TIMEADJ.sub(" ", _DASH.sub(",", head))
    return [_cut_rel(c) for c in h.split(",")]


def _heads(text: str) -> set[str]:
    """T-366b: head nouns of a noun phrase: English is head-final, so the head is the last content word of a segment; segments are cut at commas,
    prepositions and conjunctions. T-366c: only the first content segment and the prepositional phrase directly after it count ("Staff in the
    depots", "Calls to the helpline"); a chain ("Staff in line with budget") never reaches the third segment, and a word in a modifier or bracket
    never becomes the subject."""
    t = _BRACKETS.sub(" ", text.casefold())
    segs = []
    for part in t.split(","):
        part = _cut_rel(part) if _REL.search(part) and part is not text else part
        cur: list[str] = []
        for w in re.findall(r"[a-z]+", part):
            if w in _PREP:
                segs.append(cur)
                cur = []
            else:
                cur.append(w)
        segs.append(cur)
    cs = [[_stem(w) for w in sg if len(w) >= 3 and w not in _SUBJ_STOP and w not in _MONTHS and w not in _VERBS] for sg in segs]
    idx = [i for i, c in enumerate(cs) if c]
    if not idx:
        return set()
    i = idx[0]
    out = set(cs[i][-2:])   # head plus its one modifier ("call volumes" ~ "Calls")
    if i + 1 < len(cs):
        out |= set(cs[i + 1][-2:])
    return out


def _skippable(clause: str) -> bool:
    ws = re.findall(r"[a-z]+", clause.casefold())
    if not ws:
        return False
    if ws[0] in _OPEN or ws[-1] in _TRAIL or "being" in ws or (len(ws) == 1 and ws[0].endswith("ly")):
        return True
    # T-366c r3: absolute phrases ("budget or not", "cuts and all")
    return len(ws) >= 2 and (ws[-2:] == ["or", "not"] or ws[-2:] == ["and", "all"])


def _opener_head(clause: str) -> set[str] | None:
    """A clause opening with a preposition is an adjunct plus subject ("After budget growth in 2022 staff numbers"): only the head of its last segment."""
    ws = re.findall(r"[a-z]+", _BRACKETS.sub(" ", clause.casefold()))
    if ws and ws[0] in _PREP:
        segs: list[list[str]] = [[]]
        for w in ws:
            if w in _PREP:
                segs.append([])
            else:
                segs[-1].append(w)
        cs = [[_stem(w) for w in sg if len(w) >= 3 and w not in _SUBJ_STOP and w not in _MONTHS and w not in _VERBS] for sg in segs]
        cs = [c for c in cs if c]
        if cs:
            return set(cs[-1][-2:])
    return None


def _clause_pick(head: str, fallback: bool = True) -> tuple[set[str], set[str]]:
    """T-366b r2 / T-366c: the subject lives in the comma clause right before the verb. A verb set off by commas or dashes ("Staff, like the budget,
    doubled", "Budget aside, staff, remarkably, doubled") has no clause of its own: walk over adjuncts nearest-first (clauses opening with a preposition,
    conjunction or relative pronoun, and lone -ly adverbs) to the nearest subject clause; if none is left, the sentence-initial clause.
    Returns (head nouns, all content words of the chosen clause)."""
    clauses = _norm_head(head)
    pick = clauses[-1] if _heads(clauses[-1]) else None
    if pick is None and fallback:
        cands = [c for c in reversed(clauses[:-1]) if not _skippable(c) and _heads(c)]   # nearest first
        if cands:
            # T-366c r3: two or more candidate subjects with different heads ("Budget, staff, remarkably, doubled") are ambiguous: fail closed
            if len({frozenset(_heads(c)) for c in cands}) > 1:
                return set(), set()
            pick = cands[0]
        if pick is None:
            pick = clauses[0]
            if not _heads(pick):
                return _heads(head), _content(head)
    if pick is None:
        return set(), set()
    op = _opener_head(pick)
    return (op if op is not None else _heads(pick)), _content(pick)


def _clause_heads(head: str) -> set[str]:
    return _clause_pick(head)[0]


def _label_words(label: str) -> list[str]:
    """Row label, in order: the words before the first preposition or bracket ("Budget £k for staff" is about budget); "Number of crews" (nothing
    before 'of') is about crews."""
    t = _BRACKETS.sub(" ", label.casefold())
    words = re.findall(r"[a-z]+", t)
    pre: list[str] = []
    for w in words:
        if w in _PREP:
            break
        pre.append(w)
    c = [_stem(w) for w in pre if len(w) >= 3 and w not in _SUBJ_STOP and w not in _MONTHS]
    return c if c else [_stem(w) for w in words if len(w) >= 3 and w not in _SUBJ_STOP and w not in _MONTHS]


def _label_heads(label: str) -> set[str]:
    return set(_label_words(label))


def _after_pick(rest: str) -> tuple[set[str], set[str]]:
    """The noun phrase right after 'twice as many': it ends at the first verb or relative pronoun ("staff were funded from the budget" is about staff)."""
    after = re.split(r"[.;:!?,]", rest)[0]
    after = re.sub(r"(?i)^\s*(?:as\s+)?(?:many|much|high|large|big|great|more|the|that|those|its|their|our|this|last)\b", "", after)[:120]
    for m in re.finditer(r"[A-Za-z]+", after):
        if m.group(0).casefold() in _AUX or m.group(0).casefold() in ("that", "which", "who", "whom", "whose"):
            after = after[:m.start()]
            break
    return _heads(after), _content(after)


def _subject_ex(span: str, d: str, k: Decimal) -> tuple[set[str], set[str]]:
    """T-357/T-366b/T-366c: the claim subject = head noun(s) of the words before the multiplier phrase ("Crew numbers" in "Crew numbers doubled"),
    plus the content words of that phrase (for the row-modifier test). With "twice as many" the subject is the clause right before the phrase ("Staff numbers were",
    "We handled") plus the noun phrase after it; if the clause right before has no content ("..., there were twice as many staff ...") earlier
    adjuncts never count (no fallback to the sentence-initial clause). No subject -> empty (the caller fails closed)."""
    s = span[:CAP]
    m = None
    verb = False
    for rx, dd, kk in _MUL:
        if dd == d and Decimal(kk) == k:
            m = rx.search(s)
            if m:
                verb = bool(re.fullmatch(r"(?i)(?:re)?doubl(?:ed|ing)|halv(?:ed|ing)|tripl(?:ed|ing)|trebl(?:ed|ing)|quadrupl(?:ed|ing)|quintupl(?:ed|ing)", m.group(0)))
                break
    if m is None:
        m = _NUMTIMES.search(s) or _NUMFACTOR.search(s)
        if m is None:
            return _heads(s), _content(s)
    head = re.split(r"[.;:!?]", s[:m.start()])[-1][-200:]
    if verb:
        return _clause_pick(head)
    bh, bw = _clause_pick(head, fallback=False)
    ah, aw = _after_pick(s[m.end():])
    return bh | ah, bw | aw


def _subject(span: str, d: str, k: Decimal) -> set[str]:
    return _subject_ex(span, d, k)[0]


def _row_matches(label: str, subj: set[str], words: set[str] | None = None) -> bool:
    """T-366c: the row's head word must be in the subject, and any modifier written BEFORE it in the label ("Agency staff") must also be in the
    claim's subject phrase: a bare "Staff numbers" claim is not about an "Agency staff" row."""
    lw = _label_words(label)
    hit = [i for i, w in enumerate(lw) if w in subj]
    if not hit:
        return False
    if words is None:
        return True
    return all(w in words or w in subj for w in lw[:hit[0]])


_COORD_MARK = re.compile(r"(?i)\b(?:and|as\s+well\s+as|too|alike|included|also|plus|both|together\s+with|along\s+with)\b|[&/]")
_COORD_SPLIT = re.compile(r"(?i),|\b(?:and|as\s+well\s+as|too|alike|included|also|plus|both|together\s+with|along\s+with)\b|[&/]")


def _coord_heads(span: str, d: str, k: Decimal) -> list[tuple[set[str], set[str]]]:
    """T-375: a coordinated subject ("Budget and staff doubled", "Budget, staff too, doubled", "Budget, staff included, doubled") makes the claim about EVERY
    conjunct. Returns one (heads, words) per conjunct that has a content head, or [] when the subject is not coordinated (fewer than two conjuncts). Block-only:
    the caller still requires the ordinary single-subject check to pass."""
    s = span[:CAP]
    m = None
    for rx, dd, kk in _MUL:
        if dd == d and Decimal(kk) == k:
            m = rx.search(s)
            if m:
                if not re.fullmatch(r"(?i)(?:re)?doubl(?:ed|ing)|halv(?:ed|ing)|tripl(?:ed|ing)|trebl(?:ed|ing)|quadrupl(?:ed|ing)|quintupl(?:ed|ing)", m.group(0)):
                    return []
                break
    if m is None:
        return []
    head = re.split(r"[.;:!?]", s[:m.start()])[-1][-200:]
    if not _COORD_MARK.search(_BRACKETS.sub(" ", head)):
        return []
    out = []
    for piece in _COORD_SPLIT.split(_TIMEADJ.sub(" ", _DASH.sub(",", head))):
        if not piece.strip() or _skippable(piece):
            continue
        h = _opener_head(piece)
        if h is None:
            h = _heads(piece)
        if h:
            out.append((h, _content(piece)))
    return out if len(out) >= 2 else []


_SYN = [frozenset(_stem(w) for w in g.split()) for g in ("staff workforce employees employee headcount people personnel fte post posts", "income revenue turnover")]
_MEASURE = frozenset(_stem(w) for w in "staff headcount workforce employees volunteers budget turnover revenue income spend cost costs".split())


def _syn_expand(heads: set[str]) -> set[str]:
    out = set(heads)
    for g in _SYN:
        if heads & g:
            out |= g
    return out


def _mult_backed(span: str, d: str, k: Decimal, ev: list[str], quote: str) -> bool:
    if not _mult_backed_one(span, d, k, ev, quote, None):
        return False
    # T-375 r2: a piece is enforced only when a cited table row matches it; a piece with no row of its own ("Health and safety training", "sales and marketing") is left to the single-subject check
    # T-379: synonyms (workforce/employees/staff) are matched to the row as one group; a piece with no row at all is still enforced when it is a known measure noun ("Budget and headcount doubled" vs a Budget-only table)
    labels = [lab for p in ev for t in tables_of(p) for lab, _v, _r in t.rows]
    pieces = _coord_heads(span, d, k)
    # T-379 r2: one row whose label names every conjunct ("Health & safety training hours", "Staff and volunteers") is one combined measure the ordinary check already backed,
    # but only when no conjunct also has a row of its own (else a decoy label such as "Staff training budget" would skip the per-conjunct checks)
    lw = lambda lab: {_stem(w) for w in re.findall(r"[a-z]+", lab.casefold())}
    combined = [lab for lab in labels if all(h & lw(lab) for h, _w in pieces)]
    if combined and not any(_row_matches(lab, _syn_expand(h)) for h, _w in pieces if _syn_expand(h) & _MEASURE for lab in labels if lab not in combined):
        return True
    for heads, words in pieces:
        ex = heads if any(_row_matches(lab, heads) for lab in labels) else _syn_expand(heads)   # T-379 r3: synonyms only when no row matches the conjunct's own words
        if any(_row_matches(lab, ex) for lab in labels):
            if not _mult_backed_one(span, d, k, ev, quote, (ex, words | ex)):
                return False
        elif labels and heads & _MEASURE and not any(heads & {_stem(w) for w in re.findall(r"[a-z]+", lab.casefold())} for lab in labels):
            return False   # (a label that mentions the word anywhere, "Staff and volunteers", is one combined row)
    return True


def _mult_backed_one(span: str, d: str, k: Decimal, ev: list[str], quote: str, subj_override) -> bool:
    qt = _toks(quote)
    yrs = sorted({int(y) for y in _YEAR.findall(span)})
    atl = bool(_ATLEAST.search(span))
    anc = _anchor(span)
    spanfigs = {(v, u) for v, u, _, _ in _figs(span)}
    subj, swords = _subject_ex(span, d, k) if subj_override is None else subj_override
    # pairs: (small-side figure, large-side figure, period of each or None) from one table row or one prose sentence
    for p in ev:
        # the passage itself says the same multiplier of the claim's figures
        for s in _prose_units(p):
            if any(rx.search(s) for rx, dd, kk in _MUL if dd == d and Decimal(kk) == k) and spanfigs <= {(v, u) for v, u, _, _ in _figs(s)} and spanfigs:
                return True
        for t in tables_of(p):
            for _label, vals, raw in t.rows:
                if not set(_toks(_label + " " + " ".join(raw)).split()) <= set(qt.split()):
                    continue   # the row must be in the quote
                # T-357: the row must be about the claim's subject; no content subject (or no shared word) -> only a table with one data row stands (fail closed otherwise)
                if subj:
                    if not _row_matches(_label, subj, swords):
                        continue
                elif len(t.rows) != 1 or _label_heads(_label):
                    continue   # T-366b: no subject ("Totals doubled") stands only on a lone row whose own label is generic ("Total")
                pts = [(vals[i], t.years[i]) for i in range(len(vals)) if vals[i] is not None]
                if _pair_ok(pts, [_val(x)[1] if _val(x) else "n" for x in raw if _FIGRE.fullmatch(x)], d, k, spanfigs, raw, yrs, atl, anc):
                    return True
        for s in _prose_units(p):
            fg = _figs(s)
            dp = _dated_prose(s)
            pts = [(v, y) for v, u, y in dp] if len(dp) >= 2 else [(v, None) for v, u, _, _ in fg]
            units = [u for _, u, _ in dp] if len(dp) >= 2 else [u for _, u, _, _ in fg]
            if _pair_ok(pts, units, d, k, spanfigs, None, yrs, atl, anc):
                return True
    return False


def _pair_ok(pts, units, d, k, spanfigs, raw, yrs=(), atl=False, anc=None) -> bool:
    if len(pts) > 40:
        return False
    latest = max((y for _, y in pts if y is not None), default=None)
    for i, (a, ya) in enumerate(pts):
        for j, (b, yb) in enumerate(pts):
            if i == j:
                continue
            if units and (len(units) == len(pts)) and units[i] != units[j]:
                continue
            # a is the earlier figure by the claim: doubled/tripled -> b = k*a ; halved -> b = a/k
            r_ok = _ratio_ok(a, b, k, atl) if d == "up" else _ratio_ok(b, a, k, atl)
            if not r_ok:
                continue
            if ya is not None and yb is not None and ya >= yb:
                continue   # dated: the earlier figure comes first
            if ya is not None and yb is not None and yrs:
                # the pair must be the years the claim names: two years -> (lo, hi); one year Y -> (Y-1, Y)
                if len(yrs) >= 2:
                    want = (yrs[0], yrs[-1])
                elif anc and anc[0] == "since":
                    want = (anc[1], latest)
                elif anc and anc[0] == "span":
                    want = (anc[1], anc[2])
                else:
                    want = (yrs[0] - 1, yrs[0])
                if (ya, yb) != want:
                    continue
            if spanfigs:
                if not any(v in (a, b) for v, _ in spanfigs):
                    continue
            return True
    return False


def _series_values(span: str, ev: list[str], d: str, two_ok: bool = False) -> bool | None:
    """True/False: a series shown and strictly monotone / not. None: no series shown."""
    spanyears = sorted({int(y) for y in _YEAR.findall(span)})
    words = {w for w in re.findall(r"[a-z]+", span.casefold()) if w not in _STOP and len(w) > 2}
    found = False
    for p in ev:
        for t in tables_of(p):
            for label, vals, _raw in t.rows:
                lw = {w for w in re.findall(r"[a-z]+", label.casefold()) if w not in _STOP}
                if not lw or not any(w.rstrip("s") == x.rstrip("s") for w in lw for x in words):
                    continue
                pts = sorted((t.years[i], vals[i]) for i in range(len(vals)))
                if any(v is None for _, v in pts):
                    return False
                if spanyears:
                    lo, hi = spanyears[0], spanyears[-1]
                    if not (pts[0][0] <= lo and pts[-1][0] >= hi):
                        return False
                    pts = [(y, v) for y, v in pts if lo <= y <= hi]
                if len(pts) < (2 if two_ok else 3) or any(pts[i + 1][0] - pts[i][0] != 1 for i in range(len(pts) - 1)):
                    return False
                found = True
                if not _mono(pts, d):
                    return False
        for s in _prose_units(p):
            dp = _dated_prose(s)
            if len(dp) >= (2 if two_ok else 3) and any(w in s.casefold() for w in words):
                pts = sorted((y, v) for v, _, y in dp)
                if two_ok and [y for y, _ in pts] != spanyears:
                    return False
                if len({y for y, _ in pts}) != len(pts) or any(pts[i + 1][0] - pts[i][0] != 1 for i in range(len(pts) - 1)):
                    return False
                found = True
                if not _mono(pts, d):
                    return False
    return True if found else None


def _mono(pts, d) -> bool:
    vs = [v for _, v in pts]
    ups = all(vs[i + 1] > vs[i] for i in range(len(vs) - 1))
    downs = all(vs[i + 1] < vs[i] for i in range(len(vs) - 1))
    return ups if d == "up" else downs if d == "down" else (ups or downs)


def _row_moves(t: Table, span_years: list[int], d: str, vals: list[Decimal | None]) -> bool:
    pts = sorted((t.years[i], vals[i]) for i in range(len(vals)))
    if any(v is None for _, v in pts):
        return False
    ys = dict(pts)
    if len(span_years) >= 2:
        lo, hi = span_years[0], span_years[-1]
        if lo not in ys or hi not in ys:
            return False
        a, b = ys[lo], ys[hi]
    elif len(span_years) == 1:
        y = span_years[0]
        if y not in ys or (y - 1) not in ys:
            return False
        a, b = ys[y - 1], ys[y]
    else:
        if len(pts) < 2 or not _mono(pts, d if d != "neutral" else "up") and not (d == "neutral" and _mono(pts, "down")):
            return False
        a, b = pts[0][1], pts[-1][1]
    return b > a if d == "up" else b < a if d == "down" else b != a


def _collective_backed(span: str, d: str, n: int | None, ev: list[str]) -> bool:
    years = sorted({int(y) for y in _YEAR.findall(span)})
    names = [w for w in re.findall(r"(?<![.!?]\s)(?<!^)\b[A-Z][a-z]+\b", span) if w.casefold() not in _MONTHS and w not in ("We", "Our", "The", "In", "At", "All", "Both", "Each", "Every")]
    for p in ev:
        for t in tables_of(p):
            matched = [nm for nm in names if any(nm.casefold() in r[0].casefold() for r in t.rows)]
            if not matched and t.corner in _GENERIC_CORNER:
                continue   # rows are metrics, not members
            rows = t.rows
            moving = [lab for lab, vals, _ in rows if _row_moves(t, years, d, vals)]
            if matched and n is not None and len(matched) >= n:
                if all(any(nm.casefold() in lab.casefold() for lab in moving) for nm in matched):
                    return True
                continue
            if names and n is not None:
                continue   # capitalised names the table does not hold as rows: members are not shown (fail closed)
            if n is not None and len(rows) == n and len(moving) == n:
                return True
            if n is None and len(rows) >= 2 and len(moving) == len(rows):
                return True
    return False


_UNITW = r"(?:\s+(?:million|thousand|billion|seconds?|secs?|minutes?|mins?|hours?|days?|weeks?|months?|per\s+cent|percent|points?|[a-z]{2,12}))?"
_FIGU = _FIG + _UNITW   # a figure and one optional unit word ("41 minutes", "£3.1 million")
_FROMTO = [
    re.compile(r"(?i)\b(?P<v>[a-z ]{2,24}?)\s+from\s+(?:about\s+|around\s+)?(?P<x>" + _FIGU + r")(?:\s+(?:in|for)\s+(?:FY\s?)?(?:19|20)\d\d)?\s+to\s+(?:about\s+|around\s+)?(?P<y>" + _FIGU + r")"),
    re.compile(r"(?i)\b(?P<v>[a-z ]{2,24}?)\s+to\s+(?:about\s+|around\s+)?(?P<y>" + _FIGU + r")(?:\s+(?:in|for)\s+(?:FY\s?)?(?:19|20)\d\d)?,?\s+from\s+(?:about\s+|around\s+)?(?P<x>" + _FIGU + r")"),
]


_FIGNUM = re.compile(r"(" + _FIG + r")(?:\s+(million|thousand|billion))?", re.I)


def _figu_val(tok: str) -> tuple[Decimal, str] | None:
    """Value of `41 minutes` / `£3.1 million`: the number and its million/thousand/billion word; any other unit word is ignored."""
    m = _FIGNUM.match(tok.strip())
    return _val(m.group(1) + (" " + m.group(2) if m.group(2) else "")) if m else None


def _fromto(text: str) -> list[tuple[str, Decimal, Decimal, str, str]]:
    """(direction, X, Y, X text, Y text) for each `rose from X to Y` / `fell to Y from X` of the text."""
    out = []
    for rx in _FROMTO:
        for m in rx.finditer(text[:CAP]):
            ws = set(re.findall(r"[a-z]+", m.group("v").casefold()))
            d = "up" if ws & _UP else "down" if ws & _DOWN else None
            if d is None and bool(ws & _UP2) != bool(ws & _DOWN2):
                d = "up" if ws & _UP2 else "down"
            x, y = _figu_val(m.group("x")), _figu_val(m.group("y"))
            if _is_year_tok(m.group("x").split()[0]) or _is_year_tok(m.group("y").split()[0]):
                continue
            if d and x and y and x[1] == y[1] and not (ws & _UP and ws & _DOWN) and not (ws & _UP2 and ws & _DOWN2):
                out.append((d, x[0], y[0], m.group("x"), m.group("y")))
    return out[:8]


_BRACKET = re.compile(r"(" + _FIGU + r")(?:\s+(?:in|for)\s+(?:FY\s?)?((?:19|20)\d\d))?\s*\(\s*((?:19|20)\d\d)\s*:\s*(" + _FIGU + r")\s*\)", re.I)


def _dated_order(p: str, x: Decimal, y: Decimal) -> str | None:
    """'up' / 'down': how the passage's own dates move the figure from the one it dates X to the one it dates Y, when it dates both (a
    year-column table row, or "X in 2022 ... Y in 2024" in one sentence); else None."""
    def move(xy: int, yy: int) -> str | None:
        return None if xy == yy else "up" if (y > x) == (yy > xy) else "down"
    for t in tables_of(p):
        for _lab, vals, _raw in t.rows:
            xi = [t.years[i] for i, v in enumerate(vals) if v == x]
            yi = [t.years[i] for i, v in enumerate(vals) if v == y]
            if len(xi) == 1 and len(yi) == 1:
                return move(xi[0], yi[0])
    for s in _prose_units(p):
        dp = _dated_prose(s)
        xi = [yr for v, _, yr in dp if v == x]
        yi = [yr for v, _, yr in dp if v == y]
        if len(xi) == 1 and len(yi) == 1:
            return move(xi[0], yi[0])
        # UK prior-year bracket: every "FIG (2023: FIG2)" of the sentence is its own current/prior pair; FIG is the year after the bracketed
        # one (or the year it names: "FIG in 2024 (2023: FIG2)"). Give up when a value is dated twice with different years.
        dd: dict[Decimal, int] = {}
        clash = False
        for b in _BRACKET.finditer(s):
            if _is_year_tok(b.group(1).split()[0]):
                continue
            cur, yr, prior = _figu_val(b.group(1)), int(b.group(3)), _figu_val(b.group(4))
            if cur and prior and cur[1] == prior[1]:
                for val, yv in ((cur[0], int(b.group(2)) if b.group(2) else yr + 1), (prior[0], yr)):
                    if dd.setdefault(val, yv) != yv:
                        clash = True
        if not clash and len(dd) >= 2 and x in dd and y in dd:
            return move(dd[x], dd[y])
    return None


def _direction_swapped(span: str, ev: list[str]) -> bool:
    for d, x, y, _xt, _yt in _fromto(span):
        if x == y or (d == "up") != (y > x):
            return True   # the claim contradicts its own figures
        for p in ev:
            o = _dated_order(p, x, y)
            if o is not None and o != d:
                return True
            for d2, x2, y2, _a, _b in _fromto(" ".join(p.split())):
                if (x2, y2) == (x, y) and d2 != d:
                    return True
    return False


# ---- entry -----------------------------------------------------------------------------------------------------------------------------------
def unbacked(span: str, quote: str, pool: list[str]) -> bool:
    """True (block) when the span makes a class 1, 2 or 3 claim that the cited passages do not show. `pool` should be the line-keeping passages."""
    span = " ".join(span.split())[:CAP]
    ev = _evidence(quote, pool)
    # class 3 (first: it needs only a contradiction)
    if _direction_swapped(span, ev):
        return True
    # class 1
    for d, k in multipliers(span):
        if not ev or not _mult_backed(span, d, k, ev, quote):
            return True
    # class 2: a series word
    d = _direction(span)
    ws = set(re.findall(r"[a-z]+", span.casefold()))
    if _SERIES.search(span) and (d is not None or ws & (_UP | _DOWN | _NEUTRAL)):   # "cleaned every month" says nothing about a trend
        if d is None or not ev:
            return True
        # S1: "year on year" over exactly two consecutive named years is one fully shown step (the only series word, both points shown)
        yrs = sorted({int(y) for y in _YEAR.findall(span)})
        only_yoy = bool(re.search(r"(?i)\byear[\s-]+(?:on|over)[\s-]+year\b", span)) and len(_SERIES.findall(span)) == 1
        if _series_values(span, ev, d, two_ok=only_yoy and len(yrs) == 2 and yrs[1] - yrs[0] == 1) is not True:
            return True
    # class 2: collective
    cm = _COLL.search(span)
    if cm and d is not None:
        near = re.findall(r"[A-Za-z]+", span[max(0, cm.start() - 60):cm.end() + 60].casefold())
        if (set(near) & (_UP | _DOWN | _NEUTRAL)) and not re.search(r"(?i)\ball\s+(?:of\s+)?(?:our\s+)?(?:staff|employees|customers|clients)\b|\bacross\s+all\b", span[cm.start() - 7 if cm.start() >= 7 else 0:cm.end() + 24]):
            word = cm.group(1).casefold()
            n = 2 if word == "both" else None
            for w in re.findall(r"[a-z0-9]+", word):
                if w in _WORDN:
                    n = _WORDN[w]
                elif w.isdigit():
                    n = int(w)
            if not ev or not _collective_backed(span, d, n, ev):
                return True
    return False
