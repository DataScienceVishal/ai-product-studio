"""S4 extraction: page chunks with overlap, the extract task, merge, and the checks that run after the model (DESIGN 4.4).

The model proposes; code checks. A quote that is not on its page makes the item amber (quote_verified=false), and a
limit the page states in words that disagrees with the model is flagged. Neither removes the item.
"""
from __future__ import annotations

import logging
import re
import typing
import unicodedata
import uuid
from typing import Literal, Optional

from pydantic import BaseModel
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from ..ai import AIUnavailable  # noqa: F401  (re-exported for callers that catch it)
from ..billing import ai_access
from ..deps import subscription_of, tenant_ai_unverified
from ..errors import AppError
from ..tender_models import AITask, DocumentPage, Requirement, SourceDocument, TenderPack
from . import runner
from .gate import PACK_STATES_BEFORE_CONFIRM
from .llm import AppBudget, TaskSpec, run_task


log = logging.getLogger("app.tender.extract")

CHUNK_PAGES = 5      # pages per chunk (about 6k tokens)
OVERLAP_PAGES = 1    # the last page of a chunk is the first of the next
_settings = None


REQUIREMENT_TEXT_MAX = 4000  # the same cap as RequirementIn/Patch.text, so a stored row can always be PATCHed back (BH-4)


def configure(settings) -> None:
    global _settings
    _settings = settings


class ExtractItem(BaseModel):
    ref: str
    kind: Literal["question", "mandatory", "deadline", "other"]
    text: str
    word_limit: Optional[int]
    page_limit: Optional[int]
    marks: Optional[int]
    weight_pct: Optional[int]
    pass_fail: Optional[bool]
    deadline: Optional[str]
    source_page: int
    source_quote: str


class ExtractOutput(BaseModel):
    items: list[ExtractItem]


EXTRACT_SPEC = TaskSpec(
    "extract", "v3",
    "You read UK public-sector tender documents. List every question the bidder must answer, every mandatory or "
    "pass/fail requirement and every deadline. For each give the buyer's reference, its exact words as source_quote "
    "(copied from the page), the page number, and any stated word or page limit, marks or weighting. Do not invent items.\n"
    "kind must be exactly one of: question, mandatory, deadline, other.\n"
    "A question is something the bidder answers in writing for marks or a pass/fail score. Price lines, rate tables, "
    "schedule rows to fill in, and instructions about how to price (for example 'state any TUPE assumption', "
    "'complete all items') are not questions: use kind other. A pass/fail question is kind mandatory, never question.\n"
    "ref is the number or label the buyer prints next to the item, exactly as printed (for example '1', '4.2(a)', "
    "'Q3', 'M7'); do not add a section or part prefix such as 'Part C' or 'C', and never use the tender reference "
    "number. If nothing is printed, leave ref empty.\n"
    "A pass/fail or must-meet requirement is kind mandatory with pass_fail true. Write one mandatory item per printed "
    "row, bullet or numbered item of a pass/fail list; do not combine several rows and do not repeat a row. Also "
    "include as mandatory any sentence that says a bid will be excluded or rejected. Contract terms, service credits, "
    "notice periods, price formulas, scoring methods, and general instruction or specification 'must' lines are kind "
    "other, NOT mandatory.\n"
    "A date or time to submit by is kind deadline. A table of key dates gives one deadline item per row, with the "
    "row's label as ref. Always include the final submission or tender-return deadline, with its time.\n"
    "word_limit and page_limit are only a limit printed for that one question. If one limit is shared across several "
    "questions (for example 'Shared: 1,000 words in total across 4.1-4.3'), leave word_limit (or page_limit) null on "
    "each of those questions. A limit for the parts (a), (b) of one question is that question's own limit.",
    ExtractOutput, 6000, "low")

