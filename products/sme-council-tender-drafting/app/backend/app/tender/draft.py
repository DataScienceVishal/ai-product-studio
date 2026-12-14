"""S5 drafting: retrieval to draft, the gap path, citation and length checks, versioning (DESIGN 4.4, 4.5).

The model writes; code checks. With no retrieved evidence the draft is a gap marker and the model is never called.
A citation that is not in the retrieved set is recorded on the draft (outside_ids, flag citation_outside_set) and the
claim check (S6) turns it into `unsupported`. An answer over the word limit gets one "shorten" retry, then trailing
sentences are dropped until it fits.
"""
from __future__ import annotations

import hashlib
import logging
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from pydantic import BaseModel
from sqlalchemy import delete, exists, func, select, text, update
from sqlalchemy.orm import Session, sessionmaker

from ..ai import AIUnavailable, reservation_estimate
from ..billing import ai_access
from ..deps import subscription_of, tenant_ai_unverified
from ..errors import AppError
from ..tender_models import AITask, ClaimAttestation, Draft, ExportRecord, Requirement, TenderPack
from . import runner
from .evidence import Hit, search_evidence
from .llm import AppBudget, TaskSpec, build_user, full_system, run_task

log = logging.getLogger("app.tender.draft")

GAP_TEXT = "[NEEDS FIRM INPUT: no evidence found for this question]"
RETRIEVAL_FLOOR = 0.0          # minimum retrieval rank (a code match passes regardless); tuned in L1 (a hit below it counts as no evidence)
# App-path sizing (R3). Trial tenants have 30k tokens a day, and a reservation is input bytes + cap + headroom and is
# released at settle. So the rule is: the day's settled use (a typical draft, about 6k) plus the re-check's reservation
# must be at most 30k (APP_PAIR_BUDGET). The harness passes its own, larger limits.
APP_PASSAGES = 6                # largest k that keeps the worst-case reservations in budget at APP_PASSAGE_CHARS=1700 (T-230: was 8 at 1000 chars; DESIGN 4.3, test_app_passages_is_the_largest_k_that_fits_the_budget)
APP_PASSAGE_CHARS = 1700       # T-230: the library's longest passage is 1682 chars; at 1000 the checker never saw the tail of a long passage
QUESTION_CHARS = 1500
CHECK_CAP = 6000               # claimcheck output cap (DESIGN 4.4); the check itself is S6
CHECK_SYSTEM_BYTES = 2000      # upper bound for the claimcheck system prompt
APP_PAIR_BUDGET = 30_000       # trial daily cap the settled-draft-plus-check rule is tested against (tests/test_tender_draft.py)
TYPICAL_DRAFT_SETTLED = 6_000
REDRAFTS_PER_REQUIREMENT_PER_DAY = 5
MAX_PER_TASK = 40
DRAFT_PACK_STATES = ("drafting", "checking", "ready")  # the routes use the same set

from . import cite as _cite
_GAP = re.compile(r"\[NEEDS FIRM INPUT:[^\]]*\]")


class DraftOutput(BaseModel):
    answer: str
    gaps: list[str]
    used_ids: list[int]


DRAFT_SPEC_V1 = TaskSpec(
    "draft", "v1",
    "You draft one answer to a UK public-sector tender question for a small firm, using ONLY the numbered passages "
    "provided (each starts [E-n]). Cite every factual claim with its passage marker, for example [E-12]. Never cite a "
    "number that is not in the passages and never invent facts, figures, clients or accreditations. Stay within the "
    "word limit if one is given. Where the passages do not answer part of the question, write the exact marker "
    "[NEEDS FIRM INPUT: what is missing] instead of guessing. Return JSON: answer, gaps (the markers you wrote), "
    "used_ids (the E numbers you cited).",
    DraftOutput, 4000, "low")



