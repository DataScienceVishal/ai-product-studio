"""The export gate (DESIGN 4.5): a pure function, no database and no AI, so it can be tested exhaustively (A6b).

`export_allowed` takes plain values (the dataclasses below; `load_gate_inputs` in claimcheck_store builds them from
rows) and returns (allowed, reasons). Each reason is "code: message". There is no general override: a block is fixed by
editing or removing the text, or by re-checking.

2026-12-03 T-312 (ADR 0002): one narrow exception. A claim whose verdict is `unsupported` does not block when a named owner
attested it (GateClaim.attested, set by the loader only for a non-voided attestation on the current text hash of the latest
draft) and ATTESTATION_ENABLED is on. `contradicted`, `unchecked` and any unknown verdict still block, attested or not, and
so do bad_citation, evidence_removed, over_limit, not_checked and missing_draft. Attestations are part of the sign-off digest.
"""
from __future__ import annotations

import hashlib
import logging
import os
import unicodedata
from dataclasses import dataclass, field
from typing import Iterable, Sequence

_log = logging.getLogger(__name__)
_TRUE = frozenset({"1", "true", "yes", "on"})
_warned: set[str] = set()


def _env_flag(name: str, default: bool) -> bool:
    """Fail closed (T-312 security S3): unset gives `default`; only 1/true/yes/on (any case, trimmed) enable; any other set
    value, including a typo such as `disable` or an empty string, disables and logs one warning per variable."""
    v = os.environ.get(name)
    if v is None:
        return default
    ok = v.strip().lower() in _TRUE
    if not ok and v.strip().lower() not in ("0", "false", "no", "off") and name not in _warned:
        _warned.add(name)
        _log.warning("%s has the unrecognised value %r; treating it as off (use 1/true/yes/on to enable)", name, v[:40])
    return ok


# T-312 kill switch (ADR 0002): False makes the gate, the digest, the loader and the routes ignore every attestation.
# Read at call time as gate.ATTESTATION_ENABLED, so tests and an operator restart with ATTESTATION_ENABLED=false both work.
ATTESTATION_ENABLED: bool = _env_flag("ATTESTATION_ENABLED", True)

STATEMENT_VERSION = "v1"
# Fixed in code (DESIGN 4.5): the sign-off stores the version, and a change of text means a new version.
STATEMENT_TEXT = ("I understand that my firm, not the software, is responsible for every statement in this bid. I have read each "
                  "answer, checked each claim against our own records, and I will remove the [E-n] markers and any gap markers "
                  "before submission.")
PACK_STATES_BEFORE_CONFIRM = frozenset({"uploaded", "extracting", "review"})
# Allow-list (fail closed): export is legitimate only from these states. A new, misspelt or unknown status blocks.
PACK_STATES_EXPORTABLE = frozenset({"ready", "signed", "exported"})

# Gate reasons that mean the answers themselves must change (not a missing sign-off): a pack with one of these is not `ready`.
BLOCKING_CODES = frozenset({"evidence_removed", "bad_citation", "claims_blocked", "over_limit", "not_checked", "missing_draft"})

from . import cite as _cite


def count_words(text: str) -> int:
    """Words as the sign-off counts them: [E-n] markers excluded, gap markers included."""
    return sum(1 for w in _cite.strip_cites(text).split() if any(c.isalnum() for c in w))


@dataclass(frozen=True)
class GatePack:
    status: str


@dataclass(frozen=True)
class GateReq:
    id: str
    kind: str
    status: str            # proposed | confirmed | removed
    word_limit: int | None
    ref: str = ""          # T-396: the buyer's number (4.4(b)) and the first words of the question, so reasons name it
    seq: int = 0
    text: str = ""


def safe_cut(text: str, n: int) -> str:
    """The first `n` code points of `text`, backed off so a combining mark, variation selector, zero-width joiner (emoji
    sequence), emoji modifier, half a flag, an emoji tag sequence (England flag) or an Indic conjunct (virama + consonant) is
    never separated from its base (T-397b, T-411; stdlib has no grapheme segmenter)."""
    if len(text) <= n:
        return text
    def glued(i: int) -> bool:  # does the character at i belong with the one before it?
        c, prev = text[i], text[i - 1]
        if unicodedata.category(c).startswith("M") or c in "\u200d\u200c" or "\ufe00" <= c <= "\ufe0f" or "\U0001f3fb" <= c <= "\U0001f3ff":
            return True
        if prev == "\u200d":
            return True
        if "\U000e0020" <= c <= "\U000e007f":  # emoji tag sequence (England, Scotland, Wales flags), up to the cancel tag
            return True
        if unicodedata.category(prev) == "Mn" and unicodedata.combining(prev) == 9 and c.isalpha():  # virama + consonant: a conjunct (Unicode InCB)
            return True
        if "\U0001f1e6" <= c <= "\U0001f1ff" and "\U0001f1e6" <= prev <= "\U0001f1ff":  # flags: regional indicators pair up
            run = 0
            while i - 1 - run >= 0 and "\U0001f1e6" <= text[i - 1 - run] <= "\U0001f1ff":
                run += 1
            return run % 2 == 1
        return False
    while n > 0 and glued(n):
        n -= 1
    return text[:n]