KINDS = typing.get_args(ExtractItem.model_fields["kind"].annotation)
_NEG = re.compile(r"\b(?:non|not|un)[\s-]*(?:mandatory|pass\s*/?\s*-?\s*fail|required)|\boptional\b|\bnot\s+(?:a\s+)?(?:pass|mandatory)", re.I)


def normalise_kind(kind, pass_fail=None) -> str:
    """Defensive: map a free-text kind (a non-strict provider or model_construct) onto the four stored kinds.
    Negations ('Non-mandatory', 'Not pass/fail', 'optional') never become mandatory; 'deadline' beats 'question'."""
    k = str(kind or "").strip().casefold()
    negated = bool(_NEG.search(k))
    k_pos = _NEG.sub(" ", k)
    if k in KINDS:
        out = k
    elif "deadline" in k_pos:
        out = "deadline"
    elif not negated and ("pass/fail" in k or "pass-fail" in k or "pass / fail" in k):
        out = "mandatory"
    elif "mandatory" in k_pos:  # 'Mandatory question': pass_fail decides (False: a must-answer scored question)
        out = "question" if "question" in k_pos and pass_fail is False else "mandatory"
    elif "question" in k_pos:
        out = "question"
    else:
        out = "other"
    if out == "other" and pass_fail is True and not negated:
        out = "mandatory"
    return out


def make_chunks(pages: list[tuple[int, str]], size: int = CHUNK_PAGES, overlap: int = OVERLAP_PAGES) -> list[list[tuple[int, str]]]:
    """pages is [(page_no, text)] in order. Chunks share `overlap` pages so a requirement on a boundary is seen whole."""
    if not pages:
        return []
    step = max(size - overlap, 1)
    chunks, i = [], 0
    while True:
        chunks.append(pages[i:i + size])
        if i + size >= len(pages):
            return chunks
        i += step


def chunk_text(chunk: list[tuple[int, str]]) -> str:
    return "\n\n".join(f"[page {n}]\n{t}" for n, t in chunk)


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).casefold()
    s = s.replace("­", "").replace("ﬁ", "fi").replace("ﬂ", "fl")
    s = re.sub(r"[‐-―\-]+", "-", s)
    return re.sub(r"\s+", " ", s).strip()


def quote_ok(quote: str, page_text: str) -> bool:
    q = norm(quote)
    return bool(q) and q in norm(page_text)


_LIMIT = re.compile(r"(?:maximum(?: of)?|max\.?|no more than|not exceed(?:ing)?|up to|limit(?:ed)?\s+(?:to|of))\s+(\d[\d,]*)\s+words", re.I)
_PAGE_LIMIT = re.compile(r"(?:maximum(?: of)?|max\.?|no more than|not exceed(?:ing)?|up to|limit(?:ed)?\s+(?:to|of))\s+(\d+)\s+"
                         r"(?:sides? of A4|pages?(?: of A4)?)", re.I)
# The next numbered question starts a new window; so does the next pipe-table row (a DOCX table is stored one row per line, T-363).
_NEXT_QUESTION = re.compile(r"\n\s*(?:q(?:uestion)?\s*)?\d+(?:\.\d+)*\s*[.):]|\n[ \t]*\|", re.I)


_HEADING_LOOKBACK = 300
# A one-line block that opens with a question verb is the previous (unnumbered) question, not a heading for the next one (T-201 item 7).
_QUESTION_LEAD = re.compile(r"^(?:\d+[.)]\s*)?(?:please\s+)?(?:describe|explain|set out|provide|outline|state|detail|give|tell us|"
                            r"demonstrate|confirm|list|identify|how|what|why|who|when|where|do you|can you|have you)\b", re.I)


def _is_heading(line: str) -> bool:
    if not line or "\n" in line or len(line) > 150 or re.search(r"[.!?]$", line):
        return False
    # Only a request ("Describe your approach ...") is the previous question; a heading such as "How we deliver social
    # value (max 300 words)" has no "you/your" and stays a heading.
    return not (_QUESTION_LEAD.match(line) and re.search(r"\byou(?:r|rs)?\b|\bus\b", line, re.I))


