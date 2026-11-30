"""The one citation parser for the tender app (T-229 slice 1).

A citation is a bracket holding one or more evidence ids: `[E-17]`, `[E-17,E-4]`, `[E-17, E-4]`, `[E-17; E-4]`, `[E-17, 4]`.
The first id always carries the `E-` prefix (a bare `[4]` is not a citation); later ids may drop it. Spaces around the
separators are allowed. A malformed bracket (`[E-]`, `[E-1,]`, `[E-1,,2]`) is not a citation at all, so the sentence
holding it counts as uncited and the claim check and the export gate treat it as before (fail closed).

Every site that reads citations (draft, claimcheck, gate, export, the scripted fake) goes through this module.
"""
from __future__ import annotations

import re

_ID = r"[0-9]+"
_SEP = r"\s*[,;]\s*"
# [E-1] | [E-1,E-2] | [ E-1 ; 2 ]
CITE = re.compile(rf"\[\s*E-{_ID}(?:{_SEP}(?:E-)?{_ID})*\s*\]")
# A run of citations at the start of a segment (a citation that follows the full stop belongs to the sentence before it).
LEAD = re.compile(rf"(?:{CITE.pattern}\s*)+")
_NUM = re.compile(_ID)
_ANY = re.compile(r"E-([0-9]+)")


MAX_ID = 2_147_483_647  # evidence numbers are int32 in Postgres; a larger number can never name a passage (T-253 L1, BH-3)


def cited_ids(text: str) -> list[int]:
    """Ids in order of first appearance, each once, from every well-formed citation bracket in `text`.
    A number above MAX_ID is not a usable id: it is left out here (so no int32 column or query ever sees it), and
    `has_unusable_ids` reports it so the draft is flagged. The sentence then counts as uncited; what blocks export is the
    gate through `mentioned_ids`, which keeps every number (it never reaches SQL), not the claim check."""
    out: list[int] = []
    for m in CITE.finditer(text):
        for n in _NUM.findall(m.group(0)):
            if len(n) <= 12 and int(n) <= MAX_ID and int(n) not in out:
                out.append(int(n))
    return out


def _bracket_numbers(text: str) -> set[int]:
    """Every number in a well-formed bracket, unbounded. Digit runs beyond 12 become one sentinel (never live) so int() stays cheap."""
    return {int(n) if len(n) <= 12 else 10**12 for m in CITE.finditer(text) for n in _NUM.findall(m.group(0))}


def has_unusable_ids(text: str) -> bool:
    """True when a well-formed citation bracket holds a number above MAX_ID."""
    return any(len(n) > 12 or int(n) > MAX_ID for m in CITE.finditer(text) for n in _NUM.findall(m.group(0)))


def strip_cites(text: str, repl: str = " ") -> str:
    return CITE.sub(repl, text)


def mentioned_ids(text: str) -> set[int]:
    """Fail-closed superset for the gate and the purge: every `E-<digits>` token anywhere in the text, well-formed bracket or
    not (`[E-1, junk]`, `[E-1,E-2,]`, `[E-99, [E-2]]`). An id found here that is not live blocks the export.
    Not bounded at MAX_ID: the gate only compares sets, and an oversize id must stay a blocker (T-256 C1)."""
    return {int(n) if len(n) <= 12 else 10**12 for n in _ANY.findall(text)} | _bracket_numbers(text)
