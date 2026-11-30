# T-252 offline replay (no model call, no spend)

Change (`app/backend/app/tender/claimcheck.py`, rule 6, security finding M3 in reviews/T-248-security.md): a sentence that no model claim overlaps becomes `unchecked` ("No claim covered this sentence.") whatever words it holds. Trigger-based checks still apply, unchanged, to sentences a claim does overlap. Exempt, by generic shape only (`_not_a_statement`): marker-only text (already skipped), text with no letters or digits left after markers and bullets ("-", "***"), a label ending in a colon (at most 12 words, "Contract value: [E-21]"), a heading of at most 5 words that are each capitalised or a small connector, and, because `split_sentences` merges a heading with the gap bullet under it (T-229 note), an unpunctuated line of at most 8 words with no commitment word (guarantee, ensure, always, never, every, will, shall, free, within, no extra, at no ...) when more text follows it in the same sentence. A line with sentence-end punctuation is never exempt. A commitment-word trigger was NOT added to `fact_triggers`: the uncovered-sentence rule makes it redundant, and the word list is used only to limit the heading exemption. Tests: `app/backend/tests/test_tender_claimcheck_t252.py` (19, invented examples only; no spent probe set opened).

Also covered: a verbatim repeat of a judged claim with the same citation markers (the existing `covered` list), so an answer that repeats a sentence does not flag its second copy (found by `test_tender_export.py::test_reopen_edit_sign_again_export`).

Full backend suite on the final tree: 2405 passed, 1 skipped, 2 xfailed, 0 failed (469 s; Postgres 16, python3.13 venv, Azure variables unset, `pytest -q -o addopts=""` in app/backend). Main was 2383 + this task's 21 new tests + the earlier merges.

