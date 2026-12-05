"""T-352: unbacked tail wording after a trend clause. Block-only (never exports).

A claim such as "Staff rose to 82 in 2024, a tenfold increase" or ", will double next year" or ", as did turnover" carries a ratio, a forecast,
a spelled-out figure or a second metric that the trend parsers do not read. The tail is the text after the first comma, semicolon, dash or
bracket that follows the first trend word of a sentence. Every trigger word in it must also be a word of the cited quote, else the claim is blocked.
All scans are single linear passes over the capped span."""
from __future__ import annotations

import re

from . import trendclaims as tc

_TREND = tc._UP | tc._DOWN | tc._NEUTRAL | frozenset({"increase", "decrease", "growth", "rise", "fall", "reduction"})
_SPELLED = r"(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million|billion|quarter|third|half|percent|per\s+cent)"
_TRIG = re.compile(
    r"(?i)\b(?:[a-z]{2,12}fold|double[sd]?|doubling|treble[sd]?|triple[sd]?|tripling|quadruple[sd]?|quintuple[sd]?|halved|halves|twice|thrice|(?:[a-z]+|\d+(?:\.\d+)?)\s+times"
    r"|will|would|shall|expected|expects?|forecast(?:s|ed)?|projected|projects|predicted|anticipated|likely|set\s+to|on\s+track|due\s+to|next\s+(?:year|quarter|month|term)"
    r"|going\s+forward|in\s+the\s+(?:coming|next)\s+(?:year|years|months)"
    r"|as\s+did|likewise|as\s+well|while|whereas|also|too|mirror(?:s|ed|ing)|similarly|in\s+line\s+with|compared\s+(?:with|to)|against|versus|vs"
    r"|" + _SPELLED + r")\b")
_DIRW = re.compile(r"[A-Za-z]+")
_BREAK = re.compile(r"[,;()\[\]\u2013\u2014]|\s-+\s")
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


def unbacked(span: str, quote: str, pool: list[str]) -> bool:
    """True (block) when a tail after a trend clause holds a ratio, forecast, spelled figure or second-metric word that the quote does not use."""
    span = " ".join(span.split())[:tc.CAP]
    tails = _tails(span)
    if not tails:
        return False
    qwords = set(re.findall(r"[a-z0-9]+", tc._toks(quote)))
    for t in tails:
        for m in _TRIG.finditer(t):
            if not set(re.findall(r"[a-z0-9]+", m.group(0).casefold())) <= qwords:
                return True
        # a second trend word in the tail (another metric moving) must also be in the quote
        for w in _DIRW.finditer(t):
            wl = w.group(0).casefold()
            if wl in _TREND and wl not in qwords:
                return True
    return False