def _heading_start(page_text: str, qstart: int) -> int:
    """Where the question's own block starts, so a limit stated in its heading before the quote is found (T-200). The block
    starts after the last blank line or numbered-question line before the quote; when the quote opens its block and the
    block before it is one short line that does not end a sentence, that line is the heading and belongs to the question."""
    base = max(0, qstart - _HEADING_LOOKBACK)
    before = page_text[base:qstart]
    blanks = list(re.finditer(r"\n[ \t]*\n", before))
    start = blanks[-1].end() if blanks else 0
    if blanks and not before[start:].strip():  # the quote opens its block: look at the block before
        prev = before[:blanks[-1].start()]
        prev_blocks = list(re.finditer(r"\n[ \t]*\n", prev))
        pbs = prev_blocks[-1].end() if prev_blocks else 0
        line = prev[pbs:].strip()
        if _is_heading(line):
            start = pbs
    elif before[start:].count("\n"):  # the quote is inside a block: its own line, plus the line above if that is a heading
        block = before[start:]
        ls = block.rfind("\n")
        pls = block.rfind("\n", 0, ls)
        cand = block[pls + 1:ls].strip()
        start += pls + 1 if _is_heading(cand) else ls + 1
    numbered = list(_NEXT_QUESTION.finditer(before, start))
    if numbered:
        start = numbered[-1].start() + 1  # the numbered line itself, after its newline
    return base + start


def _quote_window(page_text: str, near: str, with_offset: bool = False):
    """The raw text of the item's own question: from its heading (see `_heading_start`) through the quote to the next
    numbered question (at most 400 characters past the quote). The quote is found on the raw text with whitespace-tolerant
    matching, so offsets never drift."""
    words = near.split()[:12]
    if not words:
        return None
    m = re.search(r"\s+".join(re.escape(w) for w in words), page_text, re.I)
    if m is None:
        return None
    start = _heading_start(page_text, m.start())
    end = min(len(page_text), m.start() + max(len(near), m.end() - m.start()) + 400)
    window = page_text[start:end]
    nxt = _NEXT_QUESTION.search(window, m.end() - start)
    window = window[:nxt.start()] if nxt else window
    return (window, m.start() - start) if with_offset else window


def _locate(pattern: re.Pattern, page_text: str, near: str):
    """(match, text it was found in) for the item's own limit, or (None, "")."""
    located = _quote_window(page_text, near, True) if near else None
    if located is None:
        found = pattern.search(page_text)  # no quote to locate: as before
        return found, page_text
    window, qoff = located
    # the question's own text wins; a heading's limit is used only when the question states none (T-207 C1)
    blank = re.search(r"\n[ \t]*\n", window[max(qoff, 0):])  # own text: the quote to the end of its block
    own = window[:max(qoff, 0) + blank.start()] if blank else window
    found = pattern.search(own, max(qoff, 0))
    return (found, own) if found else (pattern.search(window), window)


def _stated(pattern: re.Pattern, page_text: str, near: str) -> int | None:
    found, _ = _locate(pattern, page_text, near)
    return int(found.group(1).replace(",", "")) if found else None


# Shared wording must sit next to the limit itself (T-220 review M1): 'shared limit', 'Shared: N words', 'N words
# shared/in total/combined across 4.1-4.3'. Bare 'shared', 'shared services', 'not shared', 'across 3 sites' do not count.
_RANGE = r"(?:questions?\s+)?\d+(?:\.\d+)*\s*(?:-|\u2013|to|and|&)\s*(?:q(?:uestions?)?\s*)?\d"
_SHARED = re.compile(
    r"\bshared\s+(?:word\s+|page\s+)?(?:limit|total)\b"
    r"|\bshared\s*:"
    r"|\b(?:shared|in total|combined|together)\s+(?:across|between|by|for|over)\s+(?:(?:all|the|these|following)\s+)*(?:questions\b|" + _RANGE + r")"
    r"|\b(?:words|sides(?: of A4)?|pages)\s+shared\b", re.I)