def qlabel(r: GateReq) -> str:
    """How a person names the question in a reason: its number and a short title, never the database id (unless there is nothing else)."""
    words = " ".join(r.text.split())
    title = (safe_cut(words, 50).rstrip() + "...") if len(words) > 50 else words
    num = r.ref.strip() or (f"no. {r.seq}" if r.seq else "")
    if num and title:
        return f'{num} ("{title}")'
    return num or (f'"{title}"' if title else r.id)


@dataclass(frozen=True)
class GateDraft:
    id: str
    requirement_id: str
    version: int
    text: str
    text_sha256: str
    check_sha256: str | None


@dataclass(frozen=True)
class GateClaim:
    draft_id: str
    verdict: str
    cited_ids: Sequence[int] = field(default_factory=tuple)
    decided_by: str = ""   # T-291: `opinion` counts only when a rule decided it
    attested: bool = False  # T-312: set only by the loader, for a live attestation on the current text of the latest draft
    claim_id: str = ""
    attestation_id: str = ""


@dataclass(frozen=True)
class GateSignoff:
    statement_version: str
    drafts_digest: str


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def latest_drafts(drafts: Iterable[GateDraft]) -> dict[str, GateDraft]:
    out: dict[str, GateDraft] = {}
    for d in drafts:
        if d.requirement_id not in out or d.version > out[d.requirement_id].version:
            out[d.requirement_id] = d
    return out


def counts_as_attested(c: GateClaim) -> bool:
    """The one place that decides an attestation counts: unsupported only, flag on."""
    return bool(ATTESTATION_ENABLED and c.attested and c.verdict == "unsupported")


def drafts_digest(requirements: Iterable[GateReq], drafts: Iterable[GateDraft], claims: Iterable[GateClaim] = ()) -> str:
    """What a sign-off covers: every confirmed requirement (so an added or removed one changes it, and so does a changed
    word limit) and the text hash of each question's latest draft. T-312: also every attestation that counts (claim,
    attestation row and draft), so attesting or withdrawing after sign-off changes it. With no attestations the value is
    exactly the pre-T-312 one, so existing sign-offs stay valid."""
    latest = latest_drafts(drafts)
    parts = []
    for r in sorted((r for r in requirements if r.status == "confirmed"), key=lambda r: r.id):
        d = latest.get(r.id)
        parts.append(f"{r.id}|{r.kind}|{r.word_limit or ''}|{(d.text_sha256 + ':' + str(d.version)) if d else ''}")
    live_ids = {r.id for r in requirements if r.status == "confirmed" and r.kind == "question"}  # the set the gate and export use
    live_drafts = {d.id for rid, d in latest.items() if rid in live_ids}
    for c in sorted((c for c in claims if counts_as_attested(c) and c.draft_id in live_drafts), key=lambda c: (c.draft_id, c.claim_id, c.attestation_id)):
        parts.append(f"ATTEST|{c.draft_id}|{c.claim_id}|{c.attestation_id}")
    return sha("\n".join(parts))


_NOT_READY_TEXT = {
    "drafting": "Drafting is still running (or did not finish). Draft the answers again, then check the claims, before exporting.",
    "checking": "The claim check is still running. Wait for it to finish before exporting.",
}


# every answer has a draft, but "drafting" can follow a failed check, an edit after ready, removed evidence or a running
# redraft (draft.reopen_pack, claimcheck), so the text must be true for all of them
_CHECK_FAILED_TEXT = ("The answers changed or the last claim check did not pass. Wait for any redraft to finish, fix the flagged "
                      "claims, then check the claims again before exporting.")


# B-488-6: a pack that never had a claim check must not say a check "did not pass"
_NEVER_CHECKED_TEXT = ("No claim check has run yet. Wait for any redraft to finish, then check the claims for every answer "
                       "before exporting.")