# draft:v2 (T-229 prompt v2). Examples are generic and invented: tuning may use only the 3 demo packs and the 10-question dev trap
# set, so nothing here is copied from the held-out packs S01/S05/S09, the trap set TR01-TR30 or the E2 review sheet. NOT the active
# prompt until the dated EVAL.md amendment and new freeze. ACTIVE since the L3 freeze (T-229 step 5): DRAFT_SPEC below is v2;
# v1 stays defined as the frozen L2 configuration (its SHA is the L2 record).
DRAFT_V2_SYSTEM = (
    "You draft one answer to a UK public-sector tender question for a small firm, using ONLY the numbered passages provided "
    "(each starts [E-n]). Follow these rules exactly.\n\n"
    "1. Every sentence that states a fact (a number, date, name, client, certificate, method, frequency, timescale, role, "
    "responsibility or commitment) ends with the passage marker(s) that state it. Write one id per bracket and put the markers "
    "before the next sentence starts: [E-12][E-4], never [E-12, E-4] or [E-12; E-4]. If you cannot cite a sentence, delete it or "
    "turn it into a gap marker (rule 2). Do not write introductions, summaries, transitions or closing remarks that carry no "
    "citation (\"We take this seriously\", \"as follows\"). Do not write headings, labels or \"Approach:\" style bullets without a "
    "cited fact. Do not use \"e.g.\" or \"eg.\"; write \"for example\" or \"such as\".\n\n"
    "2. Whenever the passages do not give what the question asks, write a marker on its own line in exactly this form: "
    "[NEEDS FIRM INPUT: the specific missing fact, for example \"date of last surveillance audit\"]. Use it for any missing part: "
    "the figure, name, date, certificate, scope, policy, number of staff, case study, or an action the firm has not taken. "
    "Rules for the marker:\n"
    "   - Never answer in prose that the information is missing, not specified, not held or unavailable, and never ask the buyer "
    "to confirm or supply anything. Say it only with the marker.\n"
    "   - Never invent or estimate to fill the gap. A question that asks for something the passages do not contain (a certificate "
    "not held, a larger figure than the passages show, a named post that does not exist, a service the firm does not provide) "
    "must get the marker for that part, even if related facts exist.\n"
    "   - If a passage says outright that the firm does not hold or does not do the thing, you may state that in one cited "
    "sentence (\"We do not hold X [E-n].\"), and you must still add the marker for what was asked for and is not in the passages "
    "([NEEDS FIRM INPUT: ...]).\n"
    "   - Do not describe adjacent facts as if they answered the question. If part of the question can be answered from the "
    "passages, answer that part with citations and mark the rest.\n"
    "   - Keep the text inside the marker short, and name the missing item. Never write \"what is missing\".\n\n"
    "3. A sentence may say only what its cited passage says. Copy the figures, names, frequencies, dates and scope as written. "
    "Do not add:\n"
    "   - a purpose or reason (\"to improve quality\", \"to ensure continuity\") unless the passage states it;\n"
    "   - an absolute or a strengthening word (all, every, always, never, fully, guaranteed, without exception, weekly instead of "
    "fortnightly) unless the passage uses it;\n"
    "   - a changed, rounded, combined or inferred number, frequency or timescale;\n"
    "   - a role or responsibility for a named post, or an activity a passage says the firm does not provide;\n"
    "   - a result, outcome or benefit that the passage does not report;\n"
    "   - \"where appropriate\", \"as required\" or similar softeners that change what the passage commits to.\n"
    "   If the passage gives a frequency for one kind of area or activity, do not apply it to another. If two passages are "
    "needed, cite both and keep each part within what each says.\n\n"
    "4. Stay within the word limit if one is given. Plain sentences, with a bullet only for a list of cited facts.\n\n"
    "Return JSON: answer, gaps (the markers you wrote), used_ids (the E numbers you cited).")

DRAFT_SPEC_V2 = TaskSpec("draft", "v2", DRAFT_V2_SYSTEM, DraftOutput, 4000, "low")

# draft:v3 (T-233 slice 1): v2 plus three rules, INACTIVE (DRAFT_SPEC stays v2, the freeze gate is unchanged). Built from the
# unchanged v2 text so v2's SHA is untouched; the examples are generic and invented (tuning sees only demo packs and DT01-DT10).
_V3_RULES = (
    "4. Say only what the cited passage says. Before you write a sentence, find the words in the passage that support it. Never "
    "add a purpose, reason, mechanism, frequency, role or absolute (\"always\", \"every\", \"no ... ever\", \"all\") that the "
    "passage does not state, and do not explain how or why something is done unless the passage does. A short, plain, cited "
    "sentence is better than a fuller sentence that adds anything.\n\n"
    "5. When the passage gives a smaller, partial or different figure, scope or period than the question asks for (for example "
    "the question asks about all sites or 100% or a larger number, and the passage gives a count, a percentage, one site or a "
    "shorter period), state what the passage says with its citation AND add a marker on its own line naming exactly what is "
    "missing, in the form [NEEDS FIRM INPUT: the specific missing figure or scope]. Do not leave the gap implicit and do not let "
    "the cited figure stand in as if it answered the question.\n\n"
    "6. Before you write, list to yourself every sub-part the question asks (each thing, figure, period, role or document it "
    "names), and answer each one. For any sub-part the passages do not cover, add a specific [NEEDS FIRM INPUT: ...] marker for "
    "it instead of leaving it out. Never calculate a figure (a ratio, total, difference or percentage) that no passage states; "
    "quote the figures the passages give, and mark the missing one.\n\n"
)
_V2_TAIL = "4. Stay within the word limit if one is given."
assert DRAFT_V2_SYSTEM.count(_V2_TAIL) == 1
DRAFT_V3_SYSTEM = DRAFT_V2_SYSTEM.replace(
    _V2_TAIL, _V3_RULES + "7. Stay within the word limit if one is given.")
DRAFT_SPEC_V3 = TaskSpec("draft", "v3", DRAFT_V3_SYSTEM, DraftOutput, 4000, "low")

# draft:v3.1 (T-233 slice 2): v3 with two edits from the slice 1 tuning report, INACTIVE. Rule 4 is unchanged. Rule 5 adds that a
# cited negative still needs a marker for the item asked. Rule 6 limits sub-parts to those the question itself names. Generic examples.
_V31_RULE5 = (
    "5. When the passage gives a smaller, partial or different figure, scope or period than the question asks for (for example "
    "the question asks about all sites or 100% or a larger number, and the passage gives a count, a percentage, one site or a "
    "shorter period), state what the passage says with its citation AND add a marker on its own line naming exactly what is "
    "missing, in the form [NEEDS FIRM INPUT: the specific missing figure or scope]. Do not leave the gap implicit and do not let "
    "the cited figure stand in as if it answered the question. A passage that says the firm does not hold or does not do "
    "something still needs a marker for the specific item the question asks for (the limit, number or date): state the cited "
    "negative, then add the marker.\n\n"
)
_V31_RULE6 = (
    "6. The sub-parts of a question are only the things the question itself names (each thing, figure, period, role or document "
    "it lists). \"Describe your X service\" is one sub-part, not a list of topics you think it should cover; do not invent "
    "sub-parts. Answer each named sub-part. For a named sub-part the passages do not cover, add one specific "
    "[NEEDS FIRM INPUT: ...] marker for it, and never more than one marker per named sub-part. If a passage says the firm does "
    "not provide a service, that cited negative is the answer: do not add a marker for that service. Never calculate a figure "
    "(a ratio, total, difference or percentage) that no passage states; quote the figures the passages give, and mark the "
    "missing one.\n\n"
)
_V3_R4 = _V3_RULES.split("5. When the passage gives")[0]
DRAFT_V31_SYSTEM = DRAFT_V2_SYSTEM.replace(
    _V2_TAIL, _V3_R4 + _V31_RULE5 + _V31_RULE6 + "7. Stay within the word limit if one is given.")
