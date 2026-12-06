"""T-350 slice 2: four block-only checks on a claim's figures against the cited passage.

  1. plan stated as delivered: the claim uses achieved / delivered / "was" wording and every place the claim's figure appears in the evidence is a
     plan, target, budget, forecast or aim (a "Target" column, "Target 2025/26: 95%", "we aim to ...").
  2. wrong FY column: the evidence is a table with financial-year columns, the claim names exactly one year and its figure sits only in columns of another year.
  3. pre-restatement figure: the evidence says a figure was restated / originally reported / previously X, and the claim uses that superseded figure as a
     current fact (the figure is nowhere in the evidence except as the superseded one).
  4. thousands unit dropped: the figure sits in a table / sentence stated in £'000 / £000s / "in thousands" and the claim's pound figure carries no multiplier.

`unbacked(span, quote, pool)` only returns True (= block): no export path is added. Anything it cannot read means False (main's behaviour).
Pure functions, no I/O, scans capped.
"""
from __future__ import annotations

import re
from decimal import Decimal

from . import pipetable as pt
from . import trendclaims as tc

CAP = 6000
_PLAN = re.compile(r"(?i)\b(?:plan(?:s|ned|ning)?|target(?:s|ed|ing)?|aim(?:s|ed|ing)?|forecast(?:s|ed|ing)?|budget(?:s|ed|ing)?|projected|projections?|goals?|"
                   r"expected|expects?|anticipated|ambitions?|objectives?|intend\w*|will|outlook)\b")
_ACTUAL = re.compile(r"(?i)\b(?:actual|actuals|achieved|delivered|outturn|out-turn|outcomes?|results?|reached|completed|recorded|performance|was|were|stood|came\s+in|reported|handled|"
                     r"met|hit|saved|resolved)\b")
_CLAIM_PLAN = re.compile(r"(?i)\b(?:plan(?:s|ned|ning)?|target(?:s|ed|ing)?|aim(?:s|ed|ing)?|forecast(?:s|ed|ing)?|budget(?:s|ed|ing)?|projected|goals?|expect\w*|anticipat\w*|"
                         r"will|shall|would|should|could|intend\w*|commit\w*|promis\w*|guarantee\w*|expected|hope\w*|ambition\w*|objective\w*|going\s+to|on\s+track|"
                         r"allocat\w*|schedul\w*|approv\w*|fund\w*|specif\w*|contract\w*|earmark\w*|ring-?fenc\w*|publish\w*|pledg\w*|set\s+aside|by\s+(?:fy\s?)?(?:19|20)\d\d)\b")
_CLAIM_PAST = re.compile(r"(?i)\b(?:achiev\w*|deliver\w*|reach(?:ed|es)?|complet\w*|met|hit|saved?|resolv\w*|handl\w*|was|were|stood|had|did|ran|came|cut|rose|fell|grew|recorded|"
                         r"secured|answered|processed|recycled|collected|attended|inspected|trained|employed|reduced|increased|improved|exceeded|cleared|recruited|installed|"
                         r"responded|issued|paid|spent|won|opened|closed|served|supplied|cleaned|repaired|built|made|took|gave|received|raised|generated|diverted|avoided)\b")
_NOT_PAST_ED = frozenset("planned targeted aimed expected projected budgeted forecast anticipated intended committed proposed".split())
_SKIPFIG_UNIT = re.compile(r"(?i)^\s*(?:days?|hours?|weeks?|months?|years?|working)\b")


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _is_sep(line: str) -> bool:
    return bool(re.fullmatch(r"[\s|:\-]+", line)) and "-" in line


def _tables(text: str) -> list[tuple[list[str], list[list[str]], str]]:
    """(header cells, body rows, caption) of each pipe table, read by structure (pipetable): the same from line-per-row and flattened text."""
    return pt.read(text).tables


def _prose_lines(text: str) -> list[str]:
    return pt.read(text).prose


def _claim_figs(span: str, keep_duration: bool = False) -> list[tuple[Decimal, str, int, int]]:
    """Figures a claim states. keep_duration=True keeps counts followed by a duration unit ("33 days"): the wrong-FY-column check binds them to the
    claimed year like any other figure (T-362); the other classes skip them, since "in 5 days" there is a time limit, not the claimed measure."""
    out = []
    for v, u, a, b in tc._figs(span):
        if not keep_duration and _SKIPFIG_UNIT.match(span[b:b + 12]) and u == "n":
            continue   # "in 5 days" is a duration, not the claimed measure
        if re.match(r"\s*(?:/|-|to)\s*\d", span[b:b + 6]):
            continue
        out.append((v, u, a, b))
    return out


