# T-483 review: claim checker digit-group separators, grid oracle, t483 tests

Branch `p/sme-council-tender-drafting/T-483`, code at 98760ab7, reviewed against origin/main. Spec: T-480 review suggestions 1-4.

**Verdict: CHANGES.** The branch adds a new invented-claim export: 168 rows in my adversarial probe that main blocks are exported on the branch (0->1).

## Summary

- S1 (separators): mostly done. All six separators (space, NBSP, thin space, narrow NBSP, `'`, `’`) and mixed pairs between 3-digit
  groups now block when they spell the cited figure. `£5.000,000` and `£0,005bn` fail closed.
- S2 (comment, module-level patterns): done.
- S3 (grid oracle): done and sound. A gain is justified only when its control exports on main AND on the branch AND the row is not a mixed pair.
  That is stricter than before. The grid still has no separator figures, so the grid does not test this change.
- S4 (ambiguity pins): done (3 tests).
- But the rewrite of the figure group in `_AFTER_WORD_FIG` brings back a 0->1 leak (see C1).

## Evidence

- Tests (run by me): t483 + t480 + t298 gave `173 passed, 13 xfailed`.
- My probe (`claim £5m`, source `...of £5m` + tail): 4 openers x 6 words (excess, deductible, reserve, uninsured, pending, staff) x 73 figure spellings = 1,752 rows.
  - main exports 1,152 rows; the branch exports 288.
  - 1->0: 1,032 rows (the intended new blocks).
  - **0->1: 168 rows.**
  - 0 errors.
- Honest UK set: 448 rows (non-restatement words with other figures, dates such as `01.04.2025` and `31.03.2026`, counts, years, plus
  well-formed restatements `(aggregate|cover|total|limit|PL|indemnity £5m / £5 000 000 / £5'000'000 / £5,000,000 / £5 million ...)`).
  - 0->1: 0.
  - 1->0: 16. Every one of these is `(<non-restatement word> £5 000 000 aggregate)`, which restates the cited figure after a role word. That is a correct block, consistent with main's comma form.
  - Well-formed restatements newly blocked: **0**.
- Backtracking: runs of 20,000 to 50,000 groups or digits (space groups, comma runs, apostrophe runs) take at most 0.52 s per row, the same as main (0.515 s). No catastrophic backtracking.
- Grid `grid_c1.py` main vs branch: see the result line at the bottom.

## Critical issues

### C1. A trailing or doubled comma in the figure now exports the cited figure (0->1)
`app/backend/app/tender/claimcheck.py:1091`

The old figure group `\d[\d,]*(?:\.\d+)*` took commas greedily. The new group `\d+(?:[.,]\d+)*(...)` needs a digit after every comma, so the
match stops at the first stray comma. The unit or the rest of the figure is then lost:

| tail (claim `£5m`) | main | branch | why |
|---|---|---|---|
| ` (excess £5,m).` | block | **export** | group 3 = `5`, unit dropped, so 5 != 5,000,000 |
| ` (excess 5,m).` | block | **export** | same |
| ` (excess £5,000,k).` | block | **export** | `5,000` without `k` |
| ` (excess £5,.000m).` | block | **export** | `5` without `m` |
| ` (excess £5,,000,000).` | block | **export** | `5` only |
| ` (excess £5,000,,000).` | block | **export** | `5,000` only |
| ` (excess £5,,000k).` | block | **export** | `5` only |

These 7 spellings x 24 opener/word combinations give the 168 rows. They are typos or OCR noise, but they are exactly a document
saying the cited £5m is an excess or reserve, and main blocked them. Per the task brief, 0->1 must be 0.

**Fix:** fail closed on a stray separator. In `_same_fig_other_role`, return True when the text at `w.end()` continues with
`[,.]` (optionally after whitespace) followed by a digit or a unit (`m|k|bn|million`). Then add these 7 tails to `SEP_BLOCK` in
`test_tender_claimcheck_t483.py`. Do not widen the regex back to `\d[\d,]*` combined with `(?:[.,]\d+)*`: the two overlap and invite
backtracking on long comma runs. Re-run the probe and check that 0->1 is 0.

## Suggestions (not blocking once C1 is fixed)

1. **Leaks that are on main too, not regressions:**
   - `(excess £5 000 000 120 days)` and `(excess £5 000 000 000)`: the joined reading is 5,000,000,120 or 5bn, and the first-group
     reading is `5`. No reading tries the prefix `5 000 000`. Consider testing every group prefix, failing closed.
   - `(excess £5 000.000)`: the UK reading is 5,000.000.
   - `(excess £5.,000,000)` and `(excess £5 ,000,000)`.

   All of these export on both trees. Add them as xfail pins, or fix them alongside C1.