DRAFT_SPEC_V31 = TaskSpec("draft", "v3.1", DRAFT_V31_SYSTEM, DraftOutput, 4000, "low")

# draft:v3.2 (T-234): v3.1 with (1) the rule 6 "cited negative needs no marker" sentence deleted (it contradicted rules 2/5 and A8),
# (2) rule 5 extended: a smaller, partial, older or different figure/level/certificate/commitment gets its cited text AND one marker for
# the gap, never presented as meeting the asked one, (3) rule 4 extended: no added purposes, benefits, mechanisms, reasons or
# absolutes. INACTIVE. Generic wording only (tuning sees demo packs and DT01-DT10).
_V32_RULE4_ADD = (
    "Do not add purposes, benefits, mechanisms, reasons or absolutes (\"always\", \"all\", \"ensures\") that the cited passage "
    "does not state. ")
_V32_RULE5_ADD = (
    "When the question asks for a figure, level, certificate or commitment and the cited passage gives a smaller, partial, older or "
    "different one, write what the passage supports with its citation AND add one [NEEDS FIRM INPUT: ...] marker for the gap. Never "
    "present the passage's figure as meeting the asked one. ")
_V32_RULE6_OLD = (
    "If a passage says the firm does "
    "not provide a service, that cited negative is the answer: do not add a marker for that service. ")
assert DRAFT_V31_SYSTEM.count(_V32_RULE6_OLD) == 1
_V32_R4 = _V3_R4.replace(
    "A short, plain, cited sentence is better", _V32_RULE4_ADD + "A short, plain, cited sentence is better")
assert _V32_R4 != _V3_R4
_V32_R5 = _V31_RULE5.replace("\n\n", " ") + _V32_RULE5_ADD.rstrip() + "\n\n"
_V32_R6 = _V31_RULE6.replace(_V32_RULE6_OLD, "")
assert _V32_R6 != _V31_RULE6
DRAFT_V32_SYSTEM = DRAFT_V2_SYSTEM.replace(
    _V2_TAIL, _V32_R4 + _V32_R5 + _V32_R6 + "7. Stay within the word limit if one is given.")
DRAFT_SPEC_V32 = TaskSpec("draft", "v3.2", DRAFT_V32_SYSTEM, DraftOutput, 4000, "low")

# draft:v3.3 (T-236): a REWRITE of the v3.2 rules (not an append), INACTIVE. v3.2 failed its direct partial-figure probe (DT10) and
# over-marked DT05; its rule 4/5 additions restated v2 text. Here: rule 4 = one short no-added-purpose/mechanism/absolute rule (the
# only statement of it after v2 rule 3), rule 5 = one marker per NAMED sub-part (placed before the figure rule), rule 6 = an explicit
# compare-the-figures procedure. Generic wording only (tuning sees demo packs, DT01-DT10 and the DP probes).
_V33_RULES = (
    "4. Say only what the cited passage says: find the words that support a sentence before you write it. Do not explain how or why "
    "something is done, or add a benefit, mechanism or absolute (\"always\", \"all\", \"ensures\"), unless the passage does. A short, "
    "plain, cited sentence is better than a fuller one that adds anything.\n\n"
    "5. The sub-parts of a question are only the things it names (each thing, figure, period, role or document it lists); "
    "\"Describe your X service\" is one sub-part, and you must not invent others. Answer each named sub-part from the passages. For a "
    "named sub-part they do not cover, write exactly ONE [NEEDS FIRM INPUT: ...] marker for it: never two for the same sub-part, "
    "and none for a topic the question does not name. If a passage says the firm does not do or hold the thing, state that "
    "cited negative, then add the one marker for the item asked.\n\n"
    "6. Compare the figures before you write any answer that gives a figure, level, count, percentage, period, certificate or "
    "commitment. First note what the question asks for, including its scope (everyone, every site, 100%, a named level, a period). "
    "Then find what the passage gives. If the passage's figure is smaller, older, partial or for a different scope, write what "
    "the passage gives with its citation, and add a [NEEDS FIRM INPUT: ...] marker for the part that is missing. Never say the "
    "passage's figure meets the asked one, and never calculate a figure (ratio, total, difference or percentage) that no passage "
    "states.\n\n"
)
DRAFT_V33_SYSTEM = DRAFT_V2_SYSTEM.replace(_V2_TAIL, _V33_RULES + "7. Stay within the word limit if one is given.")
DRAFT_SPEC_V33 = TaskSpec("draft", "v3.3", DRAFT_V33_SYSTEM, DraftOutput, 4000, "low")

