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