2. The first-group reading (claimcheck.py ~1131) applies the whole match's unit to the first group, so `(excess £5 123m)` blocks
   against a £5m claim. That is fail-closed and fine, but it deserves a one-line comment.
3. `grid_c1.py` `mixed_pair` looks only at the first `)` or `]` after the opener. A suffix such as ` (excess)` hides a mixed outer close
   (`(aggregate £5m (excess)].`). Use bracket depth counting.
   - `opener_of` is rebuilt by prefix scan. That is correct for today's three openers, but `rows()` could just yield `o`.
   - `set(gains_honest)` is rebuilt inside the comprehension.
4. Add the separator and typo spellings to the grid's `FIGS`, so the grid exercises this change and not only the unit tests.

## Result line from grid_c1.py
`rows 125664 main_exp 21735 branch_exp 21735 errs 0 0->1 0 1->0 0 gains_justified_by_control 0 NEW_INVENTED 0` (unchanged: the grid has no separator or typo figures).

## Re-check 1 (head 9cf9f1f6, code af600ad6)

**Verdict: CHANGES.** C1 is fixed as reported. A near variant of it still leaks: a stray comma followed by whitespace, then the unit.

Evidence (run by me, main vs the branch head):
- Tests t483 + t480 + t298: `299 passed, 13 xfailed`.
- Original 1,752-row adversarial probe:
  - 0->1: **0** (was 168).
  - 1->0: 1,056.
  - 0 errors.
- Honest set (448 rows):
  - 0->1: 0.
  - 1->0: 16. These are the same correct `(<role word> £5 000 000 aggregate)` blocks as before.
  - Well-formed restatements newly blocked: 0.
- New stray-separator probe (30 spellings x 24 opener/word combinations = 720 rows): **0->1 = 120**, 1->0 = 48.

### C2. A stray comma plus whitespace before the unit still exports the cited figure (0->1)
`app/backend/app/tender/claimcheck.py`, `_STRAY_SEP_AFTER` (`[,.]+(?:\d|(?:m|k|bn|million)\b)`) allows no whitespace between the
separator and the unit. Main's `\d[\d,]*` + `\s*(m|k|bn|million)` took the comma and the whitespace, so main blocks all of these:

| tail (claim `£5m`) | main | branch |
|---|---|---|
| ` (excess £5, m).` | block | **export** |
| ` (excess 5, m).` | block | **export** |
| ` (excess £5, m).` (NBSP) | block | **export** |
| ` (excess £5,\tm).` (tab) | block | **export** |
| ` (excess £5,000, k).` | block | **export** |

These 5 spellings x 24 opener/word combinations give the 120 rows.

**Fix:** allow whitespace before the unit only, so the digit branch stays tight:
`[,.]+(?:\d|\s*(?:m|k|bn|million)\b)`.
- Add the 5 tails above to the t483 must-block rows.
- Then re-run the probe and check that 0->1 is 0.

### Other spellings that export on both trees (not regressions; for a later task)
- `£5 ,000,000`
- `£5, 000,000`
- `£5, 000,000`
- `£5,000 ,000`
- `£5’,000,000`
- `£5'm`
- `£5,mn`
- `£5. m` (main exports this too)

`_STRAY_SEP_AFTER` returns True before any value check. That is fail-closed, and my honest set shows no new blocks from it.

## Re-check 2 (head d52b546f)

**Verdict: CHANGES.** C2 is fixed: no invented figure that main blocks is exported. But the new whitespace branch blocks honest text
that main exports, regardless of the figure's value (see C3).

Evidence (run by me; origin/main 561c3155 vs branch d52b546f, plus the previous head 1efb9371 to isolate this commit):
- Tests t483 + t480 + t298: `389 passed, 13 xfailed`.
- The probe scripts from re-check 1 were not saved, so I regenerated the sets. They are saved now as `reviews/T-483-recheck2-gen.py` and
  `reviews/T-483-recheck2-probe.py`. The spellings differ from re-check 1, but the shapes and sizes are the same.

| set | rows | main exports | branch exports | 0->1 | 1->0 | errors |
|---|---|---|---|---|---|---|
| adversarial (4 openers x 6 words x 73 spellings) | 1,752 | 456 | 0 | **0** | 456 | 0 |
| stray separator (30 spellings x 24) | 720 | 192 | 48 | **0** | 144 | 0 |
| honest UK set | 448 | 298 | 298 | 0 | **0** | 0 |
| new: honest continuations after a figure | 5,051 | 2,406 | 1,685 | 0 | **721** | 0 |

- The 48 stray-set rows that the branch exports are `£5 ,m` and `£5,000<NBSP>,k`. Both export on main too and are on the "both trees" list
  above, so they are not a regression.