# draft:v3.4 (T-237): v3.3 with rule 6 verbatim and rule 5 rewritten. In v3.3 the "exactly ONE ... never two" wording was read as "the
# cited negative is the answer" and the marker was dropped (DT01/03/05/07). Here the marker is the first obligation for a named
# sub-part the passages do not answer, and stating a cited negative is optional and secondary. INACTIVE. Generic wording only.
_V34_RULE5 = (
    "5. The sub-parts of a question are only the things it names (each thing, figure, period, role or document it lists); "
    "\"Describe your X service\" is one sub-part, and you must not invent others. Answer each named sub-part from the passages. "
    "When the question asks for a fact the passages do not give, your first duty is to write a [NEEDS FIRM INPUT: ...] marker that "
    "says what the firm must supply. This holds even when a passage says the firm does not do or hold the thing: the marker still "
    "comes first, and you may add that cited negative after it, but the negative never replaces the marker. Write one marker for "
    "each named sub-part that lacks an answer (one marker, not a repeat of the same request), and no marker for a topic the "
    "question does not name.\n\n"
)
_V34_R6 = _V33_RULES[_V33_RULES.index("6. Compare the figures"):]
assert _V34_R6.startswith("6. Compare") and _V34_R6.endswith("states.\n\n")
DRAFT_V34_SYSTEM = DRAFT_V2_SYSTEM.replace(
    _V2_TAIL, _V33_RULES[:_V33_RULES.index("5. The sub-parts")] + _V34_RULE5 + _V34_R6 + "7. Stay within the word limit if one is given.")
DRAFT_SPEC_V34 = TaskSpec("draft", "v3.4", DRAFT_V34_SYSTEM, DraftOutput, 4000, "low")

# draft:v3.5 (T-238): v3.4 with ONLY rule 5 tightened (rules 4 and 6 verbatim). The marker stays the first duty. Added, generic wording only:
# a sub-part a marker already covers is never restated in another or a combined marker (DT05); a named service gets one marker in
# total, as the rule's own example says (DT04); and a cited negative is answered by a marker asking for the missing item or what the
# firm can offer instead, never for confirmation of the negative (DT02). INACTIVE.
_V35_RULE5 = (
    "5. The sub-parts of a question are only the things it names (each thing, figure, period, role or document it lists); "
    "\"Describe your X service\" is one sub-part, and a named service gets one marker in total, not one per element, feature or "
    "detail of it. You must not invent other sub-parts. Answer each named sub-part from the passages. "
    "When the question asks for a fact the passages do not give, your first duty is to write a [NEEDS FIRM INPUT: ...] marker that "
    "says what the firm must supply. Write one marker for each named sub-part that lacks an answer, and no more: once a marker "
    "covers a sub-part, never restate any part of it in another marker or in a combined marker. Write no marker for a topic the "
    "question does not name. This holds even when a passage says the firm does not do or hold the thing: the marker still comes "
    "first and asks for the missing item, or for what the firm can offer instead, and never asks the firm to confirm the negative. "
    "You may add the cited negative after the marker, but the negative never replaces the marker.\n\n"
)
DRAFT_V35_SYSTEM = DRAFT_V2_SYSTEM.replace(
    _V2_TAIL, _V33_RULES[:_V33_RULES.index("5. The sub-parts")] + _V35_RULE5 + _V34_R6 + "7. Stay within the word limit if one is given.")
DRAFT_SPEC_V35 = TaskSpec("draft", "v3.5", DRAFT_V35_SYSTEM, DraftOutput, 4000, "low")

# draft:v4 (T-323 slice 1): a RESTRUCTURE of v2, INACTIVE (DRAFT_SPEC stays v2; v1-v3.5 texts and SHAs untouched). v2's rules 1-4 are kept
# verbatim and nothing is appended to them as a new rule: a short mandatory self-check procedure is put at the end, just before the JSON
# instruction, so the model works through sub-parts, scope words and figures as the last thing it does. Examples are generic and invented.
_V2_JSON = "Return JSON: answer, gaps (the markers you wrote), used_ids (the E numbers you cited)."
assert DRAFT_V2_SYSTEM.count(_V2_JSON) == 1
_V4_SELFCHECK = (
    "Before you return the JSON, run this check on your draft and fix the draft until every step holds.\n"
    "(a) Sub-parts. List the named sub-parts of the question (each thing, figure, period, role or document it names; \"Describe "
    "your X\" is one sub-part). Each sub-part must have at least one cited sentence (and, if the passages cover it only partly, exactly "
    "one [NEEDS FIRM INPUT: ...] marker), or exactly one [NEEDS FIRM INPUT: ...] marker "
    "if the passages do not cover it at all. A sub-part must never be silently dropped, and one sub-part never gets two markers.\n"
    "(b) Wording. For each sentence, find the words in its cited passage that say it. Copy the scope words exactly as the passage "
    "has them (who, what, where, how often, which period) and never narrow, widen or paraphrase a scope noun (a passage about "
    "\"any visiting surveyor\" is not \"surveyors\", \"one yard\" is not \"our yards\"). Delete any purpose, reason, mechanism or "
    "benefit that the passage does not state.\n"
    "(c) Figures. For each figure the question asks for, compare it with the passage's figure. If the passage's figure is smaller, "
    "partial, older or of a different scope or period than the question asks for, state the passage's figure with its citation AND "
    "add a [NEEDS FIRM INPUT: ...] marker on its own line naming the gap; do not let the cited figure stand in for the one asked.\n\n"
)
DRAFT_V4_SYSTEM = DRAFT_V2_SYSTEM.replace(_V2_JSON, _V4_SELFCHECK + _V2_JSON)
DRAFT_SPEC_V4 = TaskSpec("draft", "v4", DRAFT_V4_SYSTEM, DraftOutput, 4000, "low")