def reasons_message(prefix: str, reasons: Iterable[str]) -> str:
    """B-488-5: one plain-English message from gate reasons: no `code:` prefixes, no internal status strings, each sentence
    capitalised and ended, repeats said once. The codes travel separately (reason_codes)."""
    seen: list[str] = []
    for r in reasons:
        t = (r.split(": ", 1)[1] if ": " in r else r).strip()
        t = t[:1].upper() + t[1:]
        if t and t[-1] not in ".!?":
            t += "."
        if t not in seen:
            seen.append(t)
    return f"{prefix} {' '.join(seen)}".strip()


def pack_not_ready_text(status: str) -> str:
    """Plain words for a pack in a state export is not allowed from (T-443 F-6). Known states get their own advice; any
    other state gets a general sentence that never prints the internal status."""
    return _NOT_READY_TEXT.get(status, "This pack is not ready to export yet. Finish drafting, check the claims, then sign off.")


def export_allowed(pack: GatePack, requirements: Sequence[GateReq], drafts: Sequence[GateDraft],
                   claims: Sequence[GateClaim], signoff: GateSignoff | None, live_evidence_ids: Iterable[int],
                   statement_version: str = STATEMENT_VERSION) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    live = set(live_evidence_ids)
    if pack.status in PACK_STATES_BEFORE_CONFIRM:
        reasons.append("not_confirmed: the checklist has not been confirmed")
    questions = [r for r in requirements if r.status == "confirmed" and r.kind == "question"]
    latest = latest_drafts(drafts)
    if pack.status in PACK_STATES_BEFORE_CONFIRM:
        pass
    elif pack.status not in PACK_STATES_EXPORTABLE:
        if pack.status == "drafting" and questions and all(r.id in latest for r in questions):
            # B-481-1: not "still running" when every answer has a draft (see _CHECK_FAILED_TEXT)
            never = not any(d.check_sha256 is not None for d in drafts)
            reasons.append(f"pack_not_ready: {_NEVER_CHECKED_TEXT if never else _CHECK_FAILED_TEXT}")
        else:
            reasons.append(f"pack_not_ready: {pack_not_ready_text(pack.status)}")
    by_draft: dict[str, list[GateClaim]] = {}
    for c in claims:
        by_draft.setdefault(c.draft_id, []).append(c)
    if not questions:
        reasons.append("no_questions: there are no confirmed questions to answer")
    for r in questions:
        d = latest.get(r.id)
        if d is None:
            reasons.append(f"missing_draft: question {qlabel(r)} has no draft")
            continue
        # the text hash is recomputed: a row whose text no longer matches its hash can never count as checked
        if d.check_sha256 is None or d.check_sha256 != d.text_sha256 or d.text_sha256 != sha(d.text):
            reasons.append(f"not_checked: the latest answer to question {qlabel(r)} has no claim check for its current text")
        mine = by_draft.get(d.id, [])
        bad = [c for c in mine if not (c.verdict == "supported" or (c.verdict == "opinion" and c.decided_by == "rule")
                                       or counts_as_attested(c))]  # T-312 attested unsupported; opinion (T-291, rule-set, shown to the signer) does not block; unsupported, contradicted, unchecked or anything unknown
        if bad:
            reasons.append(f"claims_blocked: {len(bad)} claim(s) in question {qlabel(r)} are not supported by evidence")
        cited = _cite.mentioned_ids(d.text) | {int(n) for c in mine for n in c.cited_ids}
        bad = [n for n in cited if n > _cite.MAX_ID]
        if bad:  # too big to be an evidence number: say so, instead of printing a number the user never typed
            reasons.append(f"bad_citation: question {qlabel(r)} cites a number that is not an evidence id; fix or remove it")
        gone = sorted(n for n in cited - live if n <= _cite.MAX_ID)
        if gone:
            reasons.append("evidence_removed: evidence "
                           + ", ".join(f"E-{n}" for n in gone) + f" cited in question {qlabel(r)} was removed; re-check")
        if r.word_limit is not None and count_words(d.text) > r.word_limit:
            reasons.append(f"over_limit: the answer to question {qlabel(r)} is over its {r.word_limit}-word limit")
    if signoff is None:
        reasons.append("no_signoff: the pack has not been signed off")
    else:
        if signoff.statement_version != statement_version:
            reasons.append("statement_changed: the responsibility statement changed since sign-off; sign off again")
        if signoff.drafts_digest != drafts_digest(requirements, drafts, claims):
            reasons.append("digest_mismatch: the answers or the checklist changed since sign-off; sign off again")
    return (not reasons, reasons)


def reason_codes(reasons: Iterable[str]) -> set[str]:
    return {r.split(":", 1)[0] for r in reasons}