def _same(a: tuple[Decimal, str], b: tuple[Decimal, str]) -> bool:
    return a[0] == b[0] and (a[1] == b[1] or "n" in (a[1], b[1]))


# ---- class 1: plan as delivered ---------------------------------------------------------------------------------------------------------------
_OUTCOME = re.compile(r"(?i)\b(?:exceed\w*|beat|beaten|outperform\w*|above|below|under|over|ahead|in\s+line\s+with|met|reached|hit|within|surpass\w*|missed|short\s+of)\b")


_OUT_ANY = re.compile(r"(?i)\b(?:match\w*|equal\w*|exceed\w*|beat|came\s+in|on\s+(?:target|plan|budget|track)|as\s+planned|in\s+full|in\s+line\s+with|achiev\w*|hit|met|reached|delivered|outturn|actual)\b")


def _kind_before_after(s: str, a: int, b: int) -> str:
    """'plan' / 'actual' / '' for a figure at s[a:b]: the nearest plan or actual word before it in its clause, else after it."""
    dl = re.compile(r"[.;,]|\b(?:but|while|whilst|whereas|against|compared|versus|vs)\b|\bwith\b", re.I)
    pre = s[max(0, a - 80):a]
    last = 0
    for m in dl.finditer(pre):
        last = m.end()
    pre = pre[last:]
    post0 = s[b:b + 60]
    m0 = dl.search(post0)
    if m0:
        post0 = post0[:m0.start()]
    post0 = re.sub(r"\([^)]*\)?", " ", post0)   # "98% (target 98%)": a plan word in a bracket after the figure labels the bracketed value
    if _OUT_ANY.search(pre) or _OUT_ANY.search(post0):
        return ""   # outcome or match wording in the figure's clause ("matched our target of", "equalled the target", "on target at"): no plan verdict
    kinds = [(m.start(), "plan") for m in _PLAN.finditer(pre)] + [(m.start(), "actual") for m in _ACTUAL.finditer(pre)]
    if kinds:
        pos, k = max(kinds)
        if k == "plan" and _OUTCOME.search(pre[:pos]):
            return "actual"   # "exceeded the target at 95%", "under budget at £540k": the figure is the outcome
        return k
    # plan words AFTER the figure label a comparison ("our 92% target", "[target: 98%]"), never the figure itself: only "actual" can be read from there
    return "actual" if _ACTUAL.search(post0) else ""


def _period_toks(span: str) -> set[str]:
    """The period tokens of a claim: its financial years ("2022/23") and its plain years."""
    return _fy_keys(span) | set(tc._YEAR.findall(_FYK.sub(" ", span)))


def _holds_period(text: str, toks: set[str]) -> bool:
    return bool(toks) and bool((_fy_keys(text) & toks) or (set(tc._YEAR.findall(_FYK.sub(" ", text))) & toks))