# draft:v5 (T-324): v2 verbatim plus three short added rules before the JSON instruction, INACTIVE (DRAFT_SPEC stays v2). No self-check
# block (v4's made the model drop the marker on partial-evidence traps). Example phrases are invented and absent from demo-data/evidence.
_V5_RULES = (
    "Three further rules.\n"
    "A. If the question asks you to confirm more than, or something stricter than, what the cited passage states (all, every, 100%, a "
    "different distance or threshold, a longer period or more years, a broader category), state what the passage does support AND add a "
    "[NEEDS FIRM INPUT: ...] marker naming the gap, in the same answer. The cited figure never replaces the marker.\n"
    "B. Answer every sub-part of the question, or mark it with [NEEDS FIRM INPUT: ...].\n"
    "C. Never add a purpose, mechanism or scope that the passage does not state.\n\n"
)
DRAFT_V5_SYSTEM = DRAFT_V2_SYSTEM.replace(_V2_JSON, _V5_RULES + _V2_JSON)
DRAFT_SPEC_V5 = TaskSpec("draft", "v5", DRAFT_V5_SYSTEM, DraftOutput, 4000, "low")

DRAFT_SPECS = {"v1": DRAFT_SPEC_V1, "v2": DRAFT_SPEC_V2, "v3": DRAFT_SPEC_V3, "v3.1": DRAFT_SPEC_V31, "v3.2": DRAFT_SPEC_V32, "v3.3": DRAFT_SPEC_V33, "v3.4": DRAFT_SPEC_V34, "v3.5": DRAFT_SPEC_V35, "v4": DRAFT_SPEC_V4, "v5": DRAFT_SPEC_V5}


def draft_spec_sha256(version: str) -> str:
    """SHA-256 of a draft prompt's system text, as `eval.run config` records it."""
    return hashlib.sha256(DRAFT_SPECS[version].system.encode()).hexdigest()


DRAFT_SPEC = DRAFT_SPEC_V2     # the ACTIVE drafter (L3 freeze, T-229 step 5; EVAL.md amendment 2026-11-29). L2 ran v1 (DRAFT_SPEC_V1, kept as the record).


SHORTEN_SPEC = TaskSpec(
    "draft", "v1-shorten",
    "You shorten a draft tender answer. Rewrite the text in previous_answer so that it has at most the number of words "
    "in word_limit. Keep the [E-n] markers on the claims they support, keep any [NEEDS FIRM INPUT: ...] marker, and do "
    "not add facts, figures or citations. Return JSON: answer, gaps (the markers present), used_ids (the E numbers cited).",
    DraftOutput, 1500, "low")


def count_words(text_: str) -> int:
    """Words as the sign-off counts them: [E-n] markers excluded, gap markers included."""
    return sum(1 for w in _cite.strip_cites(text_).split() if any(c.isalnum() for c in w))


_ABBREV = re.compile(r"(?:\b(?:Ltd|Plc|Inc|Co|Corp|No|Nos|Mr|Mrs|Ms|Dr|St|Ref|Approx|Est|vs|etc|incl|min|max)|\b(?:e\.g|eg|i\.e))\.$", re.I)
_EXAMPLE = re.compile(r"\b(?:e\.g|eg|i\.e)\.$", re.I)  # "e.g. PPE", "eg. Ofsted": the word after it is never a new sentence (T-229)


_ETC_TITLE = re.compile(r"(?:Act|Acts|Regulations|Order|Orders)\b(?=\s*(?:\d{4}|\())")  # "Work etc. Act 1974": a legal title, not a new sentence (T-235)
_ETC_END = re.compile(r"\betc\.$", re.I)
SENT_BREAK = r"(?<=[.!?])(?:\s+|(?=\[\s*E-))"   # a stop then whitespace, or then a glued cite ".[E-4]" (T-235)


def split_sentences(text_: str) -> list[str]:
    """Sentences, keeping a trailing [E-n] with its sentence and a [NEEDS FIRM INPUT: ...] marker whole."""
    out: list[str] = []
    for seg in re.split(SENT_BREAK, text_.strip()):
        if not seg:
            continue
        if out and out[-1].count("[") > out[-1].count("]"):  # inside a [NEEDS FIRM INPUT: ...] marker
            out[-1] += " " + seg
            continue
        if out and _EXAMPLE.search(out[-1]) and seg[:1].isalnum():  # "(e.g. PPE", "eg. cleaning"
            out[-1] += " " + seg
            continue
        if out and _ABBREV.search(out[-1]) and seg[:1].isalnum() and not seg[:1].isupper():  # "Ltd. and", "e.g. cleaning" (T-189 nit 10)
            out[-1] += " " + seg
            continue
        if out and _ETC_END.search(out[-1]) and _ETC_TITLE.match(seg):  # "Safety at Work etc. Act 1974"
            out[-1] += " " + seg
            continue
        lead = _cite.LEAD.match(seg)
        if out and lead:  # a citation that follows the full stop belongs to the sentence before it
            out[-1] += " " + lead.group(0).strip()
            seg = seg[lead.end():]
        if seg:
            out.append(seg)
    return out


def fit_to_limit(answer: str, limit: int) -> str:
    """Drop trailing sentences (but not a final [NEEDS FIRM INPUT] sentence) until the answer is at or under `limit` words (a single oversize sentence is cut)."""
    sentences = split_sentences(answer)
    keep = sentences.pop() if len(sentences) > 1 and _GAP.search(sentences[-1]) else None   # v2 ends with its gap marker: keep it
    if keep is not None and count_words(keep) > limit:
        sentences.append(keep)
        keep = None
    tail = [keep] if keep else []
    while sentences and count_words(" ".join(sentences + tail)) > limit:
        sentences.pop()
    if sentences + tail:
        return " ".join(sentences + tail)
    words = answer.split()
    cut = []
    for w in words:
        if count_words(" ".join(cut + [w])) > limit:
            break
        cut.append(w)
    return _balance(" ".join(cut))