_NEGATED = re.compile(r"(?:\bnot|n't|\bnever|\bno)\s+$", re.I)
_SHARE_REACH = 80


def _shares_limit(page_text: str, near: str, pattern: re.Pattern = _LIMIT) -> bool:
    """True when the wording within _SHARE_REACH characters of the item's own limit says it is shared across questions."""
    found, text = _locate(pattern, page_text, near) if near else (None, "")
    if found is None:
        return False
    lo, hi = max(0, found.start() - _SHARE_REACH), min(len(text), found.end() + _SHARE_REACH)
    return any(not _NEGATED.search(text[max(0, m.start() - 12):m.start()]) for m in _SHARED.finditer(text, lo, hi))


def stated_word_limit(page_text: str, near: str = "") -> int | None:
    """The word limit stated in words for the item's own question (its quote forward to the next question)."""
    return _stated(_LIMIT, page_text, near)


def stated_page_limit(page_text: str, near: str = "") -> int | None:
    """A page limit stated as 'no more than 2 sides of A4' or '3 pages'."""
    return _stated(_PAGE_LIMIT, page_text, near)


def _trigrams(s: str) -> set[str]:
    s = f"  {norm(s)} "
    return {s[i:i + 3] for i in range(len(s) - 2)}


def similarity(a: str, b: str) -> float:
    ta, tb = _trigrams(a), _trigrams(b)
    return len(ta & tb) / len(ta | tb) if ta and tb else 0.0


MIN_CONTAINED = 25  # the shorter text must be at least this long (normalised) to count as contained in the other


def _shorter_first(it: dict, k: dict) -> tuple[dict, dict]:
    """(shorter, longer) by normalised text; a tie counts `it` as the shorter."""
    return (it, k) if len(norm(it["text"])) <= len(norm(k["text"])) else (k, it)


def _ref_token_in(ref: str, haystack: str) -> bool:
    """`ref` appears in `haystack` as a whole token: digits, letters and dots are part of the token, so '3.1' is not
    found in '3.10' or '3.1.2' (a trailing sentence full stop is fine)."""
    return bool(re.search(r"(?<![\w.])" + re.escape(ref) + r"(?![\w]|\.\w)", haystack))


def _refs_compatible(short: dict, long_: dict) -> bool:
    """Containment may merge only rows that could be the same printed row: one ref blank, the refs equal, or the
    shorter row's ref is a whole token in the longer row's ref, or in its text when the shorter text does not itself
    carry that token (so 'Q1 Describe...' and 'Q1 Describe... and more' with refs Q1 and Q2 stay apart)."""
    a, b = norm(short["ref"] or ""), norm(long_["ref"] or "")
    if not a or not b or a == b:
        return True
    return _ref_token_in(a, b) or (_ref_token_in(a, norm(long_["text"])) and not _ref_token_in(a, norm(short["text"])))


def _contained(it: dict, k: dict) -> bool:
    """Same kind, compatible refs, and one normalised text is inside the other (the '... - answer Yes or No' variants)."""
    if it.get("kind") != k.get("kind"):
        return False
    short, long_ = _shorter_first(it, k)
    s, l = norm(short["text"]), norm(long_["text"])
    return len(s) >= MIN_CONTAINED and s in l and _refs_compatible(short, long_)


def _kinds_agree(it: dict, k: dict) -> bool:
    """False only when both kinds are known and differ. `kind` is the model's item kind; `row_kind` is a stored row's
    kind (re-run dedupe), kept under its own key so stored rows still never take part in containment. pass_fail is
    passed as on the write path, so "other" + pass_fail is mandatory here too (T-227 review)."""
    a, b = it.get("kind") or it.get("row_kind"), k.get("kind") or k.get("row_kind")
    return not (a and b) or normalise_kind(a, it.get("pass_fail")) == normalise_kind(b, k.get("pass_fail"))


