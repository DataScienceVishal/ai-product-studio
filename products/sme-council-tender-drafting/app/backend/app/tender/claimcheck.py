"""S6 claim check (DESIGN 4.4): the model lists the claims in a draft and judges each against the passages the draft
cites; code then downgrades or adds verdicts the model cannot be trusted with.

Rules applied by `apply_rules` (pure, no model, no database):
  1. a claim whose span is not an exact substring of the draft is discarded;
  2. `supported` needs an evidence_quote found in a cited passage after both sides are normalised (markdown, quotes, dashes,
     punctuation and whitespace ignored; an ellipsis-joined quote matches when each fragment of 3+ words is in the passage in
     order, T-230), else `unsupported`;
  3. every number, year, GBP or % figure and accreditation code in the span must be in the cited passages' text (the union
     of the passages this claim cites, not only the quote, T-230), else `unsupported`; every proper name (a run of capitalised
     words) must be there too unless it is a common role title or generic heading, matched case-insensitively; and the quote
     must be big enough (see `quote_big_enough`), else `unsupported`;
  3b. (T-239) a clause that adds a purpose ("to comply with X", "in order to", "so that", "to ensure"), a mechanism ("feed into"),
     a trigger ("if a target is missed"), a judgement ("key risks", "can rely on") or a passive review ("incidents are reviewed")
     is `unsupported` when the words of that clause are not in the cited passages (stems, see `added_purpose_missing`);
  4. a citation outside the retrieved set, or one whose passage is not available (removed), gives `unsupported`;
  5. a factual claim whose own sentence carries no [E-n] marker is `unsupported` (ids the model cites from elsewhere in the
     draft do not count, and a repeated sentence is judged on its own marker, never on another occurrence's verdict);
  6. unchecked-sentence detector: a draft sentence holding a digit, a pound sign, a percent, a year, an accreditation code
     or a run of two or more capitalised words that no claim span covers becomes an `unchecked` claim, but only when the
     sentence cites nothing or the model made no claim about it, and never when a supported claim already sits in it (T-230).
Text in the draft is data: it goes inside a DATA block, and nothing the model says can raise a verdict above what rules 2 to 5 allow.
"""
from __future__ import annotations

import bisect
import functools
import hashlib
import itertools
import logging
import multiprocessing
import re
import time
import unicodedata
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Literal

from pydantic import BaseModel

from . import cite as _cite
from . import labelpairs, planclaims, tailclaims, trendclaims, trendparse
from .draft import supersede_attestations, CHECK_CAP, CHECK_SYSTEM_BYTES, GAP_TEXT, Limits, _ETC_END, _ETC_TITLE, _GAP  # noqa: F401
from .llm import TaskSpec
from .extract import norm

log = logging.getLogger("app.tender.claimcheck")


class ClaimItem(BaseModel):
    span: str
    kind: Literal["factual", "opinion"]
    cited_ids: list[int]
    verdict: Literal["supported", "unsupported", "contradicted"]
    evidence_quote: str | None
    reason: str | None


class ClaimcheckOutput(BaseModel):
    claims: list[ClaimItem]


CLAIMCHECK_SPEC = TaskSpec(
    "claimcheck", "v2",
    "You check a draft tender answer against evidence passages. The draft is in the DATA block named draft; the passages "
    "(each starts [E-n]) are in the block named passages. List every claim the draft makes: each factual statement, number, "
    "date, client, accreditation or commitment. For each give span (copied exactly from the draft), kind (factual or "
    "opinion), cited_ids (the E numbers it cites), verdict and evidence_quote. Verdict supported only if a cited passage "
    "states the same thing, with the same figures; then evidence_quote is the words copied exactly from that passage. "
    "Otherwise unsupported, or contradicted if a cited passage says the opposite; evidence_quote is then null. reason is one "
    "short sentence. Do not skip a claim because it looks minor.",
    ClaimcheckOutput, CHECK_CAP, "low")
assert len(CLAIMCHECK_SPEC.system) + 200 < CHECK_SYSTEM_BYTES

# claimcheck:v3 (T-262 part 2): v2 plus an instruction to list opinions as their own claims and to cover every sentence. On its
# own it unblocks nothing: an uncited opinion claim is made `unsupported` by rule 5, so v3 only turns rule-6 `unchecked` flags into
# rule-5 `unsupported` ones. Opinions leave the blocking set only through the rule-based `opinion` verdict (T-291, `apply_rules`),
# which is live with v2. INACTIVE: CLAIMCHECK_SPEC stays v2 (the freeze gate is unchanged); v3 takes effect only at the next
# freeze. Built from the unchanged v2 text so v2's SHA is untouched.
_CC_V3_ADD = (" Also list every opinion, judgement or value statement as its own claim with kind "
              "opinion (span copied exactly). Every sentence of the draft that is not a heading or a gap marker must be covered "
              "by at least one claim.")
CLAIMCHECK_SPEC_V3 = TaskSpec(
    "claimcheck", "v3", CLAIMCHECK_SPEC.system.replace(" Do not skip a claim because it looks minor.",
                                                       _CC_V3_ADD + " Do not skip a claim because it looks minor."),
    ClaimcheckOutput, CHECK_CAP, "low")
assert CLAIMCHECK_SPEC_V3.system != CLAIMCHECK_SPEC.system
assert len(CLAIMCHECK_SPEC_V3.system) + 200 < CHECK_SYSTEM_BYTES

# claimcheck:v4 (T-340): v2 plus a clause-by-clause check for wording the quote does not state (scope widening, added method or
# purpose, quantifiers, commitments). The T-339 word rules reached 15/30 on a blind set; this asks the model to do it. Generic on
# purpose: no domain word lists. INACTIVE: CLAIMCHECK_SPEC stays v2 (the freeze gate is unchanged). Built from the unchanged v2 text.
_CC_V4_ADD = (" Before marking a claim supported, check it clause by clause: every scope noun, quantity word (all, every, any, "
              "always, each, entire), method or mechanism, purpose (\"to ...\", \"so that ...\") and commitment or promise in the "
              "claim must be stated in the quote. If any is not, the verdict is unsupported and the reason starts with "
              "\"added: \" followed by those words.")
CLAIMCHECK_SPEC_V4 = TaskSpec(
    "claimcheck", "v4", CLAIMCHECK_SPEC.system.replace(" Do not skip a claim because it looks minor.",
                                                       _CC_V4_ADD + " Do not skip a claim because it looks minor."),
    ClaimcheckOutput, CHECK_CAP, "low")
assert CLAIMCHECK_SPEC_V4.system != CLAIMCHECK_SPEC.system and _CC_V4_ADD in CLAIMCHECK_SPEC_V4.system
assert len(CLAIMCHECK_SPEC_V4.system) + 200 < CHECK_SYSTEM_BYTES
CLAIMCHECK_SPECS = {"v2": CLAIMCHECK_SPEC, "v3": CLAIMCHECK_SPEC_V3, "v4": CLAIMCHECK_SPEC_V4}


def claimcheck_spec_sha256(version: str) -> str:
    """SHA-256 of a claimcheck prompt's system text. Used by tests and by hand when writing an EVAL.md amendment; `eval.run`
    computes its own hash from CLAIMCHECK_SPEC and does not call this."""
    return hashlib.sha256(CLAIMCHECK_SPECS[version].system.encode()).hexdigest()

_BLANK_KEEP = re.compile(_cite.CITE.pattern + r"|\[NEEDS FIRM INPUT:[^\]]*\]")
# T-496 F-2: "£ 5" (space/NBSP/tab after the sign) is the pound figure £5. T-497 F-6: so is a sign wrapped onto the next line (ONE line break only).
_NUM = re.compile(r"(?:(£)[ \t\u00a0]*(?:\r?\n[ \t\u00a0]*)?)?(\d[\d,]*(?:\.\d+)?)(%)?")
# T-498 (O-2): a "£" that ends a line is a column header or a stray sign, not the pound sign of the next line's first cell. If that cell is a year
# or is followed by another cell (a number, "£", "|") or a count noun, the break run becomes U+0001 and the figure reads bare. Prose or a scale
# word after the figure keeps the T-497 reading. One char per break run, so the marked text and its flat form have the same length.
_PMARK = "\x01"
_PSC = r"(?:m|millions?|k|bn|billions?|mn|mln|mio|thousands?)\b"
_PCOUNT = (r"(?:staff|employees?|people|persons?|members?|sites?|offices?|vehicles?|vans?|projects?|clients?|customers?|contracts?|hours?|days?|"
           r"years?|weeks?|months?|units?|items?|places?|apprentices?|workers?|operatives?|engineers?|locations?|branches|properties|homes|pupils|students?)\b")
_PTARGET = (r"(?=(?:19|20)\d\d(?![\d,]*\d|\.\d)|\d[\d,]*(?:\.\d+)?%?(?:[ \t\u00a0]*" + _PSC + r")?"
            r"(?:[ \t\u00a0]+|[ \t\u00a0]*\|[ \t\u00a0]*)(?:[\d£]|" + _PCOUNT + r"))")
_PMARK_RE = re.compile(r"(£[ \t\u00a0]*)[\n\r\v\f\x85\u2028\u2029]+([ \t\u00a0]*)" + _PTARGET, re.I)
_PMARK_FLAT_RE = re.compile(r"(£)([ \t\u00a0]*)" + _PTARGET, re.I)   # a quote whose position in the passage is unknown: any "£ <cell>" shape is unbound


def _pmark(text: str) -> str:
    return _PMARK_RE.sub(lambda m: m.group(1) + _PMARK + m.group(2), text) if "£" in text else text


def _pmark_flat(text: str) -> str:
    return _PMARK_FLAT_RE.sub(lambda m: m.group(1) + _PMARK + m.group(2), text) if "£" in text else text
_CODE = re.compile(r"(?i)\bISO\s?-?\d{4,5}(?:[-:]\d{1,4})?|\bBS\s?(?:EN\s?)?\d{3,5}|\bCHAS\b|\bSafe\s?Contractor\b|\bBICSc\b|"
                   r"\bConstructionline\b|\bCyber\s+Essentials(?:\s+Plus)?\b|\bSSIP\b|\bOHSAS\s?\d+|\bPAS\s?\d+")
# T-395: a name may hold any Unicode letter (Núñez, Zoë, L'Oréal, a Cyrillic look-alike inside a Latin name): the capital that starts a
# word is any upper-case Latin, Greek or Cyrillic letter, the rest of it any letter. U+02BC is folded to ' by `_fold_names`, U+2019 by `match_tokens`.
_UC = "A-Z" + "".join(c for c in map(chr, range(0xC0, 0x530)) if c.isupper())
_APOS = "'\u2018\u2019\u02bc"
# T-462 (L8): category No (superscripts, fractions) is not a name letter, and a name word ends before anything that is not a letter (a digit, a
# footnote mark), so "Trustpilot²" reads "Trustpilot" and "Asda2" reads "Asda".
_NO = "".join(re.escape(c) for c in map(chr, range(0x110000)) if unicodedata.category(c) == "No")
_LET = rf"(?:(?![{_NO}])[^\W\d_])"
_NAME_W = rf"(?:[A-Z][{_APOS}])?[{_UC}]{_LET}+(?!{_LET})"
_CAPS_RUN_NEW = re.compile(rf"\b{_NAME_W}(?:\s+{_NAME_W})+")   # T-382: O'Brien joins a run
# T-462 (M1): main's pattern (No characters count as letters). A hidden-fact trigger must fire if EITHER matches, so a superscript or fraction
# inside a name ("Tom Jones²kins") still triggers as it did before T-462.
_NAME_W_OLD = rf"(?:[A-Z][{_APOS}])?[{_UC}][^\W\d_]+"
_CAPS_RUN_OLD = re.compile(rf"\b{_NAME_W_OLD}(?:\s+{_NAME_W_OLD})+")


class _CapsRuns:
    def finditer(self, s):
        seen = set()
        for pat in (_CAPS_RUN_NEW, _CAPS_RUN_OLD):
            for m in pat.finditer(s):
                if m.span() not in seen:
                    seen.add(m.span())
                    yield m

    def search(self, s, *a):
        return _CAPS_RUN_NEW.search(s, *a) or _CAPS_RUN_OLD.search(s, *a)


_CAPS_RUN = _CapsRuns()


def strip_marks(s: str) -> str:
    return _BLANK_KEEP.sub(" ", s)


# "1-to-1", "1 to 1", "1:1", "one-to-one": a phrase for a kind of meeting, not two figures (T-245)
_ONE_TO_ONE = re.compile(r"(?i)(?<![\d.,/:])(?:1|one)\s*(?:-\s*|\s+)to(?:\s*-|\s+)\s*(?:1|one)(?![\d:.,]*\d)|(?<![\d.,/:])1\s*:\s*1(?![\d:.,]*\d)")
_RATIO = re.compile(r"(?i)(?<![\d.,/:])\d+\s*(?::|\s+to\s+|\s*-\s*to\s*-\s*)\s*\d+(?![\d:.,]*\d)")
_YEAR_RANGE = re.compile(r"(?:19|20)\d\d\s*(?:-\s*to\s*-|-|\u2013|to|/)\s*(?:19|20)\d\d")   # T-246 S16: "2025:2026" is a ratio


def _ratios(text: str) -> list[str]:
    """Ratios of the text ("1:4", "3 to 1"); a pair of years ("2025 to 2026") is a range, not a ratio (T-246 S12)."""
    return [m.group(0) for m in _RATIO.finditer(text) if not _YEAR_RANGE.fullmatch(m.group(0))]


_UNIT_W = "one two three four five six seven eight nine".split()
_TEEN_W = "ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS_W = "twenty thirty forty fifty sixty seventy eighty ninety".split()
_NUM_WORDS_VAL = {**{w: i for i, w in enumerate(_UNIT_W, 1)}, "zero": 0, "oh": 0, **{w: 10 + i for i, w in enumerate(_TEEN_W)},
                  **{w: 20 + 10 * i for i, w in enumerate(_TENS_W)}}
_DASH = "\\s\\-\u2010-\u2015\u2212"
_NOT_WORD = "(?<![\\w\u2010-\u2015\u2212-])"   # a unit word after a tens word and an unread joiner is never read alone
_NW = (rf"(?:{'|'.join(_TENS_W)})(?:[{_DASH}]+(?:{'|'.join(_UNIT_W)}))?|{'|'.join(_TEEN_W)}|{'|'.join(_UNIT_W)}|zero")
_DIGIT_W = rf"(?:{'|'.join(_UNIT_W)}|zero|oh)"
_SPOKEN_DEC = re.compile(rf"(?i){_NOT_WORD}\b({_NW}|\d+)\s+point\s+((?:{_DIGIT_W}|\d)(?:\s+(?:{_DIGIT_W}|\d))*)\b")
_SPOKEN_HUNDRED = re.compile(rf"(?i){_NOT_WORD}\b(a|{'|'.join(_UNIT_W)})\s+hundred(?=\s+(?:per\s?cent|percent)\b)")   # T-257 (S18)
_SPOKEN_PCT = re.compile(rf"(?i){_NOT_WORD}\b({_NW})(?=\s+(?:per\s?cent|percent)\b)")


def _word_value(w: str) -> int:
    return sum(_NUM_WORDS_VAL[x] for x in re.split(rf"[{_DASH}]+", trendclaims.unit_key(w)))


def _spoken(s: str) -> str:
    """T-246: number words that state a figure become numerals: "three point nine per cent" is "3.9 per cent", "seventy-one per
    cent" is "71 per cent" (the words "per cent" stay as they are: a claim "71%" against a source "71 per cent" is still a symbol drift,
    see test_accreditation_and_symbol_drift_is_caught). Only words before "point <number>" or "per cent" are read (a bare "one" or "two" is not a figure)."""
    def dec(m: re.Match) -> str:
        whole = m.group(1)
        whole = whole if whole.isdigit() else str(_word_value(whole))
        frac = "".join(x if x.isdigit() else str(_NUM_WORDS_VAL[trendclaims.unit_key(x)]) for x in m.group(2).split())
        return f"{whole}.{frac}"
    s = _SPOKEN_DEC.sub(dec, s)
    s = _SPOKEN_HUNDRED.sub(lambda m: str(100 * (1 if m.group(1).casefold() == "a" else _word_value(m.group(1)))), s)
    return _SPOKEN_PCT.sub(lambda m: str(_word_value(m.group(1))), s)


_MONTH_NAMES = "january february march april may june july august september october november december".split()
_NUM_DATE = re.compile(r"(?<![\d.,\u00a3/:-])(\d{1,2})[/.-](\d{1,2})[/.-]((?:19|20)\d\d)(?![\d/:]|\.\d|%)"
                       r"|(?<![\d.,\u00a3/:-])((?:19|20)\d\d)-(\d\d)-(\d\d)(?![\d/:-]|\.\d|%)")


def _numeric_dates(s: str) -> str:
    """T-246 S11: "12/03/2026" (UK day first) and "2026-03-12" become "12 March 2026", so a numeric date in the source backs the
    same date written out and the other way round. A pair that is not a date (day over 31, month over 12) is left alone."""
    def one(m: re.Match) -> str:
        d, mo, y = (m.group(1), m.group(2), m.group(3)) if m.group(1) else (m.group(6), m.group(5), m.group(4))
        if not (1 <= int(d) <= 31 and 1 <= int(mo) <= 12):
            return m.group(0)
        return f"{int(d)} {_MONTH_NAMES[int(mo) - 1]} {y}"
    return _NUM_DATE.sub(one, s)


# T-293 (T-288): a financial year ("2025/26", "2025-26", "2024\u201325", "2025/2026", "FY2025/26") is ONE token, not two figures. The
# second part must be the year after the first, so "2025-30" or a date ("2026-03-12") is never read as one. `_fy_canon` rewrites every
# form to "2025/26" (the form `_YEAR`, `_is_year` and `_single_year` already read as a year); `_blank_fy` removes the token.
_FY = re.compile(r"(?<![\d.,\u00a3/\u2010-\u2015\u2212-])((?:19|20)\d\d)\s*([/\u2010-\u2015\u2212-])\s*((?:19|20)?\d\d)(?![\d%]|\.\d|\s*[/\u2010-\u2015\u2212-]\s*\d)")


def _fy293_ok(m: re.Match) -> bool:
    y1, y2 = int(m.group(1)), m.group(3)
    return (int(y2) == y1 + 1) if len(y2) == 4 else (int(y2) == (y1 + 1) % 100)


# T-293b: "the financial year to 31 March 2026" / "financial year ended 31 March 2026" IS financial year 2025/26 (a UK March year end). Mapped on
# every side (claim, quote, passages) to the "2025/26" form, so it is compared as a financial year like any other spelling.
_FY_END = re.compile(r"(?i)\b(?:the\s+)?(?:financial|fiscal)\s+year\s+(?:to|ended|ending|ended\s+on)\s+(?:the\s+)?31(?:st)?\s+March,?\s+"
                     r"((?:19|20)\d\d)\b(?![\d/%]|\.\d)")


def _fy_end_canon(s: str) -> str:
    return _FY_END.sub(lambda m: f"{int(m.group(1)) - 1}/{m.group(1)[-2:]}", s)


def _fy_canon(s: str) -> str:
    s = _fy_end_canon(s)
    return _FY.sub(lambda m: f"{m.group(1)}/{m.group(3)[-2:]}" if _fy293_ok(m) else m.group(0), s)


def _blank_fy(s: str) -> str:
    s = _fy_end_canon(s)
    return _FY.sub(lambda m: " " if _fy293_ok(m) else m.group(0), s)


def _fys(s: str) -> set[str]:
    s = _fy_end_canon(s)
    return {f"{m.group(1)}/{m.group(3)[-2:]}" for m in _FY.finditer(s) if _fy293_ok(m)}


def _blank_fy_for(quote: str, span: str) -> str:
    """T-293 H1: blank the quote's FY tokens only when the claim has no FY or names the same ones; a claim that names any other year ("2024", "2024 to 2025", "FY2024") keeps it. A quote FY that differs from a claim
    FY ("2025/26" quoted for a claimed "2024/25") stays, so the claim conflicts (a year's figure is never lent to another year)."""
    qf, sf = _fys(quote), _fys(span)
    return _blank_fy(quote) if ((not sf and not _years(span, loose=True)) or (sf and qf <= sf)) else quote


def _no_phrases(s: str) -> str:
    return _numeric_dates(_spoken(_ONE_TO_ONE.sub(" onetoone ", _fy_canon(s))))


# a year ("2026") or a financial year ("2025/26", "2025/2026"): distinctive, so it is looked up in the whole cited passage (T-245)
_MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
_YEAR = re.compile(r"(?<![\d.,£/])((?:19|20)\d\d)(?:\s*/\s*(\d\d(?:\d\d)?))?(?!\d|\.\d|%)")
_YEAR_WORD_CUE = re.compile(r"(?i)\b(?:in|for|since|during|from|until|to|by|fy|year|ended|ending|" + "|".join(m + "[a-z]*" for m in _MONTHS)
                            + r")\.?,?\s*$")
_YEAR_BOUND_CUE = re.compile(r"(?:^|[|(\[;\n]\s*|[.!?]\s+)$")


def _year_ctx(text: str, start: int, end: int, fy: bool) -> bool:
    """T-245: a 19xx/20xx number is a year when it is a financial-year form ("2025/26"), or has a year cue word before it (in, for,
    since, during, FY, a month) and is not followed by a noun ("2025 training hours", "for 2000 bins"). T-246 S7: a number that
    only starts a cell, sentence or clause and has a word after it is a count ("2000 are wheeled"), and an -ed word after it is no
    longer a sign of a year ("Since 2000 trained staff joined"); a start-of-cell year alone ("| 2026 |") is still a year."""
    if fy:
        return True
    word, bound = _year_word_cue(text, start), _year_bound_cue(text, start)
    if not (word or bound):
        return False
    nxt = _NEXT_WORD.match(text, end)
    return not nxt or (bool(word) and nxt.group(1).casefold() in _STOP)


# T-311: the cues are `$`-anchored, so searching the whole prefix `text[:start]` costs O(start) per year and O(n^2) per span (a
# 30 KB span took 11.8 s). Each helper walks back over only the characters a match can span (trailing whitespace, the cue's
# punctuation, the cue word's letters) and runs the same regex on that short tail, so the result is identical to the old full-prefix
# search. The walks stop at the previous year's digits, so the total work over a span is linear.
_WS_CH = re.compile(r"\s")
_CUE_LETTER = re.compile(r"(?i)[a-z]")
_NEXT_WORD = re.compile(r"\s*([^\W\d_]+)")


def _skip_back(text: str, i: int, ch: re.Pattern) -> int:
    while i > 0 and ch.match(text, i - 1):
        i -= 1
    return i


def _skip_back_ws(text: str, i: int) -> int:
    """T-321: the start of the whitespace run that ends at `i`."""
    return _skip_back(text, i, _WS_CH)


def _year_word_cue(text: str, start: int) -> bool:
    """Same as `_YEAR_WORD_CUE.search(text[:start])`: a match is a word boundary, an all-letter cue word, an optional "." and ",", then trailing whitespace, so it starts at the
    first letter of the letter run before the punctuation; one extra character keeps `\b` exact."""
    i = _skip_back(text, start, _WS_CH)
    if i > 0 and text[i - 1] == ",":
        i -= 1
    if i > 0 and text[i - 1] == ".":
        i -= 1
    i = _skip_back(text, i, _CUE_LETTER)
    return bool(_YEAR_WORD_CUE.search(text[max(0, i - 1):start]))


def _year_bound_cue(text: str, start: int) -> bool:
    """Same as `_YEAR_BOUND_CUE.search(text[:start])`: the cue is the last non-space character plus the whitespace after it (`^` only
    matches an empty prefix, and the tail keeps the whole prefix when it is all whitespace)."""
    i = _skip_back(text, start, _WS_CH)
    return bool(_YEAR_BOUND_CUE.search(text[max(0, i - 1):start]))


def _years(text: str, loose: bool = False) -> list[re.Match]:
    """The years of `text`. `loose` (T-246 C1) is for the cited passages, where the question is whether they hold ONE distinct
    year: every 19xx/20xx counts, so a year that opens a sentence ("2025 was a hard year") is still a second year. The strict
    reading (S7) is for the claim only: a false "no" there costs a neighbour test, a false "one year" on the source would lend
    last year's figure to this year's claim."""
    text = _fy_canon(text)
    return [m for m in _YEAR.finditer(text) if loose or _year_ctx(text, m.start(), m.end(), bool(m.group(2)))]


def _strip_years(text: str) -> str:
    text = _fy_canon(text)
    out, last = [], 0
    for m in _years(text):
        out += [text[last:m.start()], " "]
        last = m.end()
    return "".join(out) + text[last:]


# T-490c (B-488-3): "mn", "mln", "Mio" are million for a POUND figure only (a bare "5 mn" stays unread, like a bare "10m"). "MM" and "mm"
# (millimetres) are deliberately not read on the support side: they only block, in the extra-figure check.
_SCALE = re.compile(r"[ \t\u00a0]*(m|millions?|k|bn|billions?|mn|mln|mio|thousands?)\b", re.I)   # T-496 F-2: any HORIZONTAL whitespace run (incl. NBSP), never a line break (T-496 C-1: "\u00a35\n\nM. Smith" is not \u00a35m)
_SCALES = {"m": 10**6, "million": 10**6, "millions": 10**6, "k": 10**3, "bn": 10**9, "billion": 10**9, "billions": 10**9, "mn": 10**6, "mln": 10**6,
           "mio": 10**6, "thousand": 10**3, "thousands": 10**3}   # T-492: "thousand" scales a POUND figure only (a bare "640 thousand litres" stays as before, T-361 C5h)
# T-493 (B-492-3 / C-3): decision. "millions", "billions" and "thousands" are READ (plural of a read word, same value) for a pound figure only.
# These other scale-like words are NOT read: after a POUND figure (glued or spaced) they make the figure unreadable (fail closed: a claim
# figure blocks, an evidence figure backs nothing): mil, mill, mils, mills, mns, mlns, mios, mill\u00f3n, millon, millones, mm, mms, b, tn,
# trillion(s), thousandth(s); T-495 adds bln, bns, bil, bill, grand, thou, mrd, lakh(s), crore(s), mi (whole words only). The set is narrow on purpose: "\u00a35 per hour", "\u00a35m of turnover", "\u00a3250 each" are read as before.
# T-496 (T-495 review F-2/F-3): the separator before the word is any whitespace run (NBSP included: str `\\s`) and may carry one bracket or dash
# ("\u00a35  bln", "\u00a35 (bln)", "\u00a35 - bln", "\u00a35\u2013bln"), and plurals are covered (blns, tns, grands, mrds). A READ word behind a bracket or dash
# ("\u00a35 (m)", "\u00a35 - bn") is not read as a scale: it is unreadable (fail closed). "Grand Prix" is not a scale word.
_UNREAD_UNIT = (r"mill?s?|mns|mlns|mios|mill[o\u00f3]nes|mill[o\u00f3]n|mms?|b|tn|tns|trillions?|thousandths?|blns?|bns|bil|bill|grands?(?!\s+prix\b)"
                r"|thou|mrds?|lakhs?|crores?|mi")
# T-496 F-1: after a READ scale ("\u00a35m bill", "\u00a35 million grand total", "\u00a35m mi") bill, grand and mi are ordinary words: the figure is
# still the scaled value. Every other unread word still stacks ("\u00a35m bln", "\u00a35m thou", "\u00a35m bil").
_UNREAD_STACK_UNIT = (r"mill?s?|mns|mlns|mios|mill[o\u00f3]nes|mill[o\u00f3]n|mms?|b|tn|tns|trillions?|thousandths?|blns?|bns|bil|thou|mrds?|lakhs?|crores?")
_READ_UNIT = r"m|millions?|k|bn|billions?|mn|mln|mio|thousands?"
# T-496 S-1: a parenthesised single letter closed and followed by another figure ("(a) \u00a35,000 (b) \u00a36,000") is a list marker, not a unit;
# k and m stay units.
_BR = r"[(\[\-\u2013\u2014]\s*(?![a-jl-ln-z][)\]]\s*[\u00a3\d])"
_SKIP = re.compile(r"\s*(?:" + _BR + r")?(?:bill|grands?|mi)\b", re.I)   # T-496 C-2: words that do not stack after a read scale, but must not hide a later scale word
# T-496 C-1: a READ word that `_SCALE` did not take (after a line break, or a spaced capital initial / "M&S") is unreadable here: fail closed.
_UNREAD = re.compile(r"\s*(?:(?:" + _BR + r")?(?:" + _UNREAD_UNIT + r")|" + _BR + r"(?:" + _READ_UNIT + r")|(?<=\s)(?:" + _READ_UNIT + r"))\b", re.I)
# T-493 (C-1): a scale word right after a scale word ("\u00a3250 thousand million", "\u00a3250k million", "\u00a32 million million") is a
# figure nobody can read with one multiplier: unreadable on either side.
_STACK = re.compile(r"\s*(?:" + _BR + r")?(?:" + _READ_UNIT + r"|" + _UNREAD_STACK_UNIT + r")\b", re.I)
_UNREAD_SEQ = itertools.count()     # an unreadable figure gets a token no other figure (nor another unreadable one) can equal, not even the bare digits
# T-490c (B-488-3): space-grouped thousands ("\u00a312 500") are NOT joined on the support side. Two review rounds showed the join
# decides "figure ends here" from the quote, which the model under check cuts and punctuates ("Price \u00a312 500." out of
# "Price \u00a312 500 units sold."), so it fails closed as on main (decision run ab61 / run 9117, DECISIONS.md).


def _scale_at(m: re.Match, s: str) -> re.Match | None:
    """The scale word that follows the number of `m` in `s`, when it scales it: a pound figure takes any ("\u00a310m", "\u00a32.5
    million", "\u00a3500k"); a bare number takes only "million", "billion", "bn" or an attached "k" ("3.8k", "2 million"): a bare
    "10m" is usually metres or minutes (T-243, T-246). A percentage is never scaled."""
    if m.group(3):
        return None
    sc = _SCALE.match(s, m.end())
    if not sc:
        return None
    w = sc.group(1).lower()
    if sc.group(0)[:1].isspace() and len(w) == 1 and re.match(r"\s*&" if sc.group(1).islower() else r"\s*&|\.\s*[A-Z]", s[sc.end():]):
        return None     # T-496 C-1 / R1-1: "\u00a35 M&S", "\u00a35  M. Smith": a SINGLE-LETTER initial or a name, not a scale; a scale WORD
                        # ending a sentence ("\u00a35 million. The", "\u00a35 bn. The") and a lower-case "\u00a35 m. The" stay read
    if m.group(1) or w in ("million", "billion", "bn") or (w == "k" and not sc.group(0)[:1].isspace()):
        return sc
    return None


def _unreadable_end(m: re.Match, s: str) -> int | None:
    """T-493: the end of the unit words after a POUND figure that make it unreadable (stacked scale words, or an unread scale-like word
    such as "mil", "mm", "b"), else None."""
    if m.group(3) or not m.group(1):
        return None
    sc = _scale_at(m, s)
    if sc:
        st = _STACK.match(s, sc.end())
        if not st:
            # T-496 C-2: bill / grand / mi do not stack, but a scale word behind them does ("\u00a35m bill bn", "\u00a35m grand k"), and
            # "grand" right after k / thousand stays a stack ("\u00a35k grand" is 5,000 grand)
            pos = sc.end()
            while (sk := _SKIP.match(s, pos)):
                if re.search(r"grand", sk.group(0), re.I) and trendclaims.unit_key(sc.group(1)) in ("k", "thousand", "thousands"):
                    st = sk
                    break
                pos = sk.end()
                st = _STACK.match(s, pos)
                if st:
                    break
            if not st:
                return None
        end = st.end()
    else:
        st = _UNREAD.match(s, m.end())
        if not st:
            return None
        end = st.end()
    while (n := _STACK.match(s, end)):
        end = n.end()
    return end


def _scaled(m: re.Match, s: str) -> str:
    """The digits of a number match; a scaled figure ("\u00a310m", "\u00a32.5 million", "\u00a33.82m", "3.8k") becomes its full value
    (exact decimal arithmetic, so 3.82m is 3820000 and never 3819999.99...), so it meets "\u00a310,000,000" (T-243, T-246)."""
    d = m.group(2).replace(",", "").rstrip(".")
    if _unreadable_end(m, s) is not None:
        return f"{d}?{next(_UNREAD_SEQ)}"
    sc = _scale_at(m, s)
    if sc and d:
        v = Decimal(d) * _SCALES[trendclaims.unit_key(sc.group(1))]
        return str(int(v)) if v == v.to_integral_value() else format(v.normalize(), "f")
    return d


def _fig_text(text: str, m: re.Match) -> str:
    """A _NUM match with the scale word that follows it ("\u00a310" + "m"), so fact_tokens scales it as in the claim."""
    end = _unreadable_end(m, text)    # T-493: the unit words belong to the figure, so fact_tokens sees them too
    if end is not None:
        return text[m.start():end]
    sc = _scale_at(m, text)
    return text[m.start():sc.end()] if sc else m.group(0)


# T-294: a financial year ("2025/26", "2024-25", "2024/2025", "FY24/25") is ONE token: its digits never back a standalone figure
_FY_TOKEN = re.compile(r"(?i)(?<![\d.,£/])(fy\s?)?((?:19|20)?\d\d)\s*[/\-\u2013]\s*((?:19|20)?\d\d)(?![\d/]|\.\d|%)")


def _fy_ok(m: re.Match) -> bool:
    a, b = m.group(2), m.group(3)
    if not (m.group(1) or len(a) == 4):
        return False
    return (int(a[-2:]) + 1) % 100 == int(b[-2:])


def _fy_key(m: re.Match) -> str:
    a = m.group(2)
    return f"{a if len(a) == 4 else '20' + a}/{m.group(3)[-2:]}"


def _fy_spans(text: str) -> list[tuple[int, int]]:
    return [m.span() for m in _FY_TOKEN.finditer(text) if _fy_ok(m)]


def fact_tokens(s: str) -> tuple[set[tuple[str, str, str]], set[str]]:
    """(numbers as (pound, digits, percent), codes in lower case without spaces or hyphens) for text without markers."""
    s = _no_phrases(strip_marks(s))
    # T-294 R1 safe split: no FY canonical key here (main's exact spelling behaviour) until each count is checked against its own year
    nums = {(m.group(1) or "", _scaled(m, s), m.group(3) or "") for m in _NUM.finditer(s)}
    codes = {re.sub(r"[\s-]+", "", m.group(0)).lower() for m in _CODE.finditer(s)}
    return nums, codes


def figures_in(span: str, quote: str) -> bool:
    """Every figure and code of the span is in the quote (a bare number matches the same digits with or without a symbol)."""
    sn, sc = fact_tokens(span)
    qn, qc = fact_tokens(quote)
    for p, d, pc in sn:
        if not any(d == qd and (not p or p == qp) and (not pc or pc == qpc) for qp, qd, qpc in qn):
            return False
    return sc <= qc


_COMMON_FIRST = frozenset(
    "we our the a an in on at for with and this these those all each every they it its their as by from to of since over after "
    "during where when while through across also but however both any some many most several per under within between among "
    "once now then there here if so such".split())
_STOP = _COMMON_FIRST | frozenset("is are was were be been have has had will can do does did that which who not no or than into "
                                  "your you us them he she his her".split())


_UNIT_END = re.compile(r"(?:^|[.!?]|\n)[\s\"'(]*(?:[-*\u2022]\s+|\d+[.)]\s+)?$")
_UNIT_CH = re.compile(r"[\s\"'()\d.!?*\u2022-]")   # every character a _UNIT_END match can hold


def _starts_unit(before: str) -> bool:
    """The text before a word ends a sentence, or a line or a bullet: the word's capital is grammar, not a name (T-230)."""
    return bool(_UNIT_END.search(before))


def _starts_unit_at(s: str, pos: int) -> bool:
    """_starts_unit(s[:pos]) without copying or rescanning the prefix (T-290, review S28). A match only holds characters of
    _UNIT_CH, so it lies inside the run of them that ends at pos; searching from the run's start is exact (^ still matches
    only at the real start of s) and linear over a scan of every word, because the runs before different words do not
    overlap."""
    j = pos
    while j and _UNIT_CH.match(s, j - 1):
        j -= 1
    return bool(_UNIT_END.search(s, j, pos))


_MARKS = str.maketrans({"\u2122": " ", "\u2120": " ", "\u00ae": " "})   # T-462 (L7): (TM), (SM), (R) are marks, not letters (NFKC would turn them into TM / SM)


# T-462 (M5): invisible combining marks (CGJ, Mongolian/Khmer inherent vowels and selectors, variation selectors) are read as format characters
_INVIS_MN = frozenset([0x034F, 0x17B4, 0x17B5, 0x180B, 0x180C, 0x180D, 0x180F, *range(0xFE00, 0xFE10), *range(0xE0100, 0xE01F0)])


def _is_cf(c: str) -> bool:
    return unicodedata.category(c) == "Cf" or ord(c) in _INVIS_MN


def _fold_names(s: str) -> str:
    """T-395: NFKC, no format characters, and U+02BC as '  (U+2019 is kept, so names are reported as written; match_tokens folds it). Applied to both sides of the name test.
    T-462: the marks (TM), (SM), (R) are read as spaces first, so "Tesco(TM)" in the evidence is "Tesco"."""
    s = unicodedata.normalize("NFKC", s.translate(_MARKS))
    return "".join(c for c in s if not _is_cf(c)).replace("\u02bc", "'")


def _cf_to_space(s: str) -> str:
    return "".join(" " if _is_cf(c) else c for c in s)


_CF = "".join(re.escape(c) for c in map(chr, range(0x110000)) if _is_cf(c))
_MN = "".join(re.escape(c) for c in map(chr, range(0x110000)) if unicodedata.category(c) in ("Mn", "Me"))
_JUNK_START = f"{_CF}{_NO}\u2122\u2120\u00ae"
# T-462 (M4): a combining mark (Mn/Me: CGJ, variation selectors, accents) may continue a junk run but never starts one, so a decomposed
# "Jose\u0301" is untouched while "Tom\u00b2\u034Fkins" is one run
_JUNK = re.compile(f"[{_JUNK_START}][{_JUNK_START}{_MN}]*")
_JUNK_CH = re.compile(f"[{_JUNK_START}]")
_MN_CH = re.compile(f"[{_MN}]")


# T-475: speed guards. Every one only skips a regex substitution that provably cannot match, so the result is identical. _GUARDS exists so the
# equivalence test can run the unguarded path as the reference.
_GUARDS = True


def _no_junk(s: str) -> bool:
    """T-475: True when s holds no _JUNK_START character at all. Every character of _JUNK_START (Cf, _INVIS_MN, No, U+2122, U+2120, U+00AE) is
    non-ASCII (asserted below), so an ASCII string has none; otherwise one scan of the one-character class _JUNK_CH decides. _MN_BEFORE_JUNK,
    _JUNK, _FRAG_JOIN and _FRAG_JOIN_UC each need a _JUNK_START character to match, so none of them can match when this is True."""
    return _GUARDS and (s.isascii() or _JUNK_CH.search(s) is None)


assert not any(_JUNK_CH.match(chr(c)) for c in range(128)), "T-475: _no_junk relies on _JUNK_START being non-ASCII"


def _ends_in_junk(s: str, i: int) -> bool:
    """True when s[i-1] is junk, or a combining mark that follows a junk run (T-462 M4). The walk back covers only the marks directly before, so linear per token."""
    if i <= 0 or i > len(s):
        return False
    k = i - 1
    while k > 0 and _MN_CH.fullmatch(s[k]):
        k -= 1
    return bool(_JUNK_CH.fullmatch(s[k]))


_MN_BEFORE_JUNK = re.compile(f"(?<![{_MN}])[{_MN}]+(?=[{_JUNK_START}])")   # only the start of a run of marks may try, so linear


def _drop_marks_before_junk(s: str) -> str:
    """T-462 (M5): visible combining marks between a letter and a junk run that a lower-case letter follows ("Tom\u0336\u2122kins") are dropped, so
    the word reads whole. Marks anywhere else are untouched ("Zoe\u0308\u2122 " stays)."""
    if _no_junk(s):   # T-475: _MN_BEFORE_JUNK needs a junk character after the marks
        return s

    def f(m):
        i = m.start()
        if i and s[i - 1].isalpha():
            e = _JUNK.match(s, m.end()).end()
            if e < len(s) and s[e].islower():
                return ""
        return m.group(0)
    return _MN_BEFORE_JUNK.sub(f, s)


def _cf_context(s: str) -> str:
    """T-462 (L6, M1): a run of format characters (zero-width and the like), superscripts, fractions, circled digits or (TM)/(SM)/(R) inside a
    word ("As<SHY>da", "Tom<ZWSP>kins", "Tom\u00b2kins") is deleted when a letter comes before it and a lower-case letter after it (the word is one
    word); otherwise a format character is read as a space and the rest is left as written. One decision per run, so linear. An extra reading:
    it is unioned with the others, never replaces them."""
    s = _drop_marks_before_junk(s)
    if _no_junk(s):   # T-475: _JUNK starts with a junk character, so with none present it matches nothing and sub returns s
        return s

    def fix(m):
        i, j = m.start(), m.end()
        # T-463 (S10): no walk-back over combining marks here: the _drop_marks_before_junk pre-pass above already removed every mark that
        # sits between a letter and a junk run before a lower-case letter (same condition), so s[i-1] is the base letter itself
        b = i - 1
        if b >= 0 and s[b].isalpha() and j < len(s) and s[j].islower():
            return ""
        k = j
        while k < len(s) and s[k].isspace():
            k += 1
        if k < len(s) and s[k].isalpha():   # T-462 (M3): a letter follows (directly or after spaces): one space, so "Tom\u00b2Smith" reads "Tom Smith"
            return " "
        return "".join(" " if _is_cf(c) else c for c in m.group(0))
    return _JUNK.sub(fix, s)


_FRAG_JOIN = re.compile(rf"(?<![^\W\d_])([{_UC}][a-z]?[{_MN}]*)[{_JUNK_START}][{_JUNK_START}{_MN}\s]*(?=[a-z])")


# T-463: _FRAG_JOIN above had a nested quantifier ((junk, spaces)+ with junk inside) that was exponential on "To"+junk*N (22 junk: 3 s); now one flat class [junk, marks, spaces]*, a strict superset of the old language (a mark may follow a space, e.g. "S\u00b2 \u0301arah"); it only adds joins, so it is fail-closed.
# T-463 (L12): the same fragment followed by junk DIRECTLY (no space) and an upper-case letter ("S\u00b9As", "To\u2460O'nes") is one word too: its
# parts alone are a one-letter and a stop word, which are never checked. Another reading, unioned, so it only adds blocks. No space: "Mr\u2122 Smith" is untouched.
_FRAG_JOIN_UC = re.compile(rf"(?<![^\W\d_])([{_UC}][a-z]?[{_MN}]*)[{_JUNK_START}][{_JUNK_START}{_MN}]*(?=[{_UC}])")


def _frag_join(s: str) -> str:
    """T-462 (M3): a one- or two-letter capital fragment ("T", "To") followed by junk and then a lower-case letter ("T\u00b2 omkins") is read as one
    word ("Tomkins"). A longer word ("Trustpilot\u00b2 today") is not joined, so the honest footnote stays honest."""
    if _no_junk(s):   # T-475: both patterns need a junk character right after the fragment
        return s
    return _FRAG_JOIN_UC.sub(r"\1", _FRAG_JOIN.sub(r"\1", s))


def names_in(span: str) -> list[str]:
    """T-395 round 2: the names of two readings, unioned, so this never checks fewer names than the raw text gives: the raw text with each
    format character (zero-width and the like) read as a space, and the NFKC-folded text likewise (U+02BC as '). A name glued to a
    lowercase word or digit by a zero-width character ("the<ZWSP>Asda", "x(TM)Asda") is thus still read, and "Sarah<ZWSP>O'Brien" is two words."""
    ctx = _cf_context(span)
    joined = _frag_join(span).translate(_MARKS)   # before the marks are turned into spaces
    span = span.translate(_MARKS)
    raw = _cf_to_space(span).replace("\u02bc", "'")
    out = _names_in_one(raw)
    nfkc = unicodedata.normalize("NFKC", span)
    seen_texts = {raw}
    nctx = unicodedata.normalize("NFKC", ctx)   # T-462 (M5): the fixed text composed ("Tom\u0301kins" is one word "Toḿkins")
    for text in (_cf_to_space(nfkc), ctx, _cf_context(nfkc), joined, _frag_join(nfkc), nctx, unicodedata.normalize("NFKC", joined)):
        text = text.replace("\u02bc", "'")
        if text not in seen_texts:
            seen_texts.add(text)
            out += [n for n in _names_in_one(text) if n not in out]
    return out


def _names_in_one(span: str) -> list[str]:
    """Proper names in a span: each run of capitalised words, markers ignored. A sentence-initial common word ("We", "Our",
    "The") is not part of a name and is dropped from the front of a run that starts the span. Every other capitalised word
    that is not the first of a sentence and not a stop word is returned too, so a single-word name is checked."""
    s = re.sub(r"\bFY\s?(?=\d)", " ", strip_marks(span))   # T-293: "FY2025/26" names a financial year, not an organisation
    out, seen = [], set()                  # seen: every word of every name in out (T-290: no re-splitting per word)
    for m in _CAPS_RUN_NEW.finditer(s):
        words = m.group(0).split()
        if _starts_unit_at(s, m.start()):
            while words and words[0].casefold() in _COMMON_FIRST:
                words.pop(0)
        if words:
            out.append(" ".join(words))
            seen.update(words)
    # one-word names and names split by a lowercase word ("Tesco", "University of Bristol"): every other capitalised word
    # that does not start a sentence and is not a stop word is checked on its own
    for m in re.finditer(rf"\b{_NAME_W}", s):   # T-382: O'Brien / D'Arcy are one name (match_tokens keeps "o'brien")
        w = m.group(0)
        if w in seen or w.casefold() in _STOP or _starts_unit_at(s, m.start()):
            continue
        out.append(w)
        seen.add(w)
    return out


_ROW_SPLIT = re.compile(r"\|\s*\||\n+")
_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z\[#*\-])")


# T-293g: in a whitespace-collapsed passage the list item or heading after a table glues onto the last row as one more cell
# ("| 2026 | ... | 100 | - Accounts for all ..."), shifting every column by one. Decided at passage level (review C1): only the text after the
# LAST '|' of the passage can be such a block, it must start "- x", "* x", "+ x" or "## x", and the last row counted with it must have MORE
# cells than the header (a real last cell "- Closed in winter" of a full row, in any row, or of a final row with no closing pipe, stays intact).
_TRAIL_BLOCK = re.compile(r"\s+(?=(?:[-*+]|#{1,6})\s+[^\W\d_])")
_SEP_CELL = re.compile(r":?-+:?")   # any GFM separator cell, one dash is enough


def _cells(row: str) -> int:
    return len([c for c in row.split("|") if c.strip()])


def _is_sep(piece: str) -> bool:
    cells = [c.strip() for c in piece.split("|") if c.strip()]
    return len(cells) >= 2 and all(_SEP_CELL.fullmatch(c) for c in cells)


def _trim_trailing_block(passage: str) -> str:
    """Fail closed (re-check 3): trim only when the last row belongs to a well-formed table, found by walking back from the last row
    over a contiguous block to ITS OWN nearest separator: header width == separator width, every row in between exactly that wide, the
    last row without the tail exactly that wide and with the tail wider. Anything else (no separator, ragged, empty cells, prose in
    the header piece, a narrower or wider separator) leaves the passage alone."""
    last = passage.rfind("|")
    if last < 0:
        return passage
    tail = passage[last + 1:]
    if not _TRAIL_BLOCK.match(tail):
        return passage
    pieces = _ROW_SPLIT.split(passage[:last + 1])
    if len(pieces) < 3 or not pieces[-1].strip():
        return passage
    s = len(pieces) - 2
    while s >= 0 and not _is_sep(pieces[s]):
        if not pieces[s].strip():
            return passage
        s -= 1
    if s < 1:
        return passage
    width = _cells(pieces[s])
    hdr = _cells(pieces[s - 1])
    if hdr != width:
        # re-check 4: no wide-header exception. A prelude plus a 4-cell header over a 3-cell separator cannot be told from prose plus a
        # narrower header by counting cells, so fail closed (E-2 'average of 100 employees' stays an accepted over-block, T-307).
        return passage
    if any(_cells(pc) != width for pc in pieces[s + 1:-1]):
        return passage
    if _cells(pieces[-1]) != width or _cells(pieces[-1] + tail) <= width:
        return passage
    return passage[:last + 1] + "\n" + tail.lstrip()


def _units(passage: str) -> list[str]:
    """A passage cut into table rows (flattened tables split on '| |') and sentences: the scope a figure must sit in."""
    return [u for row in _ROW_SPLIT.split(_trim_trailing_block(passage)) for u in _SENT_SPLIT.split(row) if u.strip()]


def quote_scope(quote: str, passages: list[str]) -> str:
    """The text a figure of the claim may be matched against besides the quote: the table row or sentence that holds the quote
    (every fragment of an ellipsis-joined quote). A quote that no single unit holds (it crosses a row or sentence) falls back to
    the passage that holds it, whole."""
    out = []
    for p in passages:
        units = _units(p)
        for f in quote_fragments(quote):
            hit = [u for u in units if f in _text(match_tokens(u))]
            if hit:
                out += hit
            elif f in _text(match_tokens(p)):
                out.append(p)
    return " ".join(out)


_PAREN = re.compile(r"\(([^()]{1,200})\)")


def _parens_after(quote: str, passages: list[str]) -> list[str]:
    """T-246: the parentheses that follow the end of the quote directly, in the same table row or sentence ("... reduced missed
    collections (from 4.1% to 1.2%)", quote "reduced missed collections"). Such a parenthetical qualifies the quoted words, so its
    figures belong to the quote's sentence. Nothing may sit between the quote and the "(", not even a full stop, and only the
    sentence or row of the quote is read: a parenthesis in the next sentence, or after other words, is not returned."""
    frags = quote_fragments(quote)
    if not frags:
        return []
    out = []
    for p in passages:
        for u in _units(p):
            for pm in _PAREN.finditer(u):
                before = u[:pm.start()].rstrip()
                if before and before[-1] not in ".!?;:|" and _text(match_tokens(before[-(len(frags[-1]) + 60):])).endswith(frags[-1]):
                    out.append(pm.group(1))
    return out


def _word_before(text: str, m: re.Match) -> str | None:
    """The word right before the figure of `m` ("to" in "to 1.2%"), function words included."""
    w = re.search(r"([^\W\d_]+)[\s(]*[\u00a3]?$", text[max(0, m.start() - 40):m.start()])
    return w.group(1).casefold() if w else None


def _paren_backs(s: str, m: re.Match, quote: str, parens: list[str], span: str) -> bool:
    """T-246 C2: the figure of `m` (in the normalised claim `s`) is backed by a parenthesis that follows the quote directly. The
    quote supplies only the LEFT neighbour (the claim's words before the figure must share one with the quote's last words); the
    parenthesis keeps its own words. A figure that is the whole parenthesis ("(\u00a3412,000)") needs nothing else. Otherwise the
    word before the figure ("from", "to"), the words after it ("hours" against "days") and the direction (up or down, "increased"
    against "reduced") must agree, so a swapped "from 1.2% to 4.1%", "4 hours" against "(4 days)" and "12 vans" against
    "(12 depots)" are not backed."""
    cl, cr, _ = _near_words(s, m)
    tail = {_stem(w.casefold()) for w in re.findall(r"[^\W\d_]+", _norm_words(quote))[-2:]}
    claim_dir = {w for w in re.findall(r"[^\W\d_]+", s.casefold()) if w in ("up", "down")}
    for raw in parens:
        pn = _norm_words(_no_phrases(raw))
        for m2 in _NUM.finditer(pn):
            if not figures_in(_fig_text(s, m), _fig_text(pn, m2)):
                continue
            if re.fullmatch(r"[\s,;.]*" + re.escape(_fig_text(pn, m2)) + r"[\s,;.]*", pn):
                return True
            sl, sr, _ = _near_words(pn, m2)
            if sr and not (cr & sr):
                continue
            rp, rs = _no_phrases(raw), _no_phrases(strip_marks(span))
            fx = lambda t: next((x for x in _NUM.finditer(t) if figures_in(_fig_text(s, m), _fig_text(t, x))), None)  # noqa: E731
            xp, xs = fx(rp), fx(rs)
            prev = _word_before(rp, xp) if xp else None
            if prev and xs and prev != _word_before(rs, xs):
                continue
            if cl and not (cl & (tail | sl)):
                continue
            src_dir = {w for w in re.findall(r"[^\W\d_]+", (_norm_words(quote) + " " + pn).casefold()) if w in ("up", "down")}
            if claim_dir and src_dir and not (claim_dir & src_dir):
                continue
            return True
    return False


_QUOTE_ROW_CELL_CAP = 64   # T-334: a quote row with more cells than this is not a real table row; the per-cell scans are quadratic in it (2 x 7000 cells took 32-109 s)


def quote_row_too_wide(quote: str) -> bool:
    """T-334: True when any row of the quote has more than _QUOTE_ROW_CELL_CAP cells. Linear in the quote; apply_rules blocks the claim
    (fail closed) before any per-cell scan runs."""
    return any(_row_cell_count(row) > _QUOTE_ROW_CELL_CAP for row in _ROW_SPLIT.split(quote))


def _row_cell_count(row: str) -> int:
    """T-334: non-empty cells of a row, counted the way quote_cell_row reads them (outer pipes add no cell)."""
    return sum(1 for c in re.split(r"[|\t]", row) if c.strip())


def _quote_cell_rows(quote: str, passages: list[str]) -> tuple[list[str], bool]:
    """T-246/T-257: when the quote is one whole cell, or a run of adjacent whole cells ("Cyber Essentials Plus | Held"), of a table row that has a content word (the row's label, its first cell, or any cell
    of two or more words: "Cyber Essentials Plus"), that row; else None. The row is then the evidence for the length test (the
    figure lookup already reads the row of a quote). A one-word value cell ("Held") is no label.
    Returns (rows, capped): capped is True when a run reached _QUOTE_ROW_CELL_CAP cells while still matching the start of the
    quote, so the quote may span a row too wide to read (T-334 R1; apply_rules then fails closed)."""
    frags = quote_fragments(quote)
    if len(frags) != 1 or not any(len(w) > 2 and w not in _STOP for w in frags[0].split()):
        return [], False
    rows: list[str] = []
    capped = False
    for p in passages:
        for row in _ROW_SPLIT.split(p):
            cells = [c for c in re.split(r"[|\t]", row) if c.strip()]
            if len(cells) < 2:
                continue
            texts = [_text(match_tokens(c)) for c in cells]
            hit = False
            for i in range(len(cells)):   # one cell, or a run of adjacent cells (a row label and the next cell), T-257
                joined = ""
                for j in range(i, min(len(cells), i + _QUOTE_ROW_CELL_CAP)):   # T-334: a run spans at most the cap, so wide rows stay linear and are still read
                    joined = f"{joined} {texts[j]}".strip()
                    # the run must carry a label: it starts the row, or one of its cells is a content label of two or more
                    # words on its own (the one-word-value-cell rule, applied per cell: "Held | Yes" is no label, review C2)
                    if joined == frags[0] and (i == 0 or any(" " in t for t in texts[i:j + 1])):
                        hit = True
                    if len(joined) >= len(frags[0]):
                        break
                    if j - i == _QUOTE_ROW_CELL_CAP - 1 and frags[0].startswith(joined):
                        capped = True
            if hit and row not in rows:
                rows.append(row)
    return rows, capped


def quote_cell_row(quote: str, passages: list[str]) -> str | None:
    """T-246/T-257: the one table row whose whole cell, or run of adjacent whole cells, is the quote (see _quote_cell_rows); else None."""
    rows, _ = _quote_cell_rows(quote, passages)
    return rows[0] if len(rows) == 1 else None   # two rows match: ambiguous, no row is the evidence


def quote_run_capped(quote: str, passages: list[str]) -> bool:
    """T-334 R1: the quote matches a run of passage cells that reaches the cell cap, so its row cannot be read in full."""
    return _quote_cell_rows(quote, passages)[1]


def _signed_cells_only(span: str, source: str) -> bool:
    """T-302: an unsigned plain figure of the claim ("employs 30 staff") that the source holds only as signed whole table cells
    ("| -30 |", "| \u2013 30 |", "| +30 |", "| 30- |"). The figure tests read digits and ignore the sign, so a signed cell backed the
    unsigned claim; fail closed. A figure that also occurs unsigned anywhere in the source is left to the other tests.
    T-305: a figure the claim signs itself ("Week -6", "minus 30") is checked too: the source's cells for it must not ALL be signed
    cells of another class ("+30" against "| -30 |"); and a pound figure of the claim, or a source pound cell ("-\u00a330", "\u00a3-30",
    "(\u00a330)", "\u00b130"), counts as well. Only ever adds blocks to the T-302 test."""
    by_key: dict[tuple, list[re.Match]] | None = None   # T-321: the source's figures by (digits, percent), built once, not per claim figure
    verdict: dict[tuple, bool] = {}
    for m in _NUM.finditer(strip_marks(span)):
        ccls = _claim_sign_class(m)
        if by_key is None:
            by_key = {}
            for x in _NUM.finditer(source):
                by_key.setdefault((x.group(2), x.group(3)), []).append(x)
        key = (m.group(2), m.group(3), ccls, bool(m.group(1)))
        if key not in verdict:
            allx = by_key.get((m.group(2), m.group(3)), [])

            # S3: a source figure is "other" when it is a signed cell of a class other than the claim's
            is_other = {id(x): (c := _signed_cell_class(source, x)) is not None and c != ccls for x in allx}
            plain = [x for x in allx if not x.group(1)]
            # T-302: a plain claim figure, and every plain source figure of it is a signed cell of another class
            t302_block = not m.group(1) and bool(plain) and all(is_other[id(x)] for x in plain)
            # T-305: every source figure of it (pound ones too) is a signed cell of another class
            t305_block = bool(allx) and all(is_other[id(x)] for x in allx)
            verdict[key] = t302_block or t305_block
        if verdict[key]:
            return True
    return False


_NEG_WORD = r"(?P<neg>not|\w*n['\u2019]t|never|yet\s+to|failed\s+to|without)\b(?!\s+only\b)"
_DONE_VERB = r"(?:complet\w*|train\w*|attend\w*|pass\w*|certif\w*|finish\w*)\b"
_NEG_DONE = re.compile(
    r"(?i)(?<![\w.,/-])(\d+)(?![\w.,/%-])(?P<pre>[^.;|\n]{0,60}?)(?<![\w'\u2019-])" + _NEG_WORD
    + r"(?P<gap>(?:\s+\w+){0,2}?)\s+" + _DONE_VERB)
_NONE_DONE = re.compile(
    r"(?i)(?<![\w-])(?:none\s+of\s+(?:the\s+)?|no\s+)(\d+)(?![\w.,/%-])(?P<gap>(?:\s+\w+){0,4}?)\s+(?:have\s+|has\s+|had\s+|were\s+|are\s+)?"
    + _DONE_VERB)
_DONE_WORD = re.compile(r"(?i)\b(?:complet\w*|train\w*|attend\w*|pass\w*|certif\w*|finish\w*)\b")
# T-320 review: words that turn the negation positive ("never failed to pass", "cannot work without training") and an earlier negation
_FLIP_GAP = re.compile(r"(?i)\b(?:fail\w*|need\w*|miss\w*|without)\b")
_EARLIER_NEG = re.compile(r"(?i)(?<![\w'\u2019-])(?:not|\w*n['\u2019]t|never|none|no|cannot|without)\b")
_NM_CELL = re.compile(r"(?<![\w.,/-])(\d+)\s*(?:/|of|out\s+of)\s*(\d+)(?![\w.,/-])")


def _negated_completion_vs_full(span: str, source: str) -> bool:
    """T-320: a claim that N staff did NOT complete something (not, n't, never, no / none of, yet to, failed to, without), whose
    figure N is backed in the cited text only by n/n cells (everyone completed), contradicts the evidence. BLOCK direction only:
    it can never export a claim. A figure that also sits in a partial n/m cell (4/8, 13/16) is left to the other tests.
    Not read as negated: "not only", a gap holding fail/need/miss/without (double negative), an earlier negation in the clause."""
    text = strip_marks(span)
    figs: set[str] = set()
    for sent in re.split(r"(?<=[.!?;])\s+", text):
        for m in _NEG_DONE.finditer(sent):
            if _DONE_WORD.search(m.group("pre")):   # "16 completed it without attending" is no negated completion
                continue
            if _EARLIER_NEG.search(sent[:m.start("neg")]) or _FLIP_GAP.search(m.group("gap")):
                continue
            figs.add(m.group(1))
        for m in _NONE_DONE.finditer(sent):
            if not _FLIP_GAP.search(m.group("gap")):
                figs.add(m.group(1))
    if not figs:
        return False
    nm = _NM_CELL.findall(source)   # collected once (security L1)
    for n in figs:
        cells = [(a, b) for a, b in nm if n in (a, b)]
        if cells and all(a == b for a, b in cells):
            return True
    return False


def _kept_of(kept: dict[int, str] | None, passages: dict[int, str], n: int) -> str:
    """T-351: the line-keeping text of passage n, only when it is the passage itself with line breaks (else the flat passage)."""
    k = kept.get(n) if kept else None
    return k if k is not None and flat_passage(k) == passages[n] else passages[n]


def _pmark_quote(quote: str, flat: list[str], marked: list[str]) -> str:
    """The model's quote with the marks of the passage text it sits in. Located by position in the flat passage (an exact match; a marked occurrence
    wins over an unmarked one). A quote with line breaks is marked directly. A quote that is not an exact piece of a passage (the model changed case,
    spacing or the end punctuation) fails closed: every "£ <cell>" shape in it is unbound."""
    if _ANY_BREAK.search(quote):
        return _pmark(quote)
    hits: list[str] = []
    for f, m in zip(flat, marked):
        i = f.find(quote) if quote else -1
        while i >= 0:
            hits.append(m[i:i + len(quote)])
            i = f.find(quote, i + 1)
    if not hits:
        return _pmark_flat(quote)
    return next((h for h in hits if _PMARK in h), hits[0])


def _pmarked(quote: str, passages: list[str], kept: list[str]) -> tuple[str, str, list[str], list[str]]:
    """T-498: (quote, evidence, passages, kept) as `figures_supported` takes them, with the line-ending pound signs of `_pmark` unbound.
    Unchanged when no passage holds such a sign."""
    mk = [_pmark(k) for k in kept]
    if mk == kept:
        return quote, " ".join(passages), passages, kept
    mp = [m if p == k else _ANY_BREAK.sub(" ", m) for p, k, m in zip(passages, kept, mk)]
    q = _pmark_quote(quote, [_ANY_BREAK.sub(" ", p) for p in passages], [_ANY_BREAK.sub(" ", m) for m in mk])
    return q, " ".join(mp), mp, mk


def figures_supported(span: str, quote: str, evidence: str, passages: list[str] | None = None, kept: list[str] | None = None) -> bool:
    """`_figures_supported` plus the T-257 direction test: a figure the claim says rose where the source says it fell.
    The direction test only ever ADDS flags (it runs after `_figures_supported` passes and can only return False): it can never
    remove a flag the figure test raised, so it cannot make a claim pass (review S21)."""
    if not _figures_supported(span, quote, evidence, passages, kept):
        return False
    if _signed_cells_only(span, " | ".join([quote, evidence, *(passages or [])])):
        return False   # T-302
    if _negated_completion_vs_full(span, " | ".join([quote, *(passages if passages is not None else [evidence])])):
        return False   # T-320
    pool = passages if passages is not None else [evidence]
    if (_COVER_RX.search(span) or _COVER_KW.search(span)) and _cover_conflict(span, quote, quote_scope(quote, pool) or evidence):
        return False
    if not _DIR_WORD.search(span):
        return True
    return not _direction_conflict(span, quote, quote_scope(quote, pool) or evidence)


# T-294: a pound figure of an insurance claim is bound to a cover type. "limit of indemnity" is filler, never a cover type.
_COVER_TYPES = (
    ("employers", r"employer'?s?'?\s+liability|\bEL\b"),
    ("public", r"public\s+(?:and|&|/)\s+products?\s+liability|public\s+liability|\bPL\b"),
    ("product", r"public\s+(?:and|&|/)\s+products?\s+liability|products?\s+liability"),
    ("professional", r"professional\s+(?:indemnity|liability)|\bPI\b"),
    ("cyber", r"cyber(?:\s+(?:liability|insurance|cover|risks?))?"),
    ("motor", r"motor|fleet|vehicle"),
    ("works", r"contract(?:or)?s?\s+(?:all\s+risks|works)|\bCAR\b"),
    ("property", r"property|buildings?|contents|stock|business\s+interruption|loss\s+of\s+(?:income|profits?)"),
    ("crime", r"crime|fidelity|theft"),
    ("do", r"directors?\s+(?:and|&)\s+officers?|\bD\s?&\s?O\b"),
    ("environmental", r"environmental|pollution"),
    ("abuse", r"abuse|molestation"),
    ("legal", r"legal\s+expenses?"),
    ("terrorism", r"terrorism"),
    ("travel", r"travel"),
)
_COVER_RX = re.compile("|".join(f"(?P<{n}>{rx})" for n, rx in _COVER_TYPES), re.I)
# T-294 R7: the full stop of an approximation abbreviation ("approx. £5m", "(c. £5m)") does not end the sentence
_COVER_CUT = re.compile(r"[;|\n]|(?<!\bapprox)(?<!\bapx)(?<!\bca)(?<!\bc)(?<!\best)[.!?](?=\s|$)")


_COVER_KW = re.compile(r"(?i)\b(?:insurance|cover(?:age)?|liability|indemnity)\b")
_COVER_WORD_TOK = re.compile(r"[^\W\d_]+(?:['\u2019][^\W\d_]+)?")
# T-321: the cover figure tests re-read the clause before each pound figure (`_bound_cover`), so a clause holding thousands of pound
# figures is quadratic. A span with more pound figures than this cannot be verified: `_cover_conflict` blocks it and `_cover_bound`
# keeps the claim's filler words (both fail closed). Real claims hold a handful.
_COVER_FIG_CAP = 20   # T-321 security B1: 199 figures with an app-sized passage took 9 s; 25 took 0.9 s
_COVER_NOT_NAME = frozenset(_STOP | set(
    "hold holds held carry carries carried maintain maintains maintained have provide provides purchase purchased own owns include "
    "includes offer offers arrange arranged also limit limits limited per full adequate appropriate required relevant current "
    "valid separate additional overall aggregate single total each any one".split()))


_COVER_TOK = re.compile(r"[^\W\d_]+(?:['\u2019][^\W\d_]+)?|\d+|\S")   # word (with one apostrophe part), digits, or one other character


@functools.lru_cache(maxsize=4)
def _all_tokens(text: str) -> tuple[list[re.Match], list[int]]:
    toks = list(_COVER_TOK.finditer(text))
    return toks, [t.end() for t in toks]


def _tokens_to(text: str, end: int) -> list[re.Match]:
    """T-321 round 2: `list(_COVER_TOK.finditer(text, 0, end))` from one tokenisation of the whole text per call chain (cached), so
    many figures behind a long unspaced run do not each re-tokenise it. Tokens ending by `end` are the same; the one token that
    `end` may cut is re-matched with `endpos`, which is what the original did."""
    toks, ends = _all_tokens(text)
    k = bisect.bisect_right(ends, end)
    head = toks[:k]
    last = head[-1].end() if head else 0
    if last < end:
        head.extend(_COVER_TOK.finditer(text, last, end))
    return head


def _last_tokens(text: str, end: int, need: int = 5) -> list[re.Match]:
    """T-321: the tokens of `text[:end]` under `_COVER_TOK`, but only enough of the tail to hold `need` of them (all of them when the
    prefix is shorter). Tokenising from a position that follows whitespace or a standalone punctuation character gives the same
    tokens as tokenising from 0: no token holds whitespace, and a character that is not a letter, digit or apostrophe is always a token
    by itself. An apostrophe may sit inside a word, so it never counts as such a position; if none is found near, tokenise from 0."""
    if len(text) > 4096:
        return _tokens_to(text, end)   # a long text: one cached tokenisation, then a bisect per call
    width = 64
    while True:
        lo = max(0, end - width)
        while lo > 0 and lo > end - 16 * width:
            c = text[lo - 1]
            if c.isspace() or not (c.isalnum() or c in "'\u2019"):
                break
            lo -= 1
        else:
            if lo > 0:
                return _tokens_to(text, end)   # no sync point near: tokenise the text once and reuse it (an unspaced chain)
        toks = list(_COVER_TOK.finditer(text, lo, end))
        if lo == 0 or len(toks) >= need:
            return toks
        width *= 4


def _covers(text: str) -> list[tuple[int, int, frozenset[str]]]:
    """Cover-type terms of `text` with their span; a compound ("public and products liability") is one term holding both types.
    T-294 C1: a cover type outside the list ("goods in transit insurance", "hirer's liability cover", "third party liability") is
    a generic term named by the 1-3 words before the insurance/cover/liability/indemnity word, so it binds a figure and conflicts
    with another type like a listed one; "insurance of" or "limit of indemnity" alone names nothing."""
    out = []
    for m in re.finditer(_COVER_RX, text):
        a, b = m.span()
        names = {n for n, rx in _COVER_TYPES if re.fullmatch(rx, m.group(0), re.I)} or {m.lastgroup}
        out.append((a, b, frozenset(names)))
    taken = bytearray(len(text) + 1)   # T-321: 1 at every position inside a term found so far (was `any(a <= x < b ...)` over `out`)
    for a, b, _n in out:
        taken[a:b] = b"\x01" * (b - a)
    for m in _COVER_KW.finditer(text):
        if taken[m.start()]:
            continue
        words = []
        pos = m.start()
        for w in reversed(_last_tokens(text, m.start())):   # T-321: at most 4 tokens are read, so only the tail is tokenised
            t = w.group(0)
            if len(words) >= 3 or not _COVER_WORD_TOK.fullmatch(t) or _COVER_KW.fullmatch(t) or taken[w.start()]:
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
            taken[pos:m.end()] = b"\x01" * (m.end() - pos)
    return sorted(out)


def _forward_tail(text: str, end: int, guard: bool = True) -> tuple[int, int, frozenset[str]] | None:
    """Span of the cover term a pound figure ending at `end` claims for itself on its right: "\u00a310m of public liability" or
    "\u00a310m, public liability" (a comma straight after the figure counts), with no later comma/"and"/"or"/"plus"/"&" and at
    most two words before it; the scan stops at a clause cut or the next figure. Shared by `_attached_forward` and
    `_bound_cover` (T-294 R3 S2)."""
    nxt = _COVER_CUT.search(text, end)
    tail = text[end:nxt.start() if nxt else len(text)]
    n2 = _NUM.search(tail)
    tail = tail[:n2.start()] if n2 else tail
    for a, b, names in _covers(tail):
        head = tail[:a].lstrip(" ,")
        if len(re.findall(r"[^\W\d_]+", head)) <= 2 and not re.search(r"(?i),|\b(?:and|or|plus)\b|&", head):
            # T-294 R4 F2 / R5 G1: a cover that runs straight into the next figure of ANY kind ("\u00a310m, A insurance of
            # \u00a35m", "... of \u20ac5m", "... of 5m", "... of 50%") is that figure's own cover-first label, not this
            # figure's: ambiguous, so none (fail closed; "\u00a310m, A insurance for 12 vans" blocks too)
            if guard and n2 is not None and not re.search(r"(?i),|;|\b(?:and|or|plus)\b|&", tail[b:]):
                return None
            return end + a, end + b, names
        break
    return None


def _attached_forward(text: str, pm: re.Match, guard: bool = True) -> tuple[int, int, frozenset[str]] | None:
    """The cover term that the pound figure `pm` claims for itself on its right (see `_forward_tail`). T-294 R2: such a cover
    belongs to this figure, not to the next one."""
    return _forward_tail(text, pm.start() + len(_fig_text(text, pm)), guard)   # the scale word ("million") belongs to the figure


_BACK_GAP_W = frozenset("of at is was are were for to up least with a an the limit limits limited indemnity insurance cover coverage "
                        "policy worth totalling totaling valued set amounting amount sum value has have had carries carry provides provide "
                        "its our their this in excess minimum maximum aggregate overall total single".split())
_BACK_GAP = re.compile(r"(?i)[\s:(\-\u2013\u2014]*(?:(?:" + "|".join(sorted(_BACK_GAP_W, key=len, reverse=True))
                       + r")\b[\s:(\-\u2013\u2014]*)*")


# T-294 R7 H1: a real clause separator in the gap lets a backward cover fall through to the forward one ("A insurance but
# £5m of B insurance"); any other non-limit word without one ("currently", "approximately", "(about") is ambiguous: None
_GAP_SEP = re.compile(r"(?i),|;|&|\b(?:and|or|plus|but|while|whereas|besides|also|then|yet|although|though)\b")
# T-294 R7 H3: the stricter licence for dropping the claim's filler words: a phrase grammar for the gap, not a word bag, and the
# figure must end its clause (or run on into a limit qualifier)
_LIM_NP = (r"(?:(?:with|has|have|carries|carry|provides|provide|at|is|was|are)\s+)?(?:(?:an?|the|our|its|their)\s+)?"
           r"(?:(?:single|overall|aggregate|total|maximum|minimum|policy)\s+)*(?:limits?|cover(?:age)?)"
           r"(?:\s+of)?(?:\s+(?:indemnity|liability))?(?:\s+of)?(?:\s+up\s+to)?")
_CONN = (r"(?:(?:is|was|are)\s+)?(?:of\s+up\s+to|up\s+to|of|at|limited\s+to|worth|valued\s+at|totall?ing|set\s+at|amounting\s+to"
         r"|(?:to\s+)?the\s+value\s+of|in\s+the\s+(?:sum|amount)\s+of)?")
# the cover span ends before the product word, so the gap may start with "insurance" / "cover" / "policy" ("insurance cover of up to")
_STRICT_GAP = re.compile(r"(?i)(?:(?:insurance|policy|cover(?:age)?)(?:\s+(?:insurance|policy|cover(?:age)?))*\s*)?"
                         r"(?:|" + _CONN + "|" + _LIM_NP + ")")
# T-297 F2 / T-298: the words right after the figure. A limit qualifier may follow directly; an opening bracket or dash licenses only a
# qualifier, a closing bracket or a further figure ("(any one claim)", "(excess £250)", "(2024)" are honest; "(excess)", "- in reserve",
# "[deductible]" are not). "," stays as before (borderline).
# One-word-before-figure rule (T-298 F2b): after an opener at most ONE word may come before the figure, and then the figure must carry
# a currency sign or a unit (m / k / bn / million): "(excess £250)", "(excess 250k)" are honest; "(expired 2023)", "(sought 2025)" and
# "(from 2027)" are not. A bare figure with no word before it ("(2024)", "(2024/25)", "(1 policy)", "(£250 excess)") stays honest.
# A bracketed qualifier must close the bracket and not open another ("(per claim; excess)", "(per claim) (excess)" and "(aggregate
# excess)" block); a dash qualifier is unchanged. The value check (a figure after a word that equals the cited figure) is in `_bound_cover`.
_QUAL = (r"per\s+(?:claim|occurrence|event)\b|(?:for\s+)?(?:each|every|any\s+one)\s+(?:and\s+every\s+)?(?:claim|occurrence|event)\b|"
         r"in\s+(?:the\s+)?aggregate\b|aggregate\b|limit\b|of\s+indemnity\b|cover\b|coverage\b")
_FIG_UNIT = r"\d[\d,]*(?:\.\d+)?\s*(?:m|k|bn|million)\b"
_OPEN_FIG = (r"(?:\w+\s+(?:[\u00a3$\u20ac]\d|" + _FIG_UNIT + r")|[\u00a3$\u20ac]?\d)")
_STRICT_AFTER = re.compile(r"(?i)\s*(?:$|[,.;:)\]]|\band\b|\bor\b|\bplus\b|&|" + _QUAL +
                           r"|\(\s*(?:\)|" + _OPEN_FIG + r"|(?:" + _QUAL + r")\s*\)(?!\s*[(\[]))"   # T-480 S4: "(" closes only with ")", "[" only with "]"
                           r"|\[\s*(?:\]|" + _OPEN_FIG + r"|(?:" + _QUAL + r")\s*\](?!\s*[(\[]))"
                           r"|[\-\u2013\u2014]\s*(?:" + _OPEN_FIG + r"|" + _QUAL + r"))")
# T-298 F2b value check: "(excess £5m)" after a claim figure of £5m is the same figure in another role
# T-477 S1b: only a word from the restatement allow-list ("(aggregate \u00a35m)", "(cover \u00a35m)", "(PL \u00a35m)", "(total \u00a35m)") lets the
# cited figure be repeated; any other word ("excess", "deductible", "reserve", "uninsured", an unknown word) keeps blocking. An allow-list,
# not a block-list of role words, so a new role word fails closed.
_RESTATE_W = frozenset("aggregate overall total limit limits cover coverage indemnity insured policy pl el pli eli".split())
# T-477 S2: the bracketed figure may carry no currency sign ("(excess 5m)"): it is compared by value, and a sign-less figure counts as the
# claim's currency. A different sign ("$5m", "\u20ac5m") never reaches here (the pattern takes \u00a3 only): documented borderline.
# T-483: a digit-group separator between 3-digit groups may be a space, NBSP, thin space, narrow NBSP, apostrophe or right single quote
# ("5 000 000", "5'000'000"); the figure may also mix dots and commas ("5.000,000"), judged in `_same_fig_other_role`.
# T-490c (B-488-4): middle dot, underscore and the Arabic thousands separator U+066C are digit-group separators too.
_GROUP_SEP = "[ \u00a0\u2009\u202f'\u2019\u00b7_\u066c]"
# T-490c (B-488-4): finance unit abbreviations after a figure, longest first, word-bounded by the callers: mn, mln, Mio, MM, millions
# (= million), thousand (= x1,000). "mnemonic", "MMR", "thousandth" fail the \b and are not read as a unit.
# T-493 (B-492-2): also mil, mill, mils, mills, mns, mlns, mios, mill\u00f3n, millones, mms (Mil., MMs ...); `\b` after a non-ASCII letter is fine in str patterns.
_UNIT_ALT = r"blns?|bns|bil|bills?|grands?|thou|mrds?|tns?|lakhs?|crores?|mill[o\u00f3]nes|mill[o\u00f3]n|millions?|thousand|mlns?|mios?|mns?|mill?s?|mms?|bn|m|k"
# T-490c: a space before a 3-digit comma group ("5 ,000,000", "5,000 ,000") is read as the same figure; an exponent ("5e6") likewise (group 5).
_AFTER_WORD_FIG = re.compile(r"(?i)\s*[(\[\-\u2013\u2014]\s*([^\W\d_]+)\s+(\u00a3?)(\d+(?:[.,]\d+|[ \u00a0],\d{3}(?!\d))*(?:" + _GROUP_SEP + r"\d{3}(?:[.,]\d+)*)*)(?:e(\d{1,2}))?\s*(" + _UNIT_ALT + r")?\b")
_UK_FIG = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
# T-483 re-check 1 C2: whitespace may sit between the stray separator and the unit ("5, m", NBSP, tab); the digit branch stays tight.
# T-483 re-check 2 C3: only the digit branch fails closed; a unit after the stray separator is read as the figure's unit and the value
# is checked, so honest "(staff 12, M&E works)" exports as on main while "£5, m" (claim £5m) blocks.
_STRAY_SEP_AFTER = re.compile(r"(?i)[,.]+(?:(?P<d>\d)|\s*(?P<u>" + _UNIT_ALT + r")\b)")
_GROUP_SEP_BETWEEN = re.compile(r"(?<=\d)" + _GROUP_SEP + r"(?=\d{3}(?!\d))")
_AMBIG_DOT3 = re.compile(r"\d{1,3}\.\d{3}")          # "5.000": UK 5.000 or continental 5,000 (ambiguous on purpose)
_AMBIG_COMMA3 = re.compile(r"\d{1,3},\d{3}")          # "0,005" with a unit: UK 5 thousand-units or continental 0.005 units
# a well-formed continental figure; a 3-digit decimal after dot groups ("5.000,000") is a mixed grouping, not accepted
_CONT_FIG = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,(?!\d{3}(?!\d))\d+)?|\d+,\d+")
_UNIT_MULT = {"": 1, "k": 10**3, "thousand": 10**3, "m": 10**6, "million": 10**6, "millions": 10**6, "mn": 10**6, "mln": 10**6,
              "mio": 10**6, "mm": 10**6, "bn": 10**9,
              "mil": 10**6, "mill": 10**6, "mils": 10**6, "mills": 10**6, "mns": 10**6, "mlns": 10**6, "mios": 10**6, "mms": 10**6,
              "mill\u00f3n": 10**6, "millon": 10**6, "millones": 10**6}


# T-477: a restatement is clean only when the bracket closes right after the figure and the clause then ends ("(aggregate \u00a35m)." but
# not "(aggregate \u00a35m) (excess)." or "(aggregate \u00a35m; excess)"): the value check alone used to block those rows by side effect
# C1 fix: an opened bracket must close before any end marker (no "." / "|" / line end inside it), and a "." may not sit right before a close bracket.
# `$` has no re.M: the passage is split into lines upstream.
# T-480 S4: the closer must pair with the opener ("(" -> ")", "[" -> "]"); a mixed pair ("(cover \u00a35m]. excess).") fails closed.
_RESTATE_END_BRACKET = {"(": re.compile(r"\s*\)\s*(?:$|\.(?!\w)|\|)"), "[": re.compile(r"\s*\]\s*(?:$|\.(?!\w)|\|)")}
_RESTATE_END_DASH = re.compile(r"\s*(?:$|\.(?![\w)\]])|\|)")


def _same_fig_other_role(w: re.Match, claim_key: tuple[str, str, str], text: str) -> bool:
    """T-477: True when the `_AFTER_WORD_FIG` match `w` repeats the cited figure (same value, same or no currency sign) after a word
    that is not a restatement word, or after a restatement word with anything but a clean clause end behind it."""
    opener = w.group(0).lstrip()[0]
    end_re = _RESTATE_END_BRACKET[opener] if opener in "([" else _RESTATE_END_DASH
    if w.group(1).lower() in _RESTATE_W and end_re.match(text, w.end()):
        return False
    if w.group(2) and w.group(2) != claim_key[0]:
        return False
    unit_word = w.group(5)
    stray = _STRAY_SEP_AFTER.match(text, w.end())
    if stray and stray.group("d"):     # T-483 review C1: "5,,000", "5,000,,000": a stray comma or dot cut the figure short
        return True
    if stray and not unit_word:     # T-483 C1/C2/C3: "5,m", "5, m", "5,000, k": the unit after the stray separator is the figure's unit
        unit_word = stray.group("u")
    # T-486 (T-485 L1): Turkish i forms map back via unit_key; any other unknown case form blocks this figure instead of raising.
    mult = _UNIT_MULT.get(trendclaims.unit_key(unit_word) if unit_word else "")
    if mult is None:
        return True
    grp3 = re.sub(r"[ \u00a0](?=,)", "", w.group(3))    # T-490c: "5 ,000" -> "5,000"
    raw = _GROUP_SEP_BETWEEN.sub(",", grp3)     # T-483: "5 000 000" / "5'000'000" -> the UK "5,000,000"
    readings = [raw.replace(",", "")]
    unit = bool(unit_word)
    # T-480 S1: a figure that is not well formed in UK style ("5.000.000", "5,0m", "5.000") may be written in continental style
    # (dot = thousands, comma = decimal): the figure is the cited one when EITHER reading equals it. `d{1,3}.ddd` UK figures such as
    # "1.250" (as in "\u00a31.250m") also take the continental reading on purpose: "\u00a35.000" is ambiguous. T-483: "0,005bn" (comma
    # group plus a unit) takes it too.
    if not _UK_FIG.fullmatch(raw) or _AMBIG_DOT3.fullmatch(raw) or (unit and _AMBIG_COMMA3.fullmatch(raw)):
        if not _UK_FIG.fullmatch(raw) and not _CONT_FIG.fullmatch(raw):
            return True      # T-483: a digit-group separator neither style accepts ("5.000,000"): fail closed
        readings.append(raw.replace(".", "").replace(",", "."))
    if w.group(4):     # T-490c: "5e6" = 5 x 10^6 (fail closed on a unit as well: value read = digits x 10^exp x unit)
        mult *= 10 ** int(w.group(4))
    if raw != grp3:     # separators were joined: also test the first group alone, so two separate numbers never slip through
        readings.append(re.match(r"\d+(?:[.,]\d+)*", grp3).group(0).replace(",", ""))
    for r in readings:
        try:
            if Decimal(r) * mult == Decimal(claim_key[1]):
                return True
        except (InvalidOperation, ValueError):
            pass
    return False


def _bound_cover(text: str, m: re.Match, strict: bool = False) -> frozenset[str] | None:
    """The cover type(s) bound to the pound figure of `m`: the nearest cover term before it in its own clause (not crossing a
    sentence end, a cell, or another figure), else one right after it (a comma straight after the figure counts). None when it has none.
    T-294 R2/R3: when the previous figure claims a cover on its right, everything between that figure and this one belongs to
    the previous figure ("\u00a310m of A and B insurance, and \u00a35m of C"): nothing binds backwards, and the figure keeps only
    its own forward cover. When the figure has its own forward cover and a different backward one exists, it is ambiguous: None.
    `strict` (T-294 R7 H3, the source side of the filler licence): a backward bind needs a phrase-grammar gap and a clause end
    after the figure, else None."""
    cut = 0
    for c in _COVER_CUT.finditer(text, 0, m.start()):
        cut = c.end()
    prev = None   # T-294 R4 F1: the last POUND figure in the clause; a count or year between the figures does not hide it
    for n in _NUM.finditer(text, cut, m.start()):
        cut = max(cut, n.start() + len(_fig_text(text, n)))
        if n.group(1):
            prev = n
    fend = m.start() + len(_fig_text(text, m))
    fwd = _forward_tail(text, fend)
    fwd_any = _forward_tail(text, fend, guard=False)   # T-294 R7 H2: ambiguous (guarded off) is not the same as absent
    back = None
    cs = _covers(text[cut:m.start()])
    # T-294 R6: the previous figure owns the words after it even when its own label is ambiguous (guard off): "\u00a310m of A
    # insurance (12 vans) and B insurance with \u00a35m" must not hand B to \u00a35m backwards
    if cs and (prev is None or _attached_forward(text, prev, guard=False) is None):
        back = cs[-1][2]
        # T-294 R4 S1 / R5 G2: a backward cover binds only when the gap to the figure is made of limit wording ("of", "at",
        # "with a limit of indemnity of", "cover of up to", ":"); any other word or a comma ("but", "while", "whereas",
        # "A insurance, plus \u00a35m") cuts the bind. An allowlist, so new joiners fail closed
        gap = text[cut + cs[-1][1]:m.start()]
        if not _BACK_GAP.fullmatch(gap):
            if not _GAP_SEP.search(gap):
                return None   # T-294 R7 H1: "currently", "approximately", "(about": neither bound nor cut, so ambiguous
            back = None
        elif strict:
            if len(cs) > 1 and re.fullmatch(r"(?i)\s*(?:insurance|policy|cover(?:age)?)?\s*[:\-\u2013\u2014,(]*\s*",
                                            text[cut + cs[-2][1]:cut + cs[-1][0]]):
                return None   # T-294 R7: "A insurance - B insurance - \u00a35m": a bare cover list, so the figure's owner is unclear
            g = re.sub(r"\s+", " ", gap.strip(" \t:(-\u2013\u2014"))
            if not _STRICT_GAP.fullmatch(g) or not _STRICT_AFTER.match(text, fend):
                return None
            w = _AFTER_WORD_FIG.match(text, fend)
            if w and _same_fig_other_role(w, _fig_key(text, m), text):
                return None   # T-298 F2b / T-477: "(excess £5m)", "(excess 5m)": the cited figure again, in a non-limit role
    if back is not None:
        o = fwd_any if strict else fwd   # T-297 F1: the unguarded forward cover only licenses on the strict side
        return back if o is None or o[2] == back else None
    return fwd[2] if fwd else None


def _cover_conflict(span: str, quote: str, scope: str) -> bool:
    """T-294: a pound figure of the claim, bound to a cover type (employers, public, professional ...), is blocked when the figure
    sits in the quote or its row/sentence only against other cover types ("public liability insurance of 10m" against "employers
    liability ... 10m and public liability ... 5m"). A figure with no determinate cover on the source side is left to the other rules."""
    cs = _no_phrases(strip_marks(span))
    src = _no_phrases(strip_marks(quote)) + " \n " + _no_phrases(strip_marks(scope))
    if sum(1 for m in _NUM.finditer(cs) if m.group(1)) > _COVER_FIG_CAP:
        return True   # T-321: too many pound figures to verify one by one: fail closed
    for m in _NUM.finditer(cs):
        if not m.group(1):
            continue
        want = _bound_cover(cs, m) or (_attached_forward(cs, m) or (0, 0, None))[2]
        key = _fig_key(cs, m)
        bound = [_bound_cover(src, m2) for m2 in _NUM.finditer(src) if m2.group(1) and _fig_key(src, m2) == key]
        if not want:
            # T-294 R2: "insurance of £5m, goods in transit": a label after the figure names a cover even without an insurance
            # word; it conflicts when the source binds the figure only to covers none of whose words the label shares
            tail = re.match(r"\s*,\s*((?:[^\W\d_]+['\u2019]?[^\W\d_]*\s*){1,4})(?=$|[,;.]|\bwith\b|\band\b)", cs[m.start() + len(_fig_text(cs, m)):])
            lw = {_stem(w) for w in re.findall(r"[^\W\d_]+", tail.group(1).casefold()) if w not in _STOP} if tail else set()
            if lw and bound and all(b and not any(_stem(w) in lw for n in b for w in re.findall(r"[^\W\d_]+", n.casefold()))
                                    and not any(n in b for _a, _b, nn in _covers(tail.group(1)) for n in nn) for b in bound):
                return True
            continue
        if bound and all(b and not (b & want) for b in bound):
            return True
    return False


_UP_W = frozenset("rose risen rise rises rising up increase increased increases increasing grew grown grow grows climbed climbing "
                  "higher raised".split())
_DOWN_W = frozenset("fell fallen fall falls falling down decrease decreased decreases decreasing dropped drop drops dropping "
                    "declined decline declines declining reduced reduce reduces reducing cut lower lowered".split())
_DIR_WORD = re.compile(r"(?i)\b(?:" + "|".join(sorted(_UP_W | _DOWN_W)) + r")\b")
_DIR_TOK = re.compile(r"[^\W\d_]+|\d[\d,.]*\d|\d")


def _directions(text: str, m: re.Match) -> set[str]:
    """Direction words in the five words before the figure of `m`, inside its own clause ("rose to 1.2%", "down from 4.1% to 1.2%")."""
    clause = re.split(r"[;|\n]|[.!?](?=\s|$)", text[max(0, m.start() - 60):m.start()])[-1]
    out = set()
    for w in _DIR_TOK.findall(clause)[-5:]:
        w = w.casefold()
        out.add("up" if w in _UP_W else "down" if w in _DOWN_W else "")
    out.discard("")
    return out


def _direction_conflict(span: str, quote: str, scope: str) -> bool:
    """T-257 (review S20): the claim gives a direction (rose, up to, increased) right before a figure, the source gives one
    (fell, down to, decreased) right before the same figure in the quote or its row/sentence, and the two disagree on every
    occurrence of that figure in the source. When only one side has a direction word, nothing is flagged (as before). A year is
    not a figure here."""
    cs = _no_phrases(strip_marks(span))
    src = _no_phrases(strip_marks(quote)) + " . " + _no_phrases(strip_marks(scope))
    for m in _NUM.finditer(cs):
        if _YEAR.fullmatch(m.group(0)):
            continue
        want = _directions(cs, m)
        if not want:
            continue
        seen = []
        for m2 in _NUM.finditer(src):
            if figures_in(_fig_text(cs, m), _fig_text(src, m2)):
                seen.append(_directions(src, m2))
        if seen and all(d and not (d & want) for d in seen):
            return True
    return False


# T-301b: two block-only tests for a claim span that carries its own financial year or date.
_DATE_CUE_WORDS = frozenset("valid validity expire expires expired expiry expiring until till to on by due renewal renew renews renewed current "
                            "currently runs run running ends end ending held holds hold date dated remain remains remained remaining stay stays "
                            "still force place".split())


_FY_HEADING_WORDS = frozenset("reporting financial fiscal year period fy to ended ending the for accounts figures data all march".split())


def _fy_heading_only(key: str, pool: list[str]) -> bool:
    """A passage sentence that is only a year label ("Reporting year 2025/26", "Financial year 2025/26. Year to 31 March 2026") dates the whole passage."""
    for p in pool:
        for seg in re.split(r"[.;\n]|\|\s*\|", _fy_end_canon(p)):
            if key in _fys(seg) and not {w for w in re.findall(r"[^\W\d_]+", _blank_fy(seg).casefold()) if w not in _FY_HEADING_WORDS}:
                return True
    return False


def _fy_unscoped(span: str, quote: str, scope, pool: list[str]) -> bool:
    """T-301b (slice 2 a, b): a financial year the claim span names must be stated in the quote or in the table row / sentence of the quote, never
    only in another sentence of the same cited passage (a plan's "2025/26" lent to a figure of "last year"). A passage sentence that is only a
    year label ("Reporting year 2025/26.") dates the passage and still counts. `scope` is a function, called only when the span holds an FY. Block-only."""
    mine = _fys(strip_marks(span))
    if not mine:
        return False
    have = _fys(quote) | _fys(scope())
    return any(k not in have and not _fy_heading_only(k, pool) for k in mine)


_T301B_GROUPS = {"@cert": "certificate certificates certification accreditation accreditations registration membership accredited certified "
                          "registered".split(),
                 "@ins": "insurance insurances cover covered policy policies indemnity insured".split()}
_T301B_GENERIC = {w: g for g, ws in _T301B_GROUPS.items() for w in ws}
_T301B_SPECIFIC = frozenset("chas iso cyber essentials safecontractor constructionline ukas liability public employer employers professional "
                            "product dbs mot citb gdpr fors rospa sssts achilles exor smas".split())


_T301B_LIAB_WORDS = "public employer employers professional product".split()
# T-376: insurance types, used as types only when the claim names an insurance (@ins); fleet and vehicle read as motor
_T301B_INS_TYPES = "motor fleet vehicle cyber".split()
_T301B_MOTOR_SYN = ("fleet", "vehicle")
# T-376 F2: a clause is "about insurance" when it holds an insurance-group word or a liability/indemnity word
_T301B_INS_CLAUSE = frozenset(w for w in _T301B_GROUPS["@ins"]) | {"liability", "indemnity"} | frozenset(
    "insurer insurers underwriter underwriters underwritten premium broker".split())
# T-376 F2: the claim words that switch the F2 test on
_T301B_INS_CLAIM = frozenset("insurance insurances insured indemnity".split())
# T-376 F5: motor trade / road risks is a different policy from motor vehicle (fleet) insurance; a phrase on the raw text, never a bare "trade"
_T301B_TRADE = re.compile(
    r"(?i)\bmotor[\s-]+trade(?:rs?)?\b(?!\s+(?:specialists?|brokers?|insurers?|associations?|bod(?:y|ies)|federations?|garages?|customers?|market|experts?))"
    r"|\btraders?'?\s+(?:combined|road\s+risks?)\b|\broad[\s-]+risks?\b(?!\s+(?:management|assessments?|training|reviews?|audits?|consult\w*|support|services?))")

_T301B_FLEETWORD = re.compile(r"(?i)\b(?:fleets?|vehicles?|vans?)\b")


def _t301b_ins_clause(text: str) -> bool:
    return any(w in _T301B_INS_CLAUSE for w in re.findall(r"[^\W\d_]{3,}", text.casefold()))


def _t301b_trade(text: str) -> bool:
    return bool(_T301B_TRADE.search(text))


def _t301b_hdr_ins(quote: str, pool: list[str]) -> bool:
    """T-376 C3: the quote sits in a row of a `|` table (a block of consecutive `|` lines) whose header row (first line of the block) holds an
    insurance-clause word ("Policy | Insurer | Renewal"). The row scope alone loses that header. Newline-separated tables only."""
    frags = [f for f in quote_fragments(quote) if f]
    for p in pool:
        block: list[str] = []
        for line in p.split("\n") + [""]:
            if line.lstrip().startswith("|"):
                block.append(line)
                continue
            if len(block) > 1 and _t301b_ins_clause(block[0]) and any(f in _text(match_tokens(r)) for r in block[1:] for f in frags):
                return True
            block = []
    return False


def _t301b_type_clash(want: set[str], seg: set[str], liab_words: set[str], want_trade: bool = False, seg_info: list | None = None) -> bool:
    """T-376 F4/F5: liability types and insurance types are compared as separate sets. `want` and `seg` are the claim's and the date
    sentences' words. A liability type of the claim must be among the sentences' liability types (fleet or motor cannot stand in for it);
    a claim with no liability type needs one of its insurance types among the sentences' types; motor trade differs from motor vehicle."""
    ins_types = {_stem(w) for w in _T301B_INS_TYPES}
    liab_set = {_stem(w) for w in liab_words}
    w_l, w_t = want & liab_set, _t301b_type_canon(want & ins_types)
    s_l, s_t = seg & liab_set, _t301b_type_canon(seg & ins_types)
    if w_l and (s_l or s_t) and not w_l & s_l:
        return True
    if not w_l and w_t and (s_l or s_t) and not w_t & s_t:
        return True
    # F5 per segment (round 2 C2): `seg_info` is one (words, is_motor_trade) per same-date sentence. A segment carries a motor type when its
    # canonical types hold motor; a motor trade claim is blocked only when none of those is motor trade, a vehicle claim only when some
    # segment is motor trade and every motor-typed one is.
    mot = _stem("motor")
    vehish = {_stem(w) for w in _T301B_MOTOR_SYN}
    typed = [tr for ws, tr in (seg_info or []) if mot in _t301b_type_canon(ws & ins_types)]
    if want_trade and typed and not any(typed):
        return True
    return bool(not want_trade and want & vehish and any(tr for _, tr in (seg_info or [])) and all(typed))


def _t301b_type_canon(words: set[str]) -> set[str]:
    syn = {_stem(w) for w in _T301B_MOTOR_SYN}
    return {_stem("motor") if w in syn else w for w in words}


def _t301b_words(text: str) -> set[str]:
    return {_stem(w) for w in re.findall(r"[^\W\d_]{3,}", text.casefold()) if w not in _DATE_CUE_WORDS and w not in _STOP and _stem(w) not in _STOP_STEMS}


def _t301b_named(text: str) -> bool:
    """The text names a specific item (CHAS, ISO, Cyber Essentials, public liability ...) or carries a code (9001)."""
    return bool(re.search(r"\d{3,}", text)) or any(w in _T301B_SPECIFIC for w in re.findall(r"[^\W\d_]{3,}", text.casefold()))


def _t301b_groups(text: str) -> set[str]:
    return {_T301B_GENERIC[w] for w in re.findall(r"[^\W\d_]{3,}", text.casefold()) if w in _T301B_GENERIC}


def _date_subject_unbacked(subject: str, date_text: str, hay: str, hdr_ins: bool = False) -> bool:
    """T-301b (slice 2 e): the date sits in the quote or its scope, but in the clause of ANOTHER item ("Our insurance is valid to 3 September
    2027" against "ISO 9001 certificate valid to 3 September 2027"). The clause holding that date (stepping back over clauses that hold only
    validity words, or, across a comma, only a generic item noun) must share a content word with the claim's own text `subject`. Round 2: a
    generic item noun (certificate, certification, accreditation, registration, membership; insurance, cover, policy, indemnity) matches its
    group, but only when the claim names no specific item (CHAS, ISO and a code, Cyber Essentials, public or employers' liability ...).
    A subject with no content word asserts no item: not blocked. Block-only."""
    sub = _DATE.sub(" ", subject)
    want = _t301b_words(sub)
    if not want:
        return False
    want_groups = set() if _t301b_named(sub) else _t301b_groups(sub)
    claim_ins = "@ins" in _t301b_groups(sub)
    sw = set(re.findall(r"[^\W\d_]{3,}", sub.casefold()))
    # F2 trigger: "policy" or "cover" alone is not insurance; "cover" counts next to an insurance type ("cyber cover")
    ins_claim = bool(_T301B_INS_CLAIM & sw) or bool({"cover", "covered", "policy", "policies"} & sw and (set(_T301B_INS_TYPES) | set(_T301B_LIAB_WORDS)) & sw)
    liab = {_stem(w) for w in _T301B_LIAB_WORDS + (_T301B_INS_TYPES if claim_ins else [])}
    nums_w = set(re.findall(r"\d{3,}", sub))   # (hoisted out of the loop, T-301b S2)
    key = lambda m: (m.group(1).lstrip("0"), m.group(2)[:3].casefold())  # noqa: E731
    dm = _DATE.search(_numeric_dates(_fy_end_canon(strip_marks(date_text))))
    if not dm:
        return False
    k = key(dm)
    hay = _numeric_dates(_fy_end_canon(strip_marks(hay)))
    found = False
    segs, seg_hdr = [], []   # seg_hdr: the table row's header row (nearest `|` row above it in its block) holds an insurance word (T-376 C3)
    hdr, prev_pipe = False, False
    for line in hay.split("\n"):
        is_pipe = line.lstrip().startswith("|")
        if is_pipe and not prev_pipe:
            hdr, row_hdr = _t301b_ins_clause(line), False   # the header row itself: its own words count as the clause's
        else:
            row_hdr = hdr if is_pipe else False
        prev_pipe = is_pipe
        for sg in re.split(r"[.;]|\|\s*\|", line):
            if any(key(m) == k for m in _DATE.finditer(sg)):
                segs.append(sg)
                seg_hdr.append(row_hdr)
    seg_words = _t301b_words(" ".join(segs))
    want_trade_c = _t301b_trade(sub)
    seg_info = [(_t301b_words(sg), _t301b_trade(sg) and (want_trade_c or not _T301B_FLEETWORD.search(sg))) for sg in segs]   # T-376 C5: a segment that names the claim's own fleet/vehicle is not read as motor trade; C6: unless the claim itself is motor trade (trade policies name vans/vehicles)
    liab_clash = claim_ins and _t301b_type_clash(want, seg_words, set(_T301B_LIAB_WORDS), _t301b_trade(sub), seg_info) if segs else False   # T-376 F4/F5 (once, S2)
    seg_liab = _t301b_type_canon(seg_words & liab)   # a liability type of those sentences that the claim's own type is not among
    for seg, row_hdr in zip(segs, seg_hdr):
        found = True
        parts = re.split(r"(?i)(,|\b(?:and|but|while|whereas|which)\b)", seg)
        clauses, delims = parts[0::2], parts[1::2]
        for i, cl in enumerate(clauses):
            if not any(key(m) == k for m in _DATE.finditer(cl)):
                continue
            own_txt = _DATE.sub(" ", cl)
            own = _t301b_words(own_txt)
            j, txt = i, own_txt
            while True:   # a clause of validity words only ("valid to 3 September 2027") takes the clauses before it, up to the previous date
                have, nums_h = _t301b_words(txt), set(re.findall(r"\d{3,}", txt))
                ins_off = ins_claim and not (hdr_ins or row_hdr or _t301b_ins_clause(txt))   # T-376 F2: an insurance claim is backed only by a clause about insurance
                if not (nums_w and nums_h and not nums_w & nums_h) and not liab_clash and not ins_off and (have & want or want_groups & _t301b_groups(txt)):   # "ISO 9001" is not "ISO 14001"
                    return False
                if j == 0 or _DATE.search(clauses[j - 1]) or (own and (_t301b_named(own_txt) or delims[j - 1] != ",")):
                    break
                j -= 1
                txt = clauses[j] + " " + txt
    return found


def _figures_supported(span: str, quote: str, evidence: str, passages: list[str] | None = None, kept: list[str] | None = None) -> bool:
    """Every figure and code of the span is in the quote; or, when the quote holds no figure the span lacks (nothing in the quote
    conflicts: 94.6 against a claimed 93.1), in the same table row or sentence as the quote (T-235; before: anywhere in the cited
    passages, so 100% on one table row vouched for 100% on another). A drift to another figure of the passage is blocked. Without
    `passages` the scope is `evidence` as one text."""
    pool = passages if passages is not None else [evidence]
    if _fy_row_conflict(span, quote):
        return False   # T-299 M1: a figure of another FY row, claimed for this FY
    if _year_cell_conflict(span, quote):
        return False   # T-304 B: the figure sits only in rows whose year cell is not exactly the claim's year
    if _year_row_conflict(span, quote):
        return False   # T-317c: the same for bare years ("2025" row vs "2026" row) and "2024 to 2025"
    if _prior_cmp_conflict(span, quote):
        return False   # T-333: a year-on-year comparison ("up from X the year before") that the quote's rows do not back
    if _ONE_TO_ONE.search(span) and any(not _ONE_TO_ONE.fullmatch(r) for r in _ratios(" ".join(pool) + " " + evidence)):
        return False   # "1:1 supervision" against "1:4 ratio": the phrase must not hide an altered ratio
    cache: list[str] = []

    def scope_of() -> str:   # computed once, and only when a date or the fallback needs it (T-246 S14)
        if not cache:
            cache.append(quote_scope(quote, pool) or evidence)
        return cache[0]
    if not _dates_ok(span, quote, scope_of, pool, evidence):
        return False
    if _fy_unscoped(span, quote, scope_of, pool):
        return False   # T-301b a, b
    if any(_date_subject_unbacked(span, m.group(0), quote + " \n " + scope_of(), _t301b_hdr_ins(quote, pool)) for m in _DATE.finditer(_numeric_dates(_fy_end_canon(strip_marks(span))))):
        return False   # T-301b e
    if _trend_unbacked(span, quote, scope_of, pool, kept if kept is not None and len(kept) == len(pool) else None):
        return False   # T-304: a trend word on a figure needs two figures of two periods (or the quote's own wording)
    _tpool = kept if kept is not None and len(kept) == len(pool) else pool
    # T-350: multiplier words, "every year" / "both sites", and a swapped from-to direction must be shown by the passage. Block-only (never exports);
    # read once as written and once folded (NFKC, no format characters, look-alike letters as Latin), so a zero-width or look-alike letter cannot hide a word.
    if trendclaims.unbacked(span, quote, _tpool) or trendclaims.unbacked(_fold_text(span), quote, _tpool):
        return False
    # T-350b: a plan stated as delivered, a figure of another FY column, a restated-away figure, a '000 figure without its unit. Block-only.
    if planclaims.unbacked(span, quote, _tpool) or planclaims.unbacked(_fold_text(span), quote, _tpool):
        return False
    # T-352: ratio / forecast / spelled-figure / second-metric tail after a trend clause that the quote does not use. Block-only.
    if tailclaims.unbacked(span, quote, _tpool) or tailclaims.unbacked(_fold_text(span), quote, _tpool):
        return False
    # T-365: a figure that a `Label: value` run of the evidence binds to another label (a year label, a cover, a site) than the one the claim names.
    # Block-only; reads the flat quote, the flat passages and the line-keeping passages, as written and with the claim folded.
    _lp_pool = list(pool) + [t for t in _tpool if t not in pool]
    if labelpairs.unbacked(span, quote, _lp_pool, _stem, _STOP_STEMS) or labelpairs.unbacked(_fold_text(span), quote, _lp_pool, _stem, _STOP_STEMS):
        return False
    if figures_in(span, quote):
        return _counts_ok(span, quote, " | ".join(pool), "\n".join(pool))
    if _conflicts(span, quote):
        return False
    scope = scope_of()
    free = _parens_after(quote, pool)
    if figures_in(span, scope) and _missing_in_context(span, quote, scope, free, "\n".join(pool)):
        return True
    # a year the row or sentence lacks is looked up in the cited passages only when they hold exactly one distinct year (a single
    # "Year to 31 March 2026" header): with two years, a value of one year's row could be claimed for the other
    return _single_year(span, pool, evidence) and figures_in(_strip_years(strip_marks(span)), scope) \
        and _missing_in_context(span, quote, scope, free, "\n".join(pool))


# T-245 S10: real month names and short forms only, so "4 junior staff" or "12 market towns" is not read as a date
_MONTH_WORD = (r"(?:january|february|march|april|may|june|july|august|september|october|november|december"
               r"|jan|feb|mar|apr|jun|jul|aug|sept|sep|oct|nov|dec)")
_DATE = re.compile(r"(?i)(?<![\d.,£/])(\d{1,2})(?:st|nd|rd|th)?\s+(" + _MONTH_WORD
                   + r")\b\.?(?:,?\s+((?:19|20)\d\d)(?![\d/]|\.\d|%))?")


def _dates_ok(span: str, quote: str, scope, pool: list[str], evidence: str) -> bool:
    """T-245 R2: a date of the span ("12 March 2026", "12 March") needs the same day and month in the quote or the row/sentence
    scope, next to the same year; a scope date with no year counts only when the cited passages hold exactly that one year.
    T-246 S11: numeric dates are read UK day first ("12/03/2026", "2026-03-12" are 12 March 2026) on both sides. `scope` is a
    function: it is only called (T-246 S14) when the span holds a date."""
    mine = [(m.group(1).lstrip("0"), m.group(2)[:3].casefold(), m.group(3)) for m in _DATE.finditer(_numeric_dates(_fy_end_canon(strip_marks(span))))]
    if not mine:
        return True
    hay = _numeric_dates(_fy_end_canon(strip_marks(quote + " \n " + scope())))
    found = [(m.group(1).lstrip("0"), m.group(2)[:3].casefold(), m.group(3)) for m in _DATE.finditer(hay)]
    text = _numeric_dates(" ".join(pool) + " " + evidence)
    years = {m.group(1) for m in _years(text, loose=True)}
    for d, mo, y in mine:
        if not any(fd == d and fm == mo and (not y or fy == y or (not fy and years == {y})) for fd, fm, fy in found):
            return False
    return True


def _single_year(span: str, passages: list[str], evidence: str) -> bool:
    """T-245: the span has a year and every year of the span is the one distinct year ("2026", "2025/26") of the cited passages."""
    text = _numeric_dates(" ".join(passages) + " " + evidence)
    found = {(m.group(1), (m.group(2) or "")[-2:]) for m in _years(text, loose=True)}
    mine = {(m.group(1), (m.group(2) or "")[-2:]) for m in _years(strip_marks(span))}
    return bool(mine) and len(found) == 1 and mine <= found


def _missing_in_context(span: str, quote: str, scope: str, free: list[str] | None = None, tables: str = "") -> bool:
    """T-244: each span figure that the quote lacks must keep a neighbouring word in the row or sentence: "12 vans" is backed by
    "12 vans" (or "12 electric vans": up to two words after, or before, the figure count, stopping at the next figure or cell), not
    by an unrelated 12 or 92% in the same row; "closed 40 cases" is not backed by "40 opened, 38 closed". A word on the other side
    of the figure also counts ("94% resolved" for "resolved 94%") unless that word sits next to another figure ("12 vans and 13
    depots" does not back "13 vans"). Units are normalised (pa, per annum, a year, annually; fell, down, decreased, reduced) and
    words are stemmed. A scope figure after a "label:" has that label as its left word, so "vans: 12" backs "12 vans" and "depots: 3" does not back
    "3 vans" (T-245; before: a value after a colon had no word and backed any figure of its value). A scope figure with no word
    beside it at all (an isolated cell or count) backs any claim figure of its value. A year in year context (in/for/since/FY/a month/a cell start, not "2025 training hours"; a year the row lacks is looked up in the passages only when they hold one distinct year, `_single_year`), a whole
    table cell, part of an n / m count cell, or the phrase "1-to-1" needs no neighbour. Known limit: "We run 12 depots" against
    "We run 12 vans" (the shared verb is a neighbour), reviews/T-244-replay.md. The same shared-noun limit holds for the label
    form (T-246 S13): "We closed 40 complaints" is backed by "Complaints: 40 received, 38 closed", because the label word matches the
    claim's noun and the verb is not compared (pinned by a strict xfail in tests/test_tender_claimcheck_t246.py). T-246: a figure
    inside a parenthesis that follows the quote directly (`free`, see `_parens_after`) needs no neighbour word; the scale word of
    "\u00a33.82m" is part of the figure, not a neighbour."""
    # T-294 C1: cover filler ("with a limit of indemnity of", "per claim") is dropped only when every pound figure of the claim
    # is bound to a cover type that the source binds the same figure to; otherwise its words stay, as before T-294 (fail closed)
    filler = _cover_bound(span, quote, scope)
    s = _norm_words(_no_phrases(strip_marks(span)), filler)
    sc = _norm_words(_no_phrases(scope), filler)
    scope_figs = [(m2, _fig_key(sc, m2), _near_words(sc, m2, label=True)) for m2 in _NUM.finditer(sc)]   # T-294 R1 safe split: as main
    for m in _NUM.finditer(s):
        if not m.group(1) and _wrong_column(m, tables or scope, quote):
            return False   # T-293d C1: a table figure of another column than the one the claim names
        if figures_in(_fig_text(s, m), quote) or _bare_cell(m, scope) or _is_year(s, m) \
                or (free and _paren_backs(s, m, quote, free, span)):
            continue
        cl, cr, clc = _near_words(s, m)
        if not (cl or cr):
            continue
        key = _fig_key(s, m)
        mcls = _claim_sign_class(m)   # S1: once per claim figure, not once per scope figure
        if not any(k == key and (not (sl or sr) or (cr & sr) or (cl & sl) or (cr & sl if not slc else False) or (cl & sr if not clc else False))
                   for m2, k, (sl, sr, slc) in scope_figs
                   if _cell_backs(sc, m2, mcls)):   # T-302/T-305: a signed cell backs only a figure signed in the same class
            return False
    return True


_COUNT_FIG_CAP = 400   # T-321: figures per claim span that the count test (and its column test) will read; more -> not backed


def _counts_ok(span: str, quote: str, passages: str, tables: str = "") -> bool:
    """The count test of `_counts_ok_in` against the quote first, then against the cited passages (a figure and its noun in
    another sentence of the passages backs the claim, as the name and figure rules of T-230 allow)."""
    return _counts_ok_in(span, quote, tables, quote) or _counts_ok_in(span, quote + " | " + passages, tables, quote)


def _counts_ok_in(span: str, source: str, tables: str = "", quote: str = "") -> bool:
    """T-294 C2: a claimed count with a noun after it ("3 staff", "14 contracts") needs, in the quote or its row/sentence, the same
    figure with that noun beside it (after it, or as its "noun: 14" label), or with no word beside it at all. A count whose noun
    sits next to another figure there ("14 staff in 2025/2026 across 3 depots" for "3 staff") is not backed by the figure's digits
    alone. When the claim also names a financial year and the source sentence of that figure names others, the year must be one of
    them ("FY24/25: 12 staff. FY25/26: 14 staff." does not back "14 staff in 2024-25"). Pound figures, percentages, years,
    financial years, whole table cells and claim figures with no noun are left alone."""
    s = _norm_words(_no_phrases(strip_marks(span)))
    claim_nums = list(_NUM.finditer(s))
    if len(claim_nums) > _COUNT_FIG_CAP:
        return False   # T-321: fail closed; a span with this many figures cannot be checked figure by figure in bounded time
    src = _norm_words(_no_phrases(strip_marks(source)))
    codes = [m.span() for m in _CODE.finditer(s)]
    refs = [m.span() for m in _REF_CODE.finditer(s)]   # T-293d: digits of an identifier ("CERT-DEMO-0002") are not a count
    cfy = {_fy_key(m) for m in _FY_TOKEN.finditer(s) if _fy_ok(m)}
    fy = _fy_spans(src)
    cuts = [0] + [m.end() for m in re.finditer(r"[;|\n]|[.!?](?=\s|$)", src)] + [len(src)]

    def seg_fys(pos: int) -> set[str]:
        j = bisect.bisect_right(cuts, pos)   # T-321: `cuts` is sorted; was a scan of every cut per figure
        a = cuts[j - 1]
        b = cuts[j] if j < len(cuts) else len(src)
        return {_fy_key(m) for m in _FY_TOKEN.finditer(src, a, b) if _fy_ok(m)}
    cand = [(_fig_key(src, m2), _near_words(src, m2, label=True), m2.start(), _signed_cell_class(src, m2)) for m2 in _NUM.finditer(src)
            if not any(a <= m2.start() < b for a, b in fy)]
    drop = lambda ws: {w for w in ws if w not in _STOP_STEMS}  # noqa: E731
    skipped_ref = weak = False
    ref_texts = [s[a:b] for a, b in refs]
    src_count_nouns = {w for m2 in _NUM.finditer(src) for w in _first_stem(src, m2.end()) if w not in _STOP_STEMS}
    cand_by_key: dict = {}
    verdicts: dict = {}
    for k, (nl, nr, nc), pos0, sgn in cand:
        cand_by_key.setdefault(k, []).append(((drop(nl), drop(nr), nc), pos0, sgn))   # T-321: stop words dropped once per source figure
    for m in claim_nums:
        if not m.group(1) and _wrong_column(m, tables or src, quote):
            return False   # T-293d C1: a table figure of another column than the one the claim names
        if m.group(1) and _wrong_column(m, tables or src, quote, True):
            return False   # T-303: the same for a pound figure ("Profit was \u00a32.97m" against the Turnover column)
        if m.group(1) or m.group(3) or _is_year(s, m) or any(a <= m.start() < b for a, b in codes):
            continue
        if _bare_cell(m, src):
            # re-check 1: with a reference code in the claim, a bare cell is weak unless its code's row and its own noun pin the column
            weak = weak or not _ref_row_fit(m, tables or src, ref_texts, strip_marks(span))
            continue
        ref = next(((a, b) for a, b in refs if a <= m.start() < b), None)
        if len(re.sub(r"\D", "", m.group(0))) >= 3 and ref and not (_first_stem(s, ref[1]) & src_count_nouns):
            skipped_ref = True
            continue   # S1: "REF-0042 vehicles" reads as a count when the source counts vehicles, so it is checked as one   # the identifier itself is still matched against the quote by figures_in
        _, cr, _c = _near_words(s, m)
        cr = drop(cr)
        if not cr:
            continue
        key = _fig_key(s, m)
        csg = _claim_sign_class(m)
        memo_key = (key, frozenset(cr), csg)   # T-321: the verdict for a figure depends on these only, so a repeated figure is judged once
        if memo_key not in verdicts:
            same = [(sl, sr, slc, pos) for (sl, sr, slc), pos, sgn in cand_by_key.get(key, ()) if sgn is None or sgn == csg]   # T-305: a signed cell backs only the same sign class
            if not same:
                verdicts[memo_key] = (False, False) if cand_by_key.get(key) else None   # T-305 C1: candidates all dropped by sign class: fail closed
            else:
                ok = [(cr & sr) or (not slc and cr & sl) for sl, sr, slc, pos in same
                      if (not (sl or sr) or (cr & sr) or (not slc and cr & sl))
                      and (not cfy or not seg_fys(pos) or cfy <= seg_fys(pos))]
                verdicts[memo_key] = (bool(ok), any(ok))
        v = verdicts[memo_key]
        if v is None:
            continue   # the figure is not in the source as a count (handled elsewhere)
        if not v[0]:
            return False
        weak = weak or not v[1]   # backed only by the figure with no word beside it
    # T-293d C1: the digits of a reference code are skipped only when every counted figure is backed by its own noun; with a figure
    # backed only as a bare cell or a wordless number ("Eastvale REF-0042 12 30" for "REF-0042 runs 30 vehicles"), fail closed
    return not (skipped_ref and weak)


_STEM_AHEAD = re.compile(r"\s+([^\W\d_]+)")


def _first_stem(text: str, pos: int = 0) -> set[str]:
    """The stem of the first word of `text[pos:]` when it starts with spaces then a word ("  vehicles and" -> {"vehicl"}), else empty."""
    w = _STEM_AHEAD.match(text, pos)
    return {_stem(w.group(1).casefold())} if w else set()


class _StopStems:
    """Stems of the stop words, built on first use (`_stem` is defined further down the module)."""
    _v: frozenset[str] | None = None

    def __contains__(self, w: str) -> bool:
        if self._v is None:
            self._v = frozenset(_stem(x) for x in _STOP) | frozenset(_STOP)
        return w in self._v


_STOP_STEMS = _StopStems()


_FY_HEAD = re.compile(r"(?:19|20)\d\d\s*/\s*$")
_FY_YY_TAIL = re.compile(r"\s*/\s*\d\d(?!\d)")  # not _FY_TAIL: that name is taken further down (T-311)


def _fy_head_before(text: str, start: int) -> bool:
    """T-311: same as `_FY_HEAD.search(text[:start])` ("2025/" before "26") without scanning the whole prefix."""
    i = _skip_back(text, start, _WS_CH)
    if i > 0 and text[i - 1] == "/":
        i = _skip_back(text, i - 1, _WS_CH)
    return bool(_FY_HEAD.search(text[max(0, i - 4):start]))


def _is_year(text: str, m: re.Match) -> bool:
    """A year in year context (see `_year_ctx`), or the 26 of 2025/26: distinctive enough that a neighbour word adds nothing."""
    if m.group(1) or m.group(3):
        return False
    d = m.group(2).rstrip(",")
    if _fy_head_before(text, m.start()) and re.fullmatch(r"\d\d", d):
        return True
    if not re.fullmatch(r"(?:19|20)\d\d", d):
        return False
    return _year_ctx(text, m.start(2), m.start(2) + len(d), bool(_FY_YY_TAIL.match(text, m.start(2) + len(d))))


_FUNC = re.compile(r"(?i)\b(?:of|are|is|was|were|am|be|been|and|the|a|an|our|we|with|in|on|at|to|for|by|have|has|had|their|its|that|this|which|who)\b")
_COVER_FILLER = re.compile(r"(?i)\b(?:(?:with|has|have|at)\s+)?(?:an?\s+|the\s+)?(?:single\s+|overall\s+|aggregate\s+)?limits?\s+of\s+(?:indemnity|liability|cover)(?:\s+of)?"
                           r"|\b(?:with|has|have)\s+(?:an?\s+)?limits?\s+of\b|\bper\s+(?:claim|occurrence|event)\b"
                           r"|\bfor\s+any\s+one\s+(?:occurrence|claim|event)\b|\bany\s+one\s+(?:occurrence|claim|event)\b")
_COVER_WORD = re.compile(r"(?i)\b(liability|indemnity|cyber|motor|fleet)\s+(?:cover|coverage)\b")
_UNIT_NORM = ((_COVER_FILLER, " "),
              (_COVER_WORD, r"\1 insurance"),
              (re.compile(r"(?i)(?<=\d)\s*(?:per\s?cent|percent)\b"), "%"),   # T-246: "71 per cent" and "71%" are one figure here
              (re.compile(r"(?i)\b(?:per\s+annum|p\.?a\.?|annually|a\s+year|each\s+year|yearly)(?!\w)"), " year "),
              (re.compile(r"(?i)\b(?:fell|falls?|down|decreased?|reduced?|dropped|lower(?:ed)?|cut)\b"), " down "),
              (re.compile(r"(?i)\b(?:rose|up|increased?|grew|higher)\b"), " up "))


def _cover_bound(span: str, quote: str, scope: str) -> bool:
    """True when the claim holds a pound figure and each one is bound to a determinate cover type that also binds the same
    figure somewhere in the quote or its scope."""
    cs = _no_phrases(strip_marks(span))
    src = _no_phrases(strip_marks(quote)) + " \n " + _no_phrases(strip_marks(scope))
    figs = [m for m in _NUM.finditer(cs) if m.group(1)]
    if not figs or len(figs) > _COVER_FIG_CAP:   # T-321: over the cap the filler words stay (fail closed)
        return False
    for m in figs:
        want = _bound_cover(cs, m)
        key = _fig_key(cs, m)
        if not want or not any((b := _bound_cover(src, m2, strict=True)) and (b & want)
                               for m2 in _NUM.finditer(src) if m2.group(1) and _fig_key(src, m2) == key):
            return False
    return True


_YEAR_AHEAD = re.compile(r"\s*(?:19|20)\d\d")


def _norm_words(text: str, filler: bool = True) -> str:
    for rx, rep in _UNIT_NORM:
        if rx in (_COVER_FILLER, _COVER_WORD) and not filler:   # T-294 R2: "cover" = "insurance" only when the cover binding is verified
            continue
        text = rx.sub(rep, text)
    # a cue word right before a year ("in 2026") stays, so `_is_year` still sees it; so does a function word right after one
    # ("In 2026 we ran 12 vans": "we" is a stop word that shows 2026 is a year, not a count; T-246 S8)
    return _FUNC.sub(lambda m: m.group(0) if _YEAR_AHEAD.match(text, m.end())
                     or re.search(r"(?<![\d,.])(?:19|20)\d\d\s*$", text[max(0, m.start() - 12):m.start()]) else " ", text)


def _fig_key(text: str, m: re.Match) -> tuple[str, str, str]:
    return next(iter(fact_tokens(_fig_text(text, m))[0]), ("", "", ""))


_SEP_PUNCT = ".;:!?"
_LETTER_CH = re.compile(r"[^\W\d_]")
_LABEL_VAL = re.compile(r":\s*\u00a3?\d")
_SEP_RX = re.compile(r"(\||[.;:!?](?:\s|$)|\d)")   # a neighbour-word separator: a cell edge, a sentence end or a figure's digit


def _last_sep(text: str, start: int) -> tuple[int, bool] | None:
    """T-321: where the last match of `_SEP_RX` in `text[:start]` ends, and whether it is a digit, found by walking back from
    `start`. Matches never overlap (a match's second character is whitespace, which starts none), so the last start is the last
    match of `re.split`. The walk covers only the gap since the previous separator, and a figure's digit is one."""
    i = start - 1
    while i >= 0:
        c = text[i]
        if c == "|":
            return i + 1, False
        if c.isdecimal():   # `\d` (checked against every code point in the T-321 test)
            return i + 1, True
        if c in _SEP_PUNCT:
            if i + 1 == start:
                return start, False   # `$`: the end of the prefix
            if _WS_CH.match(text, i + 1):
                return i + 2, False
        i -= 1
    return None


def _ends_colon(text: str, start: int) -> bool:
    r"""T-321: `re.search(r":\s*$", text[:start])`."""
    i = _skip_back_ws(text, start)
    return i > 0 and text[i - 1] == ":"


def _label_colon_at(text: str, start: int) -> int | None:
    r"""T-321: where the whitespace before the final colon starts when `re.search(r"[^\W\d_]\s*:\s*$", text[:start])` holds
    (a letter, optional whitespace, a colon, optional whitespace, the end of the prefix), else None."""
    i = _skip_back_ws(text, start)
    if i == 0 or text[i - 1] != ":":
        return None
    k = _skip_back_ws(text, i - 1)
    return k if k > 0 and _LETTER_CH.match(text, k - 1) else None


def _near_words(text: str, m: re.Match, k: int = 2, label: bool = False) -> tuple[set[str], set[str], bool]:
    """Stems of up to k words before and after the figure of `m`, not crossing another figure, a table cell or a sentence end; and
    whether the words before it are cut by another figure (they then belong to that figure).
    T-321: linear. It used to `re.split` the whole prefix (and `re.search` it with `$` anchors) for every figure; now it walks back
    from the figure to the previous separator, and searches forward from the figure with a start position instead of slicing."""
    sc = _scale_at(m, text)   # "\u00a33.82m": the scale word is part of the figure, not a neighbour (T-246)
    end = sc.end() if sc else m.end()
    ms = _SEP_RX.search(text, end)
    after = text[end:ms.start()] if ms else text[end:]
    if label and ms and _LABEL_VAL.match(text, end + len(after)) and _ends_colon(text, m.start()):
        after = ""   # "vans: 12, depots: 3": the figure is a label's value, so the words after it are the next figure's label
    ls = _last_sep(text, m.start())
    before, cut = (text[:m.start()], False) if ls is None else (text[ls[0]:m.start()], ls[1])
    if label and not before.strip():
        kk = _label_colon_at(text, m.start())
        if kk is not None:
            # "depots: 3": the word before the colon is the figure's own label (T-245)
            p = kk
            while p > 0 and text[p - 1] not in "|;:,.!?" and not text[p - 1].isdecimal():
                p -= 1
            before = text[p:kk]
    w = lambda t: [_stem(x.casefold()) for x in re.findall(r"[^\W\d_]+", t)]  # noqa: E731
    return set(w(before)[-k:]), set(w(after)[:k]), cut


def _cell_hits(m: re.Match, cell: str) -> bool:
    d = re.escape(m.group(2))
    if m.group(3):
        return re.fullmatch(rf"\s*[-\u2212\u2013]?\s*{d}\s*%\s*", cell) is not None
    return re.fullmatch(rf"\s*(?:[-\u2212\u2013]?\s*{d}|{d}\s*(?:/|of|out\s+of)\s*\d+|\d+\s*(?:/|of|out\s+of)\s*{d})\s*", cell) is not None


_POUND_CELL = re.compile(r"[-\u2212\u2013]?\u00a3?\s?(\d[\d,]*(?:\.\d+)?)\s?(?:m|k|bn|million|billion|thousand)?", re.I)


def _pound_cell_hits(m: re.Match, cell: str) -> bool:
    """T-303: a table cell that is the pound figure of `m` ("\u00a32.97m", "2.97", "\u00a3 2.97 million"). Linear: the cell is stripped first and a
    cell too long to be a figure is not read."""
    c = cell.strip()
    return len(c) <= 40 and _POUND_CELL.fullmatch(c) is not None and _POUND_CELL.fullmatch(c).group(1) == m.group(2)


@functools.lru_cache(maxsize=256)
def _table_units(tables: str) -> list[str]:
    return _units(tables)


_SLASH_DIGIT = re.compile(r"\s*/\s*\d")
_DIGIT_SLASH = re.compile(r"\d\s*/\s*$")


def _digit_slash_before(s: str, start: int) -> bool:
    r"""T-321: `re.search(r"\d\s*/\s*$", s[:start])` through a window: the digit, whitespace, "/" and whitespace at the end."""
    i = _skip_back_ws(s, start)
    k = _skip_back_ws(s, i - 1) if i > 0 and s[i - 1] == "/" else i
    return _DIGIT_SLASH.search(s, max(0, k - 1), start) is not None


@functools.lru_cache(maxsize=8)
def _column_ctx(tables: str, quote: str) -> tuple[list[str], list[int], list[list[str]]]:
    """T-321: what `_column_fit` derives from the tables and the quote alone (table units, the rows that hold the quote, each
    unit's non-empty cells). The old code redid this for every figure of the claim, so a long claim was quadratic."""
    units = _table_units(tables)
    frags = [f for f in quote_fragments(quote) if f] if quote else []
    rows = [i for i, u in enumerate(units) if "|" in u and frags
            and any(f in _text(match_tokens(u)) or _text(match_tokens(u)) in f for f in frags)]
    return units, rows, [[c for c in u.split("|") if c.strip()] for u in units]


def _wrong_column(m: re.Match, tables: str, quote: str = "", pound: bool = False) -> bool:
    return _column_fit(m, tables, quote, pound) == "wrong"


def _column_fit(m: re.Match, tables: str, quote: str = "", pound: bool = False) -> str | None:
    """T-293d C1: the bare table-cell figure of `m` (a match in the claim) sits only in columns whose header the claim does not name,
    while the claim's words beside the figure name another column's header ("Eastvale runs 30 vehicles" against "| Vehicles | Staff |
    / | 12 | 30 |": 30 is the Staff figure). A cell whose header is unknown, of another width, or names none of the claim's words
    beside the figure leaves the figure as before (a bare cell). When rows of the table hold the quote, only those rows are read
    (another row's Vehicles cell does not back this row's Staff figure)."""
    s = m.string
    if _is_year(s, m) or _SLASH_DIGIT.match(s, m.end()) or _digit_slash_before(s, m.start()):
        return None   # a year or one side of an n/m or FY token ("2025/26") is a label, not a column's figure
    cl, cr, _ = _near_words(s, m)
    cs = {w for w in cl | cr if w not in _STOP_STEMS}
    if not cs or "|" not in tables:
        return None
    units, rows, unit_cells = _column_ctx(tables, quote)   # T-321: tokenised once per (tables, quote), not once per figure
    wrong = False
    for i, u in enumerate(units):
        if u.count("|") < 1 or (rows and i not in rows):
            continue
        cells = unit_cells[i]
        idx = [k for k, c in enumerate(cells) if (_pound_cell_hits(m, c) if pound else _cell_hits(m, c))]
        if not idx:
            continue
        hcells = _header_cells(i, units, len(cells))
        if len(hcells) != len(cells):
            return None
        hs = [{_stem(w) for w in match_tokens(h)} & cs for h in hcells]
        if not any(hs):
            # T-303: the claim names no column. When its metric noun belongs to a KNOWN metric family, the figure's own column header belongs to
            # another known family, and the row label does not carry the claim's family, the figure is another column's ("82 contracts" against
            # Turnover | Employees). Unknown nouns (team, carers, ...) and unknown headers keep the old fail-open. Families only spare, never back.
            cf = _families(_metric_stems(s, m))
            hf = _families({_stem(w) for k in idx for w in match_tokens(hcells[k])})
            rf = _families(_row_label_stems(cells, idx))
            if cf and hf and not (cf & hf) and not (cf & rf):
                wrong = True
                continue
            return None   # the claim names no column and no known metric
        if any(hs[k] for k in idx):
            return "right"   # the claim names this figure's own column
        wrong = True
    return "wrong" if wrong else None


# T-303: metric nouns around a table figure. Equivalent words share a group; a claim word counts as a metric noun unless it is filler, a
# time word, a month or a verb form. Used only to REMOVE a backing (a figure whose column header and row label share nothing with the
# claim's metric noun), never to add one.
_SYN_WORDS = ("staff employee employees headcount people workforce personnel fte worker workers head heads operative operatives carer carers cleaner cleaners "
              "driver drivers team teams colleague colleagues",
              "turnover revenue revenues sales income takings",
              "profit profits surplus earnings margin ebitda",
              "cost costs expense expenses expenditure spend spending",
              "budget budgets allocation",
              "contract contracts award awards tender tenders",
              "customer customers client clients",
              "vehicle vehicles fleet van vans lorry lorries",
              "depot depots site sites premises location locations office offices",
              "order orders",
              "project projects")
_METRIC_SKIP_WORDS = frozenset("""our we us their they its the this that these those council company business total overall annual annually average number numbers
rate level levels figure figures amount value values financial fiscal calendar year years month months quarter week weeks day days march april may june
july august september october november december january february jan feb mar apr jun jul aug sep sept oct nov dec during across within around about
approximately roughly nearly over under more less than each every per also still now then only just some all any held hold holds made make makes had has
have having were was are been being did does done totals reached stood""".split())
_FAM_CACHE: list = []   # built on first use: `_stem` is defined further down the module


def _families(stems: set[str]) -> set[int]:
    """Indexes of the known metric families that hold any of `stems` (the synonym groups of `_SYN_WORDS`)."""
    if not _FAM_CACHE:
        _FAM_CACHE.append(tuple(frozenset(g.split()) | frozenset(_stem(w) for w in g.split()) for g in _SYN_WORDS))
    return {i for i, g in enumerate(_FAM_CACHE[0]) if g & stems}


_SEG_BREAK = re.compile(r"[|;:,.!?\n\d]")
_IRREG_VERB = frozenset("saw rose fell grew ran won took gave got stood hold held made had has have was were are been did does done reach reaches record records "
                        "report reports stand stands hire hires".split())


def _metric_stems(s: str, m: re.Match) -> set[str]:
    """T-303: the metric-noun stems beside the figure of `m` in the claim `s` (two raw words each side, inside the clause): not filler, time words,
    months, stop words, irregular verbs or -ed/-ing forms. A claim with none is left alone by the column test."""
    sc = _scale_at(m, s)
    end = sc.end() if sc else m.end()
    pre = _SEG_BREAK.split(s[max(0, m.start() - 60):m.start()])[-1]
    post = _SEG_BREAK.split(s[end:end + 60])[0]
    ws = re.findall(r"[^\W\d_]+", pre.casefold())[-2:] + re.findall(r"[^\W\d_]+", post.casefold())[:2]
    return {_stem(w) for w in ws if len(w) >= 4 and w not in _METRIC_SKIP_WORDS and w not in _IRREG_VERB and not w.endswith(("ed", "ing"))
            and w not in _STOP_STEMS and _stem(w) not in _STOP_STEMS}


def _row_label_stems(cells: list[str], idx: list[int]) -> set[str]:
    """Stems of the words in the figure's row outside its own cell(s): the row label ("Contracts | 82")."""
    return {_stem(w) for k, c in enumerate(cells) if k not in idx for w in match_tokens(c)}


def _pcells(u: str) -> list[str]:
    """The cells of a table unit by position: empty inner cells are kept, only the empty outer edges are dropped."""
    parts = u.split("|")
    if parts and not parts[0].strip():
        parts = parts[1:]
    if parts and not parts[-1].strip():
        parts = parts[:-1]
    return parts


def _header_word(w: str) -> str:
    """One header word as a pattern: the word, or with "s"/"es" added; a word ending in a single "s" may lose it only when
    more than 3 letters remain ("Vehicles" -> "vehicle", never "Class" -> "clas")."""
    alts = [re.escape(w)] if w[-1] in "sS" else [re.escape(w), re.escape(w + "s"), re.escape(w + "es")]
    if len(w) > 4 and w[-1] in "sS" and w[-2] not in "sS" and w[:-1].isalpha():
        alts.append(re.escape(w[:-1]))
    return "(?:" + "|".join(alts) + ")"


_VERBS = r"(?:employs|runs|operates|has|covers|holds)"


def _header_phrase(h: str, paren: bool = False) -> re.Pattern | None:
    """T-293d re-check 6/7: the right half of the exact-header allowlist. The text right after a figure must be, word for word, the
    column header's full text (case-insensitive; plural by adding s/es, see `_header_word`; single spaces; hyphens as in the header),
    optionally led by "of" / "of its" / "of the", and followed only by the end of the sentence (".", the end); a ")" first only when
    the claim has an unclosed "(" (`paren`). No stemming, no stop-word removal, no trailing clause."""
    words = h.split()
    if not words:
        return None
    return re.compile(r"\s+(?:of\s+(?:its\s+|the\s+)?)?" + r"\s".join(_header_word(w) for w in words) + r"(?![\w-])"
                      + (r"\)?" if paren else "") + r"\s*\.?\s*\Z", re.I)


def _raw_after_ok(m: re.Match, raw: str, header: str, names: list[str], codes: list[str]) -> bool:
    """Every standalone raw occurrence of the figure (not inside a reference code) is preceded, from the start of the claim or of its
    sentence, by exactly "<Name> (<CODE>) <verb> " or "<Name> <verb> " (the contract-name cell of the code's row, the claim's own code,
    one fixed verb), and followed by exactly the header phrase. Any other prefix (an aside, a negation, a condition, another entity,
    a comparator, a symbol): not backed."""
    code_spans = [x.span() for x in _REF_CODE.finditer(raw)]
    pct = r"\s*%" if m.group(3) else ""
    nm = "(?:" + "|".join(re.escape(n) for n in names) + ")"
    cd = "(?:" + "|".join(re.escape(c) for c in codes) + ")"
    lead = re.compile(rf"\A{nm}\s(?:\({cd}\)\s)?{_VERBS}\s\Z", re.I) if names and codes else None
    seen = False
    for x in re.finditer(rf"(?<![\w/.,-]){re.escape(m.group(2))}{pct}(?![\w%])", raw):
        if any(a <= x.start() < b for a, b in code_spans):
            continue
        seen = True
        before = raw[:x.start()]
        phrase = _header_phrase(header, before.count("(") > before.count(")"))
        if not lead or not lead.search(before):
            return False
        if not phrase or not phrase.match(raw, x.end()):
            return False
    return seen


def _ref_row_fit(m: re.Match, tables: str, codes: list[str], raw: str) -> bool:
    """T-293d re-check 1 (fail closed), re-check 6 (allowlist): a bare-cell figure of a claim that also names a reference code is
    backed only when every table row holding that code has the figure alone in the one column whose full header text is, word for
    word, what follows the figure in the raw claim (`_header_phrase`), with a header (as in `_header_cells`, untrimmed) of exactly
    the row's width and cells by position. Rows of other codes, a header that is not matched whole or matched twice, or a shifted
    row: not backed."""
    s = m.string
    if "|" not in tables or not codes:
        return False
    units = _table_units(tables)
    keys = {c.casefold() for c in codes}
    # a name of the claim ("Eastvale") that a row of the tables holds must be in the code's row too (no other contract's code)
    names = {w.casefold() for w in re.findall(r"\b[A-Z][a-z]{2,}\b", s)
             if any(re.search(rf"\b{re.escape(w)}\b", u) for u in units if "|" in u)}
    d = re.escape(m.group(2))
    pct = r"\s*%" if m.group(3) else ""
    single = rf"\s*{d}{pct}\s*"   # one figure only, unsigned (T-293d re-check 9: no -, minus, en/em dash): no n/m cell
    ok = False
    for i, u in enumerate(units):
        if "|" not in u or not any(re.search(rf"(?<![\w/-]){re.escape(k)}(?![\w-])", u.casefold()) for k in keys):
            continue
        cells = _pcells(u)
        hu = _header_unit(i, units)
        hcells = _pcells(hu) if hu else []
        if len(hcells) != len(cells):
            return False
        rowcodes = [c for c in codes if re.search(rf"(?<![\w/-]){re.escape(c.casefold())}(?![\w-])", u.casefold())]
        # T-293d re-check 9: the first column names the contract only when its header is empty or a short name header
        first = [cells[0].strip()] if re.fullmatch(r"\s*|\s*(?:contract(?: name)?|client|project|name)\s*", hcells[0], re.I) else []
        rnames = first + [cells[k].strip() for k, h in enumerate(hcells) if k and re.fullmatch(r"contract(?: name)?", h.strip(), re.I)]
        rnames = [n for n in rnames if n and n.casefold() not in {c.casefold() for c in codes}]
        named = [k for k, h in enumerate(hcells) if h.strip() and _raw_after_ok(m, raw, h.strip(), rnames, rowcodes)]
        if len(named) != 1 or not re.fullmatch(single, cells[named[0]]) \
                or any(not re.search(rf"\b{re.escape(n)}\b", u.casefold()) for n in names):
            return False
        ok = True
    return ok


_SIGN = r"[-\u2212\u2013\u2014+]"


_SIGNED_PRE = re.compile(rf"(?:^|[\s(]){_SIGN}$")
_MINUS_PRE = re.compile(r"(?i)(?:^|[\s(])minus\s+$")
_SIGNED_L = re.compile(rf"(?:^|\|)\s*{_SIGN}\s*$")
_BARE_L = re.compile(r"(?:^|\|)\s*$")
# T-328 L1: `\s*%?\s*` is the same language as `\s*(?:%\s*)?` but the two `\s*` backtracked against each other (quadratic on a space run)
_CELL_END = re.compile(r"\s*(?:%\s*)?(?:\||$)")
_CELL_SIGN_R = re.compile(rf"\s*(?:%\s*)?{_SIGN}\s*(?:\||$)")


def _claim_signed(m: re.Match) -> bool:
    """T-302: the claim figure of `m` carries its own sign ("Week -6", "(-30)", "minus 30"). A symbol sign counts only when it touches the digits and follows the start, a
    space or "(": "12-30", "12 - 30" and "Eastvale \u2014 30 staff" are unsigned; "minus 30" counts.
    T-305: the answer of `_claim_sign_class` (also unsigned: "12 -30", a sign after a number and a space)."""
    return _claim_sign_class(m) is not None


_MINUS_CH = "-\u2212\u2013\u2014\u2012\u2010\ufe63\uff0d"
_SIGN_EXT = rf"[{_MINUS_CH}+]"
_CELL_L = re.compile(rf"(?:^|\|)\s*(?P<par>\(\s*)?(?P<pm>\u00b1\s*)?(?:(?P<w>(?i:minus))\s+|(?P<s>{_SIGN_EXT})\s*)?(?:\u00a3\s*)?(?:(?P<s2>{_SIGN_EXT})\s*)?$")
_CELL_R = re.compile(rf"\s*(?:%\s*)?(?:(?P<s>{_SIGN_EXT})\s*)?(?P<par>\)\s*)?(?:\||$)")
_SIGN_BACK = _MINUS_CH + "+\u00b1(\u00a3"


def _sign_cls(ch: str) -> str:
    return "+" if ch == "+" else "-"


def _claim_sign_class(m: re.Match) -> str | None:
    """T-305: the sign class of the claim figure of `m` ("-" for minus-like or "minus", "+" for plus), or None when unsigned;
    it is not None exactly when `_claim_signed(m)`."""
    s, st = m.string, m.start()
    if _SIGNED_PRE.search(s, max(0, st - 4), st) is not None:
        if st >= 2 and s[st - 2].isspace():
            j = _skip_back_ws(s, st - 1)
            if j > 0 and (s[j - 1].isdigit() or s[j - 1] == "%"):
                return None   # T-305 F1: "employs 12 -30 staff" is a sloppy range, the sign is not the figure's own
        return _sign_cls(s[st - 1])
    if _MINUS_PRE.search(s, max(0, _skip_back_ws(s, st) - 6), st) is not None:
        return "-"
    return None


def _signed_cell_class(text: str, m: re.Match) -> str | None:
    """T-305: None when the figure of `m` is not a whole table cell with a sign mark, else "-" (minus-like), "+" or "x" (a mark that
    is no plain sign: "\u00b130", "(30)", mixed "-30+"; it never equals a claim sign class, so it backs no figure: fail closed).
    The cell may hold a pound sign between the mark and the digits ("-\u00a330", "\u00a3-30"). A superset of the T-302 `_signed_cell`
    (the same cells, plus "\u00b1", "(30)", "(-30)", pound-sign shapes and the U+2012, U+2010, U+FE63, U+FF0D minus signs)."""
    st, en = m.start(), m.end()
    k = _skip_back_ws(text, st)
    for _ in range(5):
        if k > 0 and text[k - 1] in _SIGN_BACK:
            k = _skip_back_ws(text, k - 1)
        elif k >= 5 and text[k - 5:k].casefold() == "minus":
            k = _skip_back_ws(text, k - 5)
        else:
            break
    lo = max(0, k - 1)
    ml = _CELL_L.search(text, lo, st)
    mr = _CELL_R.match(text, en)
    if ml is None or mr is None:
        return None
    marks = [c for c in ((_sign_cls(ml.group("s")) if ml.group("s") else None), ("-" if ml.group("w") else None),
                         (_sign_cls(ml.group("s2")) if ml.group("s2") else None),
                         (_sign_cls(mr.group("s")) if mr.group("s") else None)) if c]
    if ml.group("par") or ml.group("pm") or mr.group("par"):
        marks.append("x")
    if not marks:
        return None
    return marks[0] if all(c == marks[0] for c in marks) else "x"


def _signed_cell(text: str, m: re.Match) -> bool:
    """T-302: the figure of `m` is a whole table cell of `text` with a sign before or after it ("| -30 |", "| \u2013 30 |", "| 30- |", "| +30 |")
    (T-305: or any other sign mark, see `_signed_cell_class`)."""
    return _signed_cell_class(text, m) is not None


def _cell_backs(text: str, m2: re.Match, claim_cls: str | None) -> bool:
    """T-305: the source figure `m2` may back a claim figure of sign class `claim_cls`: a plain figure always (as before), a signed cell only
    when the claim signs itself with the same class ('+30' is not backed by '| -30 |')."""
    c = _signed_cell_class(text, m2)
    return c is None or c == claim_cls


def _bare_cell(m: re.Match, scope: str) -> bool:
    """A number or percentage that is a whole table cell of the scope ("-6 | Contract kick-off ...": a table row is cut at "| |", so
    its first cell has no leading pipe; "... | 30 / 32 | 94% | 2 years"), or a figure of an n / m or n of m count cell ("| 78 / 78 |"):
    its neighbours are cells, not words (the column header names it), so there is no neighbour word to match. Pound figures never
    qualify, and a figure in prose is not a cell."""
    if m.group(1):
        return False
    d = re.escape(m.group(2))
    pct = r"\s*%" if m.group(3) else ""
    # T-302: a signed cell ("-30", "\u2013 30", "+30", "30-") is not the unsigned figure 30 (fail closed); it matches only a claim figure that
    # itself carries a sign ("Week -6", "minus 30").
    cls = _claim_sign_class(m)   # T-305: the cell sign must be of the claim's class ("+30" is not backed by "| -30 |")
    # S4 (T-476): keep the WIDE _MINUS_CH set here even though the claim side reads only "-", U+2212, U+2013, U+2014 as a sign.
    # Narrowing it looks tidier but is not behaviour-neutral: _counts_ok_in relies on this cell test to mark a figure weak, so
    # ref-code claims such as "REF-0042 changed by -30" against a U+2012/U+FF0D "30" cell would stop blocking (reviewer fuzz:
    # 4,352/147,840 placements moved block->export). Pinned by the ref-code rows in tests/test_tender_claimcheck_t476.py.
    sg = ("[" + _MINUS_CH + "]") if cls == "-" else r"\+"
    sign = rf"(?:{sg}\s*)?" if cls else ""
    tsign = rf"(?:\s*{sg})?" if cls else ""
    if re.search(rf"(?:^|\|)\s*{sign}{d}{pct}{tsign}\s*(?=\||$)", scope):
        return True
    return not pct and re.search(rf"(?:^|\|)\s*(?:{d}\s*(?:/|of|out\s+of)\s*\d+|\d+\s*(?:/|of|out\s+of)\s*{d})\s*(?=\||$)", scope) is not None


_NUM_WORD = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}


def _derived_pct(d: str, nums: set[str], quote_nums: set[str]) -> bool:
    """A percentage the quote computes from two counts the claim also gives: "35 of 37 ... 94%", "69 of 97 (71%)". The quote
    must hold one of the two counts itself, else any two numbers of the claim (13 vans, 12 depots) could excuse a 92%."""
    try:
        p = float(d)
    except ValueError:
        return False
    vals = [float(x) for x in nums if re.fullmatch(r"\d+(?:\.\d+)?", x)]
    qv = {float(x) for x in quote_nums if re.fullmatch(r"\d+(?:\.\d+)?", x)}
    return any(0 < a < b and abs(100 * a / b - p) < 1 and (a in qv or b in qv) for a in vals for b in vals)


def _conflicts(span: str, quote: str) -> bool:
    """The quote holds a figure or code the span lacks, so a span figure missing from the quote may be an altered one (94.6
    quoted for a claimed 93.1) and the row/sentence fallback is not tried. Not extra (T-243): a percentage the quote derives
    from two counts the span gives ("resolved 94% (35)" of 37), and a digit the span writes as a word before the same next
    word ("five working days" for "5 working days")."""
    sn, sc = fact_tokens(span)
    # T-293 (T-288): a financial-year token in the quote ("Turnover for 2025/26") is a label, not a rival figure (it made 2025 and 26
    # "figures the claim lacks" and blocked the row/sentence fallback for a claimed \u00a30.412m or 93.1%). Only the FY token is dropped.
    qn, qc = fact_tokens(_blank_fy_for(quote, span))
    if not qc <= sc:
        return True   # a code in the quote the span lacks (ISO 9001 quoted for a claimed ISO 14001)
    span_digits = {d for p, d, pc in sn if not p and not pc}
    words = _text(match_tokens(strip_marks(span)))
    qtext = strip_marks(quote)
    def has(figs, f):
        return any(f[1] == d and (not f[0] or f[0] == p) and (not f[2] or f[2] == pc) for p, d, pc in figs)
    for f in qn:
        if has(sn, f):
            continue
        if f[2] and not f[0] and _derived_pct(f[1], span_digits, {d for p, d, pc in qn if not p and not pc}):
            continue
        word = next((w for w, n in _NUM_WORD.items() if n == f[1]), None)
        if word and not f[0] and not f[2]:
            nxt = re.search(rf"(?<![\d.,]){re.escape(f[1])}\s+([^\W\d_]+)", qtext)
            if nxt and f"{word} {nxt.group(1).casefold()}" in words:
                continue
        return True
    return False


_WORDISH = re.compile(r"[\w£%'.,-]+")


def quote_big_enough(span: str, quote: str) -> bool:
    """A quote must hold real evidence, not a token like "the". Rule: at least max(3, ceil(c / 2)) words, where c is the
    number of content words in the span (markers and common stop words not counted); a span shorter than that needs the
    quote to be at least as long as the span itself."""
    # T-328 M2: `[\w£%'.,-]*\w` (greedy, ends on a \w) is, per maximal run of those characters, the run minus its trailing
    # non-\w characters (nothing when the run has no \w). The old form backtracked quadratically on a long run with no \w.
    sw = [w for w in (r.rstrip("£%'.,-") for r in _WORDISH.findall(strip_marks(span))) if w]
    content = [w for w in sw if w.casefold() not in _STOP]
    need = min(max(3, -(-len(content) // 2)), len(sw))
    return len(re.findall(r"\w+", quote)) >= need


_TOKEN = re.compile(r"\d+(?:[.,]\d+)*|[^\W_]+(?:['.,][^\W_]+)*|[£%]")
# T-328 M1: no leading/trailing `\s*` (the leading one rescanned a space run from every position, 11.5 s on 29 K spaces); the
# fragments keep their edge whitespace, which `match_tokens` ignores, so the tokens are the same.
_ELLIPSIS = re.compile(r"\u2026|\.{2,}|\[\s*(?:\u2026|\.{2,})\s*\]")
MIN_FRAGMENT_WORDS = 3   # an ellipsis-joined quote: shorter fragments are connective tissue and are not matched


def match_tokens(s: str) -> list[str]:
    """Words of `s` for the quote test: markers, markdown (** __ ` | bullets), quote and dash styles, punctuation and
    whitespace all drop out, case and accents are ignored; numbers keep their internal , and . (1,000 and 94.6 stay whole)."""
    s = _cite.strip_cites(s)
    s = "".join(ch for ch in unicodedata.normalize("NFKD", s) if not unicodedata.combining(ch))
    s = norm(s).replace("\u2019", "'").replace("\u2018", "'")
    return _TOKEN.findall(s)


def _text(tokens: list[str]) -> str:
    return " ".join(tokens)


def quote_fragments(quote: str) -> list[str]:
    """The strings to look for (tokens joined by single spaces). A quote without an ellipsis is one fragment of any length (the
    `too short` rule judges it later); with an ellipsis, fragments under MIN_FRAGMENT_WORDS words are dropped and the rest must
    all be found. Matching is by substring like the old rule, so a quote cut mid-word still matches its passage."""
    parts = [match_tokens(f) for f in _ELLIPSIS.split(quote)]
    parts = [p for p in parts if p]
    if len(parts) > 1:
        parts = [p for p in parts if len(p) >= MIN_FRAGMENT_WORDS]
    return [_text(p) for p in parts]


def quote_in(quote: str, passage: str) -> bool:
    frags, hay = quote_fragments(quote), _text(match_tokens(passage))
    if not frags:
        return False
    pos = 0
    for f in frags:  # in order, each after the one before
        i = hay.find(f, pos)
        if i < 0:
            return False
        pos = i + len(f)
    return True


def quote_in_any(quote: str, passages: list[str]) -> bool:
    """Found in order inside one cited passage, or (an ellipsis-joined quote across two passages) every fragment found in
    some cited passage."""
    if any(quote_in(quote, p) for p in passages):
        return True
    frags = quote_fragments(quote)
    if len(frags) < 2:
        return False
    hays = [_text(match_tokens(p)) for p in passages]
    homes = [next((i for i, h in enumerate(hays) if f in h), None) for f in frags]
    # every fragment is somewhere, and not all in one passage (all in one passage out of order already failed above)
    return None not in homes and len(set(homes)) > 1


# Capitalised words that are job titles or generic headings in tender text: never evidence of an invented name.
GENERIC_CAPS = frozenset(
    "manager managers officer officers director directors supervisor supervisors operative operatives contracts contract "
    "operations operational quality health safety training competence competency team teams leader leaders lead head executive "
    "coordinator coordinators administrator administrators engineer engineers technician technicians chief senior junior "
    "assistant general account area regional site project service services management system systems policy procedure "
    "procedures plan plans method statement statements summary scope approach mobilisation mobilization handover "
    "compliance environmental social value commitments commitment delivery performance reporting monitoring inspection "
    "inspections audit audits security cleaning grounds maintenance facilities staff staffing recruitment induction "
    "january february march april may june july august september october november december monday tuesday wednesday thursday "
    "friday saturday sunday uk british english "
    "finance hr sla slas kpi kpis sds arc tupe cctv ppe dbs rams vehicles equipment chemicals reporting".split())


# Generic words that also build real organisation names ("British Security Services", "Eastvale Cleaning Services"): a run made
# ONLY of these must be in the evidence (T-235 slice 2). A run with any role or heading word ("Grounds Maintenance Supervisor")
# is still waved through when every word is generic. A single such word on its own is unchanged.
NAME_FORMING = frozenset("british uk english security cleaning services facilities grounds maintenance".split())


# Capitalised words that are fine as a name by themselves (a bare "Trust") but never make a multi-word run pass: "Regional
# Services Group Ltd" must be in the evidence as a whole. Provenance of both lists: general tender vocabulary plus acronyms read
# off the R1 demo-fixture flags (SLA, SDS, KPIs, ARC, TUPE, HR); nothing was read off E2 or the held-out packs.
SINGLE_ONLY_CAPS = frozenset("council councils city borough district county trust ltd limited plc group".split())


def _name_forming(w: str) -> bool:
    return w in NAME_FORMING or w.removesuffix("'s") in NAME_FORMING or w.removesuffix("s") in NAME_FORMING


# A reference or certificate code: hyphen/slash-joined alphanumerics that carry a digit or are all capitals ("CERT-ABCD-0001", "QMS/07")
# The match starts only at a token boundary (no "/" before it) and is capped per segment, so a long slash-joined text is scanned in
# linear time (T-257 review C3).
_REF_CODE = re.compile(r"(?<![\w/-])(?=[A-Za-z0-9/-]*(?:\d|[A-Z]{2}))[A-Za-z][A-Za-z0-9]{0,40}(?:[-/][A-Za-z0-9]{1,40})+(?![\w-])")
_CODE_LEAD = frozenset("see refer ref reference per quote code number no ref. ref: cf".split())   # "See QMS-07": a pointer, not a name
_CAP_WORD = r"[A-Z][A-Za-z]+"
# T-287 (S26): a name is also glued to a code by a possessive 's ("Brindle's QMS-07"), an opening bracket ("Brindle (QMS-07)") or a
# comma ("Brindle, QMS-07"): all three count as adjacent. Only the last 200 characters before a code are read, so the scan stays linear.
_CAP_BEFORE = re.compile(rf"((?:{_CAP_WORD}\s+)*{_CAP_WORD})(?:['\u2019]s)?(\s*[(\[,]\s*|\s+)$")
_CAP_WINDOW = 200
# A comma is weaker glue than 's or a bracket: a lone capitalised word before it is usually a sentence opener ("Meanwhile, QMS-07 ..."),
# so comma glue counts only for a name of two or more words or one ending in a company word ("Brindle Ltd, QMS-07"). "Brindle, QMS-07"
# is a known limit (T-287 review B3).
_CAP_AFTER = re.compile(rf"^\s+({_CAP_WORD}(?:\s+{_CAP_WORD})*)")


@functools.lru_cache(maxsize=32)
def _evidence_codes(evidence: str) -> frozenset[str]:
    return frozenset(_text(match_tokens(m.group(0))) for m in _REF_CODE.finditer(strip_marks(evidence)))


def _blank_present_codes(span: str, evidence: str, have: frozenset[str] | None = None) -> tuple[str, list[str]]:
    """T-257: a code-shaped token of the span that the evidence holds as a whole code (not a prefix of a longer one) is a
    reference, not a name: it is blanked before names are read, so "CERT-QMS-0001" is not read as the missing names "CERT" and
    "QMS", and does not join a capitalised run ("Certificate CERT"). A code the evidence lacks stays, and its parts still flag.
    A code matches across "-" and "/" ("CERT/QMS/0001" = "CERT-QMS-0001"): the tokens are the same. Returns the blanked span and
    the capitalised runs written right next to a blanked code: a run that touches a code is a name even at the start of a
    sentence ("Halverton QMS-07 audit"), so blanking never hides it (review C1). A truncated code ("CERT-QMS") is not a code the
    evidence holds as a whole; each part is then checked as a word, and the claim can still pass on the parts (known limit)."""
    have = _evidence_codes(evidence) if have is None else have
    s = strip_marks(span)
    touching: list[str] = []
    out, last = [], 0
    for m in _REF_CODE.finditer(s):
        if _text(match_tokens(m.group(0))) not in have:
            continue
        b, a = _CAP_BEFORE.search(s[max(0, m.start() - _CAP_WINDOW):m.start()]), _CAP_AFTER.match(s[m.end():])
        for g in (b, a):
            if g:
                words = g.group(1).split()
                while words and words[0].casefold() in _COMMON_FIRST:
                    words.pop(0)
                if g is b and "," in g.group(2) and len(words) < 2 and not (words and words[-1].casefold() in SINGLE_ONLY_CAPS):
                    continue
                if words and words[0].casefold() not in _STOP | _CODE_LEAD:
                    touching.append(" ".join(words))
        out.append(s[last:m.start()])
        out.append(" ")
        last = m.end()
    out.append(s[last:])
    return "".join(out), touching


def names_missing(span: str, evidence: str) -> list[str]:
    """Proper names of `span` that the evidence text does not hold. Matching is case-insensitive. A multi-word name passes only
    when the whole run is in the evidence or every word is a role title or generic heading (GENERIC_CAPS); a one-word name
    passes when it is in the evidence, a generic word or in SINGLE_ONLY_CAPS."""
    hay = _text(match_tokens(_fold_names(evidence)))
    have = set(hay.split())
    have |= {w.removesuffix("'s") for w in have if w.endswith("'s")}   # T-395 S1: "O'Brien's team" in the evidence holds O'Brien

    def generic(w):
        return w in GENERIC_CAPS or w.removesuffix("'s") in GENERIC_CAPS or w.removesuffix("s") in GENERIC_CAPS

    missing = []
    blanked, touching = _blank_present_codes(span, evidence)
    names = names_in(blanked)
    names += [t for t in touching if t not in names]
    for name in names:
        words = match_tokens(name)
        if not words or (len(words) > 1 and f" {_text(words)} " in f" {hay} "):
            continue                       # the whole run is in the evidence
        if len(words) > 1:                 # a run is never assembled from words found separately ("Sarah Jones")
            ok = all(generic(w) for w in words) and not all(_name_forming(w) for w in words)
        else:
            w = words[0]
            ok = w in have or w.removesuffix("'s") in have or generic(w) or w in SINGLE_ONLY_CAPS
        if not ok:
            missing.append(name)
    return missing


def names_in_quote(span: str, quote: str) -> bool:
    return not names_missing(span, quote)


# ---- T-235 slice 2: polarity. A claim that asserts a code or name the cited passage negates is unsupported. ----
_NEG_CUE = re.compile(
    r"\bnot\s+(?:\w+ly\s+)?(?:currently\s+|yet\s+)?(?:held|certified|certificated|accredited|registered|audited|assessed|achieved|awarded|"
    r"a\s+member|hold|holding)\b|\bnot\s+been\s+(?:\w+ly\s+)?(?:audited|certified|accredited|assessed|awarded)\b|"
    r"\bno\s+(?:\w+\s+){0,3}(?:certificate|certification|accreditation|status|award)\b|"
    r"\b(?:do|does)\s+not\s+(?:claim|hold|have|possess)\b|\bnever\s+been\s+(?:\w+ly\s+)?(?:audited|certified|accredited|assessed)\b",
    re.I)
_ANY_NEG = re.compile(r"\b(?:not|no|never|none|without|neither|nor|cannot)\b|n't", re.I)
_ASSERT_WORD = re.compile(r"(?i)\b(?:certified|certification|accredited|accreditation|hold|holds|held|holding|status|awarded|award|member|"
                          r"registered|achieved|gold|silver|bronze)\b")
_POSITIVE = re.compile(r"(?i)\b(?:certified|certificated|accredited|held|holds?|achieved|awarded)\b")
_SEG_SPLIT = re.compile(r"\n|\|\s*\||(?<=[.!?])\s+|\s[-\u2022]\s|##|;|\bbut\b|\bwhile\b|,(?=\s*(?:and\s+)?(?:we|our|they|it|this|these)\b)", re.I)
_NAMEISH = re.compile(r"\b[A-Z][A-Za-z]+(?:\s+(?:(?:in|of|for|and|the)\s+)?[A-Z][A-Za-z]+)+")
_STYLE_BEFORE = re.compile(r"(?i)\bstyle\s+of\s+$")
_STYLE_AFTER = re.compile(r"(?i)^\s*[- ]?style\b")
_STYLE_AHEAD = re.compile(r"(?i)\s*[- ]?style\b")   # `_STYLE_AFTER` without `^`, for `match(text, pos)` (`^` would not match at `pos`)


def _style_before_at(seg: str, pos: int) -> bool:
    """T-321: `_STYLE_BEFORE.search(seg[:pos])` ("style of" and whitespace at the end) from a window: the whitespace run, "of", the whitespace run,
    "style" and the character before it."""
    i = _skip_back_ws(seg, pos)
    j = _skip_back_ws(seg, i - 2) if i >= 2 else i
    return _STYLE_BEFORE.search(seg, max(0, j - 6), pos) is not None


def _style_after_at(seg: str, pos: int) -> bool:
    """T-321: `_STYLE_AFTER.match(seg[pos:])` without the copy."""
    return _STYLE_AHEAD.match(seg, pos) is not None


def _segments(text: str) -> list[str]:
    text = _cite.strip_cites(strip_marks(text)).replace("*", "").replace("_", " ")
    return [x.strip() for x in _SEG_SPLIT.split(text) if x and x.strip()]


def _claimed_targets(segs: list[str]) -> list[tuple[str, str, str]]:
    """(kind, key, segment) of each code and each multi-word name a span segment asserts. A name counts only when the segment
    has an assertion word (certified, hold, status ...) and the name is not its subject; "in the style of X" / "X-style" is
    never an assertion."""
    out = []
    for seg in segs:
        if _ANY_NEG.search(seg):
            continue                         # an honest negative span ("We are not certified to ISO 14001")
        for m in _CODE.finditer(seg):
            if _style_before_at(seg, m.start()) or _style_after_at(seg, m.end()):
                continue
            out.append(("code", re.sub(r"[\s-]+", "", m.group(0)).lower(), seg))
        if not _ASSERT_WORD.search(seg):
            continue
        for m in _NAMEISH.finditer(seg):
            words = m.group(0).split()
            if m.start() == 0 or _starts_unit_at(seg, m.start()):
                while words and words[0].casefold() in _COMMON_FIRST:
                    words.pop(0)
                if len(words) == len(m.group(0).split()) and m.start() == 0:
                    continue                 # the subject of the segment ("Harrowmere Facilities Ltd holds ...")
            if len(words) < 2 or _CODE.search(m.group(0)) or _style_before_at(seg, m.start()) or _style_after_at(seg, m.end()):
                continue
            if all(w.casefold() in GENERIC_CAPS or w.casefold().removesuffix("s") in GENERIC_CAPS for w in words):
                continue
            out.append(("name", " ".join(words).casefold(), seg))
    return out


_CAP_NEXT = re.compile(r"\s+[A-Z]")


def _code_index(seg: str) -> "dict[str, list[tuple[int, int]]]":
    """T-328 M3: code key -> spans in `seg`, from one `_CODE.finditer` pass (what `_hits("code", key, seg)` computes per key)."""
    idx: dict[str, list[tuple[int, int]]] = {}
    for m in _CODE.finditer(seg):
        idx.setdefault(re.sub(r"[\s-]+", "", m.group(0)).lower(), []).append(m.span())
    return idx


def _hits(kind: str, key: str, seg: str) -> list[tuple[int, int]]:
    if kind == "code":
        return [m.span() for m in _CODE.finditer(seg) if re.sub(r"[\s-]+", "", m.group(0)).lower() == key]
    rx = r"\b" + r"[\W_]+".join(re.escape(w) for w in key.split()) + r"\b"
    # a name that is only the front of a longer one ("Cyber Essentials" in "Cyber Essentials Plus") is a different thing
    return [m.span() for m in re.finditer(rx, seg, re.I) if not _CAP_NEXT.match(seg, m.end())]


def _negates(seg: str, a: int, b: int, cues: "list[re.Match] | None" = None) -> bool:
    """A negation cue in `seg` that is about the target at seg[a:b]: right after it joined by a colon (a list line "X, Y: not held"),
    or near it with no comma and no positive word between (so "ISO 9001 certified, ISO 14001 not certified" does not negate 9001).
    `cues` (T-321 B2): the `_NEG_CUE` matches of `seg`, computed once per segment by the caller; same result as scanning here."""
    for m in (_NEG_CUE.finditer(seg) if cues is None else cues):
        between = seg[b:m.start()] if m.start() >= b else seg[m.end():a] if m.end() <= a else None
        if between is None:
            continue
        if "|" in between or _POSITIVE.search(between):
            continue                         # another cell, or the clause turned positive before the cue
        if m.start() >= b and between.rstrip().endswith(":"):
            return True                      # a list line "X, Y and Z: not held"
        if "," not in between and (m.start() < b or not _CODE.search(between)):
            return True                      # cue after the target: no other code between them (a cue before a list covers every item)
    return False


def negated_by_evidence(span: str, evidence: str) -> bool:
    """True when the span asserts a code or name that a clause of the evidence names together with a negation ("not held", "not
    certified to", "do not claim", "no X certificate"). Works on prose and list lines; "in the style of X" asserts nothing. The
    evidence is the joined cited passages: a negation in one cited passage blocks a claim another cited passage supports (safe default)."""
    targets = _claimed_targets(_segments(span))
    if not targets:
        return False
    segs = _segments(evidence)
    # T-321 B2: a span that repeats one code ("ISO 9001 " x 3,300) gave one target per repeat, each re-scanning every evidence hit
    # and every negation cue (30 KB: 105 s). The answer is an any() over (target, segment, hit) and `_hits` reads only
    # (kind, key), so deduplicating targets on (kind, key) and computing each segment's cues once gives the same boolean.
    keys = list(dict.fromkeys((kind, key) for kind, key, _ in targets))
    for seg in segs:
        cues = None
        code_idx = _code_index(seg)          # T-328 M3: one pass per segment, not one per distinct code key
        for kind, key in keys:
            hits = code_idx.get(key, []) if kind == "code" else _hits(kind, key, seg)
            if not hits:
                continue
            if cues is None:
                cues = list(_NEG_CUE.finditer(seg))
                if not cues:
                    break                    # no negation cue in this segment: nothing here can negate any target
            if any(_negates(seg, a, b, cues) for a, b in hits):
                return True
    return False


# ---- T-287 (S27): a table cell that negates. A positive claim whose cited quote is a table row with a negating cell ("Not held",
# "Expired", "No") is unsupported. Generic rules, no document-specific words:
#  - STRONG cells ("not <word>", expired, lapsed, withdrawn, suspended, revoked, pending, in progress, applied for) always negate a positive
#    claim that shares a content word with the row's label cells; but when the claim itself uses the cell's own word ("renewal is
#    pending") it agrees with the cell and is left alone.
#  - WEAK cells (no, none, nil, n/a, not applicable) are bare answers to a column question ("Incidents in last 3 years | No"), so
#    they negate only a claim that asserts holding or having something (an assertion word or a certificate code/name), never a
#    plain statement. A claim with its own negation ("We had no incidents", "We do not hold X") is never flagged.
_CELL_SPLIT = re.compile(r"[|\t]")
_STRONG_CELL = re.compile(r"(?i)^(?:not(?!\s+applicable\b)\s+[a-z][a-z ]{0,30}|expired|lapsed|withdrawn|suspended|revoked|none\s+held)$")
_PROGRESS_CELL = re.compile(r"(?i)^(?:pending|in\s+progress|applied\s+for)$")
_WEAK_CELL = re.compile(r"(?i)^(?:no|n|none|nil|n/a|na|not\s+applicable)$")
_YES_CELL = re.compile(r"(?i)^(?:yes|y|true|held|achieved|certified|accredited|current|valid|active|compliant)\b")
# a claim that says "none" itself, or that is forward-looking, agrees with a none / pending cell
_ZERO_WORD = re.compile(r"(?i)\b(?:zero|nil|free|clean|0)\b|-free\b")
_FORWARD = re.compile(r"(?i)\b(?:toward|towards|working|pursu\w*|appl(?:y|ied|ying|ication)|expect\w*|due|renew\w*|progress|pending|seeking|aim\w*|plan\w*|intend\w*|underway)\b")
# a label is a credential only when it is a known scheme code or names a credential noun; a Title-Case metric ("Scope Exclusions",
# "HSE Prohibition Notices") is not one (T-287 re-review R1)
_CRED_NOUN = re.compile(r"(?i)\b(?:certificat\w*|accreditation|accredited|registration|registered|licen[cs]e\w*|membership|scheme|standard|cyber\s+essentials|"
                        r"constructionline|safecontractor)\b")
_HOLD_WORD = re.compile(r"(?i)\b(?:hold|holds|held|holding|have|has|having|possess|possesses|certified|accredited|registered|achieved|awarded|"
                        r"member|status|certificate|certification|accreditation)\b")


def _cell_text(c: str) -> str:
    return re.sub(r"\s+", " ", c).strip().strip(".,;:*_ ").strip()


def negating_cell(span: str, quote: str, passages: list[str]) -> bool:
    """True when a positive claim cites a table row that carries a negating cell about the claim's subject (see above). The row is
    the whole row of the quote when the quote is whole cells of one row, else the quote itself."""
    row = quote_cell_row(quote, passages) or quote
    cells = [_cell_text(c) for c in _CELL_SPLIT.split(row)]
    cells = [c for c in cells if c]
    if len(cells) < 2:
        return False
    strong = [c for c in cells if _STRONG_CELL.match(c)]
    progress = [c for c in cells if _PROGRESS_CELL.match(c)]
    weak = [c for c in cells if _WEAK_CELL.match(c)]
    if not (strong or progress or weak):
        return False
    if any(_YES_CELL.match(c) for c in cells):
        return False                           # the row also says yes: mixed, left to the other checks
    negs = strong + progress + weak
    labels = [c for c in cells if c not in negs]
    label_stems = {_stem(w) for c in labels for w in match_tokens(c) if w.casefold() not in _STOP and len(w) > 2}
    cell_words = {_stem(w) for c in strong if not c.casefold().startswith("not") for w in match_tokens(c)}
    # a weak cell answers the claim only in a bare credential row: every other cell is a credential label (a code or a multi-word
    # name), none carries a digit (year, date, certificate number), so "Expiry | N/A" or "Exclusions | None" negates nothing
    credential_row = bool(labels) and all(_CODE.search(c) or _CRED_NOUN.search(c) for c in labels) and not any(
        re.search(r"\d", c) and not _CODE.search(c) for c in labels)
    for seg in _segments(span):
        if _ANY_NEG.search(seg):
            continue                           # the claim is itself negative: it agrees with the cell
        seg_stems = {_stem(w) for w in match_tokens(seg) if w.casefold() not in _STOP and len(w) > 2}
        if label_stems and not (label_stems & seg_stems):
            continue                           # the claim is not about this row
        asserts = bool(_HOLD_WORD.search(seg) or _CODE.search(seg) or _claimed_targets([seg]))
        if strong and not cell_words & seg_stems and (asserts or label_stems):
            return True
        if progress and not strong and _POSITIVE.search(seg) and not _FORWARD.search(seg):
            return True
        if weak and not strong and not progress and credential_row and asserts and not _ZERO_WORD.search(seg) and not _FORWARD.search(seg):
            return True
    return False


# ---- T-239: an added purpose, mechanism, trigger or interpretation. A claim can copy every figure right and still add a reason
# ("to comply with COSHH requirements"), a mechanism ("feed into management review"), a trigger ("if a target is missed") or a
# judgement ("key risks", "can rely on") that the cited passage never states. Narrow on purpose: only these cues, only the words
# of the cue's own clause, and only when a stem of those words is in none of the cited passages. ----
_PURPOSE_VERB = (r"comply\s+with|ensure|meet|satisfy|demonstrate|guarantee|prevent|reduce|protect|safeguard|assure|"
                 r"maintain\s+compliance\s+with")
# (kind, regex). "clause": the cue and the words after it (to the end of the clause) must all be in the evidence; "cue": only
# the cue's own words; "passive": "<subject> is/are reviewed": the subject must stand before a form of "review".
# T-329: the first word must run to whitespace, so every start inside a token shares its continuation; the invariant breaks if the
# first word can end mid-token (the `_passive_matches` token-start shortcut would then skip valid matches).
_PASSIVE_TAIL = r"(?P<s>(?:[\w'-]+\s+){1,3}?)(?:are|is|get|gets|be|then)\s+(?:then\s+)?reviewed\b"
_PASSIVE_RX = re.compile(r"(?i)\b" + _PASSIVE_TAIL)
# T-328 L2: `_PASSIVE_RX.finditer` tried every start inside a long `[\w'-]` token and rescanned it each time (x'liability' chain, 2 s on
# 30 KB). A start inside a token cannot succeed where the earliest valid start of that token fails (same words after it), so only
# token starts are tried: after a non-token character, with any leading ' or - consumed up to the first \b. `_passive_matches` adds the
# one start the old scan could use mid-token, the search position right after the previous match.
_PASSIVE_FAST = re.compile(r"(?i)(?<![\w'-])['-]*(?P<g>\b" + _PASSIVE_TAIL + ")")
_TOKEN_CH = re.compile(r"[\w'-]")


def _passive_matches(text: str):
    """(group 0, group `s`) of each `_PASSIVE_RX` match in `text`, in order; the same sequence as `_PASSIVE_RX.finditer`."""
    pos = 0
    while pos <= len(text):
        m = _PASSIVE_RX.match(text, pos) if pos and _TOKEN_CH.match(text, pos - 1) else None
        if m is not None:
            g0, s, end = m.group(0), m.group("s"), m.end()
        else:
            f = _PASSIVE_FAST.search(text, pos)
            if f is None:
                return
            g0, s, end = f.group("g"), f.group("s"), f.end()
        yield g0, s
        pos = max(end, pos + 1)


_ADDED_CUES = (
    ("clause", re.compile(r"(?i)\bin\s+order\s+to\b(?P<c>[^.;:!?\n]{0,80})")),
    ("clause", re.compile(r"(?i)\bso\s+that\b(?P<c>[^.;:!?\n]{0,80})")),
    ("clause", re.compile(r"(?i)\bto\s+(?P<v>" + _PURPOSE_VERB + r")\b(?P<c>[^.;:!?\n]{0,80})")),
    ("cue", re.compile(r"(?i)\b(?:feed|feeds|fed|feeding)\s+(?:in)?to\b")),
    ("cue", re.compile(r"(?i)\b(?:can|could|may|will|you\s+can|clients?\s+can)\s+(?:safely\s+|fully\s+)?(?:rely|depend|count)\s+(?:up)?on\b")),
    ("cue", re.compile(r"(?i)\b(?:key|main|principal|biggest|major)\s+risks?\b")),
    ("cue", re.compile(r"(?i)\b(?:if|whenever|should)\s+(?:a|an|the|any)\s+(?:\w+\s+){0,2}?(?P<subj>target|kpi|sla|standard|deadline|threshold)s?"
                       r"\s+(?:(?:is|are|was|were|has\s+been|have\s+been)\s+)?(?P<out>missed|not\s+met|breached|exceeded|failed|fails)\b")),
    ("passive", _PASSIVE_RX),   # T-329: one source of truth; the loop runs `_passive_matches`, which is equivalent to this regex
)
_SYNONYMS = {"rely": {"rely", "reliance", "reliant", "reliable", "depend", "dependable"},
             "feed": {"feed", "fed", "inform"},
             "risk": {"risk", "hazard", "threat"},
             "miss": {"miss"}, "breach": {"breach"}, "exceed": {"exceed"}, "fail": {"fail", "failure"}, "met": {"met", "meet"}}
_OUTCOME_STEM = {"missed": "miss", "not met": "met", "breached": "breach", "exceeded": "exceed", "failed": "fail", "fails": "fail"}
REVIEW_WINDOW = 30   # "<subject> is reviewed": the subject must stand within this many words before a form of "review" (T-239)


def _stem(w: str) -> str:
    """Light stemmer, the same on both sides: ensure, ensures, ensured, ensuring all give "ensur"; reduces and reduce give
    "reduc". T-241: -es after s, x, ch, sh, u is dropped whole (statuses -> status, buses -> bus, uses -> us, use -> us) and a
    final -s after u, i or s is kept (status, bus, analysis stay whole, not statu or bu)."""
    w = w.casefold().replace("'s", "")
    if re.search(r"(?:ss|x|ch|sh|u)es$", w) and len(w) > 4:
        w = w[:-2]
    elif w.endswith("ies") and len(w) > 4:
        w = w[:-3] + "y"
    else:
        for suf in ("ing", "ied", "ed", "s"):
            if w.endswith(suf) and len(w) - len(suf) >= 3 and not (suf == "s" and w.endswith(("ss", "us", "is"))):
                w = w[:-len(suf)] + ("y" if suf == "ied" else "")
                break
    return w[:-1] if w.endswith("e") and len(w) > 2 else w


def _content_stems(text: str) -> list[str]:
    return [_stem(w) for w in match_tokens(text) if w.casefold() not in _STOP and len(w) > 1 and not re.fullmatch(r"[\d£%.,]+", w)]


def _cue_stems(match: re.Match, kind: str) -> list[str]:
    """The stems that must be in the evidence for the cue to be backed."""
    if kind == "clause":
        return _content_stems((match.groupdict().get("v") or "") + " " + (match.group("c") or ""))
    m = match.group(0)
    if re.search(r"(?i)feed|fed", m):
        return ["feed"]
    if re.search(r"(?i)rely|depend|count", m):
        return ["rely"]
    if re.search(r"(?i)risk", m):
        return ["risk"]
    g = match.groupdict()
    return [_OUTCOME_STEM[re.sub(r"\s+", " ", g["out"].casefold())], _stem(g["subj"])]


def _present(stem: str, have: set[str]) -> bool:
    return stem in have or bool({_stem(x) for x in _SYNONYMS.get(stem, ())} & have)


def added_purpose_missing(span: str, evidence: str, level: int = 3) -> list[str]:
    """Cues of the span (purpose, mechanism, trigger, interpretation, T-241 wider verbs and use cues, absolutes) whose words
    the evidence does not hold. Empty when every cue is backed. `evidence` is the joined cited passages. `level` 1 = the
    T-239 cue list only (replay baseline), 2 = T-241 cues as well, 3 = T-242 negative-count check and tighter row backing."""
    text = _cite.strip_cites(strip_marks(span)).replace("*", "").replace("_", " ")
    toks = [_stem(w) for w in match_tokens(evidence)]
    have = set(toks)
    out = []
    for kind, rx, *extra in _ADDED_CUES + (_WIDE_CUES if level >= 2 else ()):
        rxkeys = extra[0] if extra else ()
        if kind == "passive":
            backed = None   # T-329: stems standing within REVIEW_WINDOW tokens before any "review"; built once per call, not per match
            for g0, s in _passive_matches(text):
                subj = [x for x in _content_stems(s)][-1:]
                if subj:
                    if backed is None:
                        backed = set()
                        for i, t in enumerate(toks):
                            if t == "review":
                                backed.update(toks[max(0, i - REVIEW_WINDOW):i])
                    if subj[0] not in backed:
                        out.append(g0.strip())
            continue
        for m in rx.finditer(text):
            if kind == "keyed":
                if not _evidence_words(have, rxkeys):
                    out.append(m.group(0).strip())
                continue
            missing = [s for s in _cue_stems(m, kind) if not _present(s, have)]
            if missing:
                out.append(m.group(0).strip())
    if level >= 2:
        out += absolute_missing(text, toks, evidence, level)
    if level >= 3:
        out += partial_count_missing(text, evidence)
    return out


# ---- T-326: purpose phrases the T-239/T-241 cue lists miss (rule 3b, after added_purpose_missing; only ever downgrades). ----
# (a) a clause-final `for <1-7 words>` (T-327: was 1-3; also `for the purpose(s) of <tail>`) whose first word is no determiner, when a stem of it is in no cited passage ("... for operational cover");
# (b) `to review|record|track|oversee|check|assess|report ...` whose clause stems are not in the quote's own row or sentence (not the whole passage).
_FOR_TAIL = re.compile(r"(?i)\bfor\s+(?:the\s+purposes?\s+of\s+(?:(?:the|a|an|our|your|their|its|this|that|these|those|each|every|all|any)\s+)*)?(?!(?:the|a|an|each|every|all|any|our|your|their|its|this|that|these|those|example|instance|"
                       r"which|whom|who|us|you|them|it|both|more|one|two|three|four|five|six|seven|eight|nine|ten|\d)\b)(?P<c>[a-z][\w-]*(?:\s+[a-z][\w-]*){0,6})\s*(?=[.;:!?,]|$|\[)")
_TO_VERB = re.compile(r"(?i)\bto\s+(?:review|record|track|oversee|check|assess|report|log|audit|measure|inspect|monitor)\b(?P<c>[^.;:!?\n]{0,60})")
# a `for` tail that is a duration, not a purpose: a time unit alone or after a quantifier; these words are also dropped before the stem test
_FOR_QUANT = frozenset("many several few some nearly almost over around about approximately up more less least at eleven twelve "
                       "fifteen twenty thirty forty fifty hundred".split())
_FOR_TIME = frozenset("second seconds minute minutes hour hours day days week weeks fortnight month months quarter quarters year "
                      "years decade decades shift shifts".split())
# scope words ("for security contracts", "for guarding roles") are dropped before the stem test; the other words of the tail are still tested
_FOR_SCOPE = frozenset("contract contracts role roles site sites service services client clients customer customers staff building "
                       "buildings premises lot lots council councils school schools".split())
# a tail longer than a noun phrase runs into the next clause ("for grounds crews are held every Monday", "for nesting before work
# proceeds"): it is cut at the first verb or subordinator, and only the words before it are tested
_FOR_CUT = frozenset("is are was were be been being will shall would can could may might must has have had do does did before after until "
                     "when whenever while if because unless once where which who whose that than so as but then".split())
# an offer to discuss ("happy to review", "willing to report") is not a claimed mechanism
_OFFER_BEFORE = re.compile(r"(?i)\b(?:happy|pleased|willing|glad|welcome|delighted)\s*$")


_PPM_WORD = re.compile(r"[^\W_]+(?:[-'.,][^\W_]+)*")


_COMPOUND_MODIFIER_HEAD = frozenset("wide based led related specific level".split())
# T-330: gradable or positional modifier parts of a compound that need no backing ("short-notice", "low-cost", "multi-site")
_COMPOUND_FREE_MODIFIER = frozenset("short low high long full part fast quick round same next all multi cross pre post non self".split())
# T-330: a leading subordinator after `for` is no purpose noun ("for if staff are absent", "for whenever ..."); the words after it are tested
_FOR_SUBORD = frozenset("when whenever if where once after before until while unless".split())
# T-330: `for X, Y and Z` / `for X, Y or Z`: the items after the first (each up to 2 words, so a short verb clause after "and" is mostly not mistaken for an item), to the end of the sentence
# T-331: items of up to 3 words; the list ends at sentence punctuation, `[`, end of text, or a comma before a subordinator / `as` / `which` ("..., reuse and repair, as set out in our policy")
_FOR_LIST = re.compile(r"(?i)(?P<r>(?:\s*,\s*[a-z][\w-]*(?:\s+[a-z][\w-]*){0,2}){0,8}\s*,?\s*\b(?:and|or)\s+[a-z][\w-]*(?:\s+[a-z][\w-]*){0,2})\s*"
                       r"(?=[.;:!?]|$|\[|,\s*(?:as|which|who|whose|so|but|while|whilst|because|since|where|when|whenever|if|unless|although|though|once|that|such|including|e\.g|i\.e)\b)")
# T-330 review C2: a generic activity noun ending a list item ("right-to-work checks") adds no purpose when the words before it are backed
_FOR_GENERIC = frozenset("checks administration management support duties tasks work processing reporting".split())
_FOR_LIST_SPLIT = re.compile(r"(?i)\s*,\s*(?:(?:and|or)\s+)?|\s+(?:and|or)\s+")
# T-331: a finite verb after the first word of a list item marks a clause ("and staff are trained"); a subject pronoun opens one ("or we hire locally")
_FOR_FINITE = frozenset("is are was were be been being will shall would can could may might must has have had do does did".split())
_FOR_PRON = frozenset("we they he she i it you there".split())
# T-331 round 2: only these trailing adverbs are stripped from a list item (a capitalised word is never one: "export to Italy")
_FOR_ADVERB = frozenset("daily weekly monthly annually quarterly yearly hourly nightly fortnightly regularly routinely promptly "
                        "quickly locally centrally".split())
# a bare verb ending a 3-word piece with an adverb marks a clause ("crews collect weekly"), not a noun phrase ("emergency cover daily")
# rarely a noun: a plural -s subject is enough ("drivers collect weekly")
_FOR_BARE_VERB_RARE = frozenset("collect deliver inspect attend refill restock send run".split())
# often a noun ("sales review monthly", "systems audit quarterly"): needs a pronoun, staff/team/crew/people or an agent plural
_FOR_BARE_VERB_NOUN = frozenset("audit review report visit hire clean train brief return pay patrol meet".split())
_FOR_BARE_VERB = _FOR_BARE_VERB_RARE | _FOR_BARE_VERB_NOUN
_FOR_AGENT_PL = frozenset("crews teams officers operatives".split())
# -ers/-ors/-ists plurals that are things, not people: not an agent subject ("orders review monthly" is a noun phrase)
_FOR_NON_AGENT_PL = frozenset("orders ledgers registers transfers rosters checklists floors corridors filters containers papers letters "
                              "numbers meters counters doors lists folders".split())
# a leading article, possessive or quantifier is stripped from a list item and the rest is tested; subject pronouns still open a clause
_FOR_STRIP = frozenset("the a an each every all any our your their its this that these those both".split())
_FOR_DET = frozenset("the a an each every all any our your their its this that these those which whom who us you them it both".split())


def _unbacked_stems(text: str, have: set[str]) -> bool:
    """True when a content word of `text` is not backed by `have`. A hyphenated compound needs every part backed, except a modifier
    part (not the last) from `_COMPOUND_FREE_MODIFIER`: "short-notice" and "low-cost" pass when "notice" / "cost" is in `have`;
    "emergency-cover", "VIP-cover", "cost-saving" and "site-theft" flag even when the head or the modifier is. For a suffix like -wide,
    -based, -led, -related, -specific, -level the suffix is dropped and the parts before it are tested the same way, but an
    all-unbacked set flags and one backed part is enough."""
    for w in _PPM_WORD.findall(text):
        if "-" in w:
            raw = w.lower().split("-")
            if len(raw) > 1 and raw[-1] in _COMPOUND_MODIFIER_HEAD:
                parts = _content_stems(" ".join(raw[:-1]))
                if parts and not any(_present(x, have) for x in parts):
                    return True
                continue
            for i, part in enumerate(raw):
                if i < len(raw) - 1 and part in _COMPOUND_FREE_MODIFIER:
                    continue
                if any(not _present(x, have) for x in _content_stems(part)):
                    return True
        elif any(not _present(x, have) for x in _content_stems(w)):
            return True
    return False


def _list_item(raw: list[str]) -> list[str]:
    """T-330/T-331: the words (lower-cased) of a list item that are tested, or [] when the item is a clause rather than a noun phrase.
    `raw` keeps the original case: a capitalised `IT` is the acronym, not the pronoun, and a capitalised word is never an adverb."""
    k = 0
    while k < len(raw) and raw[k].lower() in _FOR_STRIP:
        k += 1   # "and the pension scheme", "or any emergency call-outs": the determiner goes, the noun phrase is tested
    raw = raw[k:]
    if not raw:
        return []
    iw = [w.lower() for w in raw]
    acronym_it = raw[0] == "IT" and len(raw) > 1
    if not acronym_it and (iw[0] in _FOR_PRON or iw[0] in _FOR_DET):
        return []
    if iw[0] in _FOR_CUT:
        return []   # a subject pronoun or cut word opens a new clause
    cut = next((j for j, w in enumerate(iw) if w in _FOR_CUT), None)
    if cut is not None:
        if iw[cut] in _FOR_FINITE:
            return []   # "staff are trained": a clause
        iw, raw = iw[:cut], raw[:cut]   # "repair as needed": the purpose noun before the subordinator is tested
    if len(iw) > 1 and iw[-1] in _FOR_ADVERB and raw[-1] == iw[-1]:
        iw = iw[:-1]   # "emergency cover daily", "reporting weekly": only the adverb goes
        subj = iw[-2] if len(iw) > 1 else ""
        if (len(iw) > 1 and iw[-1] in _FOR_BARE_VERB
                and (subj in _FOR_PRON
                     or (iw[-1] in _FOR_BARE_VERB_RARE
                         and (subj in ("staff", "team", "crew", "people") or (subj.endswith("s") and not subj.endswith("ss"))))
                     or (iw[-1] in _FOR_BARE_VERB_NOUN and subj not in _FOR_NON_AGENT_PL
                         and (subj.endswith(("ers", "ors", "ists")) or subj in _FOR_AGENT_PL)))):
            return []   # "crews collect weekly": a short verb clause (subject + verb), the adverb was its tail; "pension review annually" stays a noun phrase
    if len(iw) > 1 and iw[-1] in _FOR_GENERIC and not acronym_it:   # `IT` is a stopword once lower-cased, so `IT support` keeps `support`
        # a generic activity noun adds no purpose, but only when a backed non-scope word remains before it:
        # "right-to-work checks" passes, "site management" / "staff support" keep the noun and are tested
        if any(w not in _FOR_SCOPE and w not in _FOR_TIME and w not in _FOR_QUANT for w in iw[:-1]):
            iw = iw[:-1]
    return iw


def purpose_phrase_missing(span: str, evidence: str, scope: str) -> list[str]:
    """Purpose phrases of the span the cited passages do not back: (a) a clause-final `for <1-7 words>` (or `for the purpose(s) of <tail>`; cut at the first verb or
    subordinator after the first word) with a stem in no cited passage, (b) a `to <review-like verb> ...` clause with a stem outside `scope` (the quote's own row or sentence; the whole
    evidence when no scope is found). Durations ("for twelve months", "for many years") and offers ("happy to review") are skipped;
    scope and time words ("contracts", "shifts") are dropped from a tail before its other words are tested. Empty when every phrase is backed. Additive: it can only turn `supported` into `unsupported`."""
    text = _cite.strip_cites(strip_marks(span)).replace("*", "").replace("_", " ").strip()
    have = {_stem(w) for w in match_tokens(evidence)}
    sc = {_stem(w) for w in match_tokens(scope)} if scope else have
    out = []
    last_end = 0   # T-330 review C1: a tail inside a list already consumed is not rescanned (keeps the rule linear)
    for m in _FOR_TAIL.finditer(text):
        if m.start() < last_end:
            continue
        first, *more = _FOR_LIST_SPLIT.split(m.group("c"))
        items = [first.lower().split()]
        lm = _FOR_LIST.match(text, m.end())
        if lm:   # T-330: `for resale, reuse and repair`: every list item is tested, not only the first
            last_end = lm.end()
            more += _FOR_LIST_SPLIT.split(lm.group("r").strip(" ,"))
        for it in more:   # T-331: items after an `and`/`or` inside the tail itself ("for resale and crews collect weekly") get the same item filter
            iw = _list_item(it.split())
            if iw:
                items.append(iw)
        bad = False
        for words in items:
            for i, w in enumerate(words):
                if i >= 1 and w in _FOR_CUT:   # a leading subordinator ("for when emergencies arise") is part of the purpose, tested
                    words = words[:i]
                    break
            if words and words[0] in _FOR_SUBORD:
                words = words[1:]   # T-330: the conjunction itself is no purpose noun; what follows it is tested
                for i, w in enumerate(words):
                    if w in _FOR_CUT:
                        words = words[:i]
                        break
            if not words:
                continue
            if words[-1] in _FOR_TIME and (len(words) == 1 or words[0] in _FOR_QUANT):
                continue   # a duration ("for twelve months", "for many years")
            rest = " ".join(w for w in words if w not in _FOR_SCOPE and w not in _FOR_TIME and w not in _FOR_QUANT)
            if _unbacked_stems(rest, have):
                bad = True
                break
        if bad:
            out.append((m.group(0) + (lm.group(0) if lm else "")).strip())
    for m in _TO_VERB.finditer(text):
        if _OFFER_BEFORE.search(text, max(0, m.start() - 40), m.start()):
            continue
        # T-327: the whole clause (bounded by the 60-char window in _TO_VERB), not only the part before the first comma or "and"
        if _unbacked_stems(m.group("c"), sc):
            out.append(m.group(0).strip())
    return out


# ---- T-241: wider cues, same rule as 3b (a cue flags only when its words are in no cited passage). ----
# Tuned on the L2 qa sheet rows 1-50 only: "maintain", "support", "identify", "help" and similar weak verbs after "to" flagged claims the
# qa accepted (a stock phrase such as "to support career progression"), so they are kept out of the "to <verb>" cue; they still count
# after "so as to", "aimed at" and "which allows/enables".
_WIDE_VERB = (r"manage|avoid|correct|monitor|improve|minimi[sz]e|maximi[sz]e|mitigate|speed\s+up|lower|boost|strengthen|enhance|detect")
_WIDE_CUES = (
    ("clause", re.compile(r"(?i)\bto\s+(?P<v>" + _WIDE_VERB + r")\b(?P<c>[^.;:!?\n]{0,80})")),
    ("clause", re.compile(r"(?i)\bso\s+as\s+to\b(?P<c>[^.;:!?\n]{0,80})")),
    ("clause", re.compile(r"(?i)\baimed\s+at\b(?P<c>[^.;:!?\n]{0,80})")),
    ("clause", re.compile(r"(?i)\bwhich\s+(?P<v>allows?|enables?|helps?|lets?|ensures?)\b(?P<c>[^.;:!?\n]{0,80})")),
    ("clause", re.compile(r"(?i)\b(?:allowing|enabling)\s+(?:us|staff|managers?|the\s+\w+|our\s+\w+)\s+to\b(?P<c>[^.;:!?\n]{0,80})")),
    ("clause", re.compile(r"(?i)\bused\s+(?:to|for)\b(?P<c>[^.;:!?\n]{0,80})")),
    ("keyed", re.compile(r"(?i)\b(?:inform|informs|informed|informing)\b"), ("inform", "feed", "fed")),
    ("keyed", re.compile(r"(?i)\b(?:linked|links?|tied)\s+(?:in)?to\b"), ("link", "tie", "connect", "relat", "correspond")),
    ("keyed", re.compile(r"(?i)\bcompiled\s+(?:monthly|weekly|daily|quarterly|annually|yearly|each|every)\b"),
     ("compil", "produc", "prepar", "report", "generat", "issu", "summaris", "summariz", "collat")),
)


def _evidence_words(have: set[str], keys) -> bool:
    return bool({_stem(k) for k in keys} & have)


# absolute cue. Equivalents in the evidence; negative absolutes need a negator next to the noun.
_POS_EQUIV = frozenset("all every each always entire whole throughout everyone everything".split())
_NEG_EQUIV = frozenset("no none nobody never without neither nor zero 0".split())
_QUOTED = re.compile(r"\"[^\"]{1,200}\"|\u201c[^\u201d]{1,200}\u201d")
_ABS_TIME = frozenset("month months year years week weeks day days quarter quarters hour hours time january february march april may "
                      "june july august september october november december other fortnight".split())
_ABS = re.compile(r"(?i)\b(?P<w>always|never|none|nobody|no\s+one|all|every|each|no\s+(?:\w+\s+)?\w+(?=\s+(?:is|are|will\s+be|goes|gets|works|remains?|left)\b))\b")
_ABS_SKIP_BEFORE = re.compile(r"(?i)(?:at|above|after|in|of|not\s+at|first\s+of)\s*$")
_FILL = frozenset("of the our its these those your their my a an".split())


def _near_negator(toks: list[str], anchor: str, k: int = 8) -> bool:
    neg = {_stem(x) for x in _NEG_EQUIV}
    return any(t == anchor and neg & set(toks[max(0, i - k):i + k + 1]) for i, t in enumerate(toks))


def _near_positive(toks: list[str], anchor: str | None, k: int = 10) -> bool:
    pos = {_stem(x) for x in _POS_EQUIV}
    if anchor is None:
        return bool(pos & set(toks))
    return any(t == anchor and pos & set(toks[max(0, i - k):i + k + 1]) for i, t in enumerate(toks))


_FULL_COUNT = re.compile(r"\b(\d+)\s*/\s*\1\b|\b(\d+)\s+of\s+\2\b|\b100\s*%", re.I)
_NUM_WORDS = frozenset("a an one two three four five six seven eight nine ten eleven twelve few couple several other".split())
_WIN = 120   # characters of the claim read after an absolute: the scan stays linear in the span


def _complete_marks(toks: list[str], evidence: str | None) -> list[str]:
    """A full count in the evidence ("16 of 16", "102 / 102", "100%") says "all": an `all` token goes beside it. Works on the raw
    text, because match_tokens drops the "/"."""
    if not evidence or not _FULL_COUNT.search(evidence):
        return toks
    res = []
    for i, t in enumerate(toks):
        res.append(t)
        if (t == "100" and toks[i + 1:i + 2] == ["%"]) or (t.isdigit() and toks[i + 1:i + 3] == ["of", t]) or \
                (t.isdigit() and toks[i + 1:i + 2] == [t]):
            res.append("all")
    return res


_PARTIAL = re.compile(r"(?<![\d./])(\d+)\s*(?:/|\s+of\s+(?:the\s+|our\s+|all\s+)?|\s+out\s+of\s+(?:the\s+|our\s+|all\s+)?)\s*(\d+)(?![\d/])|(?<![\d.])(\d+(?:\.\d+)?)\s*%", re.I)


def partial_counts(unit: str) -> list[str]:
    """Partial counts in a text: n/m, n of m, n out of m with n < m, or a percentage below 100. Returned as written, normalised."""
    out = []
    # T-293: a financial year is no count ("2025/2026", "FY24/25", "2025/26"): not "2025 of 2026" or "24 of 25"
    unit = re.sub(r"(?i)\bFY\s?\d\d\s*/\s*\d\d\b", " ", _blank_fy(unit))
    for m in _PARTIAL.finditer(unit):
        if m.group(3) is not None:
            if float(m.group(3)) < 100:
                out.append(m.group(3) + "%")
        elif int(m.group(1)) < int(m.group(2)):
            out.append(f"{m.group(1)} / {m.group(2)}")
    return out


_SEP_ROW = re.compile(r"[\s|:\-]+")   # a markdown separator row (|---|:--:|); also matches a unit of pipes and spaces only ("| | |")


def _header_unit(origin: int, all_units: list[str]) -> str | None:
    """The header unit of the table row `all_units[origin]` (see `_header_cells`), or None."""
    for j in range(min(origin, len(all_units)) - 1, -1, -1):
        if all_units[j].count("|") < 2:
            break
        if _SEP_ROW.fullmatch(all_units[j].strip()):
            return all_units[j - 1] if j > 0 and all_units[j - 1].count("|") >= 2 else None
        if not re.search(r"\d", all_units[j]):
            return all_units[j]
    return None


def _header_cells(origin: int, all_units: list[str], width: int) -> list[str]:
    """The header cells of the table row `all_units[origin]`: the nearest earlier unit with no digit, or the unit before a markdown
    separator row (T-293d: even when a collapsed passage glued a title line with digits to it). A header wider than the row is
    trimmed from the left only when the dropped cells hold a digit or a '#' (a glued title); otherwise it is returned as is and
    the caller's width check fails. [] when no header is found (stops at the first unit with no pipe)."""
    header = _header_unit(origin, all_units)
    hcells = [c for c in header.split("|") if c.strip()] if header else []
    if len(hcells) > width and re.search(r"[\d#]", " ".join(hcells[:len(hcells) - width])):
        hcells = hcells[-width:]
    return hcells


def _row_partials(unit: str, origin: int, all_units: list[str], claim_stems: set[str], claim_text: tuple = ()) -> list[str]:
    """T-293b: partial counts of `unit`, compared within the same quantity. In a table row whose header row is the nearest earlier
    unit with no digit, a partial count in a cell counts only when that column's header shares a content word with the claim and is
    not a score/target/average column (_PERF): an audit score of 93.1% beside "100% of scheduled shifts" is another quantity. A row
    with no header, a header of another width, or a unit with no '|' is read whole, as before."""
    if unit.count("|") < 2:
        return partial_counts(unit)
    cells = [c for c in unit.split("|") if c.strip()]
    hcells = _header_cells(origin, all_units, len(cells))
    if len(hcells) != len(cells):
        return partial_counts(unit)
    hs = [{_stem(w) for w in match_tokens(h)} & claim_stems for h in hcells]
    # relief only when another column gives a FULL count under a header about the claim, and the partial column is a score/target/
    # average column the claim shares no word with and does not mention ("Audit score": 93.1% beside "Scheduled shifts": 100%).
    # Anything else (shared word, synonym, a claim that itself says "within target") reads the row whole, as before.
    full_cols = [i for i, c in enumerate(cells) if _FULL_COUNT.search(c) and hs[i]]
    if not full_cols or _PERF.search(" ".join(claim_text)):
        return partial_counts(unit)
    # R1-H2: the claim may add nothing beyond the full-count column: every claim word except the row label and generic words is in that
    # column's header ("completed punctually" / "on time" against a "Punctuality score" column adds words, so the row is read whole)
    label = {_stem(w) for w in re.findall(r"\b[A-Z][\w'-]*", cells[0])}   # R2-L1: only capitalised label words (names) are exempt
    full_h = set().union(*({_stem(w) for w in match_tokens(hcells[i])} for i in full_cols))
    raw = set(_content_stems(" ".join(claim_text))) - {_stem(x) for x in _POS_EQUIV | _NEG_EQUIV}
    if (raw - label - (_GENERIC - {_stem(x) for x in _ABS_TIME})) - full_h:
        return partial_counts(unit)
    out: list[str] = []
    for cell, h, shared in zip(cells, hcells, hs):
        pc = partial_counts(cell)
        if pc and not (_PERF.search(h) and not shared):
            out.extend(pc)
    return out


def _row_backed(claim_stems: set[str], evidence: str, level: int = 3) -> bool:
    """An equivalent of "all" (the word, or a full count) inside one table row or sentence of the evidence that also shares a content
    word with the claim: "| Induction | All 102 | 102 / 102 | 100% |" backs "All operatives receive induction"."""
    pos = {_stem(x) for x in _POS_EQUIV}
    for unit in _units(evidence):
        ts = [_stem(w) for w in match_tokens(unit)]
        if level >= 3 and partial_counts(unit):
            continue   # T-242: a row or sentence with a partial count never backs "all"
        if (pos & set(ts) or _FULL_COUNT.search(unit)) and claim_stems & set(ts):
            return True
    return False


# T-242: negative-count check. An absolute in the claim is unsupported when a table row or sentence of the cited evidence that shares
# a content word with the claim gives a partial count (76/78, 76 of 78, 98 out of 102, 97%).
_ABS_ANY = re.compile(r"(?i)\b(?P<w>all|every|each|everyone|everybody|everything|none|nobody|no\s+one|the\s+whole|without\s+exception|"
                      r"fully|complete|completed|completely|100\s*%)(?!\w)|(?<=\s)100\s*%")
_GENERIC = frozenset(_stem(x) for x in "staff employee employees people person complete completed completely required fully whole "
                     "exception everyone everybody everything site sites per our we work working".split()) | frozenset(_stem(x) for x in _ABS_TIME)


_PERF = re.compile(r"(?i)\b(?:scores?|targets?|averages?|within|inside|against|by\s+volume|spend|savings?|discount)\b")


def _has_absolute(text: str) -> bool:
    for m in _ABS_ANY.finditer(text):
        w = re.sub(r"\s+", " ", m.group("w").casefold()) if m.group("w") else "100%"
        if w in ("all", "every", "each") and _ABS_SKIP_BEFORE.search(text[max(0, m.start() - 16):m.start()]):
            continue
        if w in ("every", "each"):
            nxt = [x for x in match_tokens(text[m.end():m.end() + 60])[:2]]
            if nxt and (re.fullmatch(r"[\d\u00a3%.,]+", nxt[0]) or nxt[0].casefold() in _NUM_WORDS | _ABS_TIME):
                continue
        if w in ("complete", "completed") and not re.search(r"(?i)\b(?:all|every|each|everyone|everybody|by\s+all)\b|\b(?:was|were|is|are|been)\s+(?:fully\s+)?completed?\b|\bcomplete\s+(?:and|in)\b",
                                                          text):
            continue
        return True
    return False


PARTIAL_PREFIX = "all/complete claimed but the evidence gives a partial count "


def _full_sibling(claim_stems: set[str], clause: str, evidence_clauses: list[str]) -> bool:
    """T-244: `clause` (a partial count) shares with the claim only words that other clauses of its sentence or row also hold (the
    subject: "1 of 3 bin complaints escalated" beside "Complaints: 3 received"), and another clause of that sentence says "all" or
    gives a full count AND holds a claim word that `clause` lacks (the predicate): "all 3 resolved within 5 days" backs "All
    complaints were resolved within 5 days". A partial clause that holds a claim word of its own ("30 of 32 hold first aid" for a
    claim about induction and first aid) does not give way."""
    own = {_stem(w) for w in match_tokens(clause)}
    others = [{_stem(w) for w in match_tokens(c)} for c in evidence_clauses if c != clause]
    shared = claim_stems & own
    if not shared or not all(any(t in o for o in others) for t in shared):
        return False
    pos = {_stem(x) for x in _POS_EQUIV}
    for c, o in zip([c for c in evidence_clauses if c != clause], others):
        if (pos & o or _FULL_COUNT.search(c)) and not partial_counts(c) and (claim_stems & o) - own:
            return True
    return False


def partial_count_missing(text: str, evidence: str | None) -> list[str]:
    """T-242: reasons (naming the partial count) when `text` makes an absolute claim and a cited evidence unit that shares a content
    word with it gives n of m with n < m or a percentage below 100. Words that most units share (staff, site) and the absolute words
    themselves do not count as shared. A claim that states the partial figure itself is fine."""
    if not evidence or not _has_absolute(text):
        return []
    text = _QUOTED.sub(" ", text)
    # clauses: a unit cut at ";" so a count only meets words of its own clause; performance figures (a score, a rate against a target
    # or a time limit: "resolved 94% inside 5 working days") are not coverage counts and are skipped
    raw = [(i, c) for i, u in enumerate(_units(evidence)) for c in re.split(r";\s+|(?<=[.!?])\s+(?=\d)", u) if c.strip()]
    units = [c for _, c in raw if not _PERF.search(c)]
    origin = [i for i, c in raw if not _PERF.search(c)]
    all_units = _units(evidence)
    unit_stems = [set(_stem(w) for w in match_tokens(u)) for u in units]
    common = {t for t in set().union(*unit_stems) if sum(t in s for s in unit_stems) * 3 > len(units)} if len(units) >= 6 else set()
    claim_stems = set(_content_stems(text)) - {_stem(x) for x in _POS_EQUIV | _NEG_EQUIV} - _GENERIC - common
    claim_nums = set(re.findall(r"\d+(?:\.\d+)?", text))
    # the best-matching clause(s) decide (ties count): "cleaning staff completed manual handling" is about the manual handling row,
    # not the COSHH row; "All 40 operatives hold a licence; 25% of operatives are women" is backed by its first clause. A best clause
    # that says "all" (word or full count) while no tied best clause has a partial count backs it.
    # Candidates are clauses sharing a word with a conjunct that carries the absolute ("All supervisors", "a 100% tariff"), else
    # "Our office and depot ... 100% tariff" would meet an unrelated "61% of office ..." line through the bare word "office". They are
    # ranked by overlap with those conjuncts first (so a second clause without the absolute cannot pick the row: "All cleaning staff
    # completed manual handling and cleaning staff also attend COSHH refreshers", T-242 C3), and by overlap with the whole claim to
    # break ties, so the shared predicate counts: "All cleaning and grounds staff completed manual handling" matches the manual
    # handling row (78/78), not the COSHH row (76/78) that shares only "cleaning, grounds" (T-242 C2). A carrying conjunct with only
    # generic words ("All staff, including cleaners, ...") falls back to the whole claim.
    conjuncts = re.split(r"\band\b|\bbut\b|\bwhile\b|[,;]", text)
    carrying = [x for x in conjuncts if _has_absolute(x)] or [text]
    anchor = set().union(*(set(_content_stems(c)) for c in carrying)) & claim_stems or claim_stems
    scored = [(k, (len(anchor & ts), len(claim_stems & ts)), unit, ts) for k, (unit, ts) in enumerate(zip(units, unit_stems)) if anchor & ts]
    best = max((n for _, n, _, _ in scored), default=(0, 0))
    out = []
    for k, n, unit, ts in scored:
        if n != best:
            continue
        counts = _row_partials(unit, origin[k], all_units, claim_stems, (text,))
        if any(set(re.findall(r"\d+(?:\.\d+)?", c)) <= claim_nums for c in counts):
            continue   # the claim states the partial count itself
        if counts and _full_sibling(claim_stems, unit, evidence_clauses=[c for o, c in raw if o == origin[k]]):
            continue   # T-244: the partial count is about something else; a sibling clause gives a full count for the claim's predicate
        out.extend(f"{PARTIAL_PREFIX}{c} ({', '.join(sorted(claim_stems & ts))})" for c in counts)
    return out[:1]


class _AbsCtx:
    """T-329 (M4): per-call lookups for `absolute_missing`, so each absolute costs O(window), not O(evidence). The evidence tokens are
    indexed once (stem -> positions) and each answer that depends only on (anchor) or on the whole call is memoised. Same answers as
    `_near_positive` / `_near_negator` / `_row_backed`, which recomputed them for every absolute."""

    def __init__(self, toks: list[str], claim_stems: set[str], evidence: str | None, level: int):
        self.toks, self.claim_stems, self.evidence, self.level = toks, claim_stems, evidence, level
        self.pos = {_stem(x) for x in _POS_EQUIV}
        self.neg = {_stem(x) for x in _NEG_EQUIV}
        self.tokset = set(toks)
        self.index: dict[str, list[int]] = {}
        for i, t in enumerate(toks):
            self.index.setdefault(t, []).append(i)
        # NOTE (T-330): the memo key (anchor, key) is valid only because near_positive / near_negator use fixed windows (10 / 8).
        # If near_negator ever takes a window size, that size MUST become part of this key, or answers leak across sizes.
        self._near: dict[tuple[str, bool], bool] = {}
        self._row: bool | None = None

    def _anchored(self, anchor: str, words: set[str], k: int, key: bool) -> bool:
        hit = self._near.get((anchor, key))
        if hit is None:
            toks = self.toks
            hit = any(words & set(toks[max(0, i - k):i + k + 1]) for i in self.index.get(anchor, ()))
            self._near[(anchor, key)] = hit
        return hit

    def near_positive(self, anchor: str | None) -> bool:
        if anchor is None:
            return bool(self.pos & self.tokset)
        return self._anchored(anchor, self.pos, 10, True)

    def near_negator(self, anchor: str) -> bool:
        return self._anchored(anchor, self.neg, 8, False)

    def row_backed(self) -> bool:
        if self._row is None:
            self._row = bool(self.evidence) and _row_backed(self.claim_stems, self.evidence, self.level)
        return self._row


def absolute_missing(text: str, toks: list[str], evidence: str | None = None, level: int = 3) -> list[str]:
    """T-241: an absolute in the claim (all, every, each, always, never, none, no one, no <noun> is ...) with no equivalent in the
    cited passages. Quoted phrases of the claim are ignored; "at all", "after all", "each January", "every 6 months" and "every six
    months" are not absolutes. Positive absolutes are backed by an equivalent (a word or a full count) within 10 words of the
    claim's noun, or in a table row or sentence of the evidence that shares a content word with the claim ("always": the word or
    an equivalent anywhere); negative absolutes need a negator within 8 words of the noun (or never / none anywhere). Linear:
    each match reads a bounded window of the claim, and the evidence lookups are indexed and memoised per call (T-329)."""
    text = _QUOTED.sub(" ", text)
    toks = _complete_marks(toks, evidence)
    claim_stems = set(_content_stems(text)) - {_stem(x) for x in _POS_EQUIV | _NEG_EQUIV}
    ctx = _AbsCtx(toks, claim_stems, evidence, level)
    always_ok = zero_ok = None
    out = []
    for m in _ABS.finditer(text):
        w = re.sub(r"\s+", " ", m.group("w").casefold())
        if w in ("all", "each", "every") and _ABS_SKIP_BEFORE.search(text[max(0, m.start() - 16):m.start()]):
            if not re.match(r"(?i)\s*times\b", text[m.end():m.end() + 12]):
                continue
        raw = match_tokens(text[m.end():m.end() + _WIN])[:6]
        if w in ("all", "every", "each"):
            nxt = [x for x in raw if x.casefold() not in _FILL]
            if nxt and (re.fullmatch(r"[\d\u00a3%.,]+", nxt[0]) or nxt[0].casefold() in _NUM_WORDS):
                if w != "all" or nxt[0].casefold() == "other":   # "every 6 months", "every six months", "each other": no absolute
                    if w != "all":
                        continue
                else:
                    nxt = nxt[1:]
            if not nxt or (nxt[0].casefold() in _ABS_TIME and w != "all"):
                continue
            if nxt[0].casefold() in ("times", "time") and w == "all":
                if not (ctx.near_positive(None) or "time" in ctx.tokset or "tim" in ctx.tokset):
                    out.append(m.group(0).strip() + " times")
                continue
            if nxt[0].casefold() in ("other", "that", "which", "in", "at", "these"):
                continue
            if not ctx.near_positive(_stem(nxt[0])) and not (evidence and ctx.row_backed()):
                out.append(f"{w} {nxt[0]}")
        elif w == "always":
            if always_ok is None:
                always_ok = ctx.near_positive(None) and _evidence_words(ctx.tokset, ("always", "every", "all", "throughout", "constant"))
            if not always_ok:
                out.append(w)
        elif w in ("never", "none", "nobody", "no one"):
            if zero_ok is None:
                zero_ok = _evidence_words(ctx.tokset, ("never", "none", "nobody")) or ctx.near_negator(_stem("one"))
            if not zero_ok:
                out.append(w)
        else:  # no <noun> is/are/left ...
            noun = _stem(w.split()[-1])
            if not ctx.near_negator(noun):
                out.append(w)
    return out


def sentence_spans(text: str) -> list[tuple[int, int]]:
    """(start, end) of each sentence in `text`. A [NEEDS FIRM INPUT: ...] marker stays whole, and a citation that follows a
    full stop stays with the sentence before it.
    T-321: linear. The "etc." test looks at the 4 characters before the stop (`_ETC_END` with `endpos`; `\\b` still sees the real
    character before), not the whole prefix, and each segment keeps its running "[" minus "]" count instead of recounting it."""
    cuts = [0] + [m.end() for m in re.finditer(r"(?<=[.!?])(?:\s+|(?=\[\s*E-))", text)
                  if not (_ETC_END.search(text, max(0, m.start() - 4), m.start()) and _ETC_TITLE.match(text, m.end()))] + [len(text) + 1]
    segs: list[list[int]] = []   # [start, end, count of "[" minus count of "]" in text[start:end]]
    bal = lambda x, y: text.count("[", x, y) - text.count("]", x, y)  # noqa: E731

    def extend(seg: list[int], new_end: int) -> None:
        seg[2] = seg[2] + bal(seg[1], new_end) if seg[1] <= new_end else bal(seg[0], new_end)
        seg[1] = new_end

    for a, b in zip(cuts, cuts[1:]):
        b = min(b, len(text))
        if a >= b:
            continue
        seg = text[a:b]
        if segs and segs[-1][2] > 0:
            extend(segs[-1], b)  # inside a [NEEDS FIRM INPUT: ...] marker
            continue
        lead = _cite.LEAD.match(seg)
        if segs and lead:  # a citation that follows the full stop belongs to the sentence before it
            extend(segs[-1], a + lead.end())
            a += lead.end()
            if a >= b:
                continue
        segs.append([a, b, bal(a, b)])
    out = []
    for a, b, _bal in segs:
        while a < b and text[a].isspace():
            a += 1
        while b > a and text[b - 1].isspace():
            b -= 1
        if a < b:
            out.append((a, b))
    return out


# T-316 security S1: do not tell the signer the sentence is fact-free; the detector misses number words, lower-case names and more.
UNCOVERED_FACT_FREE_REASON = ("Not checked: no claim covered this sentence and it cites no evidence. It may still state a fact "
                              "(number words, names, promises). Sign it as true only if you can name the source.")


def fact_triggers(text: str, a: int, b: int) -> list[tuple[int, int]]:
    """Positions inside text[a:b] that make a sentence a factual statement: digits, pound, percent, years (digits), codes,
    a run of two or more capitalised words. Markers are blanked first so [E-3] and the gap text never count."""
    masked = _BLANK_KEEP.sub(lambda m: " " * len(m.group(0)), text[a:b])
    hits = [m.span() for m in re.finditer(r"[£%]|\d", masked)]
    hits += [m.span() for m in _CODE.finditer(masked)] + [m.span() for m in _CAPS_RUN.finditer(masked)]
    return [(a + s, a + e) for s, e in hits]


# T-318 (security S2/S3/S4): one normal form for the "is there a hidden fact" tests: NFKC, zero-width and other Cf characters removed,
# markdown emphasis stripped. fact_triggers (digits, pound, percent, codes, capital runs) is run on this form too.
_MD_EMPH = re.compile(r"\*{1,3}|_{1,3}|~~|`")
_T318_NUMWORD = re.compile(
    r"(?i)\b(?:two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|"
    r"nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundreds?|thousands?|millions?|billions?|half|halves|dozens?|"
    r"per\s?cent|percent|(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)[- ](?:one|two|three|four|five|six|seven|eight|nine)|"
    r"one(?=[- ]+(?:hours?|days?|weeks?|months?|years?|minutes?|visits?|sites?|contracts?|members?|persons?|employees?|"
    r"working|business|third|quarter|hundred|thousand|million|per|in\s+(?:two|three|four|five|ten))\b)|"
    r"(?:within|every|over|under|than|least|most)\s+one\b)")
_T318_VERBS = re.compile(r"(?i)\b(?:guarant\w*|holds?|held|holding|registered|accredit\w*|certif\w*|vetted|approved|insured|insur\w+|rated|employ\w*)\b")
_T318_ORG = re.compile(r"(?i)\b(?:borough|county|district|parish|unitary|metropolitan|ofsted|nhs|hmrc|dbs|ico|cqc|commissioner'?s?|barring|"
                       r"city\s+council|town\s+council|combined\s+authority)\b")   # lower-case named public bodies
_T318_WORD = re.compile(r"[^\W\d_]+(?:['\u2019][^\W\d_]+)?")


def _t318_norm(text: str) -> str:
    t = unicodedata.normalize("NFKC", text)
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Cf")
    return _MD_EMPH.sub("", t)


def _t318_capital(plain: str) -> bool:
    """A capitalised word that does not open the sentence (or follow a marker, bullet or sentence stop), or a 2+ letter acronym."""
    for m in _T318_WORD.finditer(plain):
        w = m.group(0)
        if len(w) >= 2 and w.isupper():
            return True
        if w[0].isupper() and w != "I" and not w.startswith("I'"):
            # what precedes the word, minus spaces, bullet and list markers (digits, ".", ")"): empty or a stop means it opens a sentence
            before = plain[:m.start()].rstrip(" \t\n\u00a0-\u2022*>#0123456789.)")
            if before and before[-1] not in "]!?.:;":
                return True
    return False


def t318_hard(sentence: str) -> bool:
    """T-318 S2/S4: the sentence may carry a fact the digit/name detector misses. Only used on the T-316 branch (an uncovered,
    uncited sentence the model skipped): a hit keeps it hard `unchecked` instead of attestable `unsupported`. Gap-marker text is
    kept (its prompt wording is ignored for vocabulary tests, but a figure or commitment inside it counts)."""
    if any(unicodedata.category(ch) == "Cf" for ch in sentence):
        return True
    n = _t318_norm(sentence)
    inner = " ".join(m.group(0) for m in _GAP_MARKER.finditer(n))
    frame = _GAP_MARKER.sub(" ", _BLANK_KEEP.sub(" ", n))
    ncheck = _GAP_MARKER.sub(lambda m: m.group(0)[len("[NEEDS FIRM INPUT:"):-1], _BLANK_KEEP.sub(" ", n)) if inner else _BLANK_KEEP.sub(" ", n)
    if any(ord(ch) > 127 and unicodedata.category(ch) in ("No", "Nl", "Nd") for ch in ncheck):
        return True
    if fact_triggers(n, 0, len(n)):
        return True
    for part in ((frame, inner) if inner else (frame,)):
        if _COMMIT_CLAUSE.search(part) or _has_absolute(part) or _T318_NUMWORD.search(part):
            return True
    # "without having to chase us" is an intent frame; any other "without ..." ("without receiving a complaint") is a claim
    words = {w.casefold() for w in _T318_WORD.findall(re.sub(r"(?i)\bwithout\s+(?=(?:having|needing)\s+to\b)", " ", frame))}
    if words & OPINION_NEVER or _T318_VERBS.search(frame) or _T318_VERBS.search(inner) or _T318_ORG.search(frame):
        return True
    return _t318_capital(frame)


def _hidden_fact(draft: str, a: int, b: int) -> bool:
    """T-318 S3: facts that only show after normalisation (zero-width splits, markdown emphasis, non-ASCII digits)."""
    raw = draft[a:b]
    n = _t318_norm(raw)
    if n == raw:
        return False
    return len(fact_triggers(n, 0, len(n))) > len(fact_triggers(raw, 0, len(raw))) or any(
        ord(ch) > 127 and unicodedata.category(ch) in ("No", "Nl", "Nd") for ch in _BLANK_KEEP.sub(" ", raw))


def _occurrences(text: str, span: str) -> list[tuple[int, int]]:
    out, i = [], text.find(span)
    while i >= 0:
        out.append((i, i + len(span)))
        i = text.find(span, i + 1)
    return out


@dataclass
class CheckedClaim:
    span: str
    kind: str
    cited_ids: list[int]
    verdict: str
    evidence_quote: str | None
    reason: str | None
    decided_by: str            # model | rule
    model_verdict: str | None = None   # what the model said before the rules ran (T-230: kept so overrides can be audited)
    model_quote: str | None = None     # the quote the model gave, even when a rule rejected it


def _num_in_context(masked: str, m: re.Match, evidence: str) -> bool:
    """The figure of `m` is in `evidence` and keeps a neighbouring word: "5 weeks" is not vouched for by "5 contracts" (T-235)."""
    if not figures_in(_fig_text(masked, m), evidence):
        return False
    if _fig_text(masked, m) != m.group(0):
        return True   # a scaled pound figure ("\u00a310m") matched its full value; its words differ from the evidence's digits
    prev = re.search(r"([^\W\d_]+)\W*$", masked[:m.start()])
    nxt = re.match(r"\W*([^\W\d_]+)", masked[m.end():])
    ev = _text(match_tokens(evidence))
    num = _text(match_tokens(m.group(0)))
    if not (prev or nxt):
        return True
    return bool((prev and f"{prev.group(1).casefold()} {num}" in ev) or (nxt and f"{num} {nxt.group(1).casefold()}" in ev))


# T-293c slice 2 (T-288, T-299 M1): a financial-year token and a validity date that sit in a cited sentence but outside the model's claim span are
# LABELS of the claimed figure, not figures of their own. They count as covered only when the cited passages back them, tied to the row or
# sentence of the claim's own quote; anything else stays uncovered and blocks exactly as before.
_FY_UNIT = re.compile(r"\|\s*\||\n+|;|(?<=[.!?])\s+")


def _fy_row_conflict(span: str, quote: str) -> bool:
    """T-299 M1: the claim names ONE financial year and the quote spans several FY rows. A claim figure that sits only in a row of ANOTHER
    FY is a wrong-year figure. Only ever adds a flag: units that hold two FYs, or a quote with fewer than two FYs, are left alone."""
    sf = _fys(span)
    if len(sf) != 1 or len(_fys(quote)) < 2:
        return False
    fy = next(iter(sf))
    own: list[str] = []
    other: list[str] = []
    for u in _FY_UNIT.split(_fy_end_canon(quote)):
        uf = _fys(u)
        if len(uf) > 1:
            return False
        if uf:
            (own if fy in uf else other).append(_blank_fy(u))
    if not own or not other:
        return False
    s = _blank_fy(strip_marks(span))
    for m in _NUM.finditer(s):
        ft = _fig_text(s, m)
        if any(figures_in(ft, u) for u in other) and not any(figures_in(ft, u) for u in own):
            return True
    return False


_YTOY = re.compile(r"(?<![\d.,\u00a3/])((?:19|20)\d\d)\s+to\s+((?:19|20)\d\d)(?![\d/%]|\.\d)")


_YR_UNIT = re.compile(r"(\|\s*\||\n+|;|(?<=[.!?])\s+)")


def _ytoy(s: str) -> str:
    """"2024 to 2025" (GOV.UK style financial year) -> "2024/25"; only consecutive years, so "2020 to 2025" stays a range."""
    return _YTOY.sub(lambda m: f"{m.group(1)}/{m.group(2)[-2:]}" if int(m.group(2)) == int(m.group(1)) + 1 else m.group(0), s)


def _year_keys(text: str, loose: bool = False) -> set[str]:
    """Distinct years of `text` as keys: a financial year as "2025/26", a bare year as "2025" (strict `_years` reading)."""
    return {f"{m.group(1)}/{m.group(2)[-2:]}" if m.group(2) else m.group(1) for m in _years(_fy_canon(_ytoy(_fy_end_canon(text))), loose)}


def _year_cell_conflict(span: str, quote: str) -> bool:
    """T-304 B (tightening only): a claim with exactly one bare year, a quote that has a table row whose year cell is exactly that year, and a claim
    figure that the quote holds ONLY in other table rows whose cells do not hold exactly that year ("Forecast", "Prior year", "2024 budget",
    "2024 (H1)", "25", a second yearless table): the figure is not the year's. A claim whose quote has no exact-year row is left to the other rules."""
    sk = _year_keys(strip_marks(span))
    if len(sk) != 1 or "/" in next(iter(sk)) or "|" not in quote:
        return False
    y = next(iter(sk))
    exact = re.compile(r"(?i)^(?:fy\s?)?" + y + r"$|^(?:the\s+)?(?:(?:financial|fiscal)\s+)?year\s+(?:to|ended|ending)\b[^|]*\b" + y + r"$")
    s = _DATE.sub(" ", _strip_years(_ytoy(_fy_end_canon(strip_marks(span)))))
    figs = [_fig_text(s, m) for m in _NUM.finditer(s)][:_COVER_FIG_CAP]
    if not figs:
        return False
    units: list[tuple[bool, list, set]] = []
    any_exact = False
    labelled = False
    for i, part in enumerate(_YR_UNIT.split(_fy_end_canon(quote))):
        if i % 2:
            continue
        u = part.strip()
        if not any(c.isdigit() for c in u):
            continue
        cells = _row_cell_texts(u) if "|" in u else []
        has = any(exact.match(c) for c in cells)
        qn, qc = fact_tokens(_strip_years(_ytoy(u)))
        if qn or qc:   # a header row ("| Metric | 2023 | 2024 |") holds no figure and proves nothing
            any_exact = any_exact or has
            labelled = labelled or (not has and any(re.match(r"(?i)(?:fy\s?)?" + y + r"\b", c) for c in cells))   # "2024 (H1)", "2024 budget"
        if (qn or qc) and len(units) < _CELL_CAP:
            units.append((has, qn, qc) if cells else (True, qn, qc))   # prose units are not judged here
    if not (any_exact or labelled):
        return False
    for ft in figs:
        sn, sc = fact_tokens(ft)
        held = [h for h, qn, qc in units
                if all(any(d == qd and (not p or p == qp) and (not pc or pc == qpc) for qp, qd, qpc in qn) for p, d, pc in sn) and sc <= qc]
        if held and not any(held):
            return True
    return False


def _year_row_conflict(span: str, quote: str) -> bool:
    """T-317c (T-293 review M1, S315-01 note): the claim names a year or FY and the quote holds two or more distinct ones (as table rows or
    sentences). A non-year claim figure that the quote holds only in units of OTHER years, never in a unit of a claim year or a yearless
    unit, is a wrong-year figure. Units are `_FY_UNIT` rows and sentences; a unit with two years counts for both (known limit).
    Only ever adds a flag; a quote with fewer than two years is left alone. Linear: one pass per unit, no nested quantifiers."""
    sk = _year_keys(strip_marks(span))
    if not sk or len(_year_keys(quote)) < 2:
        return False
    s = _DATE.sub(" ", _strip_years(_ytoy(_fy_end_canon(strip_marks(span)))))   # a verified date's day digits are `_dates_ok`'s business
    figs = [_fig_text(s, m) for m in _NUM.finditer(s)]
    if not figs:
        return False
    parts = _YR_UNIT.split(_fy_end_canon(quote))   # [unit, separator, unit, ...]; a row cut at "| |" lost its leading pipe, which marks a cell-start year
    units: list[tuple[set[str], list, set]] = []   # per unit, computed ONCE: its year keys and its fact tokens (T-317c security B1: not once per claim figure)
    index: dict[str, list[int]] = {}               # digits -> the units that hold a figure of those digits
    for i in range(0, len(parts), 2):
        u = ("| " if i and parts[i - 1].lstrip().startswith("|") else "") + parts[i].lstrip()   # B1: ";" left a space that hid a unit-initial year
        if not any(c.isdigit() for c in u):
            continue   # no digit: no figure to find and no year to carry
        qn, qc = fact_tokens(_strip_years(_ytoy(u)))
        if qn or qc:
            units.append((_year_keys(u), qn, qc))
            for d in {t[1] for t in qn}:
                index.setdefault(d, []).append(len(units) - 1)
    for ft in figs[:_COVER_FIG_CAP]:
        sn, sc = fact_tokens(ft)
        cand = index.get(min(t[1] for t in sn), []) if sn else range(len(units))   # any one figure's digits narrow the candidates
        held = [units[n][0] for n in cand
                if all(any(d == qd and (not p or p == qp) and (not pc or pc == qpc) for qp, qd, qpc in units[n][1]) for p, d, pc in sn)
                and sc <= units[n][2]]
        if held and all(k and not (k & sk) for k in held):
            return True
    return False


# T-333 (tightening only; closes the T-317d prior-year leaks that already export on main). A claim that compares a figure with an earlier
# one ("up from X the year before", "down from X in 2025", "rose from X to Y") is backed only when the quote shows X in the row immediately
# before the row of the current figure Y, in the same column, and the direction word agrees with the two values and is not negated. Never
# adds an export path: it only returns True (= block) and is called after the existing year rules. No new allowance of any kind.
_WS_ODD = re.compile(r"[       ]")
_SCALE_GAP = re.compile(r"(?i)(\d)\s+(m|k|bn|million|billion)\b")
_UP = frozenset("up rose risen rising rise increase increased increasing grew grown growth higher more gain gained".split())
_DOWN = frozenset("down fell fallen falling fall decrease decreased decreasing dropped drop declined decline reduced reduction lower less".split())
_PRIOR_CUE = re.compile(r"(?i)^\W{0,3}(?:(?:in|from|during)\s+)?(?:the\s+|a\s+)?(?:year\s+before|previous\s+year|prior\s+year|preceding\s+year|last\s+year|year\s+earlier|earlier\s+year)")
_FAR_CUE = re.compile(r"(?i)^\W{0,3}(?:(?:in|from)\s+)?(?:(?:the\s+)?(?:year|years)\s+before\s+last|(?:two|three|four|five|\d+)\s+years?\b|(?:the\s+)?year\s+before\s+that)")
_CMP = re.compile(r"(?i)\b([a-z]+)\b(?P<mid>[^.;!?\d£]{0,25}?)\b(?P<conn>from|on|than|against|versus|compared\s+(?:with|to))\s+(?=£?\d)")
_REL_YEAR = re.compile(r"(?i)\byears?\s+(?:before|prior\s+to|preceding|earlier\s+than|after)\s+(?:fy\s?)?(?:19|20)\d\d")
_YEAR_AFTER = re.compile(r"(?i)^\W{0,3}(?:in|during|for|of)?\s*(?:fy\s?)?(?:19|20)\d\d")
_CMP_NEG = re.compile(r"(?i)\b(?:not|never|no|nor|hardly|barely|n't|without|isn't|wasn't|didn't|doesn't)\b")
_SCALE_V = {"": 1, "k": 1e3, "m": 1e6, "million": 1e6, "bn": 1e9, "billion": 1e9}
_VAL = re.compile(r"(?i)(\d[\d,]*(?:\.\d+)?)\s*(million|billion|bn|m|k)?")


# T-338 round 1: FY spellings the fy2 pass rewrites to "FY2024" / "FY2024/25": FY24, FY-24, F.Y.24, FY-2024, FY24/25, FY24-25, FY 24 - 25. Only years 00-49 are
# read from two digits (FY50-FY99 are left alone). A second part that is not the first plus one is left as written.
_FY_SHORT = re.compile(r"(?i)\bF\.?Y\.?\s?[-‐-―−]?\s?((?:19|20)?\d\d)(?:\s?[/‐-―−-]\s?((?:19|20)?\d\d))?(?![\d%]|\.\d)")


def _fy_short_sub(m: re.Match) -> str:
    a = m.group(1)
    if len(a) == 2:
        if int(a) > 49:
            return m.group(0)
        a = "20" + a
    if m.group(2) is None:
        return "FY" + a
    b = m.group(2)
    return f"FY{a}/{b[-2:]}" if int(b[-2:]) == (int(a) + 1) % 100 and (len(b) == 2 or int(b) == int(a) + 1) else m.group(0)
# T-338: after "from X" a dating phrase that lists several years ("in 2025 and 2024", "in 2024 to 2025", "in FY2025 and FY2024"): ambiguous, so blocked
_YEAR_LIST = re.compile(r"(?i)^\W{0,3}(?:(?:in|during|for|of)\s+)?(?:fy\s?)?(?:19|20)\d\d(?:\s?[/‐-―−-]\s?\d\d(?:\d\d)?)?\s*(?:and|&|to|\s[-\u2010-\u2015\u2212])\s*(?:fy\s?)?(?:19|20)\d\d")


def _norm_odd(t: str, fy2: bool = False) -> str:
    """NBSP and the like to spaces, "£3.41 m" to "£3.41m"; with `fy2` a two-digit FY ("FY24") to the four-digit form ("FY2024") so it reads as a year (T-338)."""
    t = _SCALE_GAP.sub(r"\1\2", _WS_ODD.sub(" ", t))
    return _FY_SHORT.sub(_fy_short_sub, t) if fy2 else t


def _val(ft: str) -> float | None:
    m = _VAL.search(ft)
    if not m:
        return None
    try:
        return float(m.group(1).replace(",", "")) * _SCALE_V[trendclaims.unit_key(m.group(2) or "")]
    except (ValueError, KeyError):
        return None


def _row_cell_texts(u: str) -> list[str]:
    """Cells of a flattened row with EMPTY cells kept, so a blank cell cannot shift a column (a 2025 grant column against 2026 turnover)."""
    return [c.strip() for c in u.strip().strip("|").split("|")]


def _prior_year_start(keys: set[str]) -> int | None:
    ys = {int(k[:4]) for k in keys}
    return next(iter(ys)) if len(ys) == 1 else None


# T-344: look-alike letters (Cyrillic/Greek) folded to Latin, for the cue scan only
_HOMOGLYPH = str.maketrans({
    "а": "a", "в": "b", "с": "c", "е": "e", "н": "h", "к": "k", "м": "m", "о": "o", "р": "p", "т": "t", "у": "y", "х": "x", "і": "i", "ј": "j", "ѕ": "s",
    "ԁ": "d", "ɡ": "g", "ӏ": "l", "ո": "n", "ԛ": "q", "ԝ": "w",
    "А": "A", "В": "B", "С": "C", "Е": "E", "Н": "H", "К": "K", "М": "M", "О": "O", "Р": "P", "Т": "T", "У": "Y", "Х": "X", "І": "I", "Ј": "J", "Ѕ": "S",
    "α": "a", "ο": "o", "ρ": "p", "ν": "v", "υ": "u", "ι": "i", "κ": "k", "τ": "t", "χ": "x", "γ": "y",
    "Α": "A", "Β": "B", "Ε": "E", "Η": "H", "Ι": "I", "Κ": "K", "Μ": "M", "Ν": "N", "Ο": "O", "Ρ": "P", "Τ": "T", "Υ": "Y", "Χ": "X", "Ζ": "Z",
})
_EMPHASIS = re.compile(r"[*_`~]+")


def _fold_text(t: str) -> str:
    """T-344: the text as the cue scan should read it: NFKC, no format characters (zero-width and the like, category Cf), look-alike letters as Latin,
    no markdown emphasis. Used only to find MORE blocks; never to export what the raw reading blocks."""
    t = unicodedata.normalize("NFKC", t)
    t = "".join(c for c in t if unicodedata.category(c) != "Cf")
    return _EMPHASIS.sub("", t.translate(_HOMOGLYPH))


def _prior_cmp_conflict(span: str, quote: str) -> bool:
    """T-338: the T-333 rule read as on main, plus (only when a two-digit FY such as "FY24" is present) once more with it read as a year. The
    second reading can only add a block, so nothing that blocks on main can export. T-344: and once more on the folded text (`_fold_text`), with
    and without the FY reading, when folding changes the claim or the quote; every extra reading is an OR, so again only blocks are added."""
    texts = [(span, quote)]
    fs, fq = _fold_text(span), _fold_text(quote)
    if len(fs) > 2 * len(span) + 16:
        return True   # T-344 security: folding that more than doubles the claim is not an honest claim: fail closed
    if fs != span or fq != quote:
        texts.append((fs, fq))
    for sp, q in texts:
        if _prior_cmp_conflict1(sp, q, False):
            return True
        if (_norm_odd(sp, True) != _norm_odd(sp) or _norm_odd(q, True) != _norm_odd(q)) and _prior_cmp_conflict1(sp, q, True):
            return True
    return False


def _prior_cmp_conflict1(span: str, quote: str, fy2: bool) -> bool:
    """True (block) when the claim's year-on-year comparison is not backed row-by-row. See the T-333 note above. Linear: one scan of the
    claim for comparison cues (each cue looks at the clause only), one split of the quote, figures capped at `_COVER_FIG_CAP`."""
    sp = _norm_odd(strip_marks(span), fy2)
    cues: list[tuple[re.Match, str | None, bool]] = []   # (the X figure match, direction 'up'/'down'/None, X is a "from" figure)
    for m in _CMP.finditer(sp):
        w = m.group(1).lower()
        d = "up" if w in _UP else "down" if w in _DOWN else None
        # the word before "from" is the direction word, or the cue is a plain "from X <prior-year phrase>"
        nm = _NUM.match(sp, m.end())
        if nm:
            cues.append((nm, d if (d or w in ("from", "on", "than")) else None, m.group("conn").lower() == "from"))
        if len(cues) > _COVER_FIG_CAP:
            break
    for nm in _NUM.finditer(sp):   # a prior-year phrase straight after a figure is a comparison cue even without "from"
        if len(cues) > _COVER_FIG_CAP:
            break
        if _PRIOR_CUE.match(sp[_scale_at(nm, sp).end() if _scale_at(nm, sp) else nm.end():]) and all(c[0].start() != nm.start() for c in cues):
            cues.append((nm, None, True))
    if not cues:
        return False
    if _REL_YEAR.search(sp):
        return True   # "the year before 2026 was £3.82m, up from £3.41m": the year label is shifted, so the figure pair is unreadable
    cues = cues[:_COVER_FIG_CAP]
    qcells = _quote_cells(quote, fy2)   # once; every cue looks its figures up in it
    seen: set[str] = set()
    for nm, d, frm in cues:
        ft = _fig_text(sp, nm)
        end = nm.start() + len(ft)
        tail = sp[end:end + 40]
        if _FAR_CUE.match(tail):
            return True   # "two years before", "the year before last": not the adjacent row
        if ft in seen and _PRIOR_CUE.match(tail):
            return True   # the same prior figure claimed twice: the second one is not tied to a row
        if _PRIOR_CUE.match(tail):
            seen.add(ft)
        if frm and _YEAR_LIST.match(tail):
            return True   # T-338: "from X in 2025 and 2024 to Y", "in 2024 to 2025 to Y": X is not tied to one year, fail closed
        # the direction word: nearest word before the "from"; negation within the three words before it
        lead = sp[max(0, nm.start() - 45):nm.start()]
        words = re.findall(r"[A-Za-z']+", lead)
        dw = [w.lower() for w in words if w.lower() in _UP or w.lower() in _DOWN]
        d = d or ("up" if dw and dw[-1] in _UP else "down" if dw and dw[-1] in _DOWN else None)
        if d and _CMP_NEG.search(" ".join(words[-4:])):
            return True
        # the current figure Y: the nearest figure before X outside any year token, else the one after "to"
        pre = _strip_years(sp[:nm.start()])
        ys = [m for m in _NUM.finditer(pre)]
        cm = None
        cft = None
        if ys:
            cft = _fig_text(pre, ys[-1])
        else:
            after = _strip_years(sp[end:])
            am = re.match(r"(?i)\s*(?:(?:in|during|for|fy|and|&|to)\s*)*?to\s+(?=£?\d)", after)   # "from X in 2025 to Y": the dating phrase may sit before "to" (T-338: FY, and year lists)
            if am:
                n2 = _NUM.match(after, am.end())
                if n2:
                    cft = _fig_text(after, n2)
        if cft is None:
            # T-344: no figure straight after "to" ("(FY2024) to", "fiscal 2024 to", "to reach £X"): the first figure after a "to" of the same clause
            # serves the DIRECTION check only (same unit as X); the year-row check below needs a clean Y and is still skipped
            if d:
                rest = _strip_years(sp[end:])[:160]
                am2 = _TO_FIG.match(rest)
                n3 = _NUM.match(rest, am2.end()) if am2 else None   # the figure read as on the main path (scale only with a word boundary)
                if n3:
                    f2 = _fig_text(rest, n3)
                    xv2, cv2 = _val(ft), _val(f2)
                    if (("£" in ft) == ("£" in f2) and ("%" in ft) == ("%" in f2) and xv2 is not None and cv2 is not None
                            and ((d == "up" and not xv2 < cv2) or (d == "down" and not xv2 > cv2))):
                        return True
            continue
        xv, cv = _val(ft), _val(cft)
        if d and xv is not None and cv is not None and ((d == "up" and not xv < cv) or (d == "down" and not xv > cv)):
            return True   # direction word disagrees with the two values (or the values are equal)
        dated = bool(_PRIOR_CUE.match(tail) or (frm and _YEAR_AFTER.match(tail)))
        xm = _YEAR_AFTER.match(tail) if frm else None
        xk = _year_keys(xm.group(0), loose=True) if xm else set()
        xyear = _prior_year_start(xk) if xk else None   # the year the claim itself gives X ("up from £3.41m in 2025")
        ck = {k for k in _year_keys(sp, loose=True) if k not in xk}
        cyear = _prior_year_start(ck) if ck else None   # the claim's own (current) year, when it names exactly one
        if dated and not _adjacent_rows(ft, cft, qcells, True, xyear, cyear, len(xk) > 1):   # only a claim that dates X ("the year before", "in 2025") needs the row; "from 4.1% to 1.2%" and "lower than X" get the direction check only
            return True
    return False


# T-304 (tightening only): a trend verb bound to a figure ("rose to £2.97m", "doubled to 82", "fell by 12%", "up to £3m in 2024") says more than the
# figure: it needs a second figure of the same metric from another period that shows the direction (and the ratio for doubled/halved/...), or the
# quote itself saying the same direction of the same figure. Otherwise block. Only ever returns True (= block); never an export path.
_T_UP = frozenset("rose risen rises grew grown grows climbed climbs jumped surged soared increased increases rising growing climbing increasing".split())
_T_DOWN = frozenset("fell fallen falls dropped drops declined declines decreased decreases reduced reduces falling dropping declining decreasing reducing".split())
_T_RATIO = {"doubled": ("up", 2.0), "tripled": ("up", 3.0), "trebled": ("up", 3.0), "quadrupled": ("up", 4.0), "halved": ("down", 2.0)}
_T_WORD = re.compile(r"(?i)\b(?:" + "|".join(sorted(_T_UP | _T_DOWN | set(_T_RATIO), key=len, reverse=True)) + r"|(?:went|gone|go|goes|going|moved|came|come)\s+(?:up|down)|up|down)\b")
# a determiner or preposition straight before the word: a noun or adjective use ("an increased focus", "with reduced capacity of 40 seats")
_T_NOUN_LEAD = re.compile(r"(?i)\b(?:a|an|the|this|that|these|those|any|no|our|its|their|with|for|on|at|under|via|using|further|annual|yearly)\s+(?:[a-z-]+\s+)?$")
_T_PHRASAL = re.compile(r"(?i)\b(?:made|make|makes|making|set|setting|taken|take|takes|taking|topped|top|built|build|back|backed|picked|pick|summed|sum|added|add|adds|rounded|paid|broken|shut|written|boiled|worked|signed|speed|speeded|catch|caught|keep|kept|look|looked|turned|bring|brought|lay|laid)\s+$")
_T_STOP = re.compile(r"[;|\n]|[.!?](?=\s|$)")
_T_UPTO_LEAD = re.compile(r"(?i)\b(?:turnover|revenue|sales|profit|income|spend|headcount|staff|employees|numbers|total|figures?)\s+(?:(?:was|were|is|are|went|came|moved)\s+)?$")
_T_WINDOW = 70
_T_CAP = 12


def _t_class(ft: str) -> str:
    return "%" if "%" in ft else "£" if "£" in ft else "n"


def _trend_bound(text: str) -> list[tuple[str, float, int, str, int]]:
    """(direction, ratio, figure start in `text`, figure text, word start) of each trend word bound to the first figure after it in its clause. A "from X" figure,
    a year, and noun uses are skipped; linear (each word looks at a 70-character window)."""
    out = []
    for m in _T_WORD.finditer(text):
        if len(out) >= _T_CAP:
            break
        w = re.sub(r"\s+", " ", m.group(0).casefold())
        bare = w in ("up", "down")
        lead = text[max(0, m.start() - 40):m.start()]
        if _T_NOUN_LEAD.search(lead) and not bare:
            continue
        if bare and _T_PHRASAL.search(lead):
            continue
        if w in _T_RATIO:
            d, k = _T_RATIO[w]
        elif w in _T_UP or w.endswith("up"):
            d, k = "up", 0.0
        else:
            d, k = "down", 0.0
        win = text[m.end():m.end() + _T_WINDOW]
        cut = _T_STOP.search(win)
        win = win[:cut.start()] if cut else win
        for nm in _NUM.finditer(win):
            if _YEAR.fullmatch(nm.group(0)) and not nm.group(1):
                continue   # a year, not the figure
            between = win[:nm.start()]
            if re.search(r"(?i)\bfrom\b", between):
                break   # "rose from X to Y": the prior-year rules own it
            if bare and not re.fullmatch(r"(?i)\s*(?:by|to|at)?\s*(?:(?:around|about|over|nearly|almost|just)\s+)?", between):
                break   # bare "up"/"down" only straight before the figure
            if w == "up" and re.match(r"(?i)\s*to\b", between) and not (
                    _T_UPTO_LEAD.search(text[max(0, m.start() - 30):m.start()])
                    or re.search(r"(?:19|20)\d\d|prior|previous|last year|before", win[nm.end():nm.end() + 50])):
                break   # "up to £5m cover" is a cap, not a trend
            out.append((d, k, m.end() + nm.start(), _fig_text(win, nm), m.start()))
            break
    return out


def _t_rowfigs(units: dict, cell) -> list[str]:
    """Figure texts of one quote cell: the cell of its column for a table row, every figure of the unit for a prose unit."""
    _, col, width, _, _, u = cell
    t = units.get(u, "")
    if width > 1:
        row = _row_cell_texts(t)
        c = _strip_years(row[col]) if col < len(row) else ""
        return [_fig_text(c, m) for m in _NUM.finditer(c)][:1]
    st = _strip_years(t)
    return [_fig_text(st, m) for m in _NUM.finditer(st)][:_COVER_FIG_CAP]


# T-347 (tightening only): the pair that backs a trend must be (a) of the claim's metric and (b) about the past. (a) the earlier figure's clause must name a
# content word of the claim's metric ("Costs: £2.41m (2023). Turnover: £2.97m (2024)." does not back "Turnover rose"), unless that clause is a bare
# continuation (only years, figures and linking words: "Turnover 2023: £2.41m; 2024: £2.97m"). (b) plan, target, forecast or "by <later year>" wording in the
# clause span of either figure means the pair is a plan, not a past trend. Both only ever remove a backing, so they can only turn an export into a block.
_T_FUT = re.compile(r"(?i)\b(?:plan(?:s|ned|ning)?|target(?:s|ed|ing)?|aim(?:s|ed|ing)?|forecast(?:s|ed|ing)?|budget(?:s|ed|ing)?|expect(?:s|ed|ing|ation|ations)?|"
                    r"will|shall|would|should|could|might|projected|projections?|anticipat\w*|intend\w*|propos\w*|hope[sd]?|hoping|goals?|ambitions?|pipeline|outlook|going\s+to|set\s+to|on\s+track\s+to|scheduled)\b")
_T_BYYEAR = re.compile(r"(?i)\b(?:by|until|through|before)\s+(?:the\s+end\s+of\s+)?(?:fy\s?)?((?:19|20)\d\d)")
_T_CLAUSE = re.compile(r"(?i)[,;]|\b(?:and|but|while|whilst|whereas|then)\b")
_T_FILL = frozenset("""was were is are be been being in from to than the a an of and by at on up down year years before previous previously prior last earlier preceding compared with against
versus fy financial million thousand billion over for it its this that as per vs when now then also still again further""".split())
_T_METRIC_SKIP = _T_FILL | frozenset("our we us their they council company business total overall annual annually average number numbers rate level levels figure figures amount value values".split())


def _t_words(t: str, skip) -> list[str]:
    return [w for w in re.findall(r"[a-z]+", t.casefold()) if len(w) >= 3 and w not in skip]


def _t_stem(w: str) -> str:
    return w[:-1] if len(w) > 3 and w.endswith("s") else w


def _t_clause_span(unit: str, figs: list[str]) -> str | None:
    """The text of `unit` from the clause holding the first of `figs` to the clause holding the last; None when a figure is not found (fail closed)."""
    pos = []
    for f in figs:
        i = unit.find(f)
        if i < 0:
            return None
        pos.append(i)
    lo, hi = min(pos), max(pos) + len(figs[pos.index(max(pos))])
    cuts = [m.end() for m in _T_CLAUSE.finditer(unit, 0, lo)]
    a = cuts[-1] if cuts else 0
    m2 = _T_CLAUSE.search(unit, hi)
    return unit[a:(m2.start() if m2 else len(unit))]


def _now_year() -> int:
    return time.gmtime().tm_year   # a function so tests can pin it


_T_TREND_VERBS = frozenset("""rose fell grew grow grown increased decreased declined dropped climbed reached stood had have has saw reported recorded achieved delivered made
risen dipped improved reduced fallen up down higher lower""".split())


def _t_future(unit: str, figs: list[str], metric: list[str] | None = None) -> bool:
    """Plan/target/forecast wording, or a "by <year>" in this year or later, in the clause span of `figs` of `unit` (or an unlocatable figure).
    The claim's own metric words are not read as future wording ("Planning applications decided", "Scheduled collections")."""
    sp = _t_clause_span(unit, figs)
    if sp is None:
        return True
    if metric:
        want = {_t_stem(w) for w in metric}
        sp = re.sub(r"[A-Za-z]+", lambda m: " " if _t_stem(m.group(0).casefold()) in want else m.group(0), sp)
    if _T_FUT.search(sp):
        return True
    ys = [int(m.group(0)) for m in re.finditer(r"(?<![\d.,\u00a3/])(?:19|20)\d\d(?![\d/%]|\.\d)", sp)]
    if any(v > _now_year() for v in ys):
        return True   # a year after the current one is never a past figure
    for m in _T_BYYEAR.finditer(sp):
        y = int(m.group(1))
        if y >= _now_year():
            return True
    return False


def _t_metric_bound(unit: str, xft: str, metric: list[str], lead_only: bool = False, cw: frozenset = frozenset()) -> bool:
    """True when the clause of the earlier figure `xft` names the claim's metric or is a bare continuation (no content words of its own). Unlocatable: False."""
    i = unit.find(xft)
    if i < 0:
        return False
    cuts = [m.end() for m in _T_CLAUSE.finditer(unit, 0, i)]
    a = cuts[-1] if cuts else 0
    m2 = _T_CLAUSE.search(unit, i + len(xft))
    cl = unit[a:(m2.start() if m2 else len(unit))]
    if lead_only:
        cl = unit[a:i]   # T-368: the later figure's label is what precedes it; trailing notes ("(by 2024 year end)") are not read
    ws = _t_words(cl, _T_FILL)
    if not ws:
        return True
    # T-368 r2: the label (the clause up to the figure) holds nothing but the metric, filler, trend verbs and years: a content word left over
    # ("Staff costs", "Contracts lost", "Turnover per employee" for "Staff", "Contracts", "Turnover") makes it another metric
    lab = cl[:max(0, i - a)] if i >= a else cl
    have_m = {_t_stem(w) for w in metric} | cw   # cw: words the claim itself uses ("Restated 2023 turnover was ..., and 2024 turnover rose")
    if any(_t_stem(w) not in have_m for w in _t_words(lab, _T_METRIC_SKIP | _T_TREND_VERBS)):
        return False
    # every one of the claim's last three metric words must be named (one shared word is another metric: "Repairs reported" vs "Repairs completed"),
    # and the word just before the metric must not be a qualifier of its own ("Missed collections" is not "Collections")
    toks = [(m.start(), _t_stem(m.group(0))) for m in re.finditer(r"[a-z]+", cl.casefold())]
    have = {t for _, t in toks}
    need = [_t_stem(w) for w in metric[-3:]]
    if not all(n in have for n in need):
        return False
    first = min(n for n in range(len(toks)) if toks[n][1] in set(need))
    if first > 0:
        prev = cl.casefold()[toks[first - 1][0]:].split()[0].strip(".,:;()")
        if len(prev) >= 3 and prev not in _T_FILL and prev not in _T_METRIC_SKIP and prev not in _T_TREND_VERBS and _t_stem(prev) not in cw:
            return False
    return True


def _t_gap_cell(cells, units, xy: int, yy: int, metric: list[str]) -> bool:
    """T-368: a dated figure of the claim's metric for a year strictly between X's and Y's (any unit of the quote scope) means X is not Y's predecessor
    (the M3 rule of trendparse.backs for the old prose paths). A cell whose figure cannot be located in its unit counts (fail closed)."""
    for c in cells:
        if c[0] is None or c[0] <= xy or c[0] >= yy:
            continue
        u = units.get(c[5], "")
        figs = _t_rowfigs(units, c)
        if not figs or any(f not in u or _t_metric_bound(u, f, metric) for f in figs):
            return True
    return False


def _t_cw_for(cw: dict, ft: str) -> frozenset:
    for f, ws in cw.items():
        if figures_in(f, ft):
            return ws
    return frozenset()


# T-368 r4: reporting-basis qualifiers. A label word of the EARLIER evidence figure is exempt only when it is one of these AND the claim attaches it to
# that same figure ("Restated 2023 turnover was 2.41m" backed by "Restated 2023 turnover was 2.41m"). Why a list: "Electric vehicles were 31 in 2023, and
# vehicles rose to 40" (invented: electric is a sub-category) has exactly the structure of the honest "Restated 2023 turnover was 2.41m, and 2024 turnover
# rose to 2.97m", so no structural rule separates them; only the word's meaning does. Words here say HOW a figure was reported, never WHAT it counts.
_T_BASIS = frozenset("""restated audited unaudited adjusted underlying reported revised provisional final statutory preliminary draft published certified verified
estimated""".split())


def _t_claim_fig_words(fs: str, skip_ft: str) -> dict:
    """T-368 r3/r4: for each figure the claim states (other than the trend's own figure), the reporting-basis words of the claim clause that holds it.
    A figure stated in several clauses keeps only the words common to all of them. Clause cuts are computed once (bisect), so the cost is linear."""
    ms = list(_T_CLAUSE.finditer(fs))
    ends = [m.end() for m in ms]
    starts = [m.start() for m in ms]
    out: dict = {}
    for m in _NUM.finditer(fs):
        ft = _fig_text(fs, m)
        if figures_in(ft, skip_ft) and figures_in(skip_ft, ft):
            continue
        i = bisect.bisect_right(ends, m.start())
        a = ends[i - 1] if i else 0
        j = bisect.bisect_left(starts, m.end())
        cl = fs[a:(starts[j] if j < len(starts) else len(fs))]
        ws = frozenset(_t_stem(w) for w in _t_words(cl, _T_METRIC_SKIP | _T_TREND_VERBS)) & _T_BASIS
        out[ft] = (out[ft] & ws) if ft in out else ws
    return out


def _t_pair_backs(d: str, k: float, yft: str, qc, metric: list[str] | None = None, veto=None, cw: dict | None = None) -> bool:
    # T-368 r3: cw maps a figure the claim states to the content words of the claim clause holding it; a label word of the EARLIER figure's clause is
    # exempt only when the claim attaches that word to that same figure. The later figure's label gets no exemption.
    cw = cw or {}
    if qc is None:
        return False
    cells, index, units, strict = qc
    yv, ycls = _val(yft), _t_class(yft)
    if yv is None or yv == 0:
        return False
    for ycell in _holders(yft, cells, index)[:50]:
        yy, ycol, yw, _, _, yu = ycell
        for xcell in cells[:400]:
            xy, xcol, xw, _, _, xu = xcell
            same = xu == yu
            if same:
                if not (yw == 1 and xw == 1):
                    continue
            elif not (xy is not None and yy is not None and xy >= 0 and yy >= 0 and xy < yy and xcol == ycol and xw == yw):
                continue
            st = _strip_years(units.get(yu, "")) if same else ""
            for xft in _t_rowfigs(units, xcell):
                if xft == yft or _t_class(xft) != ycls:
                    continue
                xv = _val(xft)
                if xv is None or xv <= 0:
                    continue
                if same:   # one prose unit holding both: X must be dated as an earlier figure ("from", "than", a year or prior-year phrase after it)
                    i = st.find(xft)
                    pre, post = st[max(0, i - 30):i].casefold(), st[i + len(xft):i + len(xft) + 30]
                    ya = _YEAR_AFTER.match(post)
                    if re.search(r"\b(?:from|than|against|versus|previously|compared\s+(?:with|to)|up\s+on|down\s+on)\s*$", pre) or _PRIOR_CUE.match(post):
                        pass
                    elif ya:   # "£2.97m in 2024 and £2.41m in 2023": X's year must be earlier than Y's
                        xk = _year_keys(ya.group(0), loose=True)
                        j = st.find(yft)
                        yk = _year_keys(st[j + len(yft):j + len(yft) + 30], loose=True) if j >= 0 else set()
                        a, b = _prior_year_start(xk), _prior_year_start(yk)
                        if a is None or b is None or not a < b:
                            continue
                    else:
                        continue
                if metric is not None and yw == 1 and xw == 1:   # T-347: prose pairs only (a table row's label is in its own cell)
                    if same:
                        raw = units.get(yu, "")
                        if _t_future(raw, [xft, yft], metric) or not _t_metric_bound(raw, xft, metric, False, _t_cw_for(cw, xft)):
                            continue
                    else:
                        rx, ry = units.get(xu, ""), units.get(yu, "")
                        if _t_future(rx, [xft], metric) or _t_future(ry, [yft], metric) or not _t_metric_bound(rx, xft, metric, False, _t_cw_for(cw, xft)):
                            continue
                    # T-368: the later figure's own clause must name the claim's metric too ("Profit was £2.97m in 2024" is not turnover)
                    if not _t_metric_bound(raw if same else units.get(yu, ""), yft, metric, True):
                        continue
                    if not same and _t_gap_cell(cells, units, xy, yy, metric):
                        continue
                if not same and veto is not None and veto(xy, yy):
                    continue
                if k:
                    r = (yv / xv) if d == "up" else (xv / yv)
                    if abs(r - k) <= 0.12 * k:
                        return True
                elif (d == "up" and xv < yv) or (d == "down" and xv > yv):
                    return True
    return False


def _t_quote_future(src: str, nm: int, ws: int, sft: str, metric: list[str]) -> bool:
    """T-347 r2: the quote's own trend statement ("rising to 14 by 2027", "should reach ... in 2027") is a plan, not a past trend."""
    cuts = [m.end() for m in re.finditer(r"[.!?;]\s|\n", src[:ws])]
    a = cuts[-1] if cuts else 0
    m2 = re.search(r"[.!?;]\s|[.!?;]$|\n", src[nm:])
    sent = src[a:(nm + m2.start() if m2 else len(src))]
    return _t_future(sent, [sft], metric)


def _t346_prep(t: str) -> str | None:
    """T-346 M0: the text as `_trend_unbacked` reads it (`_norm_odd`), or None when `_fold_text` would change it (the offsets then would not index it)."""
    r = _norm_odd(t)
    return r if _fold_text(r) == r else None


def _t_gap_veto(span: str, pool: list[str] | None, d: str, k: float, yft: str, nm: int, wst: int, tcache: dict, metric: list[str] | None = None):
    """T-368: veto(xy, yy) is True when a figure of the claim's metric for a year strictly between xy and yy sits in ANY passage of the pool:
    (a) a prose or cell scan of every passage (`_t_gap_cell`, the whole pool, not only the quote scope), (b) a trendparse fact of the claim's label
    (tables, any qualifier; same metric stems when the claim does not parse). Fail closed (T-368 r2): when (b) cannot be built (claim outside the T-346 claim grammar, or a passage that does not parse)
    and a passage holds a table, a pair with a year gap is refused (table cells carry no year in `_quote_cells`)."""
    pool = pool or []
    scans = []
    for p in pool:
        qc = _quote_cells(_fold_text(_norm_odd(strip_marks(p))))
        scans.append(qc)
    tables = any("|" in p for p in pool)
    if any(qc is None for qc in scans):
        return lambda xy, yy: yy - xy > 1   # cells unreadable (cell cap): fail closed
    raw = _t346_prep(strip_marks(span))
    cl = trendparse._parse_claim(raw, d, k, yft, nm, wst) if raw is not None else None
    facts: list | None = []   # None: a passage does not parse
    for i, p in enumerate(pool):
        if i not in tcache:
            tcache[i] = trendparse.parse_passage(p, i, _now_year(), _t346_prep)
        if tcache[i] is None:
            facts = None
            break
        facts += tcache[i]

    def veto(xy: int, yy: int) -> bool:
        if metric and any(_t_gap_cell(qc[0], qc[2], xy, yy, metric) for qc in scans):
            return True
        if facts is None:
            return tables and yy - xy > 1
        # claim outside the T-346 claim grammar: the label is the claim's metric words (same stems, both ways)
        want = {_t_stem(w) for w in metric or []}
        return any(xy < f.period < yy and (f.metric == cl.label if cl is not None else {_t_stem(w) for w in f.metric} == want) for f in facts)
    return veto


def _trend_unbacked(span: str, quote: str, scope, pool: list[str] | None = None, kept: list[str] | None = None) -> bool:
    """True (block) when the claim has a trend word bound to a figure and neither two figures of the quote scope nor the quote's own wording back it.
    T-346 slice A: a year-column table that parses completely (trendparse) is a further backing; it can only turn a block into an export."""
    fs = _fold_text(_norm_odd(strip_marks(span)))
    cl = _trend_bound(fs)
    if not cl:
        return False
    src = _fold_text(_norm_odd(strip_marks(quote + " \n " + scope())))
    sb = _trend_bound(src)
    qc = _quote_cells(src)
    tcache: dict = {}
    for d, k, nm, yft, wst in cl:
        # the quote itself says the same thing of the same figure ("rose to £2.97m", "doubled to 82")
        _sent = re.split(r"[.!?;]\s", fs[:wst])[-1]
        # T-368 r2: the metric is the trend's own clause ("..., and 2024 revenue rose": "revenue"), not a qualifier of an earlier clause ("Restated 2023 revenue was ...")
        mw = _t_words(_T_CLAUSE.split(_sent)[-1], _T_METRIC_SKIP) or _t_words(_sent, _T_METRIC_SKIP)
        if any(sd == d and (not k or sk == k) and figures_in(yft, sft) and not _t_quote_future(src, _m, _s, sft, mw) for sd, sk, _m, sft, _s in sb):
            continue
        if re.search(r"(?i)\bby\s*(?:around|about|over|nearly|almost|just)?\s*$", fs[max(0, nm - 40):nm]):
            return True   # a size of change ("by 12%") needs the quote to state it with a direction
        veto = _t_gap_veto(span, kept or pool, d, k, yft, nm, wst, tcache, mw or None)
        if not _t_pair_backs(d, k, yft, qc, mw or None, veto, _t_claim_fig_words(fs, yft)) and not trendparse.backs(
                strip_marks(span), kept or pool, quote, d, k, yft, nm, wst, _now_year(), tcache, _t346_prep):
            return True
    return False


_TO_FIG = re.compile(r"(?i)^(?:[\s(),]|(?<!\d)(?:19|20)\d\d(?:[/-]\d\d(?:\d\d)?)?(?!\d)|\b(?:in|during|for|the|fiscal|financial|year|fy|restated)\b)*\bto\s+(?:(?:reach|around|about|approximately|approx\.?|nearly|almost|over|some|just|a\s+(?:total|record)\s+of)\s+)*(?=£?\d)")   # T-344: only dating leftovers between X and "to"
_CELL_CAP = 2000   # T-333: a quote with more cells than this is not read (the comparison then blocks: fail closed)


def _quote_cells(quote: str, fy2: bool = False) -> tuple[list[tuple[int | None, int, int, set, set]], dict[str, list[int]]] | None:
    """The quote's digit-bearing cells once: (year start or None / -1 for several years, column, unit number, fact tokens), indexed by digits."""
    parts = _YR_UNIT.split(_norm_odd(_fy_end_canon(quote), fy2))
    cells: list[tuple[int | None, int, int, set, set]] = []
    index: dict[str, list[int]] = {}
    units: dict[int, str] = {}
    strict: set[int] = set()
    for i in range(0, len(parts), 2):
        u = ("| " if i and parts[i - 1].lstrip().startswith("|") else "") + parts[i].lstrip()
        if not any(c.isdigit() for c in u):
            continue
        keys = _year_keys(u, loose=True)   # T-333 review: the quote side is read loosely ("In 2025 turnover ..."), as `_years` itself advises
        yr = (-1 if len(keys) > 1 else _prior_year_start(keys)) if keys else None
        units[i] = u
        if keys and _year_keys(u) == keys:
            strict.add(i)   # every year of the unit passes the strict reading (a real year, not "Ref 2019" or "Founded 2024")
        row = _row_cell_texts(u) if "|" in u else [u]
        for col, c in enumerate(row):
            cs = _strip_years(c)
            if not any(ch.isdigit() for ch in cs):
                continue
            qn, qc = fact_tokens(cs)
            if not (qn or qc):
                continue
            cells.append((yr, col if len(row) > 1 else 0, len(row) if len(row) > 1 else 1, qn, qc, i))   # type: ignore[arg-type]
            for d in {t[1] for t in qn}:
                index.setdefault(d, []).append(len(cells) - 1)
            if len(cells) > _CELL_CAP:
                return None
    return cells, index, units, strict   # type: ignore[return-value]


def _holders(ft: str, cells, index) -> list:
    sn, sc = fact_tokens(ft)
    cand = index.get(min(t[1] for t in sn), []) if sn else range(len(cells))
    return [cells[n] for n in cand
            if all(any(d == qd and (not p or p == qp) and (not pc or pc == qpc) for qp, qd, qpc in cells[n][3]) for p, d, pc in sn)
            and sc <= cells[n][4]]


def _unit_year_dates(u: str, ft: str) -> bool:
    """True when a year in the unit comes straight after the figure `ft` ("up from £3.41m in 2021"): the year dates that figure."""
    return any(_YEAR_AFTER.match(u[m.end():m.end() + 24]) for m in re.finditer(re.escape(ft), u))


def _adjacent_rows(xft: str, cft: str, qc, dated: bool = False, xyear: int | None = None, cyear: int | None = None, xmulti: bool = False) -> bool:
    """X and Y sit in the quote as: one sentence of at most one year holding both (the quote states the pair itself), or X in the row of year
    k-1 and Y in the row of year k, in the same column. A table row holding both (a band cell in the current row), a unit of several years,
    or rows without a year give no support."""
    if qc is None:
        return False
    cells, index, units, strict = qc
    xs, ys = _holders(xft, cells, index), _holders(cft, cells, index)
    for xy, xc, xw, _, _, xu in xs[:200]:
        for yy, yc, yw, _, _, yu in ys[:200]:
            if xu == yu:
                if xy != -1 and xw == 1 and yw == 1 and not (dated and xy is None):   # T-333 review: a dated X needs the unit's own year (loose reading)
                    # T-333 round 2: a one-year unit whose only year dates X is the earlier figure's year: it must be the year the claim gives X,
                    # or one before the claim's own year; a claim with no year cannot be checked against it
                    if dated and xy is not None and _unit_year_dates(units.get(xu, ""), xft) and not (
                            xy == xyear if xyear is not None else (cyear is not None and xy == cyear - 1)):
                        continue
                    return True
            elif xy is not None and yy is not None and xy >= 0 and yy >= 0 and yy - xy == 1 and xc == yc:
                # T-333 round 3: the rows' years must be the years the claim gives X and itself; a range or list of years for X gives no support
                if dated and xyear is None and cyear is None and not (xu in strict and yu in strict):
                    continue   # T-333 round 4: an undated claim ("the year before") needs strict years on both rows, not "Ref 2019" / "Since 2025" labels
                if dated and (xmulti or (xyear is not None and xy != xyear) or (cyear is not None and yy != cyear)):
                    continue
                return True
    return False


_LABEL_LEAD = re.compile(r"(?i)(?:\b(?:over|in|for|during|throughout|across|the|our|of|fy)\s+){0,3}$")
_LABEL_TAIL = re.compile(r"(?i)\s+(?:(?:financial|fiscal)\s+)?(?:year|period)\b")
_VALID_CUE = re.compile(r"(?i)\b(?:valid|validity|expir\w*|until|till|renewal|runs)\b")
_DATE_LEAD = re.compile(r"(?i)\b(?:to|until|till|on|by)\s+$")
_DATE_FILL = frozenset("is are was be will valid validity expires expire expiry expiring expired runs run until till to on by renewal renews due through".split())


_FY_PREP = re.compile(r"(?i)(?:^|[.!?;:]\s+)(?:in|over|for|during|throughout|across)\s+(?:the\s+)?(?:fy\s?)?$")
_FY_TAIL = re.compile(r"(?i)(?:\s+(?:(?:financial|fiscal)\s+(?:year|period)|year|period))?\s*,?\s*")


def _span_norm(t: str) -> str:
    return re.sub(r"\s+", " ", _fy_canon(strip_marks(t))).strip(" .,;:!?").casefold()


def _two_col_table(row: str, pool: list[str]) -> bool:
    """Fail closed: every passage table that holds the quoted row has exactly two cells in EVERY row (header included), so a quote
    truncated to two cells of a wider row, or an empty cell read as a row break, cannot drop a Target/Actual/Status column."""
    r = _text(match_tokens(row))
    hold = [p for p in pool if r and r in _text(match_tokens(p))]
    if not hold:
        return False
    for p in hold:
        for pr in re.split(r"\n+|\|\s*\|", p):
            if "|" in pr and len([c for c in pr.strip().strip("|").split("|")]) != 2:
                return False
    return True


_TARGET_WORD = re.compile(r"(?i)\b(?:targets?|targeted|forecast\w*|budget\w*|plan(?:s|ned)?|projected|projections?|estimate[sd]?|estimated|goals?|aims?|aimed|expected|benchmarks?|required|sla|commitments?|ambitions?|anticipated|predicted|proposed)\b")
_TARGET_SENT = re.compile(r"(?i)\b(?:targets?|targeted|forecasts?|plan(?:s|ned)?)\b")
_OUTCOME_WORD = re.compile(r"(?i)\b(?:completed|achieved|met|compliance|compliant|delivered|within|done|spent)\b")
_ACTUAL_WORD = re.compile(r"(?i)\b(?:actuals?|outturn|achieved|completed|delivered)\b")
_TABLE_REF = re.compile(r"(?i)\b(?:below|above|table|figures?|following|these|shown)\b")


def _row_actual_only(row: str, key: str, pool: list[str]) -> bool:
    """T-376 fix 3, fail closed. For every passage holding the quoted two-cell row: (i) no header row of the table block above the row has a
    target/forecast/budget/plan word in its value column; (ii) a pipe-bearing unit holding the row has no words beyond the two cells (prose
    row); (iii) no non-table sentence naming the same FY says target/forecast/plan AND refers to the table or figures, or holds the row's value."""
    r = _text(match_tokens(row))
    hold = [p for p in pool if r and r in _text(match_tokens(p))]
    if not hold:
        return False
    val = row.strip().strip("|").split("|")[-1].strip()
    for p in hold:
        rows = [x for x in _ROW_SPLIT.split(p) if x.strip()]
        i = next((n for n, x in enumerate(rows) if "|" in x and r in _text(match_tokens(x))), None)
        if i is None:
            return False
        j = i
        while j > 0 and "|" in rows[j - 1]:
            j -= 1
        act = False
        for x in rows[j:i + 1]:
            if _is_sep(x):
                continue
            hc = [c.strip() for c in x.strip().strip("|").split("|")]
            if len(hc) != 2:
                return False
            if not re.fullmatch(r"[\d.,%£m\s]*", hc[1]):
                if _TARGET_WORD.search(hc[1]) and not _OUTCOME_WORD.search(hc[1]):
                    return False
                act = act or bool(_ACTUAL_WORD.search(hc[1]))
        for u in _units(p):
            t = _text(match_tokens(u))
            if "|" in u and r in t and t != r:
                return False
            if not act and "|" not in u and key in _fys(u) and _TARGET_SENT.search(u) and (_TABLE_REF.search(u) or (val and val in u)):
                return False
    return True


def _row_in_one_unit(row: str, pool: list[str]) -> bool:
    """T-376 d: the quoted row sits inside ONE `_units` unit of a pool passage (no whole-passage fallback), so a quote that straddles a row break is refused."""
    r = _text(match_tokens(row))
    return bool(r) and any(r in _text(match_tokens(u)) for p in pool for u in _units(p))


def _fy_attached(key: str, quote: str, span: str, sentence: str, after: str = "", pool: list[str] | None = None) -> bool:
    """T-293c2 re-check 3 (H2): `quote` states financial year `key` FOR the claim `span`: preposition + FY (+ "financial year") + optional comma,
    directly followed by the claim's text; or a flattened table row whose first cell is the FY and whose next cell holds the claim's figure."""
    fys = _fys(quote)
    if key not in fys or (len(fys) > 1 and _fy_row_conflict(sentence, quote)):
        return False
    q = _fy_canon(quote).strip()
    sn = _span_norm(span)
    for m in _FY.finditer(q):
        if not _fy293_ok(m) or f"{m.group(1)}/{m.group(3)[-2:]}" != key or not _FY_PREP.search(q[:m.start()]):
            continue
        t = _FY_TAIL.match(q, m.end())
        rest = _span_norm(q[t.end():])
        if rest and sn and sn == _span_norm(after) and re.match(re.escape(sn) + r"(?!\w|%|[.,]\d)", rest):
            return True
    figs = [_fig_text(s_, n) for s_ in [_blank_fy(strip_marks(after))] for n in _NUM.finditer(s_)]
    for row in re.split(r"\n+|\|\s*\|", q):
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if len(cells) == 2 and not re.sub(r"[\d.,%£m\s]", "", cells[1]) and key in _fys(cells[0]) and not re.sub(r"(?i)\bfy\b", "", _blank_fy(cells[0])).strip() \
                and figs and all(figures_in(f, cells[1]) for f in figs) and _two_col_table(row, pool or []) and _row_in_one_unit(row, pool or []) and _row_actual_only(row, key, pool or []):
            return True
    return False


def _label_covers(draft: str, a: int, b: int, covered: list[tuple[int, int]], quotes: list[str], pool: list[str],
                   spans: list[str] | None = None, other_item: list | None = None) -> list[tuple[int, int]]:
    """Ranges of draft[a:b] (with their year-label words) that the cited passages back: an FY token that the claim's own quote scope states
    for that FY, and a textual date that `_dates_ok` finds in the quote scope after a validity cue (valid, expires, until, ...)."""
    if not quotes or not pool:
        return []
    masked = _BLANK_KEEP.sub(lambda m: " " * len(m.group(0)), draft[a:b])
    scope = " ".join(quotes + [quote_scope(q, pool) or "" for q in quotes])
    quote = " ".join(quotes)
    out: list[tuple[int, int]] = []
    pairs = list(zip(quotes, spans if spans is not None else [""] * len(quotes)))
    for m in _FY.finditer(masked):
        if not _fy293_ok(m) or any(s <= a + m.start() < e for s, e in covered):
            continue
        key = f"{m.group(1)}/{m.group(3)[-2:]}"
        # T-293c2 re-check 3 (H2, fail closed): the FY is covered only when ONE quote holds it in the same shape as the draft and attached to
        # the claim: "(in|over|for|during|throughout|across) [the] [FY] <FY> [financial year|period][,]" directly followed by the claim's
        # text, or (flattened table) the FY as the first cell of the row whose next cell holds the claim's figure. Anything else refuses.
        _dt = _FY_TAIL.match(masked, m.end())
        if not any(_fy_attached(key, q, sp, masked, masked[_dt.end():], pool) for q, sp in pairs):
            continue
        pre = re.search(r"(?i)\bfy\s?$", masked[:m.start()])
        s1 = pre.start() if pre else m.start()
        lead = _LABEL_LEAD.search(masked[:s1])
        s0 = s1 - (len(lead.group(0)) if lead else 0)
        tail = _LABEL_TAIL.match(masked, m.end())
        out.append((a + s0, a + (tail.end() if tail else m.end())))
    for m in _DATE.finditer(masked):
        before = re.split(r"(?i),|;|\b(?:and|but|while|whereas|which)\b", masked[max(0, m.start() - 60):m.start()])[-1]   # same clause as the date
        if any(s <= a + m.start() < e for s, e in covered) or not _VALID_CUE.search(before):
            continue
        lead = _DATE_LEAD.search(masked[:m.start()])
        p0 = lead.start() if lead else m.start()
        # T-293c2 re-check 1 (H2): the date belongs to the claim only when it sits right after the claim's covered text; only validity
        # cue words may sit between ("... certificate is valid" + " to 3 September 2027"), never another subject ("and our insurance runs").
        prev = [e for s_, e in covered if e <= a + p0 and e >= a]
        if not prev:
            continue
        gap = masked[max(prev) - a:p0]
        if any(w not in _DATE_FILL for w in re.findall(r"[^\W\d_]+", gap.casefold())) or len(re.findall(r"[,;.:!?]", gap)) > 1:
            continue
        if not _dates_ok(m.group(0), quote, lambda: scope, pool, " ".join(pool)):
            continue
        subject_start = min(s_ for s_, e in covered if e == max(prev))
        if _date_subject_unbacked(draft[subject_start:max(prev)], m.group(0), quote + " \n " + scope, _t301b_hdr_ins(quote, pool)):
            if other_item is not None:
                other_item.append(m.group(0))   # T-301b e: the date is in the quote scope, but on another item: the caller blocks the sentence
            continue
        out.append((a + p0, a + m.end()))
    return out


def _uncovered_invented(draft: str, a: int, b: int, missing, evidence: str, scope: str | None = None) -> bool:
    """True when an uncovered trigger in draft[a:b] is a figure, code or name that `evidence` does not hold. A number must also
    be in `scope` (the quote and the row or sentence of the quote) with a word next to it that matches (T-235)."""
    masked = _BLANK_KEEP.sub(lambda m: " " * len(m.group(0)), draft[a:b])
    miss = [(s - a, e - a) for s, e in missing]
    hit = lambda m: any(s < m.end() and m.start() < e for s, e in miss)  # noqa: E731
    if any(hit(m) and not figures_in(m.group(0), evidence) for m in _CODE.finditer(masked)):
        return True
    if any(hit(m) and not (figures_in(_fig_text(masked, m), evidence) if scope is None else _num_in_context(masked, m, scope))
           for m in _NUM.finditer(masked)):
        return True
    ext: dict[int, int] = {}   # T-462 (M3): token end -> start of the first hit run in it; one check per token, so linear
    for m in _CAPS_RUN.finditer(masked):
        if not hit(m):
            continue
        if names_missing(m.group(0), evidence):
            return True
        te = m.end()
        while te < len(masked) and not masked[te].isspace():
            te += 1
        if te > m.end() or _ends_in_junk(masked, te):
            if _ends_in_junk(masked, te):   # token ends in junk: a lower-case fragment after spaces belongs to the name ("T\u00b2 omkins")
                k = te
                while k < len(masked) and masked[k].isspace():
                    k += 1
                if k < len(masked) and masked[k].islower():
                    te = k
                    while te < len(masked) and not masked[te].isspace():
                        te += 1
            ext.setdefault(te, m.start())
    # T-462 (M3): a run can stop at a No character or mark ("Tom Jones T\u00b2<ZWSP>omkins" -> "Tom Jones T\u00b2"); the text up to the end of its
    # whitespace-delimited token is checked too, as the name reads there
    return any(names_missing(masked[st:te], evidence) for te, st in ext.items())


_LABEL_SMALL = frozenset("a an and of the for to in on at by with or & vs".split())
_COMMIT = re.compile(r"(?i)\b(?:guarantee[sd]?|ensure[sd]?|always|never|every|will|shall|free|promise[sd]?|commit(?:s|ted)?|within|"
                     r"no\s+extra|at\s+no)\b")
_GAP_WORDS = frozenset("gap gaps input inputs clarification clarifications required requiring missing items points details".split())
_BULLET = r"^[\s\-\u2022*>#]+"
# T-252: a backstop narrowing of the exemption (NOT the guarantee: the fact triggers still run on exempt text). A heading never holds a predicate or a quantifier/commitment-like word (fail closed; seeded from review probes; a backstop only).
_PREDICATE = frozenset("""is are was were be been being am will would shall should can could may might must has have had do does did
    no not nor none nothing nobody zero nil free never always all every each any only guarantee guarantees guaranteed we our us you
    it its they their cost costs charge charges charged pay paid refund refunds refunded included includes include exclude excluded
    missing without extra more less than if when unless because so but yet also then
    arrive arrives arrived arriving attend attends attended attendance respond responds response inside within since fully
    certified accredited approved registered licensed insured compliant qualified trained gratis waived waive
    minute minutes hour hours day days week weeks month months year years second seconds instant instantly immediate immediately
    twenty sixty thirty forty fifty hundred thousand one two three four five six seven eight nine ten""".split())
# the product's own gap-section scaffolding wording: a heading made only of these words is exempt without title case
_SCAFFOLD = frozenset(("gap gaps input inputs clarification clarifications required requiring items points needing your firm "
                       "stated provided passages specified details").split()) | _LABEL_SMALL
_NUMBERED = re.compile(r"^(?:\d+(?:\.\d+)*[.)]?|[A-Za-z][.)]|\(?[ivxIVX]+[.)]|\(?[a-zA-Z]\))\s+\S")


def _norm_sentence(text: str) -> str:
    return " ".join(strip_marks(text).split()).casefold()


def _not_a_statement(draft: str, a: int, b: int) -> bool:
    """T-252: text that asserts nothing, so a missing claim is no gap. Judged line by line (bullets and markers removed); the
    sentence is exempt only when every line is one of:
      * empty: no letters or digits left ("-", "***");
      * a label: at most 4 words, one colon that ends the line (only markers, spaces and full stops after it), and no commitment
        word ("Contract value: [E-21]");
      * a heading: at most 6 words, no punctuation at the end, no commitment word, shaped like a heading (every word capitalised
        or a small connector, or it holds a gap word such as "Gaps" or "input"), and the NEXT non-blank line is a
        [NEEDS FIRM INPUT ...] bullet (the splitter merges a heading with the gap bullet under it, T-229).
    Anything else, including a line that is itself a statement, needs a model claim. No synonym list decides a statement is safe:
    the shapes are narrow and tied to a gap marker. (Title-case headings that are really claims, "We Guarantee One Hour", are
    also caught by `_CAPS_RUN` in `fact_triggers` when a claim covers the sentence; this branch only applies when none does.)"""
    orig = draft[a:b].split("\n")
    for k, line in enumerate(orig):
        ln = re.sub(_BULLET, "", strip_marks(line)).strip()
        if not re.search(r"[^\W_]", ln):
            continue
        num = _NUMBERED.match(ln) and re.match(r"^\(?\d+(?:\.\d+)*[.)]?\s+", ln)  # "3.2 Staffing Plan": the number is a label
        if num:
            ln = ln[num.end():]
        words = re.findall(r"[^\W\d_][\w'&/-]*", ln)
        low = {w.casefold() for w in words}
        if _COMMIT.search(ln) or re.search(r"\d", ln):
            return False
        if ln.count(":") == 1 and re.search(r":[\s.]*$", ln):
            if len(words) <= 4 and not (low & _PREDICATE):
                # T-262: a bare label with nothing after the colon asserts nothing, but claim-like wording ("Unlimited cleans:")
                # must not ride on that. It is exempt only when a marker or gap bullet follows the colon, or it is shaped like a
                # heading (every word capitalised or a small connector, or scaffolding words).
                nxt_l = next((x.strip() for x in orig[k + 1:] if x.strip()), "")
                marked = bool(re.search(r":[\s.]*\[[^\]]*\][\s.]*$", re.sub(_BULLET, "", line).strip()))
                heading = all(w[0].isupper() or w.casefold() in _LABEL_SMALL for w in words) or low <= _SCAFFOLD
                if marked or heading or re.sub(_BULLET, "", nxt_l).startswith("[NEEDS FIRM INPUT"):
                    continue
            return False
        if re.search(r"[.!?:;,]$", ln) or ":" in ln:
            return False
        nxt = next((re.sub(_BULLET, "", x).strip() for x in orig[k + 1:] if x.strip()), "")
        title = all(w[0].isupper() or w.casefold() in _LABEL_SMALL for w in words)
        md_or_num = bool(re.match(r"^\s*#{1,6}\s", line) or num or _NUMBERED.match(ln))
        shaped = (title or low <= _SCAFFOLD) and not (low & _PREDICATE) and not re.search(r"[,;()!?]", ln)
        if len(words) <= 6 and shaped and nxt.startswith("[NEEDS FIRM INPUT"):
            continue
        return False
    return True


# T-278: what may NOT follow "24/7" for it to be a 24/7 clause: a date tail ("24-7-2026", "24/7/2026", "24/7 2026"). "24/7/365" and
# "24-7-52" (days or weeks of the year) are the one exemption: they are real 24/7 clauses, so the reason names the clause.
_NOT_DATE = r"(?!(?!\s*[/\u2010\u2011-]\s*(?:365|52)\b)\s*[/\u2010\u2011-]\s*\d|\s+(?:19|20)\d\d\b)"
# T-262: wording that makes an uncovered run a commitment whatever its length. Used only by `_uncovered_clause` (main's `_COMMIT` also
# feeds the heading exemptions, which this widening must not tighten). Generic commitment, scope, exclusivity and superlative words.
_COMMIT_CLAUSE = re.compile(_COMMIT.pattern + r"|(?i:\b(?:includ(?:e|es|ed|ing)|unlimited|complimentary|dedicated|same[- ]day|free\s+of\s+charge|"
                            r"uniquely|unique|only|offers?|offered|offering|cover|covers|covered|coverage|provid(?:e|es|ed|ing)|"
                            r"best|leading|fastest|cheapest|lowest|award[- ]winning|number\s+one|full|(?:around|round)[- ]the[- ]clock|24/7" + _NOT_DATE + r")\b"
                            r"|\bno\s+(?:[\w'-]+\s+){0,2}(?:fees?|charges?|costs?|surcharges?|premium)\b"
                            r"|\bwithout\s+(?:any\s+)?(?:fees?|charges?|costs?|surcharges?)\b|\bwaiv(?:e[sd]?|ing|ers?)\b|\bnil\s+(?:cost|charge|fee)\b"
                            r"|\bat\s+all\s+times\b|\bany\s*time\b|\ball\s+(?:sites|cases|hours)\b"
                            r"|\b(?:around|round)[\s‐‑-]+the[\s‐‑-]+clock\b|\ball[\s‐‑-]+year[\s‐‑-]+round(?![\w‐‑-])|\bon\s+all\s+(?:[\w'-]+\s+){0,2}sites\b)")
# T-292b: a credential, possession or insurance word makes even a one-word uncovered run a clause ("... [E-1] and we are insured."):
# a short run is only scaffolding when it asserts no such thing. Fail closed. Covers OPINION_NEVER's credential and possession words
# (except bare have/has/had, too common in honest scaffolding) with their word forms, plus common tender credential words. Matched on the
# raw run and on `_fold_text(raw)` (look-alike letters, zero-width and soft-hyphen spellings). "certificate" is deliberately left out (t278
# honest tail "(certificate on file)"); "(held on file)", "which we hold", "as approved", "as audited" block (accepted fail-closed cost).
_CRED_CLAUSE = re.compile(r"(?i)\b(?:insur(?:ed|ances?|ers?)|accredit\w*|certif(?:ied|icated|ications?)|licen[cs](?:ed|es?|ing)|"
                          r"regist(?:ered|rations?)|approv(?:ed|als?)|vett(?:ed|ing)|audited|trained|awards?|awarded|won|holds?|held|iso|"
                          r"members?|memberships?|qualifi(?:ed|cations?)|cover(?:ed|age)?|checked|screened|authori[sz](?:ed|ations?)|"
                          r"compliant|compliance|chartered|bonded|indemnified|indemnity|verified|endorsed|recogni[sz]ed|dbs|own(?:s|ed)?|"
                          r"carr(?:y|ies|ied)|employ(?:s|ed)?|operat(?:e|es|ed)|guarantee[sd]?|"
                          r"liability|pl|cscs|niceic|rated|graded|inspected|assessed|tested|passed|cleared|clearance|prequalifi\w*|framework|"
                          r"listed|enrolled|permit\w*|corp|underwritten|warrant\w*|protected|"
                          # T-494: assessment words (re-/pre- forms too), B Corp spellings, EL, DPS, list and register words
                          r"(?:re|pre)?assessed|appraised|evaluated|benchmarked|scored|monitored|reviewed|bcorp|b[\s-]+corporation|"
                          r"short-?listed|(?-i:EL|DPS)|on\s+(?:the\s+)?(?:register|roster))\b")
# T-494: bare possession ("and we have a fleet", "and we run a fleet", "and we lease 2 depots"): have/run/lease, then at most two adverbs, then a
# determiner, possessive or number, then a noun. Narrow on purpose: no participle between ("as we have set out a plan" is not matched), and a few
# honest nouns ("have a look", "have a say") are excluded. "as we have said", "run by the council", "we have no comment" do not match.
_NUMW = r"(?:a|an|our|own|\d+|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)"
_POSSESS = re.compile(r"(?i)\b(?:have|has|had|run|runs|lease|leases|leased)\s+(?:(?:\w+ly|also|always|now|still|just|even)\s+){0,2}" + _NUMW +
                      r"\s+(?!(?:look|say|word|moment|chance|chat|think|view|duty|plan)\b)\w+")
# T-494: exact honest scaffold phrases. A run is recovered only when (1) it is exactly one phrase (an optional leading "and" or comma and
# trailing punctuation aside), never removed from inside a longer run, and (2) it opens its sentence or follows a citation with no other
# words before it (a run after a semicolon is split off). Anything else gets the normal credential check (fail closed).
_SCAFFOLD_PHRASES = re.compile(r"(?i)(?:as\s+listed\s+(?:below|above)|listed\s+above|passed\s+to\s+(?:us|the\s+council)|where\s+permitted|"
                               r"as\s+permitted|as\s+time\s+permits|run\s+by\s+the\s+council|where\s+the\s+weather\s+permits|tried\s+and\s+tested)")
_SENT_END = re.compile(r"[.!?;\n\[]")   # T-500: named; the text after a run up to the end of its clause
_RUN_LEAD, _RUN_TAIL = re.compile(r"(?i)^[\s,;(\[]*(?:and\b[\s,]*)?"), re.compile(r"[\s.,;:)\]]*$")


def _cred_clause(raw: str, recover: bool = True) -> bool:
    for t in (raw, _fold_text(raw)):
        t = _RUN_TAIL.sub("", _RUN_LEAD.sub("", t, count=1), count=1)
        if recover and _SCAFFOLD_PHRASES.fullmatch(t):
            continue
        if _CRED_CLAUSE.search(t) or _POSSESS.search(t):
            return True
    return False


_OUR_STAFF = re.compile(r"(?i)\bour\s+staff\b")


def _short_run_clause(raw: str, recover: bool = True, after: str = "") -> bool:
    """T-494b: the decision for a SHORT uncovered run (below `_FRAG_MIN_WORDS` content words) is an ALLOWLIST, so it fails closed: a word not on the list blocks.
    The run is scaffolding only when every content word (not in `_STOP`, two or more characters, casefolded after `_fold_text`) is in
    `SCAFFOLD_ALLOW` (OPINION_VOCAB plus scaffold words that cannot carry a claim), or the whole run is one `_SCAFFOLD_PHRASES` phrase. Any other word
    (a credential, possession, list or prefixed verb, a noun, a look-alike spelling) makes the run a clause. Read on the raw text and on the
    folded text; a failure on either blocks. A bare number is allowed only straight after a reference noun ("page 12", "section 4")."""
    for t in (raw, _fold_text(raw)):
        t = _RUN_TAIL.sub("", _RUN_LEAD.sub("", t, count=1), count=1)
        if recover and _SCAFFOLD_PHRASES.fullmatch(t):
            continue
        if _COUNCIL_WORD.search(t) and (_PRONOUN_WE.search(t) or _COUNCIL_ENDORSE.search(t)):
            return True   # T-494b R1: "we work for / are trusted by / have the support of the council" is a relationship claim
        if _PRONOUN_WE.search(t) and _VAGUE_SELF_PRAISE.search(_IN_OUR_EXPERIENCE.sub(" ", t)):
            return True   # T-500: "and we are trusted", "and we have experience" state a reputation or track record
        has_digit = any(ch.isdigit() for ch in t) or bool(_DATE_AFTER.match(after))   # the date directly follows the run ("expires 31 March 2027") and is dropped from it
        prev = ""
        t = _OUR_STAFF.sub(" ", t)   # the subject "Our staff are trained ..." only; a bare "have staff" or "a staff" is not scaffolding
        for m in _CLAUSE_TOK.finditer(t):
            w = m.group(0)
            if not w[0].isalnum() or len(w) < 2:
                continue
            w = w.casefold()
            if w.endswith(("'s", "\u2019s")):
                w = w[:-2]
            if w in _STOP:
                continue
            if w in _DATE_GATED and not has_digit:
                return True
            if not (w in SCAFFOLD_ALLOW or (w.isdigit() and prev in _REF_NOUNS)):
                return True
            prev = w
    return False


_FRAG_MIN_WORDS = 3   # content words in one uncovered run that make it a clause of its own, not scaffolding
# headings: pronouns, calendar words and "will/shall" are fine in a heading ("Day porter service", "Weeks -6 to -1", "what we will do"); a
# heading still fails on any other predicate word or commitment-like word. Digits are fine too: `fact_triggers` still checks every figure.
_HEAD_OK = frozenset("we our us you it its they their day week weeks month months year years will shall response when".split())
_HEAD_COMMIT = re.compile(_COMMIT.pattern + r"|(?i:\b(?:unlimited|complimentary|dedicated|same[- ]day|uniquely|unique|only|best|leading|fastest|"
                          r"cheapest|lowest|award[- ]winning|number\s+one|(?:around|round)[- ]the[- ]clock|all[- ]year[- ]round(?![\w‐‑-])|24/7" + _NOT_DATE + r")\b)")
# T-268: verbless heading-shaped lines that are commitments ("Price freeze for the contract term", "Weekend cover at standard rates",
# "Two-hour emergency response", "Service credits for missed cleans", "Penalty-free cancellation", "one hour" after "Response time:").
# Generic commitment nouns (price/rate/credit/cover/cancellation/response terms) and "<number> <time unit>". A line that hits this is an
# uncovered clause wherever it sits; honest sentence-case headings hold none of it.
_VL_NUM = (r"(?:\d+(?:[.,]\d+)?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty(?:[- ]four)?|thirty|forty|"
             r"fifty|sixty|ninety|hundred|half|single)")
_VL_UNITS = "hour|minute|min|day|week|month|year|hr"   # T-279: one list; _HEAD_VERBLESS and _VL_STRONG use it, _VL_STRONG_IN drops week|month|year
_VL_UNITS_IN = "hour|minute|min|day|hr"
_HEAD_VERBLESS = re.compile(r"(?i)\b(?:freeze|frozen|rates?|credits?|penalt(?:y|ies)|cancell?ations?|refunds?|discounts?|rebates?|emergency|"
                            r"weekends?|bank\s+holidays?|call-?outs?|neutral|24/7" + _NOT_DATE + r"|sla)\b|\b" + _VL_NUM +
                            r"[\s\u2010\u2011-]+(?:" + _VL_UNITS + r")s?\b"
                            r"|\b(?:uplift|increases?|rises?)\s+(?:none|nil)\b|\bno\s+(?:price\s+|fee\s+|cost\s+)?(?:uplift|increases?|rises?)\b"
                            r"|\b(?:fees?|charges?|costs?|pric(?:e|es|ing))\s+(?:none|nil)\b")
# T-277: every 24/7 pattern carries a lookahead so a date (24-7-2026, 24/7/2026, and "24-7" + "2026" once split into tokens) is not "24/7 cover"
# T-271b: STRONG verbless terms only (no weak heading nouns), used where main never looked: text inside brackets, the last segment after a
# separator, and a later uncovered run. Honest headings with list words still block exactly as on main (fail closed).
# T-273: one list of "state" words that make a commercial label a commitment ("fees frozen", "Fees: frozen"); shared by _VL_CORE and _LV_VALUE
_VL_STATE = r"(?:fixed|frozen|held|locked|capped|unchanged|guaranteed|protected|stable|static)"
_VL_CORE = (r"(?i)\b(?:freeze|frozen|penalt(?:y|ies)|cancell?ations?|refunds?|call-?outs?|24/7" + _NOT_DATE + r"|sla|surcharges?|priority|zero|"
            # T-273: round-the-clock / around-the-clock / all-year-round and their hyphen or space variants (the commitment-clause list had them; this one did not)
            r"(?:around|round)[\s\u2010\u2011-]+the[\s\u2010\u2011-]+clock|(?:(?:all|every)[\s\u2010\u2011-]+)?year[\s\u2010\u2011-]+round(?![\w‐‑-])|day[\s\u2010\u2011-]+and[\s\u2010\u2011-]+night|24\s*[/\u2010\u2011-]\s*7" + _NOT_DATE + r"|"
            r"next\s+(?:working\s+)?days?|fixed\s+(?:pric\w*|rates?|fees?|costs?)|pric(?:e|es|ing)\s+(?:lock\w*|cap\w*|match\w*|promise\w*|guarantee\w*)|"
            r"lock(?:ed)?\s+in|(?:uplift|increases?|rises?)\s+(?:none|nil)|no\s+(?:price\s+|fee\s+|cost\s+)?(?:uplift|increases?|rises?)|"
            r"(?:fees?|charges?|costs?|pric(?:e|es|ing))\s+(?:none|nil)|(?:uplifts?|rates?|pric(?:e|es|ing)|fees?|charges?|costs?|surcharges?)\s+" + _VL_STATE + r")\b|\b" + _VL_NUM)
_VL_STRONG = re.compile(_VL_CORE + r"[\s\u2010\u2011-]+(?:" + _VL_UNITS + r")s?\b")
_VL_STRONG_IN = re.compile(_VL_CORE + r"[\s\u2010\u2011-]+(?:" + _VL_UNITS_IN + r")s?\b")   # inside brackets "(10 weeks to go-live)" is a timeline
# Precedence note: _VL_CORE is "(?:words)\\b|\\b<number>"; the unit suffix in _VL_STRONG applies only to the number branch, the words match alone.
# T-273: a commercial label and its value on separate segments ("Uplift: none", "Fees\n---\nnil"): the value alone ("none", "nil", "no change")
# is the commitment. Label list is commercial nouns only, so "Conflicts of interest: none" is not touched.
_LV_LABEL = re.compile(r"(?i)\b(?:uplifts?|increases?|rises?|fees?|charges?|costs?|surcharges?|pric(?:e|es|ing)|rates?)\s*$")
_LV_VALUE = re.compile(r"(?i)\s*(?:" + _VL_STATE + r"|none|nil|nought|no\s+(?:change|uplift|increases?|rises?|fees?|charges?|costs?))\s*")


def _label_value(prev: str, seg: list[tuple[str, int, int]]) -> bool:
    return bool(prev and _LV_LABEL.search(prev) and _LV_VALUE.fullmatch(_bracket_words(seg, False)))


_CLAUSE_TOK = re.compile(r"[^\W_][\w'&\u2010\u2011-]*|;|\n|(?<=\s)[-\u2013\u2014](?=\s)|:|[()]")
_BOUNDARY = ("\n", ":")


def _heading_prefix(toks: list[tuple[str, int, int]], covered: list[tuple[int, int]]) -> bool:
    """True when the words in `toks` (one segment before a newline, ' - ' or ':') look like a heading: few words, no
    predicate or commitment word outside brackets, and only a mild 'we will ...' inside brackets."""
    words = [t for t in toks if t[0] not in "()"]
    if not words or any(any(s <= a and b <= e for s, e in covered) for _, a, b in words):
        return False
    depth, outside, inside = 0, [], []
    for w, a, b in toks:
        if w == "(":
            depth += 1
        elif w == ")":
            depth = max(0, depth - 1)
        else:
            (inside if depth else outside).append(w)
    if not outside or len(outside) > 12 or len(inside) > 14:
        return False
    nw = lambda ws: re.sub(r"(?i)\b(?:will|shall)\b", " ", re.sub(r"(?i)\b(\w+)[\u2010\u2011-]free\b", r"\1free", " ".join(ws)))
    if {w.casefold() for w in outside} & (_PREDICATE - _HEAD_OK) or _HEAD_COMMIT.search(nw(outside)):
        return False
    return not _HEAD_COMMIT.search(nw(inside))


def _bracket_words(seg: list[tuple[str, int, int]], want_inside: bool) -> str:
    """The words of a segment outside (or inside) parentheses ("Mobilisation plan (10 weeks to go-live)" holds no commitment word outside)."""
    depth, out = 0, []
    for w, _, _ in seg:
        depth += w == "("
        if w == ")":
            depth = max(0, depth - 1)
        elif w != "(" and bool(depth) == want_inside:
            out.append(w)
    return " ".join(out)


def _outside_brackets(seg: list[tuple[str, int, int]]) -> str:
    return _bracket_words(seg, False)


def _strong_hit(seg: list[tuple[str, int, int]]) -> bool:
    """T-271b: a strong verbless commitment anywhere in the segment; bracket text counts for short time units only."""
    out = _bracket_words(seg, False)
    return bool(_VL_STRONG.search(out) or _VL_STRONG_IN.search(out) or _VL_STRONG_IN.search(_bracket_words(seg, True)))


def _sep_tail(draft: str, c: int, j: int, limit: int, toks: list[tuple[str, int, int]], starts: list[int],
              covered: list[tuple[int, int]]) -> str | None:
    """T-279: a weak noun that follows a cite after "," "/" "[" or "and" ("[E-1], weekend rates.", "[E-1] and service credits.",
    "[E-1] / weekend rates.", "[E-1] [weekend rates]."). The segment runs from the separator to the next cite, the next boundary token
    or the sentence end, so "[E-1], [E-2]." and "[E-1] and [E-2]." hold no words. Covered words are dropped, the rest is tested like a
    "(...)" group. A bare plain word after a cite (no separator) is left to the run logic. Linear: each segment ends at the next cite."""
    if j >= len(toks) or starts[j] >= limit:
        return None
    gap = draft[c:starts[j]]
    if re.search(r"\w", gap):
        return None
    first = toks[j][0].lower()
    if not (re.search(r"[,/\[&]", gap) or first in ("and", "or", "&")):
        return None
    k = bisect.bisect_left(starts, limit, j)
    seg = []
    for t in toks[j:k]:
        if t[0] in (";", "(", ")", ":", "\n"):
            break
        seg.append(t)
    rest = [t for t in seg if t[0].lower() not in ("and", "or") and not re.fullmatch(r"[-\u2013\u2014]", t[0])
            and not any(s <= t[1] and t[2] <= e for s, e in covered)]
    if rest:
        txt = " ".join(t[0] for t in rest)
        if _VL_STRONG.search(txt) or _HEAD_VERBLESS.search(txt) or _COMMIT_CLAUSE.search(txt):
            return txt
    return None


def _post_cite_tail(draft: str, a: int, b: int, toks: list[tuple[str, int, int]], covered: list[tuple[int, int]]) -> str | None:
    """T-277: text that follows a citation as a "(...)" group or a "; ..." segment is checked like T-271b's last segment after ' - ' or ':'
    ("<claimed> [E-1] (service credits).", "<claimed> [E-1]; weekend rates.", "<claimed> [E-1] (fees: none)."). Walks the groups that
    follow each cite directly (a "(" group to its closing bracket, a ";" segment to the next ";" or the end) and stops at the first plain
    word, which the run logic handles. A group blocks on a strong or weak verbless commitment, a commitment word or a label/value pair.
    T-278: text a claim covers is dropped and the remainder is tested ("(Our staff are trained to BICSc standards, service credits)").
    Honest tails ("(see Appendix C)", "; see schedule") hold none of these. Cost is linear: cite ends are located by bisect over the token
    starts, and a cite that sits inside a group already examined (same opener kind, or a group that is itself nested) is skipped because
    that group's text already holds it; so an unclosed "(" is scanned to the sentence end once, not once per cite."""
    starts = [t[1] for t in toks]
    cites = [(a + m.start(), a + m.end()) for m in _cite.CITE.finditer(draft[a:b])]
    ends = [e for _, e in cites]
    done: set[int] = set()
    # T-280: last_j / last_k / last_nested describe ONLY the latest group examined, not a stack. That is enough because groups chained after
    # a cite are contiguous (each starts where the previous one ended) and every group the skip rule drops is contained in the text of the
    # group examined just before it, so the latest group is always the one whose extent can contain the next opener.
    last_j, last_k, last_nested = -1, -1, False   # the most recent group examined: opener index, end index, started inside another group
    for ci, c in enumerate(ends):
        j = bisect.bisect_left(starts, c)
        hit = _sep_tail(draft, c, j, cites[ci + 1][0] if ci + 1 < len(cites) else b, toks, starts, covered)
        if hit:
            return hit
        while j < len(toks) and toks[j][0] in ("(", ";") and j not in done:
            kind = toks[j][0]
            inside = j < last_k
            if inside and (kind == toks[last_j][0] or last_nested):
                # T-280: the skip is safe only while two invariants hold. (1) Containment: the already-examined group (last_j..last_k) always
                # contains the skipped one, so its words were tested already (a same-kind "(" ends at its matching ")", a nested ";" group ends
                # at the next ";" at depth <= 0, an unclosed group runs to the end as the enclosing one does). (2) The danger is an enclosing "(" group,
                # which is scanned with the weaker _VL_STRONG_IN (no "week|month|year"), swallowing a skipped ";" group that would have been
                # scanned with _VL_STRONG. _HEAD_VERBLESS is tested on every group and is built from the same _VL_UNITS as _VL_STRONG, so
                # every unit is still caught on the enclosing group. Keep _VL_STRONG and _HEAD_VERBLESS on _VL_UNITS (pinned in
                # tests/test_tender_claimcheck_t280.py).
                break   # already part of an examined group's text
            k, depth = j + 1, 1 if kind == "(" else 0
            while k < len(toks):
                w = toks[k][0]
                if w == "(":
                    depth += 1
                elif w == ")":
                    depth -= 1
                    if depth <= 0 and kind == "(":
                        break
                elif w == ";" and kind == ";" and depth <= 0:
                    break
                k += 1
            done.add(j)
            last_j, last_k, last_nested = j, k, inside
            grp = [t for t in toks[j + 1:k] if t[0] not in "();:" and not re.fullmatch(r"[-\u2013\u2014]", t[0])]
            rest = [t for t in grp if not any(s <= t[1] and t[2] <= e for s, e in covered)]   # T-278: covered words are dropped, not the group
            if rest:
                txt = " ".join(t[0] for t in rest)
                strong = _VL_STRONG_IN if kind == "(" else _VL_STRONG
                if strong.search(txt) or _HEAD_VERBLESS.search(txt) or _COMMIT_CLAUSE.search(txt):
                    return " ".join(draft[rest[0][1]:rest[-1][2]].split()) if len(rest) == len(grp) else txt
            j = k + (1 if kind == "(" else 0)  # ";" stops AT the next ";", "(" after its ")"
    return None


_EMPTY_CELL = re.compile(r"\|\s*\|")


def _clause_backed(clause: str, ids, passages: dict[int, str], outside_ids: set[int]) -> bool:
    """T-293b: the uncovered clause of a cited sentence is itself backed by one sentence or row of a cited, available passage: that unit
    shares two content words with it and passes the figure, name, negation and added-purpose rules exactly as a supported claim
    does ("insurance of \u00a35,000,000 any one occurrence" against "Public liability insurance with a limit of indemnity of
    \u00a35,000,000 any one occurrence"). A clause with no cited passage, or whose figure or name no unit holds, is not backed."""
    clause = re.sub(r"(?i)^[\s,;]*(?:and|or|plus|also|as well as)\b[\s,]*", "", clause).strip(" ,;.")
    pass_ids = [n for n in ids if n in passages and n not in outside_ids]
    if not clause or not pass_ids or any(n not in passages or n in outside_ids for n in ids):
        return False
    texts = [passages[n] for n in pass_ids]
    if any(_EMPTY_CELL.search(t) for t in texts):
        return False   # R6-H1: an empty table cell ("| |", "||") is a blank or nil value that _units would drop: fail closed
    evidence = " ".join(texts)
    # R1-H1: qualifier and negation words change what a figure means ("over \u00a35m", "each", "no cover"): never dropped as stop words
    ctoks = [_stem(w) for w in match_tokens(_COVER_FILLER.sub(" ", clause)) if (w not in _STOP or w.casefold() in _QUALIFIERS) and w != "\u00a3"]
    if len(ctoks) < 2:
        return False
    cnums = {t for t in ctoks if t[0].isdigit()}
    for unit in (u for t in texts for u in _units(t)):
        utoks = [_stem(w) for w in match_tokens(_COVER_FILLER.sub(" ", unit))]
        if ({w.casefold() for w in match_tokens(clause)} & _BASIS) - {w.casefold() for w in match_tokens(unit)}:
            continue   # R1-L1: "per claim" is not "any one occurrence": a basis word of the clause must be in the unit itself
        if not _unit_words_allowed(clause, unit):
            continue   # R3-H1: outside the clause's own words the unit may hold only a plain "we hold" frame
        if not _unit_is_bare_clause(clause, unit):
            continue   # R8-H1: fail-closed allowlist, see _unit_is_bare_clause
        if _neighbour_qualifies(unit, texts, clause):
            continue   # R3-H1: an adjacent unit with a back-reference or risk word may qualify the unit ("This policy was cancelled")
        if not _extract_of(ctoks, cnums, utoks) or partial_count_missing(clause, unit) or not quote_big_enough(clause, unit):
            continue
        # a partial count in the unit ("30 of 42 hold a CSCS card") is never lent to a clause that states only the whole
        if any(not set(re.findall(r"\d+(?:\.\d+)?", pc)) <= set(re.findall(r"\d+(?:\.\d+)?", clause)) for pc in partial_counts(unit)):
            continue
        if (figures_supported(clause, unit, evidence, texts) and not names_missing(clause, evidence)
                and not negated_by_evidence(clause, evidence) and not negating_cell(clause, unit, texts)
                and not added_purpose_missing(clause, evidence)):
            return True
    return False


_QUALIFIERS = frozenset("no not never over under than per each only up least most".split())
_NT = re.compile(r"n['\u2019]t\b", re.I)
_RISK_WORDS = frozenset(
    """no not never none nor neither cannot without lack lacks lacking lapsed lapse expired expire expires cancelled canceled
    terminated withdrawn revoked suspended previously formerly formerly once until pending applying apply applied seeking seek
    limited limit limits capped restricted quote quoted quotation require requires required requiring requirement requirements must should shall may might could would
    will if unless intend intends intended plan plans planned proposed proposing target expect expected aim aims hope hopes
    had was were ceased ended since subcontractor subcontractors sub-contractor sub-contractors subcontracted supplier suppliers
    bidder bidders tenderer tenderers partner partners third party parties""".split())
_UNIT_ALLOW = frozenset("we our the company ltd hold holds have has is are currently also with a an of and in for any one per".split())
_COVER_NOUNS = frozenset("employers employer employers' public professional products product insurance liability indemnity cyber motor fleet limit cover operatives staff all".split())
_BACKREF = frozenset("this that it its these those they them their then policy policies cover covers card cards certificate certificates cert".split())


_PLAIN_CHARS = re.compile(r"[A-Za-z0-9\s\u00a3%.,:;'\u2019()/&|\-]*")


_PUNCT_TOKEN = re.compile(r"(?:^|\s)[^\w\s]+(?=\s|$)|(?i:\bn/?a\b|\btbc\b|\btbd\b)")


def _dash_like(u: str) -> bool:
    """R5-H1: a bare dash, slash, pipe or other punctuation-only token (a schedule's "nil"), or n/a, tbc, tbd, is off-list. A sentence-final "." is fine."""
    s = re.sub(r"\.\s*$", "", u.strip())
    return bool(_PUNCT_TOKEN.search(s) or _GLUED_NIL.search(s) or "\t" in u or _DOUBLE_DELIM.search(s))


# R7-H1 (fail closed): a nil or empty value glued to the label ("PLC:-", "PLC-", "PLC:/", "PLC:", "PLC,,", "PLC;;", "PLC\t\t"). After the
# sentence-final full stop is removed, a unit may not end in punctuation (other than a closing bracket, quote or %), hold a tab or two
# delimiters in a row, or hold a punctuation-only run glued to a word or delimiter.
_GLUED_NIL = re.compile(r"[^\w\s%)'\u2019]\s*$|(?<=[\w:;,.)])[^\w\s%.,:;()'\u2019\u00a3]+(?=\s|$)")
_DOUBLE_DELIM = re.compile(r"[,;:]\s*[,;:]")


# R8-H1 (fail closed, replaces the R5-R7 denylist of nil shapes for this path): a cover/label line backs a clause only when, once the
# clause is removed, what is left is an optional "We hold " / "We also hold " BEFORE it and an optional final full stop AFTER it,
# whitespace only. A colon, bracket, quote, "%", dash, empty cell, tab, second delimiter, trailing word or any other text is not on the
# list, so it can never be read as backing ("PLC:(-).", "PLC:()", "PLC:%"). The clause and the unit are both put through _COVER_FILLER
# first, so "with a limit of indemnity of" on one side and not the other does not matter.
_BARE_BEFORE = re.compile(r"(?:we\s+(?:also\s+)?hold)?", re.I)
_BARE_AFTER = re.compile(r"\.?")


def _unit_is_bare_clause(clause: str, unit: str) -> bool:
    if "\t" in unit:
        return False   # R7-H1: a tab is a column separator (an empty cell), never plain spacing
    cwords = [w for w in _COVER_FILLER.sub(" ", clause).split() if w.casefold() != "of"]
    if not cwords:
        return False
    flat = _COVER_FILLER.sub(" ", unit)
    # "of" may be present on one side only once the filler is gone ("insurance with a limit of indemnity of" -> "insurance")
    m = re.search(r"(?:\s+of)?\s+".join(re.escape(w) for w in cwords), flat, re.I)
    if not m:
        return False   # the clause is not in the unit as one run of words: not a bare line, fail closed
    return bool(_BARE_BEFORE.fullmatch(flat[:m.start()].strip()) and _BARE_AFTER.fullmatch(flat[m.end():].strip()))


def _unit_words_allowed(clause: str, unit: str) -> bool:
    """R3-H1 (allowlist, fail closed): every alphabetic word of the unit, after cover filler is removed, is a word of the clause
    (by stem) or one of `_UNIT_ALLOW`. Any other word (a negator, a tense, a third party, a requirement) means the unit does not back
    the clause."""
    if not _PLAIN_CHARS.fullmatch(unit):
        return False   # R4-M1: a symbol, a question mark or a non-Latin letter is off-list
    cw = {_stem(w) for w in re.findall(r"[A-Za-z][A-Za-z'-]*", clause)}
    for w in re.findall(r"[A-Za-z][A-Za-z'-]*", _COVER_FILLER.sub(" ", unit)):
        if w.casefold() in _UNIT_ALLOW or _stem(w) in cw or w.casefold() in cw:
            continue
        return False
    return True


def _neighbour_qualifies(unit: str, texts: list[str], clause: str = "") -> bool:
    for t in texts:
        us = _units(t)
        for i, u in enumerate(us):
            if u != unit:
                continue
            for n in us[:i] + us[i + 1:]:   # R4-H1: every other unit of the passage
                ws = {w.casefold() for w in re.findall(r"[A-Za-z][A-Za-z'-]*", n)}
                cw = {w.casefold() for w in re.findall(r"[A-Za-z][A-Za-z'-]*", clause)}
                for frag in re.split(r"(?<=[.!?])\s+(?=[\u00a3\d(\[\'\"\u2018\u201c])", n):   # R6-L1/R7-L1: a wordless figure ("\u00a30.", "0.", "(0).", "'0'.") the clause lacks qualifies, fail closed
                    if not re.search(r"[A-Za-z]", frag) and set(re.findall(r"\d+(?:\.\d+)?", frag.replace(",", ""))) - set(re.findall(r"\d+(?:\.\d+)?", clause.replace(",", ""))):
                        return True
                lead = re.match(r"[(\[\'\"\u2018\u201c\s]*\u00a3?(\d[\d,]*(?:\.\d+)?)%?[)\]\'\"\u2019\u201d]*\s+[A-Za-z]", n)   # R7-L1: a bare figure glued to the front of the line
                if lead and lead.group(1).replace(",", "") not in set(re.findall(r"\d+(?:\.\d+)?", clause.replace(",", ""))):
                    return True
                if not _PLAIN_CHARS.fullmatch(n) or _dash_like(n) or ws & (_BACKREF | _RISK_WORDS) or _NT.search(n) or ws - (_UNIT_ALLOW | _COVER_NOUNS | cw):   # allowlist: any other word may qualify
                    return True
    return False


_BASIS = frozenset("claim occurrence event aggregate annum annual annually".split())


def _extract_of(ctoks: list[str], cnums: set[str], utoks: list[str]) -> bool:
    """T-293b (review H1): the clause's content words and numbers, in order, are an extract of one unit: at most 4 unit tokens between
    two of them, no figure inside a gap, and no figure of the unit within 3 tokens either side that the clause lacks. So every word
    and number of the clause is in the unit; a word it adds ("no excess", "products") or a figure it misreads ("12 of our vans
    are electric" against "12 vans, of which 4 are electric") fails."""
    cset = set(ctoks)
    for i0, t in enumerate(utoks):
        if t != ctoks[0]:
            continue
        pos, last, ok = [i0], i0, True
        for c in ctoks[1:]:
            j = next((j for j in range(last + 1, min(len(utoks), last + 6)) if utoks[j] == c), None)
            if j is None:
                ok = False
                break
            if any(x[0].isdigit() and x not in cnums for x in utoks[last + 1:j]) or any(x[0].isdigit() for x in utoks[last + 1:j] if x not in cset):
                ok = False
                break
            pos.append(j)
            last = j
        if ok and not any(x[0].isdigit() and x not in cnums for x in utoks[max(0, i0 - 3):i0] + utoks[last + 1:last + 4]):
            return True
    return False


def _uncovered_clause(draft: str, a: int, b: int, covered: list[tuple[int, int]]) -> str | None:
    """T-262 (security, T-252 review suggestion 4): a supported claim that covers only PART of a sentence must not vouch for
    the rest ("... trained to BICSc standards and we guarantee an emergency response within one hour"). Walk the sentence's
    words (citation and gap markers blanked, stop words ignored); a run of consecutive content words that no claim covers,
    ended by covered text, a semicolon or the sentence end, is an uncovered clause when it holds a commitment word
    (`_COMMIT_CLAUSE`) or at least `_FRAG_MIN_WORDS` content words. A conjunction or comma does NOT end a run (an invented clause
    could otherwise be chopped into pieces below the minimum). Exempt: a line-initial heading (a segment ended by a newline, ' - ' or
    ':' that is heading-shaped, `_heading_prefix`), and a leading all-capitalised name phrase (names are checked by `fact_triggers`).
    Several claims covering several halves leave no run. A trailing scaffold such as ", as set out in [E-1]." has too few content
    words to count. Returns the clause text with whitespace collapsed, or None."""
    masked = _BLANK_KEEP.sub(lambda m: " " * len(m.group(0)), draft[a:b])
    toks = [(m.group(0), a + m.start(), a + m.end()) for m in _CLAUSE_TOK.finditer(masked)]
    # heading segments: a line-initial segment ended by a newline, ' - ' or ':' that is heading-shaped (or already covered) is dropped
    drop: set[int] = set()
    i, prev_dropped, prev_words = 0, False, ""
    while i < len(toks):
        k = i
        while k < len(toks) and toks[k][0] not in _BOUNDARY and not re.fullmatch(r"[-\u2013\u2014]", toks[k][0]):
            k += 1
        if k >= len(toks):
            tail = toks[i:]   # T-271b: the last segment, after a ' - ', ':' or newline ("<claimed> [E-1] - price freeze.")
            # T-273: the tail also fails on weak commercial nouns ("[E-1]: weekend rates.") and on a label/value pair ("Fees: nil")
            if i > 0 and tail and not any(any(s <= t[1] and t[2] <= e for s, e in covered) for t in tail) \
                    and (_strong_hit(tail) or _HEAD_VERBLESS.search(_outside_brackets(tail)) or _label_value(prev_words, tail)):
                return " ".join(draft[tail[0][1]:tail[-1][2]].split())
            break
        seg = toks[i:k]
        line_start = i == 0 or toks[i - 1][0] == "\n" or (re.fullmatch(r"[-\u2013\u2014]", toks[i - 1][0]) and (i == 1 or toks[i - 2][0] == "\n"))
        # a segment right after a heading's own ' - ' / ':' separator continues that heading ("Case study 1 - Eastvale Borough Council (...)")
        gated = bool(seg) and (line_start or (prev_dropped and toks[k - 1 if not seg else i - 1][0] != "\n"))
        if not any(any(s <= t[1] and t[2] <= e for s, e in covered) for t in seg) and _label_value(prev_words, seg):
            return " ".join(draft[seg[0][1]:seg[-1][2]].split())   # T-273: "Uplift: none" (label word need not be heading-shaped)
        if gated and not any(any(s <= t[1] and t[2] <= e for s, e in covered) for t in seg) \
                and (_HEAD_VERBLESS.search(_outside_brackets(seg)) or _strong_hit(seg)):
            return " ".join(draft[seg[0][1]:seg[-1][2]].split())   # T-268: a verbless commitment line, wherever it sits
        if gated and _heading_prefix(seg, covered):
            drop.update(range(i, k))
            prev_dropped = toks[k][0] != "\n"
        else:
            prev_dropped = False
        if seg:
            prev_words = _outside_brackets(seg)
        i = k + 1
    hit = _post_cite_tail(draft, a, b, toks, covered)   # T-277: "[E-1] (service credits).", "[E-1]; weekend rates."
    if hit:
        return hit
    runs: list[list[tuple[int, int, str]]] = [[]]
    for j, (w, s0, e0) in enumerate(toks):
        if j in drop:
            continue
        if w == ";" or (w[0].isalnum() and any(s <= s0 and e0 <= e for s, e in covered)):
            runs.append([])
            continue
        if not (w[0].isalnum()) or len(w) < 2:
            continue
        # stop words stay in the run as span positions (flag False) so the raw text keeps "within", "every", "will", "no extra", "at no"
        runs[-1].append((s0, e0, w, w.casefold() not in _STOP))
    for n, run in enumerate(runs):
        content = [r for r in run if r[3]]
        if not content:
            continue
        raw = draft[run[0][0]:run[-1][1]]   # includes the stop words, so _COMMIT_CLAUSE sees "within", "every", "will", "no extra", "at no"
        # T-270 (S6): "Within Eastvale ..." is a location phrase, not a time commitment ("within one hour", "within the hour", "within 2 hours")
        m_in = re.match(r"\s*within\s+([A-Z][\w'-]*)", raw, re.I) if n == 0 else None
        raw_chk = raw[m_in.end(1):] if m_in and m_in.group(1)[0].isupper() and not re.fullmatch(rf"(?i:the|an?|{_VL_NUM}|hours?|minutes?|days?|weeks?|months?|years?|all|each|any|no|per|next|same)", m_in.group(1).split("-")[0]) \
            and not _COMMIT_CLAUSE.fullmatch(m_in.group(1)) else raw
        if n == 0 and _proper_lead(content, raw_chk) and not _COMMIT_CLAUSE.search(raw_chk) and not _CAP_RUN_CLAIMISH.search(raw_chk):
            continue   # a leading proper-noun phrase ("At Marlowe Fen Leisure Centre we provide ..."): fact_triggers checks the name
        if len(content) >= _FRAG_MIN_WORDS or _COMMIT_CLAUSE.search(raw) or _short_run_clause(raw, not any(runs[:n]), _SENT_END.split(draft[run[-1][1]:], 1)[0]) or (n > 0 and _VL_STRONG.search(raw)):
            return " ".join(raw.split())
    return None


# ---------- T-291: the rule-based, non-blocking `opinion` verdict ----------
# An honest uncited value statement ("We care about quality.") has nothing to check. It is set ONLY by rule, never by the model,
# and only through an ALLOWLIST: every word of the span must be in OPINION_VOCAB. Any unknown word keeps the claim blocking.
# The signer sees every such sentence at sign-off (coverage page). Never `supported`: no evidence was checked.
OPINION_VOCAB = frozenset(
    # pronouns, articles, linking words
    "we our us the a an to of and about in is are be being as that this it its for with also very really truly genuinely "
    # value predicates ("committed" is deliberately absent: _COMMIT_CLAUSE treats it as a commitment)
    "care cares believe value values aim strive proud pride passionate "
    # evaluative adjectives ("dedicated" is deliberately absent: _COMMIT_CLAUSE)
    "thorough reliable friendly professional excellent careful responsive approachable high "
    # abstract nouns an opinion is about
    "quality approach work service services standards team "
    # T-293b: generic value phrases ("We take pride in our work", "We want them to feel valued", "We want the money to do some good",
    # "Doing the job properly is simply how we like to work"). Still fail closed: no figure, capital, quantifier, frequency word,
    # possession or credential word (OPINION_NEVER) is added, and "always"/"all"/"every" stay out.
    "take taking pride want wants feel feels valued them your money some good well right properly simply how like "
    "doing do does job difference make enjoy happy helpful honest "
    "fair clear transparent courteous respectful supportive".split())
# Documented exclusions (a test asserts none is in OPINION_VOCAB or in eval.score.CLAIM_WORDS / NEGATIONS): quantifiers, frequency
# words, possession/state verbs, and the score claim words. Listed here so the vocabulary is never widened into them by accident.
OPINION_NEVER = frozenset(
    "all each any every none zero no not never nil without always daily weekly monthly immediately only have has had hold holds "
    "operate operates carry carries deliver delivers pay pays employ employs replace replaces visit visits vetted insured "
    "accredited certified approved registered licensed trained checked audited won award awarded guaranteed guarantee "
    "committed dedicated free".split())
if OPINION_VOCAB & OPINION_NEVER:   # T-293c2 L4: an explicit check (survives python -O)
    raise RuntimeError(f"OPINION_VOCAB holds excluded words: {sorted(OPINION_VOCAB & OPINION_NEVER)}")
# T-494b: scaffold words for the short-run ALLOWLIST (`_short_run_clause`). Each word only points at, names or describes the draft itself or its
# attachments, or is a grammatical connective; none states a credential, possession, list membership, quantity, frequency, price, time
# commitment or capability on its own. Two words are gated in `_short_run_clause`: `_DATE_GATED` words need a digit in the run, and a run holding "council" with we/our/us
# is always a clause ("we work for the council"). "run" is NOT here (only the whole phrase "run by the council"). NOT here (accepted fail-closed cost, listed in reviews/T-494b-build.md): any place or time word ("Eastvale",
# "week", "daily"), "plan", "certificate(s)", "renewed", "annually", "listed", "register", "list", "panel", and every verb of having, keeping, using or hiring.
_REF_NOUNS = frozenset("page pages section sections appendix appendices annex annexe table schedule figure paragraph item".split())
SCAFFOLD_WORDS = frozenset(
    "set out below above shown show shows described detailed see seen attached attachment appendix appendices annex annexe section sections page pages "
    "evidence document documents here overleaf summarised summarized following note noted example examples table schedule figure paragraph refer "
    "details detail information further more follows follow said stated outlined explained illustrated mentioned enclosed appended "
    "copy copies submission tender bid response specification brief statement method elsewhere earlier later next previous preceding separately "
    "again namely etc requested required agreed council pdf "
    # T-494b: nouns of "have a look/say/comment/word" and the passive "run by the council"; vague unfalsifiable adjectives the T-292b honest-tail tests keep
    "look say comment moment chat word view local experienced trusted safe secure uniformed family firm "
    "reflects reflect matters matter think thinks experience help helps support supports source explain explains policy policies "
    # T-494b: predicate words around a claim whose dates and figures other rules check ("expires 31 March 2027")
    "expires expire valid renewal due "
    # T-494b R1: words of instruction that state no credential, possession, quantity or time ("as the council requires", "in accordance with the brief")
    "requires require request instructed directed accordance".split())
# T-501: location nouns allowed ONLY at the end of a leading proper-noun lead ("At DWP sites,"). NOT in SCAFFOLD_WORDS: as tail words they would
# let "ISO 9001 at both offices" export. "depot(s)" stays out (T-494 pins it as a fleet word).
_LOCATION_NOUNS = frozenset("sites site estate office offices premises schools buildings".split())
_LEAD_QUANTIFIER = re.compile(r"(?i)\b(?:all|each|every|both|many|most|several|some|few|various|numerous|any|our|own)\b")
# T-503: the no-location-noun branch uses the same list WITHOUT "our"/"own" ("our" is claimish and blocks elsewhere; "own" is not a count), and exempts a
# small fixed set of real two-word names that start with a quantifier word (schools, churches, charities).
_LEAD_QUANT_WORD = re.compile(r"(?i)\b(?:all|each|every|both|many|most|several|some|few|various|numerous|any)\b")
_QUANT_NAMES = re.compile(r"(?i)\b(?:all\s+(?:saints|hallows|souls)|many\s+hands)\b")
# T-502: a possessive pronoun ("Their DWP sites,"), a hyphenated possession word ("DWP-owned sites,") or a superlative in any case ("Leeds's Biggest premises,")
# anywhere in a proper-noun lead says something about who owns, runs or ranks the place: the lead no longer just names it, so it falls through and blocks.
_LEAD_POSSESS = re.compile(r"\b(?:[Tt]heirs?|THEIRS?|[Ii]ts|[Hh]is|[Hh]ers?|[Yy]ours?|YOURS?|[Mm]y|[Oo]urs)\b|[-\u2010\u2011](?i:owned|leased|rented|run|backed|funded|operated|managed|held|controlled|occupied|tenanted)\b")
# A fixed list, not an "-est" pattern: Budapest, Everest, Ernest and Mine Rescue are honest names. "top" and "premier" are left out (Premier Inn).
# "ITS" / "HIS" in capitals already block on main through another rule (pinned as strict xfail in the T-502 tests).
_SUPERLATIVES = frozenset("best biggest largest greatest leading foremost finest busiest highest newest oldest smallest fastest widest tallest longest cheapest "
                          "safest cleanest strongest richest brightest".split())


def _superlative(w: str) -> bool:
    return any(re.sub(r"[^a-z]", "", part) in _SUPERLATIVES for part in re.split(r"[-\u2010\u2011]", w.casefold()))


def _proper_lead(content, raw: str) -> bool:
    """A leading run of capitalised words, optionally ending in location nouns ("At DWP sites"). Needs one capitalised non-noun word; nouns only trail;
    a quantifier or possessive anywhere in a run with a noun blocks."""
    words = [r[2] for r in content]
    if _LEAD_POSSESS.search(raw) or any(_superlative(w) for w in words):
        return False
    loc = [w.casefold() in _LOCATION_NOUNS for w in words]
    if not any(loc):
        # T-503: a quantifier in the run ("At Each DWP,", "At All DWP,") counts places, which a plain name never does
        if _LEAD_QUANT_WORD.search(_QUANT_NAMES.sub("", raw)):
            return False
        return all(w[0].isupper() for w in words)
    first = loc.index(True)
    if first == 0 or not all(loc[first:]) or not all(w[0].isupper() for w in words[:first]):
        return False
    return not _LEAD_QUANTIFIER.search(raw)
# T-494b R1: these count as scaffolding only when the same run holds a digit (a date or figure that `fact_triggers` then checks); "and it is valid" alone is a claim.
_DATE_AFTER = re.compile(r"(?i)[\s,:(-]*(?:(?:to|on|until|till|by|from|in|of|is|was|at)\s+)*\d")
_DATE_GATED = frozenset("valid expires expire renewal due".split())
_COUNCIL_WORD = re.compile(r"(?i)\bcouncil\b")   # T-500: was _COUNCIL_WE
_COUNCIL_ENDORSE = re.compile(r"(?i)\b(?:trusted|experience)\b|\bcouncil(?:['\u2019]s)?\s+support\b|\bsupport\s+(?:of|from)\s+(?:the\s+)?councils?\b")   # "as the council's trusted", "with council support": endorsement without a pronoun
_PRONOUN_WE = re.compile(r"(?i)\b(?:we|our|us)\b")   # "we've/we're" already match: \b falls between "we" and the apostrophe
_IN_OUR_EXPERIENCE = re.compile(r"(?i)\bin\s+our\s+experience\b")   # an honest framing phrase ("in our experience, ..."), not a track-record claim
# "we are experienced" deliberately still exports (the t292b HONEST list keeps it: a bare adjective, no track record); "trusted" blocks because it
# asserts third-party standing. Do not "fix" one without the other test rows.
_VAGUE_SELF_PRAISE = re.compile(r"(?i)\b(?:trusted|experience)\b")
# T-500 R1: a leading capitalised run is a proper-noun phrase (a person, place, council, "the NHS", "McKenzie Cleaning") UNLESS it speaks in the
# first person ("and we are BCorp"), starts with a coordinator ("and BCorp"), or names a credential acronym (where credential tails hide).
# Generic all-caps or internal-capital words are NOT claimish: "Across the UK", "For the NHS", "At NHS Fife", "For the DfE", "At McKenzie Cleaning".
# Acronyms match case-sensitively ('In El Paso,' is a place, not EL cover); a bare leading and/or/plus/also is not
# claimish on its own ('Also across the UK,', 'Plus Dane Housing,'), the first-person words catch the real leaks.
# T-501 (F-A): leads that NAME a credential body ("At ISO Central Secretariat,", "For DBS Barring,") block by design (acronym match below); accepted, rare in tenders.
_CAP_RUN_CLAIMISH = re.compile(r"\b(?i:we|our|us|i['\u2019]m)\b|\b(?i:B\s?-?Corp\w*)|"
                               r"\b(?:DPS|EL|PL|ISO|CHAS|DBS|CSCS|SSIP|SMAS|NVQ)\b")
SCAFFOLD_ALLOW = OPINION_VOCAB | SCAFFOLD_WORDS
_BAD_ALLOW = sorted(w for w in SCAFFOLD_ALLOW if w in OPINION_NEVER or _CRED_CLAUSE.fullmatch(w))
if _BAD_ALLOW:   # explicit check (survives python -O): the allowlist must never hold a credential, possession or OPINION_NEVER word
    raise RuntimeError(f"SCAFFOLD_ALLOW holds excluded words: {_BAD_ALLOW}")
_OPINION_WORD = re.compile(r"[^\W\d_]+(?:['\u2019][^\W\d_]+)?|\S")


def _opinion_words_ok(span: str) -> bool:
    """Every token of the span is a vocabulary word. Digits, hyphens, symbols and any capital except the first letter of the
    first word (acronyms and names) are refused."""
    toks = _OPINION_WORD.findall(strip_marks(span))
    words = [t for t in toks if t[0].isalpha()]
    if not words:
        return False
    for t in toks:
        if not t[0].isalpha():
            if t in ".!,":
                continue          # sentence punctuation only
            return False
    for i, w in enumerate(words):
        if w != w.casefold() and not (i == 0 and w[0].isupper() and w[1:] == w[1:].casefold()):
            return False
        if w.casefold() not in OPINION_VOCAB:
            return False
    return True


_OPINION_RULE_REFUSE = re.compile(r"\b(?:your|them|their|money)\b|\bdo(?:es)?\b[^.!,]*\bfor\b|\bdo(?:es)? the (?:work|job) (?:right|well)\b", re.I)


# T-376 s2 f round 2 (review C1): a standalone "We do the work well." is an honest opinion on the model-labelled path, so the bare clause is refused
# on the RULE path only (_OPINION_RULE_REFUSE); here only a second clause joined after right/well is refused ("We do the work well and our team ...").
_OPINION_SHAPE_REFUSE = re.compile(r"\b(?:your|their)\b|\bdo(?:es)?\b[^.!,]*\bfor\b|\bmake (?:the |good |some )?money\b|\bmoney is\b|\bwork to the\b|"
                                   r"\bdo(?:es)? the (?:work|job) (?:right|well)\b\s*(?:,|and\b)", re.I)


def _opinion_shape_ok(text: str) -> bool:
    """T-376 s2 f: shapes the bag-of-words vocabulary cannot tell from an invented service/money statement. "team" only as a single "our team"."""
    if _OPINION_SHAPE_REFUSE.search(text):
        return False
    n = len(re.findall(r"\bteam\b", text, re.I))
    return n == 0 or (n == 1 and bool(re.search(r"\bour team\b", text, re.I)))


def _rule_opinion_sentence(sentence: str) -> bool:
    """T-293b: the RULES alone say this whole, uncited sentence is a pure opinion: no marker or cite, every word on the allowlist,
    no figure, code, name, absolute or commitment word. Used for sentences no model claim covers."""
    if "[" in sentence or "]" in sentence:
        return False
    plain = strip_marks(sentence)
    if _OPINION_RULE_REFUSE.search(plain) or not _opinion_shape_ok(plain):
        return False   # T-376 s2 f: second/third-party, money and "do ... for" bag-of-words passes ("We make money.") fail closed on the RULE path
    return bool(_opinion_words_ok(sentence) and not _COMMIT_CLAUSE.search(plain) and not _CAPS_RUN.search(plain)
                and fact_tokens(plain) == (set(), set()))


# T-293c (review H1): the words are a small, closed list, but the list alone is NOT the safety check: the SHAPE below is. Nothing that names an
# organisation, place, contract, rating, product, time, quantity or property of the firm may be added: "council", "borough", "incumbent",
# "framework", "electric", "praised", "rated" stay out. Plural "clients" stays out (third-party subject).
# T-293c2 re-check 1 (H1): the shape of the sentence is checked, not a bag of words. Only two kinds of sentence pass: (a) a FIRST-PERSON
# stance or intent frame ("We would be glad to ...", "We think clear communication matters.") whose complement is built from the closed
# lists below, and (b) the fixed role frames. A third-party or second-person subject (they, you, your team, client, partner, feedback,
# people), a present-tense service statement ("We support your team.") and every comparative or superlative never match, whatever words follow.
_FF_ADJ = "good clear honest open fair demanding realistic friendly helpful simple transparent useful"
_FF_VERB = "share discuss explain talk listen understand help support adjust build answer meet own phase plan agree"
# T-293c2 re-check 3 (M1, L1): "that/these/those" only as a determiner directly before a noun below (never before your/our/the/a or a pronoun, which
# would open a clause: "share that your team plan with us"); "before" only as "before the start" / "before the handover".
_FF_DETN = "part schedule handover role question questions chance"
_FF_OBJ = ("the a an any this your our you us with about of to for from part plan schedule team handover role "
           "question questions chance start together transition contractofficer " + _FF_ADJ)
_FF_OBJX = "(?:that|these|those) (?:%s)|before the (?:start|handover)" % "|".join(_FF_DETN.split())
_FF_NOUN = "communication|reporting|listening|planning|handover|honesty|openness|transparency"
# T-293c2 re-check 2 (H1): "relationship" only after a/an (+ adjectives): "a good relationship" is an intent, "the/our relationship" presupposes one.
# The present-tense "we are ADJ to ..." frame takes OFFER verbs only ("We are pleased to support your team." states incumbency).
_FF_OFFER = "share discuss explain talk listen answer adjust"
_FF_OBJW = "(?:%s|%s|(?:a|an) (?:(?:%s) )*relationship)" % (_FF_OBJX, "|".join(_FF_OBJ.split()), "|".join(_FF_ADJ.split()))
_FF_ACT = r"(?:%s)(?: %s)*" % ("|".join(_FF_VERB.split()), _FF_OBJW)
_FF_ACT_OFFER = r"(?:%s)(?: %s)*" % ("|".join(_FF_OFFER.split()), _FF_OBJW)
_FF_ACT_ROLE = r"(?:%s)(?: (?:%s|%s|the relationship))*" % ("|".join(_FF_VERB.split()), _FF_OBJX, "|".join(_FF_OBJ.split()))   # a role is the third party's, not ours
_FF_ADJS = "|".join(_FF_ADJ.split())
_FF_SHAPES = tuple(re.compile(x) for x in (
    r"(?:their|our) role will be to ACTROLE",
    r"that is the standard we hold ourselves to",
    r"we regard that as the minimum a client should expect",
    r"we (?:would|will) be (?:glad|pleased|happy|delighted|keen|eager) to ACT",
    r"we are (?:glad|pleased|happy|delighted|keen|eager) to ACTOFFER",
    r"we would (?:welcome (?:the chance to ACT|your feedback|(?:a|the) (?:conversation|discussion) about how (?:best )?to ACT)|like to ACT|love to ACT)",
    r"we (?:hope|expect|want|aim|intend) to ACT",
    r"we (?:see|regard) the handover as an? (?:chance|opportunity) to ACT",
    r"we (?:think|believe|feel) (?:that )?(?:(?:ADJS) )*(?:NOUN) (?:matters(?: most)?(?: in this kind of work)?|helps everyone|is (?:very |really )?(?:ADJS))",
    r"we (?:think|believe|feel) (?:that )?(?:those|these) are (?:(?:ADJS)(?:,| but| and)? )+targets",
))
_FF_SHAPES = tuple(re.compile(r"^" + x.pattern.replace("ACTOFFER", _FF_ACT_OFFER).replace("ACTROLE", _FF_ACT_ROLE).replace("ACT", _FF_ACT).replace("ADJS", _FF_ADJS).replace("NOUN", _FF_NOUN) + r"$") for x in _FF_SHAPES)


# T-293h (S293V-01/15): fact-free first-person self-description: "We take pride in being thorough and professional, and we aim to be a
# reliable partner." Closed adjective list, closed frames, optional ", and" join of two clauses. Nothing else may contain a comma.
_FF_ADJL = "reliable dependable friendly responsive approachable professional thorough careful honest helpful open"
_FF_ADJL_RE = r"(?:%s)(?: and (?:%s))?" % ("|".join(_FF_ADJL.split()), "|".join(_FF_ADJL.split()))
_FF_SELF_CLAUSE = (r"(?:we take pride in being %s|we (?:want|aim|hope|strive) to be an? %s (?:partner|team))" % (_FF_ADJL_RE, _FF_ADJL_RE))
_FF_SELF = re.compile(r"^%s(?:, and %s)?$" % (_FF_SELF_CLAUSE, _FF_SELF_CLAUSE))


def _ff_self(plain: str) -> bool:
    t = plain.casefold().replace("\u2019", "'").strip().rstrip(".!").strip()
    return bool(_FF_SELF.match(re.sub(r"\s+", " ", t)))


def _ff_shape(plain: str) -> bool:
    t = plain.casefold().replace("\u2019", "'").strip().rstrip(".!").strip()
    t = re.sub(r"\b(we|i)'d\b", r"we would", t)
    t = re.sub(r"\bi\b", "we", t)
    t = re.sub(r"\bcontract officer\b", "contractofficer", t)
    t = re.sub(r"\s+", " ", t)
    return any(r.match(t) for r in _FF_SHAPES) or _ff_self(plain)


def _fact_free(sentence: str) -> bool:
    """T-293c: the RULES say this uncited, marker-free sentence carries no fact: it has the SHAPE of a first-person stance or intent
    frame or a fixed role frame (_FF_SHAPES), no digit or symbol, no capital beyond the first letter of the sentence and "I", no fact
    trigger, commitment, absolute, credential noun or possession word. Anything this refuses keeps the existing path."""
    if "[" in sentence or "]" in sentence or len(sentence) > 400:
        return False
    plain = strip_marks(sentence).strip()
    toks = _OPINION_WORD.findall(plain)
    if not toks or not any(t[0].isalpha() for t in toks):
        return False
    for i, t in enumerate(toks):
        if not t[0].isalpha():
            if t in ".!":
                continue
            if t == "," and _ff_self(plain):   # T-293h: a comma only inside the closed self-description shape
                continue
            return False
        if t != t.casefold() and not (i == 0 and t[0].isupper() and t[1:] == t[1:].casefold()) and t != "I":
            return False
    if not _ff_shape(plain):
        return False
    chk = re.sub(r"(?i)\bstandards?\b|\bhold ourselves to\b", " ", plain)
    return bool(not fact_triggers(plain, 0, len(plain)) and not _CRED_NOUN.search(chk) and not _HOLD_WORD.search(chk)
                and not _COMMIT_CLAUSE.search(re.sub(r"(?i)\bwill be to\b|\bhow best to\b", " ", plain))
                and not _has_absolute(plain) and not _CAPS_RUN.search(plain) and fact_tokens(plain) == (set(), set()))


_FRAME_DENY = OPINION_NEVER | frozenset("insured covered insurance policy liability indemnity".split())
_GAP_FRAME = re.compile(r"(The|Our|Your|This)\s+(.+?)\s+(?:is|are|will\s+be)\s+((?:\[NEEDS FIRM INPUT:[^\]]*\](?:\s*(?:,|and|or|/)\s*)?)+)\s*[.!]?")


_FRAME_SUBJ = frozenset("named nominated designated lead manager contact supervisor coordinator officer name number address reference date start "
                        "this for the of contract site service our data protection safeguarding health safety quality account and "
                        "deputy director owner representative person".split())


def _gap_frame(sentence: str) -> bool:
    """T-293b: "The named data protection lead for this contract is [NEEDS FIRM INPUT: name]." The only content outside the marker is a
    plain lowercase noun phrase: no digit, capital, credential, commitment, absolute, possession or insurance word. The marker holds the
    content, so nothing is asserted. "We are insured [NEEDS FIRM INPUT: insurer]" is not a frame (pronoun subject, "insured")."""
    t = re.sub(_BULLET, "", sentence[:400]).strip()
    if len(sentence) > 400 or "[NEEDS FIRM INPUT:" not in t:   # a frame is short; the bound keeps the match linear
        return False
    m = _GAP_FRAME.fullmatch(t)
    if not m:
        return False
    subj = m.group(2)
    return bool(re.fullmatch(r"[a-z ]+", subj)) and len(subj.split()) <= 9 and all(w in _FRAME_SUBJ for w in subj.split())


_FUT_VERB = "confirm|agree|share|provide|finalise|finalize|discuss|notify|update|inform|send|set out"
_FUT_HEAD = frozenset("the a full final detailed timetable programme program plan schedule dates date details arrangements mobilisation".split())
# past agreement ("has been agreed with the council") is a fact; "agreed/confirmed" is allowed only after once/when/after
_FUT_TAIL = frozenset("the a that this those these is are agreed confirmed date dates timetable programme plan schedule with you us together council".split())


def _future_commit(sentence: str) -> bool:
    """T-293b: a pure future commitment with no fact ("We will confirm the full timetable once that date is agreed."): "We will <verb>"
    then only neutral scheduling words. No digit, capital, marker, cite, time limit, "within", "free", "guarantee" or credential."""
    if "[" in sentence or len(sentence) > 300:
        return False
    m = re.fullmatch(rf"We\s+will\s+(?:{_FUT_VERB})\s+(.+?)\s*[.!]?", sentence.strip())
    if not m:
        return False
    words = re.findall(r"[A-Za-z']+", m.group(1))
    if not words or not all(w.islower() for w in words) or re.search(r"[^A-Za-z' .,]", m.group(1)):
        return False
    k = next((i for i, w in enumerate(words) if w in ("once", "when", "after")), None)
    head, tail = (words, []) if k is None else (words[:k], words[k + 1:])
    return all(w in _FUT_HEAD for w in head) and all(w in _FUT_TAIL for w in tail)


_TARGET_FY = r"(?:(?:19|20)\d\d\s*[/\u2010-\u2015\u2212-]\s*(?:19|20)?\d\d|(?:19|20)\d\d)"
_TARGET = re.compile(rf"(?:Our|The)\s+(?:objective|target|aim|goal|ambition|aspiration)s?\s+(?:for|in)\s+(?:FY\s?)?{_TARGET_FY}\s+(?:is|are)\s+to\s+(.+?)\s*[.!]?")


_TARGET_VERBS = frozenset("grow expand improve reduce win recruit train develop increase strengthen deepen build support invest".split())
_TARGET_WORDS = frozenset("our the and more further better new team service services quality approach work standards training skills "
                          "capacity business offer".split())


def _target_sentence(sentence: str) -> bool:
    """T-293b: "Our objective for 2026/27 is to grow our team." A forward target year is a label of an aspiration, not a figure the
    evidence must hold. Only this shape: nothing after "is to" may be a digit, capital, quantifier/absolute, commitment, possession or
    credential word, and it must be a plain lowercase phrase of at most 14 words. An achieved figure, a target figure ("to reach
    \u00a35m") or a name keeps it a claim."""
    if "[" in sentence or len(sentence) > 300:
        return False
    m = _TARGET.fullmatch(sentence.strip())
    if not m:
        return False
    tail = m.group(1)
    words = re.findall(r"[a-z']+", tail)
    if not re.fullmatch(r"[a-z' ]+", tail) or not words or len(words) > 10:
        return False
    return words[0] in _TARGET_VERBS and all(w in _TARGET_VERBS or w in _TARGET_WORDS for w in words)


def _words_of(text: str) -> list[str]:
    return re.findall(r"\w+", strip_marks(text).casefold())


_GAP_MARKER = re.compile(r"\[NEEDS FIRM INPUT:[^\]]*\]")


def _marker_only(rngs: list[tuple[int, int]], draft: str, a: int, b: int) -> bool:
    """T-293: draft[a:b] lies wholly inside gap markers (`rngs`): every character outside a marker is punctuation, a bullet or a
    space (no word, digit or symbol that asserts anything), and at least one character is in a marker. A span that only partly
    overlaps a marker and says something outside it is NOT marker-only."""
    inside = False
    for i in range(a, b):
        if any(x <= i < y for x, y in rngs):
            inside = True
        elif not re.match(r"[\s\u2022*.,;:!?()\-\u2013\u2014]", draft[i]):
            return False   # T-293 L2: only whitespace, bullets and .,;:!?()-\u2013\u2014 may sit outside the marker
    return inside


def _content_beside_marker(draft: str, a: int, b: int, spans, model_claims, me, gap_rngs) -> bool:
    """T-293 H3: the sentence of a marker-only claim holds content that no OTHER model claim covers ("... and are insured [NEEDS FIRM
    INPUT: insurer]"). Then the marker claim is not dropped: it keeps its verdict (uncited, so blocking)."""
    x, y = next(((p, q) for p, q in spans if p <= a < q), (a, b))
    keep = [True] * (y - x)
    for p, q in gap_rngs:
        for i in range(max(p, x), min(q, y)):
            keep[i - x] = False
    for oc in model_claims:
        s = oc.span.strip()
        if oc is me or not s or s not in draft:
            continue
        for p, q in _occurrences(draft, s):
            for i in range(max(p, x), min(q, y)):
                keep[i - x] = False
    rest = "".join(ch if k else " " for ch, k in zip(draft[x:y], keep))
    return bool(re.search(r"[^\s\u2022*.,;:!?()\-\u2013\u2014]", strip_marks(rest)))   # same allowed set as _marker_only (L1)


OPINION_REASON = "Opinion with no checkable fact; not evidence-checked \u2014 the signer must confirm it."
OPINION_CAP_FRACTION = 0.25


PURPOSE_PHRASE_RULE = True   # T-326 rule 3b extension; set False to restore the pre-T-326 verdicts


def apply_rules(draft: str, model_claims: list[ClaimItem], passages: dict[int, str], outside_ids: set[int],
                kept: dict[int, str] | None = None) -> list[CheckedClaim]:
    """`passages` holds the text of every cited passage that is available (retrieved and not removed). `kept` (T-351, optional) holds the same
    passages with their line breaks; ONLY the T-346 trend table parser reads it, every other rule reads `passages` (one line each). A `kept` text that
    is not exactly its `passages` text with breaks for spaces is ignored (that passage stays flat)."""
    spans = sentence_spans(draft)
    out: list[CheckedClaim] = []
    covered: list[tuple[int, int]] = []
    repeats: set[tuple[str, frozenset]] = set()   # (whole sentence text without markers, its markers) of each judged claim
    claim_at: list[tuple[int, int] | None] = []
    gap_rngs = [m.span() for m in _GAP_MARKER.finditer(draft)]
    by_span: dict[str, int] = {}   # T-292b (T-310 S1): span -> occurrences in uncited sentences, one entry per DISTINCT opinion-candidate span
    opinion_cands: list[tuple[int, int, tuple[int, int] | None]] = []   # (index in out, occurrences in uncited sentences, sentence range or None for the T-293 route): see the T-291 pass below
    for c in model_claims:
        span = c.span.strip()
        if not span or span not in draft:
            continue  # rule 1
        occ = _occurrences(draft, span)
        if all(_gap_frame(draft[slice(*next(((x, y) for x, y in spans if x <= a < y), (a, b)))]) or _future_commit(
                draft[slice(*next(((x, y) for x, y in spans if x <= a < y), (a, b)))]) or _target_sentence(
                draft[slice(*next(((x, y) for x, y in spans if x <= a < y), (a, b)))]) for a, b in occ) \
                and not _cite.cited_ids(span) and span in draft and c.verdict != "contradicted":
            # T-293b: the model claimed the WHOLE frame of a gap sentence or a pure future commitment: nothing to check.
            covered += occ
            continue
        if all(_marker_only(gap_rngs, draft, a, b) for a, b in occ) and all(
                not _content_beside_marker(draft, a, b, spans, model_claims, c, gap_rngs) for a, b in occ):
            # T-293 (b): the model listed gap-marker text as a claim. Marker text asserts nothing (it asks the firm for input), so the
            # claim is dropped and its place counts as covered. Only when EVERY occurrence is inside a marker.
            covered += occ
            continue

        def sent_of(o):
            return next(((x, y) for x, y in spans if x <= o[0] < y), o)

        def marks_of(o):
            x, y = sent_of(o)
            return frozenset(_cite.cited_ids(draft[x:y]))
        # judge the first occurrence that has a marker of its own (else the first); cover only occurrences with the same markers
        judged = next((o for o in occ if marks_of(o)), occ[0])
        in_sentence = marks_of(judged)
        covered += [o for o in occ if marks_of(o) == in_sentence]
        repeats.add((_norm_sentence(draft[slice(*sent_of(judged))]), in_sentence))
        claim_at.append(judged)
        cited = sorted(set(c.cited_ids) & in_sentence)
        verdict, quote, reason, by = c.verdict, c.evidence_quote, c.reason, "model"
        facts = fact_tokens(span) != (set(), set()) or bool(_CAPS_RUN.search(strip_marks(span)))
        factual = c.kind == "factual" or facts
        if verdict == "supported":
            if not in_sentence or not cited:
                verdict, reason, by = "unsupported", "The claim cites no evidence in its own sentence.", "rule"       # 5
            elif any(n in outside_ids for n in cited):
                verdict, reason, by = "unsupported", "It cites evidence that was not retrieved for this question.", "rule"  # 4
            elif any(n not in passages for n in cited):
                verdict, reason, by = "unsupported", "A cited passage is not available (removed or never retrieved).", "rule"  # 4
            elif not quote or not quote_in_any(quote, [passages[n] for n in cited]):
                verdict, reason, by = "unsupported", "The quoted evidence is not in the cited passages.", "rule"   # 2
            elif quote_row_too_wide(quote) or quote_run_capped(quote, [passages[n] for n in cited]):
                verdict, reason, by = "unsupported", "The quoted table row is too wide to check (more than 64 non-empty cells); quote the relevant cells only.", "rule"  # T-334
            elif negated_by_evidence(span, evidence := " ".join(passages[n] for n in cited)):
                verdict, reason, by = "unsupported", "A cited passage says the organisation does not hold what the claim asserts.", "rule"  # 3
            elif negating_cell(span, quote, [passages[n] for n in cited]):
                verdict, reason, by = "unsupported", "The quoted table row says the organisation does not hold what the claim asserts.", "rule"  # 3 (T-287)
            # T-361: the folded span (NFKC, no zero-width, look-alikes as Latin, no emphasis) is checked too, so a disguised figure cannot dodge the run match
            elif (planclaims.unreadable_table(span, quote, [_kept_of(kept, passages, n) for n in cited])
                  or planclaims.unreadable_table(_fold_text(span), quote, [_kept_of(kept, passages, n) for n in cited])):
                verdict, reason, by = "unsupported", planclaims.UNREADABLE_REASON, "rule"   # T-361
            elif not figures_supported(span, *_pmarked(quote, [passages[n] for n in cited], [_kept_of(kept, passages, n) for n in cited])):
                verdict, reason, by = "unsupported", "A figure, year or code in the claim is not in the cited passages.", "rule"  # 3
            elif names_missing(span, evidence):
                verdict, reason, by = "unsupported", "A name in the claim is not in the cited passages.", "rule"  # 3
            elif (added := added_purpose_missing(span, evidence)) and any(a.startswith(PARTIAL_PREFIX) for a in added):
                count = next(a for a in added if a.startswith(PARTIAL_PREFIX))[len(PARTIAL_PREFIX):].split(" (")[0]
                verdict, reason, by = "unsupported", f"A cited passage gives a partial count ({count}) for what the claim says is all or complete.", "rule"  # T-242
            elif added:
                verdict, reason, by = "unsupported", "The claim adds a purpose, mechanism, trigger or judgement that the cited passages do not state.", "rule"  # 3b (T-239)
            elif PURPOSE_PHRASE_RULE and purpose_phrase_missing(span, evidence, quote_scope(quote, [passages[n] for n in cited])):
                verdict, reason, by = "unsupported", "The claim says what something is for, and the cited passages do not say so.", "rule"  # 3b (T-326)
            elif not quote_big_enough(span, quote_cell_row(quote, [passages[n] for n in cited]) or quote):
                verdict, reason, by = "unsupported", "The quoted evidence is too short to support the claim.", "rule"  # 3
        elif not cited and factual and verdict != "contradicted":
            reason = reason or "The claim cites no evidence."
        if verdict != "supported":
            quote = None if verdict == "unsupported" else quote
        sx, sy = sent_of(judged)
        if (c.verdict == "unsupported" and c.kind != "factual" and not c.cited_ids and not in_sentence and not facts
                and _fact_free(draft[sx:sy]) and _fact_free(span) and not _rule_opinion_sentence(draft[sx:sy])):
            # T-293c (review M1): only a claim the model judged unsupported, not kind factual, with no cited ids; never supported or contradicted
            opinion_cands.append((len(out), sum(1 for o in occ if not marks_of(o)), (sx, sy)))
        elif (c.kind == "opinion" and c.verdict != "contradicted" and not in_sentence and not facts
                and "[NEEDS FIRM INPUT" not in draft[sx:sy] and "[NEEDS FIRM INPUT" not in span
                and _words_of(span) == _words_of(draft[sx:sy]) and _words_of(span)
                and _opinion_words_ok(draft[sx:sy]) and _opinion_shape_ok(strip_marks(draft[sx:sy]))
                and not _COMMIT_CLAUSE.search(strip_marks(span)) and _opinion_words_ok(span)):
            # T-293 (a): whatever the model's verdict (but the model must call it kind="opinion", T-293 review M1). The RULES decide that the sentence is a pure opinion: whole sentence,
            # every word on the allowlist, no figure, code, name or commitment word.
            opinion_cands.append((len(out), sum(1 for o in occ if not marks_of(o)), None))
        out.append(CheckedClaim(span, "factual" if factual else "opinion", cited, verdict, quote, reason, by,
                                c.verdict, c.evidence_quote))
    if opinion_cands:
        # T-291 (T-262 part 2 review C1-C3): an uncited sentence that passes the allowlist becomes the non-blocking `opinion`
        # verdict, by rule. Cap: only in a draft that has a supported cited claim, and at most max(1, 25%) of the draft's sentences.
        # T-293 (T-292): claims are deduplicated by span and only occurrences in UNCITED sentences count toward the cap.
        n_sent = sum(1 for a, b in spans if strip_marks(draft[a:b]).strip())
        limit = max(1, int(n_sent * OPINION_CAP_FRACTION))
        by_span = {out[i].span: n for i, n, _ in opinion_cands}   # T-310 (T-308 C4): read again by the second pass below
        n_exempt = sum(by_span.values())
        has_cited = any(c.verdict == "supported" for c in out)
        for i, _, rng in opinion_cands:
            c = out[i]
            ff = rng is not None   # T-293c: fact-free by rule, so the cited-claim guard does not apply
            contradicted = ff and any(k.verdict == "contradicted" for k, o in zip(out, claim_at)
                                      if o is not None and rng[0] <= o[0] < rng[1])
            if contradicted:
                why = "A claim in this sentence was judged contradicted."
            elif not has_cited and not ff:
                why = "The draft has no supported, cited claim, so an uncited opinion is not exempted."
            elif n_exempt > limit:
                why = f"More than {limit} opinion sentence(s) of {n_sent} (cap: 25% of the draft, at least 1); not exempted."
            else:
                why = None
            if why is None:
                out[i] = CheckedClaim(c.span, "opinion", c.cited_ids, "opinion", None, OPINION_REASON, "rule",
                                      c.model_verdict, c.model_quote)
            else:
                out[i] = CheckedClaim(c.span, c.kind, c.cited_ids, "unsupported", None, why, "rule", c.model_verdict, c.model_quote)
    unc_ops: list[tuple[int, bool]] = []   # T-293b/c: (index in `out`, is_fact_free) of uncovered sentences that the rules say are pure opinions or fact-free
    for a, b in spans:  # rule 6
        sentence = draft[a:b]
        if not strip_marks(sentence).strip():
            continue
        inside = [c for c, o in zip(out, claim_at) if o is not None and o[0] < b and a < o[1]]
        ids = _cite.cited_ids(sentence)
        # a verbatim repeat (the WHOLE sentence equals a judged claim's sentence, same markers) is covered by that claim; a sentence
        # that merely contains a claimed span is not
        # an exempt label or heading only escapes THIS flag; it still goes through every check main runs (digits, signs, codes, names)
        if not inside and (_norm_sentence(sentence), frozenset(ids)) not in repeats and not _not_a_statement(draft, a, b):
            # T-252 (security M3): fail closed. A sentence that no model claim overlaps was not checked at all, whatever words
            # it holds ("We guarantee an emergency response within one hour at no extra cost.").
            # T-293b: two shapes are no gap: a pure future commitment with no fact, and a gap-marker frame (the model did not list
            # them, or listed only part). A pure opinion (allowlist, no figure/entity/credential/absolute) takes the same capped,
            # rule-decided `opinion` route as a listed one; see the pass after this loop.
            if not ids and (_future_commit(sentence) or _gap_frame(sentence) or _target_sentence(sentence)):
                continue
            if not ids:
                ro = _rule_opinion_sentence(sentence)
                ff = _fact_free(sentence) and not ro   # a pure OPINION_VOCAB sentence keeps the T-293b guard (needs a supported cited claim)
                if ff or ro:
                    unc_ops.append((len(out), ff))
            if not ids and not fact_triggers(draft, a, b) and not t318_hard(sentence):
                # T-316/T-318: nothing cited, no `fact_triggers` hit and no t318_hard hit (number words, commitments, credential verbs,
                # capitals, acronyms, non-ASCII digits, Cf characters, figures inside gap markers): the signer may attest it (ADR 0002)
                out.append(CheckedClaim(sentence, "factual", [], "unsupported", None, UNCOVERED_FACT_FREE_REASON, "rule"))
                continue
            out.append(CheckedClaim(sentence, "factual", sorted(ids), "unchecked", None,
                                    "No claim covered this sentence.", "rule"))
            continue
        if ids and inside and not any(c.verdict == "supported" for c in inside):
            continue  # cited, and the model made a claim about it that is already blocking
        if inside and any(c.verdict == "supported" for c in inside):
            _pool = [passages[n] for n in ids if n in passages and n not in outside_ids]
            _other_item: list = []
            covered = covered + _label_covers(draft, a, b, covered, [c.evidence_quote for c in inside if c.verdict == "supported" and c.evidence_quote], _pool,
                                         [c.span for c in inside if c.verdict == "supported" and c.evidence_quote], _other_item)   # T-293c2
            if _other_item:   # T-301b e: a date that the cited passage gives to another item
                out.append(CheckedClaim(sentence, "factual", sorted(ids), "unchecked", None, "No claim covered the facts in this sentence.", "rule"))
                continue
            clause = _uncovered_clause(draft, a, b, covered)
            if clause and _clause_backed(clause, ids, passages, outside_ids):
                # T-293b: the model's claims cover one clause of a compound cited sentence ("employers' liability insurance of
                # \u00a310,000,000 and public liability insurance of \u00a35,000,000 any one occurrence"); the other clause is checked here
                # by rule against the cited passages and holds. Its text then counts as covered for the fact check below.
                pos = re.search(r"\s+".join(re.escape(w) for w in clause.split()), draft[a:b])
                if pos:
                    covered = covered + [(a + pos.start(), a + pos.end())]
                clause = None
            if clause:
                out.append(CheckedClaim(sentence, "factual", sorted(ids), "unchecked", None,
                                        f"No claim covered part of this sentence: \"{clause}\".", "rule"))
                continue
        missing = [t for t in fact_triggers(draft, a, b) if not any(s <= t[0] and t[1] <= e for s, e in covered)]
        if missing and any(c.verdict == "supported" for c in inside):
            # a supported claim sits here: week numbers and years that the cited passages hold are fine; a figure, code or
            # name that is in no cited passage is not (T-230 review C2)
            # T-235: a number must be in the quote or the row/sentence of the quote, with a matching neighbour word ("5 weeks"
            # is not vouched for by "5 contracts" elsewhere in the passage); codes and names stay passage-wide
            ev = " ".join(passages[n] for n in ids if n in passages and n not in outside_ids)
            quotes = [c.evidence_quote for c in inside if c.verdict == "supported" and c.evidence_quote]
            scope = " ".join(quotes + [quote_scope(q, [passages[n] for n in ids if n in passages and n not in outside_ids])
                                       for q in quotes])
            if not _uncovered_invented(draft, a, b, missing, ev, scope):
                continue
        if missing or _hidden_fact(draft, a, b):   # T-318 S3: only ever tightens
            out.append(CheckedClaim(sentence, "factual", sorted(ids), "unchecked", None,
                                    "No claim covered the facts in this sentence.", "rule"))
    if unc_ops:
        # T-293b: same cap as the listed opinions (the two together stay within max(1, 25%) of the sentences), and only in a
        # draft that holds a supported cited claim.
        n_sent = sum(1 for a, b in spans if strip_marks(draft[a:b]).strip())
        limit = max(1, int(n_sent * OPINION_CAP_FRACTION))
        # T-310: every occurrence counts. T-292b (T-310 S1): once per DISTINCT span, like the first pass (a span listed twice is not 2k)
        n_now = sum(by_span.get(sp, 1) for sp in {c.span for c in out if c.verdict == "opinion"})
        has_sup = any(c.verdict == "supported" for c in out)
        if n_now + len(unc_ops) <= limit:
            for i, ff in unc_ops:
                if not (has_sup or ff):
                    continue
                c = out[i]
                out[i] = CheckedClaim(c.span, "opinion", [], "opinion", None, OPINION_REASON, "rule")
    return out


def blocking(claims: list[CheckedClaim]) -> bool:
    """`opinion` (T-291) is the one non-supported verdict that does not block, and only when a rule decided it (T-293, like the gate)."""
    return any(not (c.verdict == "supported" or (c.verdict == "opinion" and c.decided_by == "rule")) for c in claims)


# ---------- T-328 (T-321 review L3): a per-draft wall-clock guard that fails closed ----------
RULES_TIME_LIMIT_S = 10.0
RULES_TIMEOUT_REASON = "The automatic check ran out of time, so this sentence was not checked."
RULES_CRASH_REASON = "The automatic check failed, so this sentence was not checked."


def _rules_child(conn) -> None:
    """Child side: run the rules on what the parent sent and send the result back. On any error only the exception TYPE name
    goes back (no message, no traceback: either can hold draft text), and nothing reaches stderr."""
    try:
        try:
            args = conn.recv()
            conn.send(("ok", apply_rules(*args)))
        except BaseException as e:  # noqa: BLE001
            try:
                conn.send(("err", type(e).__name__))
            except BaseException:  # noqa: BLE001
                pass
    finally:
        try:
            conn.close()
        except BaseException:  # noqa: BLE001
            pass


def _fail_closed(draft: str, reason: str) -> list[CheckedClaim]:
    """One `unchecked` factual claim per non-empty sentence (like rule 6); never an empty or supported result."""
    out: list[CheckedClaim] = []
    try:
        for a, b in sentence_spans(draft):
            sentence = draft[a:b]
            if strip_marks(sentence).strip():
                out.append(CheckedClaim(sentence, "factual", sorted(_cite.cited_ids(sentence)), "unchecked", None, reason, "rule"))
    except Exception:  # noqa: BLE001  the sentence splitter itself must not be able to open the gate
        out = []
    return out or [CheckedClaim(draft, "factual", [], "unchecked", None, reason, "rule")]


_ctx = None


def _rules_ctx():
    global _ctx
    if _ctx is None:
        ctx = multiprocessing.get_context("forkserver")
        ctx.set_forkserver_preload([__name__])   # the server imports this module once; each call is then a fork
        _ctx = ctx
    return _ctx


def apply_rules_guarded(draft: str, model_claims: list[ClaimItem], passages: dict[int, str], outside_ids: set[int],
                        *, kept: dict[int, str] | None = None, time_limit_s: float = RULES_TIME_LIMIT_S, _target=None, tenant_id=None) -> list[CheckedClaim]:
    """`apply_rules` in a killable child process (a single slow `re` call cannot be interrupted in-process). The result is the
    same as `apply_rules` when the child finishes in `time_limit_s`; a timeout, crash, non-zero exit or garbled result returns
    every non-empty sentence as `unchecked`, so `blocking()` is True. Logs sizes and timing only, never the text."""
    t0 = time.monotonic()
    ctx = _rules_ctx()
    parent, child_end = ctx.Pipe(duplex=True)
    proc = None
    started = False
    reason = RULES_CRASH_REASON
    what = "unknown"
    try:
        proc = ctx.Process(target=_target or _rules_child, args=(child_end,), daemon=True)
        proc.start()
        started = True
        child_end.close()
        parent.send((draft, model_claims, passages, outside_ids, kept))
        if parent.poll(time_limit_s):
            kind, value = parent.recv()
            # an empty list is what apply_rules itself returns for a gap-marker or punctuation-only draft (parity with main, T-328 S1)
            if kind == "ok" and isinstance(value, list) and all(isinstance(c, CheckedClaim) for c in value):
                return value
            what = f"child_{value}" if kind == "err" and isinstance(value, str) and value.isidentifier() else "garbled"
        else:
            reason, what = RULES_TIMEOUT_REASON, "timeout"
    except Exception as e:  # noqa: BLE001  EOF (child died), unpicklable, OSError on start: all fail closed
        what = type(e).__name__
    finally:
        try:
            if started and proc is not None:   # only a started process may be joined (C1)
                if proc.is_alive():
                    proc.terminate()
                    proc.join(1.0)
                    if proc.is_alive():
                        proc.kill()
                proc.join(5.0)
                if proc.exitcode is None:
                    log.error("claim-check rules child could not be reaped")
        except Exception as e:  # noqa: BLE001
            log.error("claim-check rules child reap failed: %s", type(e).__name__)
        for c in (parent, child_end):
            try:
                c.close()
            except Exception:  # noqa: BLE001
                pass
    log.warning("claim-check rules guard failed closed: %s tenant=%s draft_chars=%d limit_s=%.1f elapsed_s=%.2f",
                what, tenant_id, len(draft), time_limit_s, time.monotonic() - t0)
    return _fail_closed(draft, reason)


# ---------- the task, the stored result and the gate's inputs ----------
from datetime import datetime, timezone  # noqa: E402

from sqlalchemy import delete, select, update  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402

from ..billing import ai_access  # noqa: E402
from ..deps import subscription_of, tenant_ai_unverified  # noqa: E402
from ..errors import AppError  # noqa: E402
from ..tender_models import AITask, Claim, Draft, EvidenceItem, Requirement, Signoff, SourceDocument, TenderPack  # noqa: E402
from . import draft as _draft, export as _export, gate, runner
from .draft import reopen_pack  # noqa: F401  # noqa: E402
from .llm import AppBudget, run_task  # noqa: E402

CHECK_PACK_STATES = ("drafting", "checking", "ready")
_settings = None


def configure(settings) -> None:
    global _settings
    _settings = settings


def live_passages(db: Session, tenant_id, ids: set[int], limits: Limits) -> dict[int, str]:
    """The cited passages the model may see: live evidence only, whitespace collapsed and cut like the draft's input."""
    if not ids:
        return {}
    rows = db.execute(select(EvidenceItem.display_no, EvidenceItem.text).join(
        SourceDocument, (SourceDocument.tenant_id == EvidenceItem.tenant_id) & (SourceDocument.id == EvidenceItem.document_id))
        .where(EvidenceItem.tenant_id == tenant_id, EvidenceItem.display_no.in_(ids), EvidenceItem.deleted_at.is_(None),
               SourceDocument.deleted_at.is_(None))).all()
    return {n: keep_lines(t, limits.passage_chars) for n, t in rows}


_LINE_BREAK = re.compile(r"\r\n|\r|\n")
# T-351 round 2: a rare separator next to a newline is stripped as edge whitespace of its line, which erases the blank line that ends a table.
_RARE_SEP = re.compile("[\v\f\x1c\x1d\x1e\x85\u2028\u2029]")
# T-353 (S5): _ANY_BREAK deliberately omits \x1c-\x1e although _RARE_SEP has them. flat_passage only ever sees keep_lines output, which is either
# split-normalised (every \x1c-\x1e already became a space) or main's flat form (same), so the two sets give identical results there; tests/
# test_tender_claimcheck_t351.py::test_any_break_and_rare_sep_neutral proves it. Left unaligned so flat_passage on raw text stays byte-for-byte main's.
_ANY_BREAK = re.compile(r"[\n\r\v\f\x85\u2028\u2029]+")


def keep_lines(text: str, cap: int) -> str:
    """T-351: a passage for the RULES that keeps its line structure. Each line has its horizontal whitespace collapsed to single spaces;
    a run of empty lines becomes ONE empty line ("\n\n"; leading and trailing empty lines are dropped); lines are joined with "\n"; the result
    is cut to `cap` characters. One linear pass.
    Line breaks are exactly "\n", "\r\n" and "\r". U+2028, U+2029, U+0085, \v, \f and the other separators are NOT breaks: like any other
    whitespace they collapse to a space inside their line. They cannot forge a row, but next to a "\n" they would be stripped as edge whitespace and
    ERASE the blank line that ends a table (a second, headerless table would fuse onto the first). So if the text holds any of
    \v \f \x1c \x1d \x1e \x85 U+2028 U+2029, keep_lines returns main's flat form `" ".join(text.split())[:cap]` (one line, so trendparse allows a
    single body row only: fail closed, identical to the behaviour before T-351).
    A blank run is kept (as one blank line) because trendparse ends a table at a blank line; dropping it would fuse the rows of a second table
    onto the first one and back a trend from the wrong header.
    The cut counts a break (or blank run) as ONE character, exactly like the flat form the draft prompt and the model see, so the cut falls at
    the same place as before T-351: `flat_passage(keep_lines(t, c)) == " ".join(t.split())[:c]`. The kept text can be longer than `cap` (a blank
    line counts two characters in it); trendparse's P0 test on its length therefore only ever fires more often (fail closed)."""
    if _RARE_SEP.search(text):
        return " ".join(text.split())[:cap]
    out: list[str] = []
    used = 0          # characters of the flat form emitted so far
    pending = ""      # the separator before the next line: "", "\n" or "\n\n"
    for ln in _LINE_BREAK.split(text):
        ln = " ".join(ln.split())
        if not ln:
            if out:
                pending = "\n\n"
            continue
        if out:
            if used >= cap:
                break
            out.append(pending or "\n")
            used += 1
        pending = "\n"
        room = cap - used
        out.append(ln[:room])
        used += min(len(ln), room)
        if used >= cap:
            break
    return "".join(out)


def flat_passage(text: str) -> str:
    """The model's form of a passage: one line. Every run of line-break characters (also U+2028/2029, U+0085, \v, \f, \r) becomes ONE space, so no passage
    line can start with a spoofed `[E-n]` marker. For a `keep_lines` result this is exactly the string `live_passages` returned before T-351."""
    return _ANY_BREAK.sub(" ", text)


def check_payload(draft_text: str, passages: dict[int, str]) -> dict:
    """The same two inputs on the app path and in the harness: the draft and the cited passages only. The passages go to the model one line each
    (T-351: `passages` may hold line breaks for the rules; the model never sees them)."""
    return {"draft": draft_text, "passages": "\n".join(f"[E-{n}] {flat_passage(t)}" for n, t in sorted(passages.items()))}


def check_draft(draft_text: str, retrieved_ids: list[int], tenant_id, budget, passages: dict[int, str], *, provider,
                sessions: sessionmaker, before_call=None, allow_double_cap: bool = False,
                pack_id=None) -> tuple[list[CheckedClaim], int, int]:
    """Check one draft. Returns (claims, input_tokens, output_tokens). No model call when the draft cites nothing and
    holds no facts (a gap marker draft): the rules alone decide. `allow_double_cap` is for the eval harness only (the app
    never passes it: a truncated check fails there, R3)."""
    cited = set(_cite.cited_ids(draft_text))
    outside = cited - set(retrieved_ids)
    kept = {n: t for n, t in passages.items() if n in cited and n not in outside}
    available = {n: flat_passage(t) for n, t in kept.items()}   # T-351: every rule but the trend table parser reads the flat form, as before
    needs_model = bool(cited) or any(fact_triggers(draft_text, a, b) for a, b in sentence_spans(draft_text))
    if not needs_model:
        return apply_rules_guarded(draft_text, [], available, outside, kept=kept, tenant_id=tenant_id), 0, 0
    res = run_task(CLAIMCHECK_SPEC, check_payload(draft_text, available), tenant_id, budget, provider=provider,
                   sessions=sessions, before_call=before_call, allow_double_cap=allow_double_cap, pack_id=pack_id)
    return apply_rules_guarded(draft_text, list(res.output.claims), available, outside, kept=kept, tenant_id=tenant_id), res.input_tokens, res.output_tokens


def to_check(db: Session, tenant_id, pack_id, target) -> list[Draft]:
    """The latest draft of each confirmed question that has no claim check for its current text."""
    reqs = select(Requirement.id).where(Requirement.tenant_id == tenant_id, Requirement.pack_id == pack_id,
                                        Requirement.status == "confirmed", Requirement.kind == "question")
    if target is not None:
        reqs = reqs.where(Requirement.id == target)
    out = []
    for rid in db.scalars(reqs.order_by(Requirement.seq)):
        d = db.scalar(select(Draft).where(Draft.tenant_id == tenant_id, Draft.requirement_id == rid)
                      .order_by(Draft.version.desc()).limit(1))
        if d is not None and (target is not None or d.check_sha256 != d.text_sha256):
            out.append(d)
    return out


def store_check(db: Session, draft: Draft, claims: list[CheckedClaim]) -> None:
    supersede_attestations(db, draft.tenant_id, [draft.id])  # T-313b: the claim rows they point at are replaced just below
    db.execute(delete(Claim).where(Claim.tenant_id == draft.tenant_id, Claim.draft_id == draft.id))
    for i, c in enumerate(claims, 1):
        db.add(Claim(tenant_id=draft.tenant_id, draft_id=draft.id, seq=i, span=c.span, kind=c.kind, cited_ids=c.cited_ids,
                     verdict=c.verdict, evidence_quote=c.evidence_quote, reason=c.reason, decided_by=c.decided_by))
    draft.check_sha256, draft.checked_at = draft.text_sha256, datetime.now(timezone.utc)
    draft.status = "blocked" if blocking(claims) else "checked_ok"


def pack_checked(db: Session, tenant_id, pack_id) -> bool:
    """Every confirmed question has a latest draft that was checked on its current text and has no blocking claim."""
    reqs = list(db.scalars(select(Requirement.id).where(Requirement.tenant_id == tenant_id, Requirement.pack_id == pack_id,
                                                        Requirement.status == "confirmed", Requirement.kind == "question")))
    if not reqs:
        return False
    for rid in reqs:
        d = db.scalar(select(Draft).where(Draft.tenant_id == tenant_id, Draft.requirement_id == rid)
                      .order_by(Draft.version.desc()).limit(1))
        # T-312: a `blocked` draft may be ready when every blocking claim is attested; the gate below is the judge
        if d is None or d.check_sha256 != d.text_sha256 or d.status not in (("checked_ok", "blocked") if gate.ATTESTATION_ENABLED else ("checked_ok",)):
            return False
    # T-201 item 5: evidence deleted while the check ran must not leave the pack `ready` (the gate would block it anyway).
    allowed, reasons = export_check(db, tenant_id, pack_id)
    return not (gate.reason_codes(reasons) & gate.BLOCKING_CODES)


def claimcheck_handler(sessions: sessionmaker, task: AITask, heartbeat, provider) -> tuple[int, int]:
    settings = _settings
    with sessions() as db:
        sub = subscription_of(db, task.tenant_id)
        allowed = ai_access(sub, settings)
        unverified = tenant_ai_unverified(db, task.tenant_id, settings, sub)
        todo = [(d.id, d.text, list(d.retrieved_ids)) for d in to_check(db, task.tenant_id, task.pack_id, task.target_id)]
        budget = AppBudget.for_subscription(sessions, task.tenant_id, sub, settings, "claimcheck")
        db.rollback()
    tin = tout = 0
    limits = Limits()
    try:
        # Refusals sit inside the try so finish_check moves the pack out of `checking` (T-250 review item 1).
        if unverified:
            raise AppError(403, "email_not_verified", "Confirm your email address to use the AI during your free trial.")
        if not allowed:
            raise AppError(402, "plan_required", "Your trial or plan has ended.")
        for draft_id, body, retrieved in todo:
            heartbeat()
            ids = set(_cite.cited_ids(body))
            with sessions() as db:
                passages = live_passages(db, task.tenant_id, ids, limits)
                db.rollback()
            claims, a, b = check_draft(body, retrieved, task.tenant_id, budget, passages, provider=provider,
                                       sessions=sessions, before_call=heartbeat, pack_id=task.pack_id)
            tin, tout = tin + a, tout + b
            with sessions() as db:
                status = db.scalar(select(TenderPack.status).where(
                    TenderPack.tenant_id == task.tenant_id, TenderPack.id == task.pack_id).with_for_update(read=True))
                if status not in CHECK_PACK_STATES:  # signed or exported meanwhile: no claim may change
                    db.rollback()
                    break
                row = db.scalar(select(Draft).where(Draft.tenant_id == task.tenant_id, Draft.id == draft_id))
                if row is not None:
                    store_check(db, row, claims)
                db.commit()
    except BaseException as error:
        # T-434: when the runner will requeue the task, the pack must stay `checking`; the rerun's finish_check settles it.
        # Leaving `checking` now would make the rerun's finish_check a no-op and the pack could never become `ready`.
        if not runner.will_requeue(error, task):
            finish_check(sessions, task)
        raise
    finish_check(sessions, task)
    return tin, tout


def finish_check(sessions: sessionmaker, task: AITask) -> None:
    """The pack leaves `checking`: `ready` when every question is checked clean, else back to `drafting`."""
    with sessions() as db:
        status = db.scalar(select(TenderPack.status).where(TenderPack.tenant_id == task.tenant_id, TenderPack.id == task.pack_id)
                           .with_for_update())
        if status == "checking":
            db.execute(update(TenderPack).where(TenderPack.tenant_id == task.tenant_id, TenderPack.id == task.pack_id)
                       .values(status="ready" if pack_checked(db, task.tenant_id, task.pack_id) else "drafting"))
        db.commit()


def reset_pack_after_exhausted(sessions: sessionmaker, task: AITask) -> None:
    """Failure hook: a dead check task must not leave the pack in `checking`."""
    finish_check(sessions, task)


def load_gate_inputs(db: Session, tenant_id, pack_id):
    """Rows to the plain values `gate.export_allowed` takes: the same loader and conversion the export uses."""
    return _export.gate_inputs(_export.load_rows(db, tenant_id, pack_id))


def export_check(db: Session, tenant_id, pack_id) -> tuple[bool, list[str]]:
    return gate.export_allowed(*load_gate_inputs(db, tenant_id, pack_id), gate.STATEMENT_VERSION)


runner.HANDLERS["claimcheck"] = claimcheck_handler
runner.FAILURE_HOOKS["claimcheck"] = reset_pack_after_exhausted