def _occurrences(ev: list[str], fig: tuple[Decimal, str], toks: set[str] | None = None) -> list[str]:
    """Kind ('plan' / 'actual' / '') of every occurrence of the figure in the evidence passages. With period tokens (T-367 F1) the occurrences in a
    table row (header, row or caption) or a sentence that holds one of them are the ones that count; the others (an unrelated count, a "Table 12."
    caption, a cell of another table) only count when no occurrence holds the period, so they can neither exempt nor hide a plan figure."""
    kinds: list[str] = []
    rel: list[str] = []
    toks = toks or set()
    for p in ev:
        for hdr, rows, cap in _tables(p):
            hdr_txt = " ".join(hdr) + " " + cap
            for row in rows:
                near: bool | None = None   # once per row, on the first matching cell
                for ci, cell in enumerate(row):
                    for v, u, _a, _b in tc._figs(cell):
                        if _same((v, u), fig):
                            h = hdr[ci] if ci < len(hdr) else ""
                            lab = row[0] if ci else ""
                            if near is None:
                                near = _holds_period(hdr_txt + " " + " ".join(row), toks)
                            mark = len(kinds)
                            hp, ha = bool(_PLAN.search(h)), bool(_ACTUAL.search(h))
                            lp, la = bool(_PLAN.search(lab)), bool(_ACTUAL.search(lab))
                            if ci and (hp ^ ha):
                                kinds.append("plan" if hp else "actual")
                            elif ci and not hp and not ha and lp ^ la:
                                kinds.append("plan" if lp else "actual")
                            else:
                                kinds.append("")
                            if near:
                                rel.append(kinds[mark])
        for ln in _prose_lines(p):
            for pieces in _sentences(ln):   # T-373: the kind is read over the abbreviation-joined sentence ("we plan to hold approx. 342" is a plan),
                sent = " ".join(pieces)     # the period binding stays per naive piece as before, so joining never makes an unrelated figure count
                starts, o = [], 0
                for piece in pieces:
                    starts.append(o)
                    o += len(piece) + 1
                masked = " ".join(x[:-1] + " " for x in pieces[:-1]) + (" " if len(pieces) > 1 else "") + pieces[-1]   # the abbreviation dot is no clause stop
                for v, u, a, b in tc._figs(sent):
                    if _same((v, u), fig):
                        kinds.append(_kind_before_after(masked, a, b))
                        i = max(k for k, st in enumerate(starts) if st <= a)
                        if _holds_period(pieces[i], toks):
                            rel.append(kinds[-1])
    return rel or kinds


def _plan_as_done(span: str, ev: list[str]) -> bool:
    if not ev or _CLAIM_PLAN.search(span):
        return False
    if not any(m.group(0).casefold() not in _NOT_PAST_ED for m in _CLAIM_PAST.finditer(span)):
        return False
    toks = _period_toks(span)
    for v, u, _a, _b in _claim_figs(span):
        k = _occurrences(ev, (v, u), toks)
        if k and all(x == "plan" for x in k):
            return True
    return False


# ---- class 2: wrong FY column -----------------------------------------------------------------------------------------------------------------
_FYK = re.compile(r"(?<![\d/-])((?:19|20)\d\d)\s*[/‐-―-]\s*((?:19|20)?\d\d)(?![\d/])")
_CMP = re.compile(r"(?i)\b(?:from|compared|versus|vs|than|previous\w*|prior|before|since|earlier|last\s+year|preceding|against|between|up\s+from|down\s+from)\b")


def _fy_keys(s: str) -> set[str]:
    out = set()
    for m in _FYK.finditer(s):
        a, b = int(m.group(1)), m.group(2)[-2:]
        if (a + 1) % 100 == int(b):
            out.add(f"{a}/{b}")
    return out


_DUR_FAMILY = (("day", re.compile(r"(?i)\bdays?\b")), ("hour", re.compile(r"(?i)\b(?:hours?|hrs?)\b")),
               ("week", re.compile(r"(?i)\bweeks?\b")), ("month", re.compile(r"(?i)\bmonths?\b")), ("year", re.compile(r"(?i)\byears?\b")))
_DUR_AFTER = re.compile(r"(?i)^\s*(?:working\s+|calendar\s+|business\s+)?(days?|hours?|hrs?|weeks?|months?|years?)\b")


def _dur_family(word: str) -> str:
    for fam, rx in _DUR_FAMILY:
        if rx.search(word):
            return fam
    return ""


def _duration_of(span: str, f: tuple) -> str:
    """Unit family ('day', 'hour', ...) of a count the default _claim_figs skips as a duration, else ''."""
    if f[1] != "n" or not _SKIPFIG_UNIT.match(span[f[3]:f[3] + 12]):
        return ""
    m = _DUR_AFTER.match(span[f[3]:f[3] + 24])
    return _dur_family(m.group(1)) if m else ""


_STD_ANY = re.compile(r"(?i)\b(?:within|under|no\s+(?:more|later|longer)\s+than|not\s+more\s+than|less\s+than|or\s+(?:less|fewer|sooner)|up\s+to|at\s+most|"
                      r"max(?:imum)?|standards?|targets?|aim\w*|must|commit\w*|pledge\w*|promise\w*|guarantee\w*|sla)\b")
_MEAS_BEFORE = re.compile(r"(?i)\b(?:took|take[ns]?|averag\w*|rose|fell|increased|decreased|reached|stood|totall?ed|improved|slipped|dropped|climbed)"
                          r"\s+(?:\w+\s+){0,2}$")
