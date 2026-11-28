# T-226 review: extract prompt v3 and containment dedupe

Branch `p/sme-council-tender-drafting/T-226` at 899c860. Diff reviewed: `git diff main...origin/p/sme-council-tender-drafting/T-226 -- products/`. The state commit e847765 was ignored.
Reviewer run: 2026-11-28.

**Verdict: CHANGES**

## Summary

- **Prompt v3** (`app/tender/extract.py:57-78`) follows `reviews/T2-extract-v2-analysis.md` section 6, items 1-4.
  - Items 1, 2 and 4 use the analysis wording, with only small edits.
  - Item 3 is the strict variant the Studio Lead chose: one mandatory item per printed row, plus exclusion sentences. Instruction and spec "must" lines are `other`.
  - The old line "even if its heading says Quality or Pricing" is removed. The version is bumped to v3, so the cache key changes.
  - The prompt part is fine.
- **Containment dedupe** (`extract.py:262-298`): within the same kind, on the same or an adjacent page, a normalised text of at least 25 characters that is contained in another text merges with it, and the longer one is kept.
  - It ignores refs completely, so distinct numbered rows whose wording is a prefix of each other get merged.
  - On the real T2 output it is meant to fix, it keeps the item with the bad ref and drops the one with the clean printed ref. That would turn a strict-mandatory pass into a fail under `eval/score.py`.
  - Both problems are below. Neither is covered by tests.
- **Tests:** the full backend suite on a worktree of the exact branch tree gives **1453 passed, 1 skipped, 0 failed** in 337.69 s.
  - Setup: Python 3.13 venv from `requirements-dev.txt`, fresh local Postgres 16 `starter_test` (role studio), Azure env unset.
  - Command: `cd app/backend && TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/starter_test python -m pytest -q -o addopts=""`.

## Evidence (probes run against the branch code)

1. **Distinct rows that share a prefix are merged.** `merge_items` returns one item in every case below:
   - `4.1 "Describe your approach to social value"` and `4.2 "Describe your approach to social value and carbon reduction"` (kind question): only 4.2 is kept.
   - `Q1 "Q1 Describe your approach"` (exactly 25 characters) and `Q2 "...approach to social value and carbon reduction"`: only Q2 is kept.
   - `3.1 "Public liability insurance of at least £5 million"` and `3.2 "Public liability insurance of at least £5 million and employer's liability of £10 million"` (mandatory): only 3.2 is kept.
   - `M3 "The bidder holds Cyber Essentials certification"` and `M4 "... at Plus level"`: only M4 is kept.
   - Two deadline rows, "Deadline for clarification questions" and "... to be answered": only one is kept.

   So the rule is **not safe** as written. A lost pass/fail row is the worst failure this product can have, because strict mandatory must be 100%.

2. **On real data it keeps the wrong ref.** Old and new `merge_items` were replayed over `eval/results/T2.jsonl`:
   - S04 p2 goes from 44 to 37 items: 7 duplicate pairs merge, as intended. 3.8 "No grounds for exclusion" stays because it is 24 characters, below the limit.
   - In each of the 7 pairs, the item dropped is the clean `ref "3.1"`, text "Public liability insurance of at least £5 million". The item kept has `ref "PPC/2027/CLEAN/01 - Declaration 3.1 Pub…"` and the long "— answer Yes or No and enclose evidence. A No to any item will lead to the bid being rejected" text.
   - I scored a key made from the printed row (ref 3.x, row text) with `eval/score.match_items`:
     - **3.1 to 3.7 are now UNMATCHED.** Text similarity to the kept item is 0.43-0.76: below the 0.8 text rule, and the ref is not equal.
     - Before this change, the clean 3.x items matched by ref at similarity 1.0.
   - In the app, `extract.py:406` stores `ref[:40]`, so users would see the ref "PPC/2027/CLEAN/01 - Declaration 3.1 Pub".
   - Prompt v3 should stop the tender-number ref. But this dedupe exists as the safety net for exactly that case, and in that case it makes the outcome worse.
   - Other passes: S04 p1 drops the clean 3.1 in the same way. S08 p0 drops "Prices are in pounds sterling..." because it is inside "Complete all items. Prices are...", which is correct under v3, where it is `other` anyway. No other changes.

