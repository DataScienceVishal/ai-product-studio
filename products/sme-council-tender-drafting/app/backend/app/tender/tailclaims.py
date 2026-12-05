"""T-352: unbacked tail wording after a trend clause. Block-only (never exports).

A claim such as "Staff rose to 82 in 2024, a tenfold increase" or ", will double next year" or ", as did turnover" carries a ratio, a forecast,
a spelled-out figure or a second metric that the trend parsers do not read. The tail is the text after the first comma, semicolon, dash or
bracket that follows the first trend word of a sentence. Every trigger word in it must also be a word of the cited quote, else the claim is blocked.
All scans are single linear passes over the capped span."""
from __future__ import annotations

import re

from . import trendclaims as tc

_TREND = tc._UP | tc._DOWN | tc._NEUTRAL | frozenset({"increase", "decrease", "growth", "rise", "fall", "reduction"})
_SPELLED = r"(?:two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million|billion|quarter|third|half|percent|per\s+cent)"
_TRIG = re.compile(
    r"(?i)\b(?:[a-z]{2,12}fold|double[sd]?|doubling|treble[sd]?|triple[sd]?|tripling|quadruple[sd]?|quintuple[sd]?|halved|halves|twice|thrice|(?:[a-z]+|\d+(?:\.\d+)?)\s+times"
    r"|will|would|shall|expected|expects?|forecast(?:s|ed)?|projected|projects|predicted|anticipated|likely|set\s+to|on\s+track|next\s+(?:year|quarter|month|term)"
    r"|going\s+forward|in\s+the\s+(?:coming|next)\s+(?:year|years|months)"
    r"|as\s+did|likewise|whereas|mirror(?:s|ed|ing)|similarly|compared\s+(?:with|to)|against|versus|vs"
    r"|" + _SPELLED + r")\b")
# connectives: harmless alone; they block only when the tail also holds a figure the quote lacks (a second metric is caught by the trend-word check)
_CONN = re.compile(r"(?i)\b(?:while|also|too|as\s+well|due\s+to|in\s+line\s+with)\b")
_YEAR = re.compile(r"(?:19|20)\d\d")
_CITE = re.compile(r"\[[A-Za-z]{1,4}-?\d{1,4}\]")
_DIGIT = {"two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10", "eleven": "11", "twelve": "12",
          "twenty": "20", "thirty": "30", "forty": "40", "fifty": "50", "sixty": "60", "seventy": "70", "eighty": "80", "ninety": "90"}
_SCALE = re.compile(r"(?i)(?<![\d,.])\d[\d,.]*\s?(?:k|m|bn|000)\b|\b000\b")
_DIRW = re.compile(r"[A-Za-z]+")
_BREAK = re.compile(r"(?<!\d),|,(?!\d)|[;()\[\]\u2013\u2014]|\s-+\s")
_SENT = re.compile(r"(?<=[a-z0-9\]\)])\.(?=\s+[A-Z])")


def _tails(span: str) -> list[str]:
    out = []
    for sent in _SENT.split(span):
        m = None
        for w in _DIRW.finditer(sent):
            if w.group(0).casefold() in _TREND:
                m = w
                break
        if m is None:
            continue
        b = _BREAK.search(sent, m.end())
        if b:
            out.append(sent[b.end():])
    return out


def _backed(word: str, qwords: set[str], quote: str) -> bool:
    """A trigger word the quote does not echo, but whose digit form, % sign or scale marker it does."""
    w = re.sub(r"\s+", " ", word.casefold())
    if _DIGIT.get(w) in qwords:
        return True
    if w in ("percent", "per cent") and "%" in quote:
        return True
    return w in ("thousand", "million", "billion") and bool(_SCALE.search(quote))


def _stem(w: str) -> str:
    return w[:5] if len(w) >= 6 else w


def unbacked(span: str, quote: str, pool: list[str]) -> bool:
    """True (block) when a tail after a trend clause holds a ratio, forecast, spelled figure or second-metric word that the quote does not use."""
    span = _CITE.sub(";", " ".join(span.split())[:tc.CAP])
    tails = _tails(span)
    if not tails:
        return False
    qwords = set(re.findall(r"[a-z0-9]+", tc._toks(quote)))
    qstems = {_stem(w) for w in qwords if w.isalpha()}
    for t in tails:
        tnums = [n for n in re.findall(r"[a-z0-9]+", t.casefold()) if n[0].isdigit()]
        for m in _TRIG.finditer(t):
            if not set(re.findall(r"[a-z0-9]+", m.group(0).casefold())) <= qwords and not _backed(m.group(0), qwords, quote):
                return True
        # a second trend word in the tail (another metric moving) must also be in the quote; "up from" / "down from" is only the earlier figure
        for w in _DIRW.finditer(t):
            wl = w.group(0).casefold()
            if wl in _TREND and wl not in qwords and _stem(wl) not in qstems:
                if wl in ("up", "down") and re.match(r"\s+from\b", t[w.end():], re.I):
                    continue
                if any(not _YEAR.fullmatch(n) for n in tnums) and all(n in qwords for n in tnums):
                    continue  # the second metric's figures are all in the quote (checked by the figure rules)
                return True
        if _CONN.search(t) and any(n[0].isdigit() and n not in qwords for n in re.findall(r"[a-z0-9]+", t.casefold())):
            return True
    return False