_DUR_AFTER_H = re.compile(r"(?i)^\s*-?\s*(?:working\s+|calendar\s+|business\s+)?(days?|hours?|hrs?|weeks?|months?|years?)\b")   # also "4-hour"
_SINCE_FY = re.compile(r"(?i)\b(?:since|from)\s+(?:FY\s?)?" + _FYK.pattern)


def _prose_states_duration(ev: list[str], fig: tuple, fam: str, y: str) -> bool:
    """The evidence prose states this number with this duration unit as a service standard: the sentence has standard wording ("within",
    "maximum", "target", "or less", "must", ...), no measuring verb sits just before the number ("voids took 33 days" is an outturn), and the
    clause holding the number names no other financial year ("since/from <FY>" says when a standard began, not which year it measures).
    Then the claim's duration is backed as a standard, not a column figure (T-362 re-checks 1-3, C2-C5). Known residual (low): a year split
    off by a comma ("In 2020/21, homes were re-let within 33 days.") still counts as a standard."""
    for p in ev:
        for ln in _prose_lines(p):
            for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z])", ln):
                for v, u, a, b in tc._figs(sent):
                    if not _same((v, u), (fig[0], fig[1])):
                        continue
                    m = _DUR_AFTER_H.match(sent[b:b + 24])
                    if not m or _dur_family(m.group(1)) != fam:
                        continue
                    if not _STD_ANY.search(sent) or _MEAS_BEFORE.search(sent[max(0, a - 30):a]):
                        continue
                    cuts = [c.end() for c in re.finditer(r"[;,()]", sent[:a])]
                    st = cuts[-1] if cuts else 0
                    nx = re.search(r"[;,()]", sent[b:])
                    clause = _SINCE_FY.sub(" ", sent[st:b + nx.start() if nx else len(sent)])
                    if _fy_keys(clause) - {y}:
                        continue
                    return True
    return False


def _wrong_fy_column(span: str, ev: list[str]) -> bool:
    ck = _fy_keys(span)
    if not ck or len(set(tc._YEAR.findall(_FYK.sub(" ", span)))) > 0:
        return False
    if len(ck) == 1 and not _CMP.search(span):
        s0 = _FYK.sub(" ", span)
        pairs = [(next(iter(ck)), f, _duration_of(s0, f)) for f in _claim_figs(s0, keep_duration=True)]
    else:   # several years or a comparison: only a figure directly followed by "in/for/(FY" is bound
        pairs = []
        for f in _claim_figs(span, keep_duration=True):
            fam = _duration_of(span, f)
            tail0 = span[f[3]:f[3] + 72]
            if fam:   # step over the duration unit itself ("33 days in 2019/20")
                dm = _DUR_AFTER.match(tail0)
                tail0 = tail0[dm.end():] if dm else tail0
            m = re.match(r"\s?(?:[A-Za-z]+\s){0,3}?(?:in|for|during)?\s?\(?(?:FY\s?)?" + _FYK.pattern, tail0[:48])
            if m and _fy_keys(m.group(0)):
                pairs.append((next(iter(_fy_keys(m.group(0)))), f, fam))
    for y, f, fam in pairs:
        if fam and _prose_states_duration(ev, f, fam, y):
            continue   # T-362: a duration the prose states as a standard is backed there
        if _wrong_one(y, [f], ev, fam):
            return True
    return False


def _wrong_one(y: str, figs: list, ev: list[str], fam: str = "") -> bool:
    """fam: the claim figure is a duration of this unit family (T-362); only rows whose label, or columns whose header, name that family count."""
    for p in ev:
        for hdr, rows, _cap in _tables(p):
            keys = [_fy_keys(h) for h in hdr]
            if sum(1 for k in keys if k) < 2 or y not in set().union(*keys):
                continue
            for v, u, _a, _b in figs:
                in_y = other = False
                for row in rows:
                    if fam and _dur_family(row[0] if row else "") != fam and not any(_dur_family(h) == fam for h in hdr):
                        continue
                    for ci, cell in enumerate(row):
                        if ci == 0 or ci >= len(keys) or not keys[ci]:
                            continue
                        if any(_same((v2, u2), (v, u)) for v2, u2, _x, _z in tc._figs(cell)):
                            if y in keys[ci]:
                                in_y = True
                            else:
                                other = True
                if other and not in_y:
                    return True
    return False