def same_item(it: dict, k: dict) -> bool:
    """The same requirement: a non-blank equal ref on the same or an adjacent page with no conflicting kind, or
    near-identical text there, or (same kind) one text contained in the other. The kind check on the ref rule keeps
    a question '1' and a pass/fail row '1' on nearby pages apart (T-227: the later one was silently dropped)."""
    if abs(it["source_page"] - k["source_page"]) > 1:
        return False
    ref, other = (it["ref"] or "").strip().casefold(), (k["ref"] or "").strip().casefold()
    return ((bool(ref) and ref == other and _kinds_agree(it, k)) or similarity(it["text"], k["text"]) >= 0.9
            or _contained(it, k))


def merge_items(items: list[dict], existing: list[dict] | None = None) -> list[dict]:
    """Drop duplicates seen in overlap pages, and items that match a row that already exists (`existing`: rows that
    survive a re-run). The first one seen wins, except that a later item that contains an earlier one's text
    (same kind) replaces it, so the longer, more complete wording is kept."""
    kept: list[dict] = []
    for it in items:
        if any(same_item(it, k) for k in (existing or [])):
            continue
        for i, k in enumerate(kept):
            if same_item(it, k):
                if _contained(it, k):
                    short, long_ = _shorter_first(it, k)
                    # Keep the longer wording but the shorter row's clean printed ref (the longer one may carry a
                    # tender-number ref). Only `it` against the entry now in `kept` is compared: a replaced entry is
                    # not re-checked against later entries, so a chain of containments can leave a near-duplicate.
                    keep = {**long_, "ref": short["ref"]} if (short["ref"] or "").strip() else long_
                    kept[i] = keep
                break
        else:
            kept.append(it)
    return kept


def check_item(item: dict, pages: dict[int, str]) -> tuple[bool, list[str]]:
    """(quote_verified, flags) for one model item against the stored pages."""
    page_text = pages.get(item["source_page"], "")
    verified = quote_ok(item["source_quote"], page_text)
    flags = []
    if item["source_page"] not in pages:
        flags.append("page_out_of_range")
    stated = stated_word_limit(page_text, item["source_quote"])
    stated_pages = stated_page_limit(page_text, item["source_quote"])
    shared = _shares_limit(page_text, item["source_quote"], _LIMIT) if stated is not None else False
    shared_pages = _shares_limit(page_text, item["source_quote"], _PAGE_LIMIT) if stated_pages is not None else False
    # A limit shared across several questions is correctly null on each member. A null is not a mismatch there; the
    # shared total copied onto a member (v1 mistake) is one, so the user sees it and sets the limit by hand.
    if stated is not None and item.get("word_limit") != stated and not (shared and item.get("word_limit") is None):
        flags.append("limit_mismatch")
    elif stated is not None and shared and item.get("word_limit") == stated:
        flags.append("limit_mismatch")
    if "limit_mismatch" not in flags and stated_pages is not None:
        pl = item.get("page_limit")
        if (pl != stated_pages and not (shared_pages and pl is None)) or (shared_pages and pl == stated_pages):
            flags.append("limit_mismatch")
    return verified, flags


def extract_handler(sessions: sessionmaker, task: AITask, heartbeat, provider) -> tuple[int, int]:
    try:
        return _extract(sessions, task, heartbeat, provider)
    except runner.LeaseLost:
        raise  # another worker owns the task now; leave the pack to it
    except BaseException as error:
        if runner.will_requeue(error, task):
            raise  # T-434: the runner requeues the task and the rerun settles the pack; resetting now would reopen it to the user
        _reset_pack_status(sessions, task)  # a failed run (budget refusal, bad output) must not leave `extracting`
        raise


def reset_pack_after_exhausted(sessions: sessionmaker, task: AITask) -> None:
    """Failure hook: a task that hit attempts_exhausted never reached the handler's own reset."""
    _reset_pack_status(sessions, task)