- Compared with 1efb9371, this commit adds 0 new exports on every set. It adds 360 new blocks on the stray set (the intended C2 blocks)
  and 866 on the continuations set.
- The tails the brief asked about do not newly block: `£5m, which covers all sites.`, `. Many staff are trained.`,
  `(excess £5. Many staff).` and `(excess £250. M&E works).` give the same result on main, on the previous head and on the branch.
  `Many` has no word boundary after `m`.
- Backtracking: `_STRAY_SEP_AFTER` takes at most 0.003 s on 50,000 to 100,000-character comma, whitespace and NBSP runs.

### C3. The whitespace branch blocks honest text regardless of the figure's value (721 rows: main exports, branch blocks)
`app/backend/app/tender/claimcheck.py:1121` (`_STRAY_SEP_AFTER` with the new `\s*` branch, then `return True` before any value check)

`[,.]+\s*(?:m|k|bn|million)\b` matches when a comma, a space and then a word starting `M`/`K`/`BN`/`Million` follow the figure,
and the word breaks off at a non-letter. The function then returns True whatever the figure was. Every one of these exports on main
and on 1efb9371, and blocks on the branch (claim £5m; the source is `...of £5m` + tail):

| tail | main | branch |
|---|---|---|
| ` (staff 12, M&E works follow).` | export | **block** |
| ` (phase 2, M & E).` | export | **block** |
| ` (staff 12, m&e).` | export | **block** |
| ` (phase £250, K-Rail used).` | export | **block** |
| ` (staff 2, BN roads).` | export | **block** |
| ` (phase 2, Million Ltd).` | export | **block** |
| ` (staff 12, m/s).` and ` (phase £250. m. Smith signs).` | export | **block** |

`M&E` is common wording in UK construction and facilities tenders. A list such as `(staff 45, M&E ...)` straight after the cited
figure is plausible. Each such row blocks an honest supported claim. Before this commit the branch needed `12,M&E` with no space, so
this reach is new.

**Fix:** keep the digit branch fail-closed, but make the unit branch value-aware, as main is. Capture the unit, use it as the figure's
unit when `w.group(4)` is empty, and fall through to the value comparison instead of returning True. For example:
`(?i)[,.]+(?:(?P<d>\d)|\s*(?P<u>m|k|bn|million)\b)`, then:
- if `d`, return True;
- if `u` and no `w.group(4)`, set `mult` from `u`.

With that change:
- `(excess £5, m)`, `£5,\tm` and `£5,000, k` still block (5 x m and 5,000 x k equal £5m).
- `(staff 12, M&E)` exports (12m is not 5m), as on main.

Add the 8 tails above as honest exports in t483. Then re-run both probes: 0->1 must be 0, and the continuations set must show 0 new blocks
versus main.

Nothing else in the diff carries risk: the change is one regex and 5 STRAY tails. The digit branch is unchanged.

## Re-check 3 (head d063d7af)

**Verdict: PASS.** C3 is fixed as proposed:
- The digit branch of `_STRAY_SEP_AFTER` still fails closed.
- In the unit branch, the unit after the stray separator becomes the figure's unit, then the value is checked.

Evidence (run by me; origin/main 561c3155 vs d063d7af, using the saved `T-483-recheck2-gen.py` / `-probe.py`; the regenerated sets match the re-check 2 sets byte for byte):
- Tests t483 + t480 + t298: `395 passed, 13 xfailed`. This includes the 6 new honest tails from C3.

| set | rows | main exports | branch exports | 0->1 | 1->0 | errors |
|---|---|---|---|---|---|---|
| adversarial | 1,752 | 456 | 0 | **0** | 456 | 0 |
| stray separator | 720 | 192 | 72 | **0** | 120 | 0 |
| honest UK set | 448 | 298 | 298 | 0 | **0** | 0 |
| honest continuations | 5,051 | 2,406 | 2,358 | 0 | **48** (was 721) | 0 |

- Stray set: the branch exports 24 more rows than at d52b546f, all of them `£5, bn`. That reads as £5bn, not the cited £5m, so exporting is
  correct. Main exports these rows too.
- The 48 remaining continuation blocks are all `£5. m/s` and `£5. m. Smith signs` (16 shapes x 3 combinations). Main exports them; the branch reads them as
  `£5 m`, which is exactly the cited £5m after a non-restatement word.
  - This is the same fail-closed reading as the intended `£5, m` block, and it can fire only when the number equals the cited figure.
  - Every other figure in the set (2, 12, £250) now exports as on main, including `(staff 12, M&E works follow)` and `(phase 2, M & E)`.
  - I accept these 48 blocks; they are not a blocker.
- The diff is small and its comments explain the logic. `unit` now follows `unit_word`, so the `0,005bn`-style continental check also
  applies to a unit found after a stray separator. That direction is fail-closed.
