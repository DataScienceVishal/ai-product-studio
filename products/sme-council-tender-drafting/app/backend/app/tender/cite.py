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
_ANY = re.compile(r"E-([0-9]{1,12})")


def cited_ids(text: str) -> list[int]:
    """Ids in order of first appearance, each once, from every well-formed citation bracket in `text`."""
    out: list[int] = []
    for m in CITE.finditer(text):
        for n in _NUM.findall(m.group(0)):
            if int(n) not in out:
                out.append(int(n))
    return out


def strip_cites(text: str, repl: str = " ") -> str:
    return CITE.sub(repl, text)


def mentioned_ids(text: str) -> set[int]:
    """Fail-closed superset for the gate and the purge: every `E-<digits>` token anywhere in the text, well-formed bracket or
    not (`[E-1, junk]`, `[E-1,E-2,]`, `[E-99, [E-2]]`). An id found here that is not live blocks the export."""
    return {int(n) for n in _ANY.findall(text)} | set(cited_ids(text))