runner.FAILURE_HOOKS["extract"] = reset_pack_after_exhausted


def _reset_pack_status(sessions: sessionmaker, task: AITask) -> None:
    with sessions() as db:
        has_items = db.scalar(select(func.count()).select_from(Requirement).where(
            Requirement.tenant_id == task.tenant_id, Requirement.pack_id == task.pack_id, Requirement.status != "removed"))
        db.execute(update(TenderPack).where(TenderPack.tenant_id == task.tenant_id, TenderPack.id == task.pack_id,
                                            TenderPack.status == "extracting")
                   .values(status="review" if has_items else "uploaded"))
        db.commit()


def _extract(sessions: sessionmaker, task: AITask, heartbeat, provider) -> tuple[int, int]:
    """Runs every chunk of the pack's tender documents through the extract task, then rewrites the proposed list."""
    settings = _settings
    with sessions() as db:
        sub = subscription_of(db, task.tenant_id)
        allowed = ai_access(sub, settings)
        unverified = tenant_ai_unverified(db, task.tenant_id, settings, sub)
        doc_ids = list(db.scalars(select(SourceDocument.id).where(
            SourceDocument.tenant_id == task.tenant_id, SourceDocument.pack_id == task.pack_id,
            SourceDocument.kind == "tender").order_by(SourceDocument.created_at)))
        per_doc = {d: [(p.page_no, p.text) for p in db.scalars(select(DocumentPage).where(
            DocumentPage.tenant_id == task.tenant_id, DocumentPage.document_id == d).order_by(DocumentPage.page_no))]
            for d in doc_ids}
        budget = AppBudget.for_subscription(sessions, task.tenant_id, sub, settings, "extract")
        db.rollback()
    if unverified:
        raise AppError(403, "email_not_verified", "Confirm your email address to use the AI during your free trial.")
    if not allowed:
        raise AppError(402, "plan_required", "Your trial or plan has ended.")
    tin = tout = 0
    collected: list[tuple[uuid.UUID, dict, dict]] = []
    for doc_id in doc_ids:
        pages = dict(per_doc[doc_id])
        found = []
        for chunk in make_chunks(per_doc[doc_id]):
            res = run_task(EXTRACT_SPEC, {"chunk": chunk_text(chunk)}, task.tenant_id, budget, provider=provider,
                           sessions=sessions, before_call=heartbeat, pack_id=task.pack_id,
                           document_id=doc_id)
            tin, tout = tin + res.input_tokens, tout + res.output_tokens
            found += [i.model_dump(mode="json") for i in res.output.items]
        for it in merge_items(found):
            collected.append((doc_id, it, pages))
    with sessions() as db:
        # The pack lock is the first statement (T-200): a user row added meanwhile is either committed before it (and read
        # below) or waits for this transaction. Every writer takes pack, then requirement rows.
        pack_status = db.scalar(select(TenderPack.status).where(TenderPack.tenant_id == task.tenant_id, TenderPack.id == task.pack_id)
                                .with_for_update())
        if pack_status not in PACK_STATES_BEFORE_CONFIRM:
            # T-434: the pack moved on (confirmed, drafting, signed...) while this run was away; its proposals must not land
            db.rollback()
            log.warning("extraction result dropped: the pack is no longer awaiting its checklist",
                        extra={"pack_id": str(task.pack_id), "status": pack_status})
            # T-436 (T-434 N2): leave a note code so the task does not end plain "done"; `_finish` keeps it (NOTE_CODES)
            try:
                db.execute(update(AITask).where(*runner._owned(task)).values(error_code=runner.PACK_MOVED_ON))
                db.commit()
            except SQLAlchemyError:  # T-439 (T-436 S2): best effort; a lost note must not turn a correct drop into a failed task
                db.rollback()
                log.warning("pack_moved_on note not written", extra={"pack_id": str(task.pack_id)}, exc_info=True)
            return tin, tout
        # Only untouched model proposals are replaced; edited, confirmed, removed and user rows survive a re-run.
        db.execute(delete(Requirement).where(Requirement.tenant_id == task.tenant_id, Requirement.pack_id == task.pack_id,
                                             Requirement.origin == "model", Requirement.status == "proposed",
                                             Requirement.edited_by.is_(None)))
        # No `kind` here, so re-run dedupe against surviving rows never uses containment (ref and similarity only);
        # `row_kind` only stops the equal-ref rule matching across kinds (T-227).
        existing = [{"ref": r.ref, "text": r.text, "source_page": r.source_page or 0, "doc": r.source_document_id,
                     "row_kind": r.kind, "status": r.status}
                    for r in db.scalars(select(Requirement).where(Requirement.tenant_id == task.tenant_id,
                                                                  Requirement.pack_id == task.pack_id))]
        base = db.scalar(select(func.coalesce(func.max(Requirement.seq), 0)).where(
            Requirement.tenant_id == task.tenant_id, Requirement.pack_id == task.pack_id)) or 0
        fresh = []
        for doc_id, it, pages in collected:
            mine = [e for e in existing if e["doc"] in (doc_id, None)]
            if merge_items([it], mine):
                fresh.append((doc_id, it, pages))
        # Cap per pack (T-253 L3): stop at the cap and say so on the rows, instead of failing the whole task.
        live_rows = sum(1 for e in existing if e["status"] != "removed")
        room_live = _settings.tender_max_requirements_per_pack - live_rows
        room_total = (_settings.tender_max_requirements_per_pack * _settings.tender_requirement_rows_backstop_multiplier
                      - len(existing))  # removed rows still count toward the backstop (T-261)
        room = max(0, min(room_live, room_total))
        capped = len(fresh) > room
        if capped:
            log.warning("extraction stopped at the requirement cap", extra={"pack_id": str(task.pack_id), "dropped": len(fresh) - room})
            fresh = fresh[:room]
            # Pack-level note for the user (T-261): the task stays "done"; the runner keeps this code on success.
            # On a tie both limits bind, but removing items frees no room, so the backstop wins (T-282).
            note = runner.BACKSTOP_REACHED if room_total <= room_live else runner.CAP_REACHED  # which limit bound (T-281)
            db.execute(update(AITask).where(*runner._owned(task)).values(error_code=note))
        for n, (doc_id, it, pages) in enumerate(fresh, 1):
            verified, flags = check_item(it, pages)
            if len(it["text"]) > REQUIREMENT_TEXT_MAX:
                flags.append("text_truncated")  # the stored question is shorter than the tender's: the reviewer should read the original
            if capped:
                flags.append(note)  # same code as the pack note: cap_reached or backstop_reached; the rest were not added
            page = it["source_page"]
            if page not in pages and pages:  # clamp to the document so the cited page always exists
                page = min(max(page, min(pages)), max(pages))
            kind = normalise_kind(it.get("kind"), it.get("pass_fail"))
            db.add(Requirement(tenant_id=task.tenant_id, pack_id=task.pack_id, seq=base + n, ref=it["ref"][:40], kind=kind,
                               text=it["text"][:REQUIREMENT_TEXT_MAX], word_limit=it["word_limit"], page_limit=it["page_limit"], marks=it["marks"],
                               weight_pct=it["weight_pct"], pass_fail=bool(it["pass_fail"]), source_document_id=doc_id,
                               source_page=page, source_quote=it["source_quote"], quote_verified=verified,
                               origin="model", status="proposed", model_json=it, flags=flags))
        db.execute(update(TenderPack).where(TenderPack.tenant_id == task.tenant_id, TenderPack.id == task.pack_id,
                                            TenderPack.status.in_(PACK_STATES_BEFORE_CONFIRM))
                   .values(status="review"))
        db.commit()
    return tin, tout


runner.HANDLERS["extract"] = extract_handler