# ---- class 3: pre-restatement figure ----------------------------------------------------------------------------------------------------------
_FG = r"(£?\s?\d[\d,]*(?:\.\d+)?\s?(?:m|k|bn|million|thousand|billion|%)?)"
_SUPERSEDED = [re.compile(p, re.I) for p in (
    r"restated\s+from\s+" + _FG, r"(?:originally|previously|formerly)\s+(?:reported|stated|published|recorded|shown)?\s*:?\s*(?:as\s+|at\s+|was\s+|of\s+)?" + _FG,
    r"\(\s*(?:was|previously|originally|prior\s+to\s+restatement)\s*:?\s*" + _FG, r"before\s+restatement\s*[:,]?\s*" + _FG,
    r"(?:original|previous|prior|pre-restatement)\s+(?:figure|value|amount|total|turnover|revenue)?\s*(?:was|of|:)?\s*" + _FG,
    r"" + _FG + r"\s*(?:\(|,|\s)\s*(?:before|prior\s+to|pre-?)\s*restate\w*", r"restated\s+down\s+from\s+" + _FG, r"restated\s+up\s+from\s+" + _FG)]
_RESTATE_WORD = re.compile(r"(?i)\b(?:restate\w*|originally|previously|prior|before|superseded|original|formerly|pre-?restatement)\b")


def _superseded(ev: list[str]) -> list[tuple[Decimal, str, int, int, int]]:
    """(value, unit, passage index, start, end) of each superseded figure the evidence names."""
    out = []
    for pi, p in enumerate(ev):
        t = p[:CAP * 2]
        if not re.search(r"(?i)restate|originally|previously|pre-?restatement", t):
            continue
        for rx in _SUPERSEDED:
            for m in rx.finditer(t):
                tok = " ".join(m.group(1).split())
                v = tc._val(tok.replace(" ", "")) if re.search(r"[mkb%]$", tok) else tc._val(tok.replace(" ", ""))
                wm = re.fullmatch(r"(?i)(.+?)\s*(million|thousand|billion)", tok)
                if wm:
                    v = tc._val(tok)
                if v and not tc._is_year_tok(tok.strip()):
                    out.append((v[0], v[1], pi, m.start(1), m.end(1)))
    return out[:40]


def _restated_superseded(span: str, ev: list[str]) -> bool:
    if not ev or _RESTATE_WORD.search(span):
        return False
    sup = _superseded(ev)
    if not sup:
        return False
    for v, u, _a, _b in _claim_figs(span):
        mine = [s for s in sup if _same((s[0], s[1]), (v, u))]
        if not mine:
            continue
        # every occurrence of this figure in the evidence is one of the superseded mentions
        total = 0
        spans = {(s[2], s[3]) for s in mine}
        for pi, p in enumerate(ev):
            for v2, u2, a2, _b2 in tc._figs(p[:CAP * 2]):
                if _same((v2, u2), (v, u)):
                    total += 1
                    if (pi, a2) not in spans and not any(s[2] == pi and s[3] <= a2 < s[4] for s in mine):
                        return False
        return True
    return False


# ---- class 4: '000 unit dropped ---------------------------------------------------------------------------------------------------------------
_THOUS = re.compile(r"(?i)(?:\(\s*[\u2018\u2019']?000s?\s*\)|[£$]\s?[‘’']?\s?000s?\b|[‘’']000s?\b|\b000s\b|\bin\s+(?:£\s?)?thousands?\b|\b(?:£|gbp)\s?thousands?\b|\(\s*[£$]?\s?k\s*\)|[£$]\s?k\b|\bthousands\s+of\s+pounds\b|\bk\s*£)")
_CURRENCY_MARK = re.compile(r"(?i)(?:in\s+[£$€]\s?thousands?|[£$€]\s?[‘’']?\s?000s?|(?:£|gbp)\s?thousands?|[£$€]\s?k\b|\bk\s*£|thousands\s+of\s+pounds)")


def _thous_nonmoney(t: str) -> bool:
    """A thousands marker that is not a currency one: "£'000" / "(£k)" say the money rows are in thousands, not a count row."""
    return bool(_THOUS.search(_CURRENCY_MARK.sub(" ", t)))