## Critical issues

1. **Containment merges distinct numbered rows.** `app/tender/extract.py:265-271` (`_contained`) and `:280` (`same_item`).
   - Why it matters: "4.1 X" and "4.2 X and Y" are separate requirements, and so are "3.1 PL £5m" and "3.2 PL £5m and EL £10m". One of them silently disappears from the checklist. Strict mandatory recall is a hard 100% bar.
   - Fix: apply containment only when the refs are compatible. Refs are compatible when:
     - either ref is blank;
     - or they are equal after normalising;
     - or the shorter item's ref appears as a whole token in the other item's ref or text (word-boundary match, so "3.1" does not match "3.10").

     This still merges the S04 case ("3.1" appears inside "PPC/2027/CLEAN/01 - Declaration 3.1 …"). It blocks 4.1/4.2, Q1/Q2, 3.1/3.2 and M3/M4.
2. **The merge keeps the longer item's ref even when it is the bad one.** `app/tender/extract.py:293-294` (`kept[i] = it`).
   - Why it matters: it drops the clean printed ref ("3.1") in favour of a tender-number ref. This breaks A3 ref matching (7 of 8 S04 p2 rows unmatched in the probe) and shows users an ugly, truncated ref.
   - Fix: when the longer text replaces the shorter one, keep the shorter (cleaner) non-blank ref. For example, `kept[i] = {**it, "ref": k["ref"]}` when `k["ref"]` is non-blank and shorter, or more generally prefer the ref that looks like a printed label.
   - The same applies in the other order (the long item seen first, the short one second): copy the short item's ref onto the kept item.
3. **Tests do not cover either case.** `tests/test_tender_extract.py:596-611`. Add:
   - prefix rows with different refs stay separate. Use the brief's example ("Q1 Describe your approach" / ref Q1 versus "Q1 Describe your approach to social value and carbon reduction" / ref Q2), plus a mandatory 3.1/3.2 pair;
   - a pair like the S04 one (short ref "3.1", long ref "PPC/2027/CLEAN/01 - Declaration 3.1 …") merges to one item whose ref is "3.1", in both orders;
   - the 25-character boundary: 24 characters does not merge, 25 does.

## Suggestions (non-blocking)

- `extract.py:390`: the `existing` rows built in `extract_handler` have no `kind`.
  - Because of that, `_contained` never fires against surviving rows in the app. I checked: `merge_items([long], existing=[short without kind])` returns `[long]`. It does fire in the test at `test_tender_extract.py:601`, which passes `kind`.
  - Either add `"kind": r.kind` (with refs guarded as in issue 1) or write down that re-run dedupe is ref and similarity only. Either way, make the test use the same shape as the app.
- `merge_items`: after `kept[i] = it` replaces an item, the new longer item is not checked against later entries in `kept`, so a chain can leave a near-duplicate.
  - This is rare and harmless today. A comment would do.
- Prompt nit: "A question is something the bidder answers ... for marks or a pass/fail score" is followed by "A pass/fail question is kind mandatory, never question".
  - This is the analysis wording, so it is acceptable. If the live re-run shows pass/fail questions tagged `question`, drop "or a pass/fail score" from the first sentence.
- `test_prompt_v3_rules_are_in_the_system_text` checks that the strings are present. That is fine as a regression guard for prompt text, but the real check is the live S04/S08/S12 x3 re-run that NEXT.md lists (approval needed).
- The deterministic fallback for a missing submission deadline (analysis item 4) is not built. NEXT.md records it as left. Track it as a board task.

## What is good

- The prompt v3 text follows the analysis closely, and the strict-mandatory decision is applied and documented in DESIGN.md and NEXT.md.
- The version is bumped, and the cache-key test checks that v1 and v3 keys differ.
- The dedupe tests check both orders, a different kind, the page distance, the length limit and a non-contained near miss. They exercise real behaviour; they are just missing the two cases above.
- There is no live call and no spend, and there are no migrations.

## Re-review (8d2dada)

Diff reviewed: `899c860..8d2dada` (`extract.py`, `test_tender_extract.py`, NEXT.md). Reviewer run: 2026-11-28.

**Verdict: PASS**

### Tests (exact branch tree 8d2dada, fresh worktree)