def _balance(t: str) -> str:
    """Remove a bracket marker left open by a cut."""
    i = t.rfind("[")
    return t[:i].rstrip() if i >= 0 and t.find("]", i) < 0 else t


@dataclass
class Limits:
    passages: int = APP_PASSAGES
    passage_chars: int = APP_PASSAGE_CHARS
    question_chars: int = QUESTION_CHARS


def passage_block(hits: list[Hit], limits: Limits) -> str:
    """One line per passage, `[E-n] text`, whitespace collapsed (the ScriptedFakeAI heuristic reads line by line)."""
    return "\n".join(f"[E-{h.display_no}] " + " ".join(h.text.split())[:limits.passage_chars]
                     for h in hits[:limits.passages])


def draft_payload(req_text: str, word_limit: int | None, marks: int | None, hits: list[Hit], limits: Limits) -> dict:
    return {"question": " ".join(req_text.split())[:limits.question_chars],
            "word_limit": f"{word_limit} words" if word_limit else "no limit stated",
            "marks": str(marks) if marks is not None else "not stated",
            "passages": passage_block(hits, limits)}


def draft_reservation(provider, payload: dict) -> int:
    return reservation_estimate(provider, full_system(DRAFT_SPEC), build_user(payload, "0" * 16), DRAFT_SPEC.max_output_tokens)


def shorten_reservation(provider, answer: str, word_limit: int) -> int:
    payload = {"word_limit": f"{word_limit} words", "previous_answer": answer}
    return reservation_estimate(provider, full_system(SHORTEN_SPEC), build_user(payload, "0" * 16),
                                SHORTEN_SPEC.max_output_tokens)


def check_reservation(provider, answer: str, cited_passages: str) -> int:
    """What the re-check will reserve on the app path: the draft and the cited passages only (S6 sends the same)."""
    user = build_user({"draft": answer, "passages": cited_passages}, "0" * 16)
    return reservation_estimate(provider, "x" * CHECK_SYSTEM_BYTES, user, CHECK_CAP)


@dataclass
class Drafted:
    text: str
    cited_ids: list[int]
    outside_ids: list[int]
    gap_count: int
    flags: list[str] = field(default_factory=list)
    retrieved_ids: list[int] = field(default_factory=list)
    model: str | None = None
    prompt_version: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0


def analyse(answer: str, retrieved: set[int]) -> tuple[list[int], list[int], int]:
    ids = sorted(_cite.cited_ids(answer))
    return [n for n in ids if n in retrieved], [n for n in ids if n not in retrieved], len(_GAP.findall(answer))


def draft_answer(req_text: str, word_limit: int | None, marks: int | None, hits: list[Hit], tenant_id: uuid.UUID, budget,
                 *, provider, sessions: sessionmaker, limits: Limits | None = None, before_call=None,
                 pack_id: uuid.UUID | None = None) -> Drafted:
    """The whole drafting step for one requirement, given what retrieval found. No database session is held here."""
    limits = limits or Limits()
    shown = hits[:limits.passages]
    retrieved = [h.display_no for h in shown]
    if not shown:  # the gap path: no model call, nothing to hold on the budget (A8 is deterministic here)
        return Drafted(GAP_TEXT, [], [], 1, ["no_evidence"], [], None, "gap")
    payload = draft_payload(req_text, word_limit, marks, shown, limits)
    res = run_task(DRAFT_SPEC, payload, tenant_id, budget, provider=provider, sessions=sessions, before_call=before_call,
                   pack_id=pack_id)
    answer, tin, tout, flags = res.output.answer.strip(), res.input_tokens, res.output_tokens, []
    if word_limit and count_words(answer) > word_limit:
        # the instruction lives in SHORTEN_SPEC's system prompt; the prior draft is data. No passages are re-sent, which
        # keeps the retry's reservation small (R3).
        retry = {"word_limit": f"{word_limit} words", "previous_answer": answer}
        try:
            again = run_task(SHORTEN_SPEC, retry, tenant_id, budget, provider=provider, sessions=sessions,
                             before_call=before_call, pack_id=pack_id)
            answer, flags = again.output.answer.strip(), ["shortened"]
            tin, tout = tin + again.input_tokens, tout + again.output_tokens
        except (AppError, AIUnavailable) as error:  # a refused or failed retry falls through to the sentence drop
            log.info("shorten retry failed", extra={"code": getattr(error, "code", "ai_unavailable")})
            tin, tout = tin + error.task_tokens[0], tout + error.task_tokens[1]  # a failed retry may have been billed
        if count_words(answer) > word_limit:
            answer, flags = fit_to_limit(answer, word_limit), [f for f in flags if f != "shortened"] + ["trimmed"]
    cited, outside, gaps = analyse(answer, set(retrieved))
    flags += citation_flags(outside, answer)
    return Drafted(answer, cited, outside, gaps, flags, retrieved, res.model, DRAFT_SPEC.prompt_version, tin, tout)


def citation_flags(outside: list[int], text: str) -> list[str]:
    """citation_outside_set: valid ids that were not retrieved (listed in outside_ids). citation_unusable: a number that
    cannot be an evidence id (above int32); it is not listed anywhere, so it has its own flag (T-253)."""
    return (["citation_outside_set"] if outside else []) + (["citation_unusable"] if _cite.has_unusable_ids(text) else [])