_UNLESS = re.compile(r"(?i)unless\s+(?:otherwise\s+)?stated")
_MULT_AFTER = re.compile(r"(?i)^\s?(?:k\b|m\b|bn\b|thousand|million|billion|,\d{3})")


def _in_thousands(ev: list[str], fig: tuple[Decimal, str], word: str = "") -> bool | None:
    """True: every occurrence of the figure sits in a thousands-stated table / line; False: some occurrence does not; None: figure absent."""
    seen: list[bool] = []
    for p in ev:
        rd = pt.read(p)
        for hdr, rows, cap in rd.tables:
            scoped = bool(_THOUS.search(" ".join(hdr)) or _THOUS.search(cap))
            for row in rows:
                rscoped = scoped or bool(_THOUS.search(row[0] if row else ""))
                if word:   # non-pound unit: the marker and the unit word must sit in that cell's own column header or row label (a caption "unless stated" is for money rows)
                    rscoped = False
                for ci, cell in enumerate(row):
                    for v, u, _a, _b in tc._figs(cell):
                        if _same((v, u), fig):
                            if word:
                                corner = hdr[0] if hdr and word in hdr[0].casefold() else ""   # the corner cell counts only when it names the unit itself ("Visits (000)"); a generic label cell is table-wide
                                own_parts = [(hdr[ci] if 0 < ci < len(hdr) else ""), corner, (row[0] if row else "")]   # never an "unless stated" marker (for other rows)
                                own_parts = [x for x in own_parts if not _UNLESS.search(x)]
                                own = " ".join(own_parts)
                                seen.append(_thous_nonmoney(own) and word in own.casefold())
                            else:
                                seen.append(rscoped or bool(_THOUS.search(cell)))
        for ln in rd.prose:
            verdict: list[bool] = []   # one marker test per line, not per figure (a long line with many figures would be quadratic)
            for v, u, a, b in tc._figs(ln):
                if _same((v, u), fig):
                    if not verdict:
                        verdict.append((_thous_nonmoney(ln) if word else bool(_THOUS.search(ln))) and (not word or word in ln.casefold()))
                    seen.append(verdict[0])
    if not seen:
        return None
    return all(seen)


_UNIT_STOP = frozenset("years days weeks months hours times pounds per in of at on to and for the with by as is are was were we our an it its or but from than that this which".split())


def _thousands_dropped(span: str, ev: list[str]) -> bool:
    if not ev:
        return False
    for v, u, a, b in _claim_figs(span):
        tail = span[b:b + 14]
        raw = span[a:b]
        if re.search(r"(?i)(?:k|m|bn|%)$", raw) or _MULT_AFTER.match(tail) or u == "%":
            continue
        word = ""
        if not (u == "£" or re.match(r"(?i)\s?(?:pounds|gbp)\b", tail)):
            wm = re.match(r"\s?([A-Za-z][A-Za-z0-9]+)", span[b:b + 24])
            if u != "n" or not wm or wm.group(1).casefold() in _UNIT_STOP:
                continue
            word = wm.group(1).casefold()[:4]
        if re.match(r"(?i)\s?(?:per|a|each|/)\b", tail):
            continue   # per-head amounts are not in the table's unit
        if _in_thousands(ev, (v, u), word) is True:
            return True
    return False


# ---- unreadable pipe runs ---------------------------------------------------------------------------------------------------------------------
UNREADABLE_REASON = "A table in the cited passage could not be read; check this figure by hand."


# abbreviations that do not end a sentence (T-373 C1). Single letters only in lower case ("Schedule C." ends one); no month names ("approved in
# Jan." can end one); "No."/"Nos." only capitalised and before a digit ("the answer is no." ends one).
_ABBR_END = re.compile(r"(?:^|[\s(\[])(?:(?i:approx|appx|i\.e|e\.g|cf|ca|circa|est|avg|incl|excl|pp|para|paras|fig|figs|ref|refs|sec|vol|vs)|c|p|v|ie|eg)\.$")
_NO_END = re.compile(r"(?:^|[\s(\[])Nos?\.$")   # capital only: a lower-case "no." ends a sentence (re-check R-1)
# after these a figure is a reference (page, report or section number), never a count (review C3)
_REF_END = re.compile(r"(?:^|[\s(\[])(?:(?i:nos?|pp|para|paras|fig|figs|ref|refs|sec|vol|ch)|p)\.$")