- **Full backend suite: 1456 passed, 1 skipped, 0 failed** (358.86 s). That is the earlier 1453 plus 3 new tests.
  - Setup: Python 3.13 venv from `requirements-dev.txt`, local Postgres 16 `starter_test`, Azure env unset.
  - Command: `TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/starter_test python -m pytest -q -o addopts=""`.
- `tests/test_tender_extract.py` alone: 87 passed.

### Critical issues from the first review

1. **Distinct prefix rows merged: fixed.** `_refs_compatible` (`extract.py`, after `_ref_token_in`) gates containment. The counterexamples from the first review now all stay separate (2 items each): 4.1/4.2, Q1/Q2 (the 25-character "Q1 Describe your approach"), 3.1/3.2 mandatory, M3/M4, and the two clarification deadline rows.
2. **Wrong ref kept: fixed.** On a merge, the kept item takes the shorter row's non-blank ref, in either order. Replaying `eval/results/T2.jsonl`:

   | Pass | Before | After | Notes |
   |---|---|---|---|
   | S04 p1 | 26 | 25 | the `PPC/2027/CLEAN/01` 3.1 duplicate merges into ref `3.1` |
   | S04 p2 | 44 | 37 | 3.1-3.7 merge, each kept item has ref `3.x` and the longer wording |

   - 3.8 "No grounds for exclusion" is still duplicated because it is 24 characters, below the limit. That was expected and is harmless.
   - S08 p0 no longer merges "Prices are in pounds…" into "Complete all items. Prices…" because the refs are incompatible. That item is `other` under v3 anyway.
   - S12 and the other passes are unchanged.
3. **Tests: added.** They cover:
   - prefix rows with different refs, in both orders (Q1/Q2, 3.1/3.2, M3/M4);
   - the tender-number pair, which merges to ref "3.1" in both orders;
   - the ref token found in the text rather than the ref;
   - a blank short ref;
   - "3.1" not matching "3.10";
   - the 24/25-character boundary.

### The two deviations

- **(a) The text path is used only when the shorter row's own text does not carry the ref token. Accepted.**
  - It is needed for Q1/Q2: without it, "Q1" appears in both texts and the rows would merge.
  - The cost errs on the safe side. If the short row's text carries its ref ("3.1 Public liability…") and the long row has a bare tender-number ref and the same "3.1 …" text, the pair is not merged, so a duplicate survives. I checked this with a probe, which returned 2 items.
  - A duplicate is a precision cost, not lost data, and prompt v3 targets the tender-number ref directly.
- **(b) `test_merge_by_similarity_when_refs_differ` now expects ref "Q9". Accepted.**
  - Row `a` (blank ref) and row `b` (ref Q9, the same text without the full stop) also satisfy containment, so the merged item keeps `a`'s text with the printed ref Q9.
  - A real ref is better than a blank one, and this is the intended "keep the clean ref" behaviour.

### Remaining suggestions (non-blocking)

- **Cross-reference false merge, still possible through the text path.**
  - Example: short row ref "3.1", "Public liability insurance of at least £5 million". Long row ref "3.2", the same text plus ", plus the cover in 3.1 for subcontractors". These merge into one item, so 3.2 is lost (probe returned 1).
  - It needs the long row to contain the whole short row and also cite its number, so it is rare.
  - Hardening: use the text path only when the longer row's ref does not itself look like a printed label (for example, short with no "/" or spaces), or when it is blank.
- **Eval matching on merged S04 p2 rows.** The kept item has the longer wording ("— answer Yes or No and enclose evidence. A No to any item will lead to the bid being rejected").
  - Against a key made from the printed row text, 3.4 and 3.6 fall below `REF_SIM_MIN` 0.5 (similarity 0.43 and 0.49), so they do not match even with the right ref. The other six match.
  - This only happens when the model emits both variants, which v3 should stop.
  - In the live S04/S08/S12 x3 re-run, watch A3. If it dips, either keep the shorter (printed-row) text, or let `score.match_items` accept an equal ref when one text contains the other.
- Still open from the first review, and correctly listed in NEXT.md:
  - the live re-run (needs approval);
  - the deterministic fallback for a missing submission deadline;
  - `existing` rows have no `kind`. This is now documented with a comment at the `existing = [...]` line, which is acceptable.