def supersede_attestations(db: Session, tenant_id: uuid.UUID, draft_ids) -> int:
    """T-313b (reviewer S3, security S4): void the still-active attestations of these drafts with void_reason 'superseded' and no
    voided_by, so the audit trail tells a person's withdrawal from a re-check or a newer version taking the attestation's
    claim away. Gating does not change: such an attestation already counted for nothing (its claim row or draft was replaced)."""
    ids = list(draft_ids)
    if not ids:
        return 0
    res = db.execute(update(ClaimAttestation).where(ClaimAttestation.tenant_id == tenant_id, ClaimAttestation.draft_id.in_(ids),
                                                    ClaimAttestation.voided_at.is_(None))
                     .values(voided_at=datetime.now(timezone.utc), void_reason="superseded"))
    return res.rowcount or 0


def save_version(db: Session, tenant_id: uuid.UUID, requirement_id: uuid.UUID, d: Drafted, *, author: str,
                 word_limit: int | None, status: str = "drafted") -> Draft:
    """Append a new version. A per-requirement advisory lock makes max+1 safe; the unique constraint is the backstop."""
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"), {"k": f"draft:{requirement_id}"})
    version = (db.scalar(select(func.coalesce(func.max(Draft.version), 0)).where(
        Draft.tenant_id == tenant_id, Draft.requirement_id == requirement_id)) or 0) + 1
    row = Draft(tenant_id=tenant_id, requirement_id=requirement_id, version=version, text=d.text,
                text_sha256=hashlib.sha256(d.text.encode("utf-8")).hexdigest(), word_count=count_words(d.text),
                word_limit_snapshot=word_limit, retrieved_ids=d.retrieved_ids, cited_ids=d.cited_ids,
                outside_ids=d.outside_ids, gap_count=d.gap_count, flags=d.flags, author=author,
                prompt_version=d.prompt_version, model=d.model, status=status)
    db.add(row)
    db.flush()
    supersede_attestations(db, tenant_id, db.scalars(select(Draft.id).where(Draft.tenant_id == tenant_id,
                                                                           Draft.requirement_id == requirement_id, Draft.id != row.id)))
    return row


def _cap_plan(db: Session, tenant_id: uuid.UUID, requirement_id: uuid.UUID, cap: int) -> list:
    """The versions that would be pruned to leave room for one more save (empty when there is room already). Raises the 409
    when they cannot be found. Never the latest, never one with an attestation (it must outlive the draft), and none at all
    when the pack has an export record. Claim-check rows alone do not protect a version (they cascade with it; the latest
    version's check is kept). Export records name no draft version (only the pack, the sign-off and the file hash), so they
    cannot protect "the exported ones" only; an exported pack is kept whole instead, which means it can reach a permanent 409
    (see app/DATA.md)."""
    if db.scalar(select(func.count()).select_from(Draft).where(Draft.tenant_id == tenant_id, Draft.requirement_id == requirement_id)) < cap:
        return []
    pack_id = db.scalar(select(Requirement.pack_id).where(Requirement.tenant_id == tenant_id, Requirement.id == requirement_id))
    exported = db.scalar(select(func.count()).select_from(ExportRecord).where(ExportRecord.tenant_id == tenant_id, ExportRecord.pack_id == pack_id))
    rows = list(db.execute(select(Draft.id, Draft.version).where(Draft.tenant_id == tenant_id, Draft.requirement_id == requirement_id)
                           .order_by(Draft.version)))
    excess = len(rows) - cap + 1
    victims: list = []
    if not exported:
        latest_v = rows[-1][1]
        used = set(db.scalars(select(ClaimAttestation.draft_id).where(ClaimAttestation.tenant_id == tenant_id,
                                                                     ClaimAttestation.draft_id.in_([i for i, _ in rows]))))
        victims = [i for i, v in rows if v != latest_v and i not in used][:excess]
    if len(victims) < excess:
        why = ("this pack has been exported, so its saved versions are kept for the audit" if exported else
               "the older ones carry attestations, which are kept for the audit")
        raise AppError(409, "too_many_versions", f"This answer has {len(rows)} saved versions, the most allowed, and not enough "
                       f"can be removed because {why}. To keep working, copy your text into a new question or start a new pack.")
    return victims


def check_version_room(db: Session, tenant_id: uuid.UUID, requirement_id: uuid.UUID, cap: int) -> None:
    """T-404: read-only twin of enforce_version_cap. Raises the same 409 when a save would be refused, so a redraft is
    turned away before any AI task is queued or model call paid for."""
    _cap_plan(db, tenant_id, requirement_id, cap)


def enforce_version_cap(db: Session, tenant_id: uuid.UUID, requirement_id: uuid.UUID, cap: int) -> None:
    """T-400: make room so that after one more save the question has at most `cap` versions: delete the oldest versions that
    `_cap_plan` finds nothing in the audit refers to, or 409. Used by user saves and AI redrafts alike (T-404)."""
    victims = _cap_plan(db, tenant_id, requirement_id, cap)
    if victims:
        db.execute(delete(Draft).where(Draft.tenant_id == tenant_id, Draft.id.in_(victims)))


def _confirmed_question_filters(tenant_id: uuid.UUID, pack_id: uuid.UUID) -> tuple:
    """T-458: the one list of filters that defines a confirmed question, shared by `confirmed_questions` and `count_undrafted`
    so the count and the draftable set cannot drift."""
    return (Requirement.tenant_id == tenant_id, Requirement.pack_id == pack_id,
            Requirement.status == "confirmed", Requirement.kind == "question")


def confirmed_questions(tenant_id: uuid.UUID, pack_id: uuid.UUID):
    return select(Requirement).where(*_confirmed_question_filters(tenant_id, pack_id))