def _joins(prev: str, nxt: str) -> bool:
    return bool(_ABBR_END.search(prev) or (_NO_END.search(prev) and nxt[:1].isdigit()))


def _sentences(ln: str) -> list[list[str]]:
    """Sentences of a prose line, each as its naive pieces (split at [.!?] + space). A piece ending in a known abbreviation ("approx.", "i.e.", "p.")
    does not end the sentence (T-373 C1), so the next piece joins it."""
    out: list[list[str]] = []
    for piece in re.split(r"(?<=[.!?])\s+", ln):
        if out and _joins(out[-1][-1], piece):
            out[-1].append(piece)
        else:
            out.append([piece])
    return out


def _noun_in_claim(text: str, b: int, words: set[str]) -> bool:
    """The word right after a figure (ending at text[b]) shares its first 4 letters with a word of the claim."""
    m = re.match(r"\s*([A-Za-z]{4,})", text[b:b + 40])
    return bool(m) and m.group(1).casefold()[:4] in words


def _backed_elsewhere(f: tuple, ev: list[str], toks: set[str], span: str = "") -> bool:
    """The figure is also stated in a prose line of the evidence whose sentence also holds the claim's period token (T-367 F1: an unrelated count, a caption or a cell of
    another table does not back it). A claim with no period token is backed by a prose line holding the figure, as before. A sentence is not cut at an
    abbreviation (T-373 C1); when the period and the figure sit on different sides of such a cut, the noun after the figure must also be a claim word, so an
    unrelated "approx. 450 tonnes" next to the period does not back "450 repairs", and a figure right after "No."/"p."/"Ref." (a reference) never backs."""
    words = {w.casefold()[:4] for w in re.findall(r"[A-Za-z]{4,}", span)}
    for p in ev:
        for ln in pt.read(p).prose:
            for pieces in _sentences(ln):   # sentence scope, as _occurrences: a flat passage is one line
                sent = " ".join(pieces)
                if toks and not _holds_period(sent, toks):
                    continue
                starts, o = [], 0
                for piece in pieces:
                    starts.append(o)
                    o += len(piece) + 1
                for v, u, a, b in tc._figs(sent):   # one figure cap per sentence, as main (review C4)
                    if not _same((v, u), f):
                        continue
                    if not toks:
                        return True
                    i = max(k for k, st in enumerate(starts) if st <= a)
                    if i and a == starts[i] and _REF_END.search(pieces[i - 1]):
                        continue
                    if _holds_period(pieces[i], toks) or _noun_in_claim(sent, b, words):
                        return True
    return False


def unreadable_table(span: str, quote: str, pool: list[str]) -> bool:
    """True (block) when a figure of the claim appears inside a pipe run that has a separator row but cannot be read (ragged flat rows, a flat header of
    another width, leftover cells) and nowhere else in the evidence (T-361 r2: a figure also backed by a prose line or a readable table is not blocked).
    Claims whose figures are not in such a run are unaffected. Never a silent no-verdict: the run is named by the reader."""
    span = " ".join(span.split())[:tc.CAP]
    figs = [(v, u) for v, u, _a, _b in tc._figs(span)]
    if not figs:
        return False
    bad = [p for p in pool if pt.read(p).unreadable]   # cheap and cached: the quote is only matched against passages that hold an unreadable run
    if not bad:
        return False
    ev = tc._evidence(quote, pool)
    toks = _period_toks(span)
    backed: dict[tuple, bool] = {}   # one evidence scan per claim figure (T-367 F4)
    for p in tc._evidence(quote, bad):
        for run in pt.read(p).unreadable:
            for v2, u2, _x, _y in tc._figs(run):
                for f in figs:
                    if _same((v2, u2), f):
                        if f not in backed:
                            backed[f] = _backed_elsewhere(f, ev, toks, span)
                        if not backed[f]:
                            return True
    return False


# ---- entry ------------------------------------------------------------------------------------------------------------------------------------
def unbacked(span: str, quote: str, pool: list[str]) -> bool:
    """True (block) when the span states a plan as delivered, a figure of another FY column, a restated-away figure, or a '000 figure without its unit."""
    span = " ".join(span.split())[:tc.CAP]
    ev = tc._evidence(quote, pool)
    if not ev:
        return False
    return _plan_as_done(span, ev) or _wrong_fy_column(span, ev) or _restated_superseded(span, ev) or _thousands_dropped(span, ev)