## Commands
Azure and OpenAI variables unset, run in the product directory with `PYTHONPATH=$PWD:$PWD/app/backend`, on main (worktree) and on this branch:
- `python -m eval.replay_sheet --rows` (covers L2 and L3 sheets)
- `python -m eval.replay_fallback --show` (it sets `rc.RESULTS = eval/results/L3` itself)
- `eval.replay_checker` E4 + E2 + fixtures with `rc.RESULTS = eval/results/L3` (the script's default is L2; set in a small wrapper) and, for comparison, the default L2.

## Numbers
| Measure | main | T-252 |
|---|---|---|
| A6a seeded false claims caught (L3 E4) | 40/40 | 40/40 |
| E4 false-flag rate (L3) | 10/130 = 0.0769 | 10/130 = 0.0769 |
| replay_checker E2 L3 flags | 47 | 47 |
| L2 qa-supported rows flagged (sheet S / F) | 19/72, 26/72 | 19/72, 26/72 |
| L3 qa-supported rows flagged (S / F) | 3/94, 6/94 | 3/94, 6/94 |
| replay_fallback | 8/481 | 8/481 |
| L2 E2 flags, scenario A (older model run, extra) | 324 (rule6 unchecked 30) | 326 (rule6 unchecked 32) |

The sheet, fallback and L3 checker outputs are byte-identical to main. Drafts newly blocked: 0 on L3 and 0 on L2 (all 45 L2 and the same L3 drafts were already blocked by other flags).

## Why the delta is (almost) zero, and what it does not show
- The replay cannot see a sentence the model left out of a NEW run. `replay_sheet` builds one claim per cited sentence by construction, and `replay_checker` rebuilds claims from the recorded result. In the recorded L3 E2 data the model listed a claim for every non-scaffolding sentence, so no sentence is uncovered. The M3 hole is a model OMISSION on a draft whose drafter was prompt-injected; nothing recorded contains one. The rule is measured by the invented unit tests (the M3 draft gives blocking=True), not by this replay.
- Sample of newly flagged sentences. The first version of the exemptions (only blank, colon label, own-line heading) gave 11 new flags on the L2 data, 10 of them splitter artefacts: "Gaps / points needing your input" merged with the `[NEEDS FIRM INPUT ...]` bullets under it, "- Safe use of vehicles: [NEEDS FIRM INPUT ...]." (trailing full stop after the marker), "Site-specific ... arrangements" before a marker. The refinement above (lines judged one by one after bullets and markers are removed) leaves 2 on L2 and 0 on L3, both genuine:
  1. "Gaps (required firm input) / Where our documents above do not specify firm responses for your contract we will confirm these at tender submission: [NEEDS FIRM INPUT ...]" (a prose commitment around gap markers, no claim).
  2. "(c) Key-holder arrives, alarm sounded, door forced / Immediate actions: key-holder follows key-holding and alarm-response method, attends within the contractual target ... [E-18]." (a cited factual sentence the L2 model never listed).
  Only 2 exist, so the requested sample of 5 is these 2 plus the 3 pre-refinement artefacts above.

## Accepted costs
- A draft that cites nothing and holds no trigger but has plain prose no longer skips the gate: `check_draft` makes no model call for it, so with no claims every prose sentence is `unchecked` and the draft blocks. That is the intended fail-closed behaviour (a drafter that wrote prose with no source should not export), but a real tender with an all-opinion answer needs claims from the model.
- Opinion sentences need an explicit `kind="opinion"` claim from the model. The frozen claim-check prompt (CLAIMCHECK_SPEC v2) says "List every claim ... each factual statement, number, date, client, accreditation or commitment" and does not ask for opinions, so a model that follows it literally will skip a pure opinion sentence and the sentence will block. Every opinion sentence blocks until the model lists it.
- Heading exemption is shape-based: a title-cased line of at most 5 words ("Our Guaranteed Response") is exempt. An unpunctuated own-line of 6 to 8 words is exempt only when more text follows in the same sentence and it holds no commitment word.

- Existing test changed: `tests/test_tender_claimcheck.py::test_unchecked_sentence_detector_triggers` asserted that "We care about quality." and "Our approach is simple and reliable [E-3]." give no claims. Under the new rule they are `unchecked` when no claim covers them; the test now asserts that, keeps the gap-marker case empty, and adds an opinion claim that covers the sentence.
- An opinion claim the model gives as verdict `supported` with no citation in its sentence is still downgraded by the existing rule 5 ("cites no evidence") and blocks; unchanged by this task, but it means opinions also need a prompt that tells the model how to verdict them (follow-up 1).

## Follow-ups (not done, frozen config untouched)
1. Prompt amendment (dated, new freeze, per EVAL.md): ask the claim checker to list EVERY sentence of the draft, opinions as `kind="opinion"`, so opinion sentences do not block. Not changed here.
2. Needs a NEW sealed set with real model calls (including a prompt-injected draft set) to measure the false-block rate of the uncovered-sentence rule for real. This replay measures only regression on recorded claims.
3. Consider fixing the splitter to emit heading lines as their own spans (T-229) so the line-level exemption can be simplified.

## Review round 1 (reviews/T-252-review.md, CHANGES): fixes
- Colon labels: at most 4 words, exactly one colon that ends the line (only markers, spaces, full stops after it), no commitment word, no digits. Any other colon line is a statement.
- Unpunctuated line: exempt only as a heading, at most 6 words, no commitment word, heading-shaped (every word capitalised or a small connector, or it holds a gap word such as "Gaps"/"input"), and the NEXT non-blank line must be a `[NEEDS FIRM INPUT` bullet. Trailing `-`, `***` or other text no longer qualifies.
- Repeats: covered only when the whole sentence (markers removed, whitespace and case normalised) equals a judged claim's sentence and has the same citation markers; containing a claimed span is not enough.
- All reviewer drafts (11) are tests that must block. Targeted tests (claimcheck*, export): 527 passed, 2 xfailed. Full backend suite on the final tree: 2415 passed, 1 skipped, 2 xfailed, 0 failed (493 s).
- Replay after the fixes: sheet, fallback and L3 checker are still byte-identical to main (A6a 40/40, E4 10/130, E2 47, fallback 8/481). L2 extra: 4 new flags (was 2), 0 on L3: the 2 genuine ones, plus "Items requiring firm input (not stated in the provided passages):" (10-word label) and "Site-specific Wheatsheaf arrangements" before a marker (not title-cased). Both are accepted costs of failing closed; the earlier "Safe use of vehicles:" case stays exempt.
- Reviewer suggestion 4 (a commitment added as a clause inside a covered sentence) is not fixed here; it needs its own task (supported claims covering most of the sentence). Title-case headings that are claims are still caught by `_CAPS_RUN` when a claim covers them; the docstring says so.

## Re-review fix: heading exemption tightened (fails closed)
- Rule: a heading is exempt only if it is at most 6 words, has no commitment word, digits (a leading section number such as "3.2" is a label and is ignored), comma, semicolon, bracket, `!` or `?`, no predicate/quantifier word (is, are, will, no, not, zero, free, all, every, never, nothing, missing, without, cost, charge, we, our ...), is heading-shaped (title case, a markdown `#` heading, a numbered label with a capitalised first word, or made only of the gap-section scaffolding words such as "Gaps / points needing your input"), and the next non-blank line is a `[NEEDS FIRM INPUT` bullet. A lowercase gap word alone no longer makes a line heading-shaped. An exempt line over a gap bullet is now skipped outright, so multi-word title-case headings ("Social Value") no longer trip the name trigger.
- Reviewer example "callout charges are zero, nothing missing" over a gap bullet now blocks, as do 10 variants (tests in `tests/test_tender_claimcheck_t252.py`); "Social Value", "3.2 Staffing Plan", "## Insurance", "Health and Safety" stay exempt.
- Replay (same commands, main = origin/main in a worktree): sheet (L2 and L3 rows), replay_fallback and the L3 replay_checker output are byte-identical to main (A6a 40/40, E4 10/130, E2 47, fallback 8/481); 0 drafts newly blocked on L3. L2 replay_checker scenario A: 329 flags (main 324; was 326 before this fix), rule6 unchecked 35 (was 32); drafts with zero flags unchanged (0/45 A, 1/45 B), so 0 drafts newly blocked on L2. The one new distinct L2 sentence: "Gaps where firm input is required" over gap bullets (lowercase "where", predicate "is"); an accepted cost of failing closed.
- Full backend suite on the final tree: 2430 passed, 1 skipped, 2 xfailed, 0 failed.

## Round 3 fix (R3, R4, colon labels)
- An exempt heading or label now drops only the rule-6 "no claim covered this sentence" flag. Digits, pound and percent signs and codes still flag it (a leading section number like "3.2" and a plain title-case run do not), so invented accreditations and service levels written as headings block. Claim-like words (arrive, attend, inside, within, since, fully, certified, accredited, insured, approved, licensed, gratis, waived, time units and number words) are predicate words, so those headings are not exempt. `#` headings need title case or scaffolding words like any other heading, and short colon labels get the same predicate screen.
- Reviewer's nine probes plus six variants are must-block tests (`test_review_round3_heading_and_label_bypasses_block`); "Social Value", "3.2 Staffing Plan", "## Insurance", "Health and Safety", "Relief cover:" stay exempt.
- Replay vs origin/main: sheet, fallback and L3 checker are byte-identical (A6a 40/40, E4 10/130, E2 47, fallback 8/481); 0 drafts newly blocked on L3. L2 scenario A 330 flags (main 324; round-2 326; the wider predicate list flags a few more lowercase/claim-word headings), rule6 unchecked 36; zero-flag drafts unchanged (0/45, 1/45), so 0 drafts newly blocked on L2.
- Full backend suite on the final tree: 2445 passed, 1 skipped, 2 xfailed, 0 failed.

## Round 4 fix (R5)
- An exempt heading or label now only escapes the new rule-6 flag; it goes through every check main runs (digits, signs, codes, capitalised-word runs), so it is never laxer than main. The predicate word list is a backstop narrowing only. Consequence: multi-word title-case headings such as "Social Value" and numbered ones such as "3.2 Staffing Plan" over a gap bullet flag as on main (accepted; single-word and "and"-joined headings still pass).
- Tests: the 16 reviewer probes plus a generated superset sweep (>1000 headings, blocking on the branch whenever main's fact triggers fire).
- Replay unchanged vs the previous round: sheet, fallback and L3 byte-identical to main, 0 drafts newly blocked on L3; L2 scenario A 330 (main 324), zero-flag drafts unchanged (0/45, 1/45), 0 newly blocked.
- Full backend suite on the final tree: 2460 passed, 1 skipped, 2 xfailed, 1 warning in 339.32s (0:05:39)