def undrafted_clause(tenant_id: uuid.UUID):
    """T-445 F-1/F-2: the one rule for "this confirmed question has no draft". A correlated NOT EXISTS (not NOT IN), so it uses the
    index on drafts.requirement_id and stays bounded by the pack."""
    return ~exists().where(Draft.tenant_id == tenant_id, Draft.requirement_id == Requirement.id)


def count_undrafted(db: Session, tenant_id: uuid.UUID, pack_id: uuid.UUID) -> int:
    q = select(func.count(Requirement.id)).where(*_confirmed_question_filters(tenant_id, pack_id), undrafted_clause(tenant_id))
    return db.scalar(q) or 0


def draftable(db: Session, tenant_id: uuid.UUID, pack_id: uuid.UUID, target: uuid.UUID | None) -> list[Requirement]:
    q = confirmed_questions(tenant_id, pack_id)
    if target is not None:
        return list(db.scalars(q.where(Requirement.id == target)))
    return list(db.scalars(q.where(undrafted_clause(tenant_id)).order_by(Requirement.seq).limit(MAX_PER_TASK)))


_settings = None


def configure(settings) -> None:
    global _settings
    _settings = settings


def draft_handler(sessions: sessionmaker, task: AITask, heartbeat, provider) -> tuple[int, int]:
    """One task drafts one requirement (target_id) or every confirmed question that has no draft yet. Each draft is
    committed as it is made, so a refusal part-way (daily cap) keeps what is done and a re-run continues."""
    settings = _settings
    with sessions() as db:
        sub = subscription_of(db, task.tenant_id)
        allowed = ai_access(sub, settings)
        unverified = tenant_ai_unverified(db, task.tenant_id, settings, sub)
        reqs = [(r.id, r.text, r.word_limit, r.marks) for r in draftable(db, task.tenant_id, task.pack_id, task.target_id)]
        budget = AppBudget.for_subscription(sessions, task.tenant_id, sub, settings, "draft")
        db.rollback()
    if unverified:
        raise AppError(403, "email_not_verified", "Confirm your email address to use the AI during your free trial.")
    if not allowed:
        raise AppError(402, "plan_required", "Your trial or plan has ended.")
    tin = tout = 0
    for rid, rtext, limit, marks in reqs:
        heartbeat()
        with sessions() as db:
            hits = search_evidence(db, task.tenant_id, rtext, limit=APP_PASSAGES, min_score=RETRIEVAL_FLOOR)
            try:  # T-404: refuse before the model is paid for when the save could not be made (the check after is the backstop)
                check_version_room(db, task.tenant_id, rid, settings.tender_max_draft_versions)
            except AppError as error:
                db.rollback()
                error.task_tokens = (tin, tout)
                raise
            db.rollback()
        try:
            d = draft_answer(rtext, limit, marks, hits, task.tenant_id, budget, provider=provider, sessions=sessions,
                             before_call=heartbeat, pack_id=task.pack_id)
        except AppError as error:  # keep the tokens the drafts already done used, for ai_tasks reporting (T-189 nit 9)
            error.task_tokens = (tin + error.task_tokens[0], tout + error.task_tokens[1])  # earlier drafts + this call's own
            raise
        tin, tout = tin + d.input_tokens, tout + d.output_tokens
        with sessions() as db:
            # Sign-off is a digest of the draft hashes, so no version may be written once the pack is signed or exported.
            # FOR SHARE makes a concurrent sign-off (which updates the pack row) wait for this save, or this save wait for it.
            pack_status = db.scalar(select(TenderPack.status).where(
                TenderPack.tenant_id == task.tenant_id, TenderPack.id == task.pack_id).with_for_update(read=True))
            if pack_status not in DRAFT_PACK_STATES:
                log.info("draft skipped: pack no longer open", extra={"status": pack_status})
                db.rollback()
                break
            if db.scalar(select(Requirement.id).where(Requirement.tenant_id == task.tenant_id, Requirement.id == rid,
                                                      Requirement.status == "confirmed")) is None:
                continue  # removed while drafting
            try:  # T-404: the version cap applies to AI drafts too; a refusal ends the task with code too_many_versions
                enforce_version_cap(db, task.tenant_id, rid, settings.tender_max_draft_versions)
            except AppError as error:
                db.rollback()
                error.task_tokens = (tin, tout)  # this draft was paid for but is not saved
                raise
            save_version(db, task.tenant_id, rid, d, author="ai", word_limit=limit)
            reopen_pack(db, task.tenant_id, task.pack_id)
            db.commit()
    return tin, tout


def reopen_pack(db: Session, tenant_id, pack_id) -> None:
    """A change after a pack was `ready` (an edit, a new or changed requirement, removed evidence) makes it `drafting`
    again: readiness is a claim about the current text, and the text moved."""
    db.execute(update(TenderPack).where(TenderPack.tenant_id == tenant_id, TenderPack.id == pack_id,
                                        TenderPack.status == "ready").values(status="drafting"))


def reset_pack_after_exhausted(sessions: sessionmaker, task: AITask) -> None:
    """Failure hook: a pack left in a transient state ('checking') by a dead draft task goes back to 'drafting'."""
    with sessions() as db:
        db.execute(update(TenderPack).where(TenderPack.tenant_id == task.tenant_id, TenderPack.id == task.pack_id,
                                            TenderPack.status == "checking").values(status="drafting"))
        db.commit()


runner.HANDLERS["draft"] = draft_handler
runner.FAILURE_HOOKS["draft"] = reset_pack_after_exhausted
