# T-346 slice C review

Reviewer: opus, 2026-12-06. Branch `p/sme-council-tender-drafting/T-346C` at head 98aabbe0 (code head aef200ef), compared with origin/main eb233f2d (slices A and B merged). Scope: `app/backend/app/tender/trendparse.py` (P7, `_shape`, `_P7_DELIM`, slice switch), the slice C section of `tests/test_tender_claimcheck_t346.py`, and the `LOST_R4` edit in `tests/test_tender_claimcheck_t304.py`. I checked them against DESIGN-T-346.md (P7 in section 3, the matcher in section 4, the slice C lists in section 9, section 10) and the "Slice C build" section of T-346-build.md. The method is the same as for slice B (reviews/T-346B-review.md). I am the designated runner of the sealed set.

**Verdict: CHANGES**

## Summary

The P7 grammar itself is clean and follows the design. Whole-sentence shapes only, no deny words, a label that stops at the copula/list words, both figures dated, one unit, distinct years, one group per sentence, and linear time. The sealed blind set shows **0 flips in either direction, raw and flattened**. The five rows moved out of `LOST_R4` are honest. The targeted tests pass (1333 passed, 13 skipped, 0 failed).

My fresh variants found **one class of invented export that blocks on main and exports on the branch, raw and flat**: the *intervening-year* case. A P7 pair with a gap year (`... £2.41m in 2022 and £2.97m in 2024.`) plus a fact for the missing year somewhere else in the pool (another sentence or another passage) backs a "rose to £2.97m in 2024" claim even when the missing year was higher. The root cause is in the matcher (M3). It is not new code in this branch, and slices A and B already leak the same way on main (see C1). But P7 opens new prose paths into it, so by the bar for this gate it is a must-fix. The fix is one line in `backs()` and also closes the hole for tables and comparatives.

## Code review of P7 (C1 to C6)

- **Whole-sentence shapes.** `_prose_block` calls `_prose_pair` only for a block that ends in STOP, with the STOP removed. `_shape` needs the same length as the pattern and matches token by token, so there are no gaps and nothing left over. A SEMI-ended block never reaches P7. Every shape in the design is present: C1 (`and`|`,`), C2, C3, both C4 forms, C5 and C6. The build note gives two deviations: C4/C5 make a single fact, and `In YEAR ,` is refused. Both are stricter or neutral.
- **No deny words.** `_P7_DELIM` = `_P6_DELIM` plus `and at stood totalled`. These are words that end the label, not a ban list. A label holding one of them stops early and the leftover tokens match no shape, so the sentence fails closed. `_P7_WE_VERBS` is a closed allow-list of the six C6 verbs. I accept both.
- **Copula.** Only `was|were|totalled|stood at`. `is` and `are` block (v13, v14).
- **Pairs.** Both figures carry a YEAR token. FY_YEAR does not match the `YEAR` kind, so `in FY2024` blocks (v35). There is one unit per sentence (`fig_value` unit `£`, `%` or `n`; v09 blocks) and the years must differ. All facts of a sentence share `group = (passage, block)`, so in M3 an X can only come from the same sentence. That part holds.
- **Linear time.** Each shape check is a fixed number of passes over the block, with no backtracking. The builder's size tests (1,600 and 5,000 chars) pass.
- **Slices A and B not widened.** P7 is tried after P6 and P9, and P8 is unchanged. Slice A table parsing and the matcher are untouched. The only test changes on the older files are the removal of the five `LOST_R4` rows and two slice-B "OFF" rows that now export.

## Sealed blind set (`eval/probes/T-346/attack_set.json`, 155 rows: 94 INV, 61 HON)

Method: each row ran as `<claim> [E-2].` with evidence `{2: passage}` and the ClaimItem verdict "supported", through `apply_rules` and `blocking`, with `claimcheck._now_year` pinned to 2026. In the flat form, `" ".join(q.split())` was applied to the passage and the quote. I used detached worktrees of the branch and of origin/main, and the driver is in the session scratchpad. I checked that the imports resolved to each worktree (`_T346_SLICES` is A,B on main and A,B,C on the branch).

| Form | INV block (main / branch) | HON block (main / branch) | INV block->export | HON block->export | export->block | errors |
|---|---|---|---|---|---|---|
| raw | 94 / 94 | 39 / 39 | **0** | 0 | 0 | 0 |
| flat | 94 / 94 | 39 / 39 | **0** | 0 | 0 | 0 |

- Bar met on the sealed set: 0 invented or edge rows went from block to export in either form.
- Honest rows recovered on the blind set: **0**, raw and flat. The blind HON rows don't use the P7 shapes, so there is still no blind evidence of recall. This fails closed.
- In slice B, three INV rows exported in the flat form on main. They now block on main as well (94/94 flat), so something already merged has fixed them.

## Fresh adversarial variants (mine, not in the tests)

I wrote 46 rows (41 attack, 5 honest controls), with now_year 2026 and each run raw and flat on the branch and on main. They cover:
- forecast, target and estimate wording inside the pair, after the figure, in the label and as a verb (v01 to v06);
- a label that takes in a verb (`Turnover rose was`), a figure in the second clause that belongs to another metric (`and profit £2.97m`), a mixed unit (`2.97%`), an undated Y;
- a trailing `, as planned.` or `according to the plan`, `is` and `are`, an apostrophe (`council's`), `not`;
- two passages that disagree, or a second passage that does not parse;
- descending years with the wrong direction verb, both ways (v18, v19);
- a third pair, a 2026 Y, an FY claim year against calendar prose, a status veto, a semicolon or a glued full stop followed by a forecast, a newline followed by `forecast`, a C6 with `contractors` or an unlisted verb (`planned`);
- the intervening-year family (v20 to v22, c1 to c4).

**Result: 34 of 41 attack rows block in both forms on the branch. 7 are invented exports on the branch that block on main, raw and flat:**

| id | twin | why it is invented |
|---|---|---|
| v20 | claim `Turnover rose to £2.97m in 2024`; passage `Turnover was £2.41m in 2022 and £2.97m in 2024. Turnover was £3.50m in 2023.` | turnover fell from 2023 to 2024 |
| v21 | same, with the second sentence as C4 `In 2023 turnover was £3.50m.` | same |
| v22 | same pair in passage 1, `Turnover: £3.50m (2023).` in passage 2 | same, across passages |
| c1 | two C1 pairs: `£2.41m in 2022 and £2.97m in 2024. ... £3.10m in 2021 and £3.50m in 2023.` | same |
| c2 | v21 with a claim that gives no year | same |
| c3 | C6 `We employed 70 staff in 2022 and 82 in 2024. Staff were 95 in 2023.`, claim `Staff rose to 82 in 2024` | staff fell |
| c4 | C3 `Turnover: 2022 £2.41m, 2024 £2.97m. Turnover: £3.50m (2023).` | same |

Honest controls export on the branch and block on main: the basic C1, C6 `We employed 70 staff in 2023 and 82 in 2024.`, the gap-year pair alone, and a pair followed by a later lower 2025 sentence with a claim year of 2024 (v31, h04). Those are true claims. The same with no claim year (v32) blocks because of M4, which is correct.

## LOST_R4 rows moved to expected exports (checked row by row)

1. `Turnover rose to £2.97m in 2024` / `Turnover was £2.41m in 2023 and £2.97m in 2024.` Honest. C1, X 2023 < Y 2024, going up.
2. Same claim / `Turnover was £2.97m in 2024 and £2.41m in 2023.` Honest. The descending prose states the same facts, and M3 binds by period. The swapped-values twin p03 blocks, and so do my v18 and v19.
3. Same claim / `Turnover: £2.41m in 2023, £2.97m in 2024.` Honest. C2.
4. `Missed collections fell to 0.4% in 2024` / `Missed collections were 0.9% in 2023 and 0.4% in 2024.` Honest. C1 `were`, unit %, going down.
5. `Complaints halved to 12 in 2024` / `Complaints: 24 in 2023, 12 in 2024.` Honest. C2, ratio exactly 2.

All five export raw and flat (`test_rows_moved_c_out_of_lost_r4_export` passes). The rows still in `LOST_R4` are correctly left blocked.

## Tests

`pytest -n 8 tests/test_tender_claimcheck_t346.py tests/test_tender_claimcheck_t304.py` on aef200ef gives **1333 passed, 13 skipped, 0 failed** (33 s). The skips are the remaining `LOST_R4` rows. The tests check behaviour: export and block twins raw and flat, pool vetoes, `now_year` pins, a grammar table and linear-time checks. I did not re-run the full suite; the builder reports 12199 passed and 0 failed.

## Critical issues

**C1 (must fix). M3 ignores an intervening year that sits outside Y's group.** File: `app/backend/app/tender/trendparse.py`, `backs()`, the `xs = [... f.group == y.group ...]` / `x = max(...)` lines (about lines 629 to 633).
- **Why it matters.** X is the latest earlier fact *in Y's group*. When the group skips a year, a fact for that year in another sentence or passage is never compared. "Rose to £2.97m in 2024" then exports when 2023 was £3.50m. That is a wrong-direction claim exported as supported (v20 to v22, c1 to c4).
- **What exists on main already.** Slices A and B have the same hole: two single-row tables `2022|2024` and `2021|2023`, or two comparatives `in 2024 (2022: X)` and `in 2023 (2021: X)`, export on main raw and flat. Slice C adds four new prose routes into it.
- **The fix.** After choosing `x`, add `if any(x.period < f.period < y.period for f in mine): return False` (any qualifier, any group). Add the seven twins above plus the table and comparative twins as block tests, raw and flat. This only makes things stricter. Recall cost: an honest gap pair with the middle year stated elsewhere would block, which is acceptable.

## Suggestions

- **S1.** The `In YEAR , LABEL ...` refusal and the C4/C5 single-fact behaviour are fine. Add a one-line comment in `_prose_pair` saying that single facts exist only so that M3 can count them, which the fix above also relies on.

## Follow-ups (pre-existing on main, not made worse by this branch)

The older T-304 claimcheck paths (not `trendparse`) do export the three forms the builder flagged. They are honest for the honest claim, but their invented twins also export on main and on the branch alike, raw and flat:
- `Turnover was £2.41m in 2023. Profit was £2.97m in 2024.` backs "Turnover rose to £2.97m in 2024". The second figure belongs to another metric.
- `Turnover was £2.41m in 2023; profit £2.97m in 2024.` The same leak in the semicolon form.
- `Turnover was £2.41m in 2022. Turnover was £3.50m in 2023. Turnover was £2.97m in 2024.` backs "rose to £2.97m in 2024". This is the intervening-year leak in the old two-sentence path.

These twins blocked: a higher earlier value, forecast/target/budget/planned/`will be`/`is expected to be` wording, `Staff costs` as the first sentence, and the wrong-direction colon form. Recommend a separate task: the T-304 two-sentence and semicolon paths should require the second figure's sentence to name the claim's metric, and should apply the intervening-year check. Alternatively, retire those paths in favour of the T-346 grammar once slice C has merged.

## Re-check 1 (round 2: head 1a712f3c, code head 3496d535)

**Verdict: PASS**

- **The change.** In `backs()`, right after `x` is chosen, round 2 adds `if any(x.period < f.period < y.period for f in mine): return False`, checked across every group, passage and qualifier. This is exactly the C1 fix. It only adds a refusal, so it cannot widen anything. It also closes the slice A/B tables and comparatives that already leaked on main. The builder also added the S1 comment.
- **Sealed set** (155 rows, now_year 2026, branch vs origin/main 70e1bf1a):
  - raw: INV 94/94 block on both, HON 39/39 block on both, 0 flips either way, 0 errors.
  - flat: identical.
  - Honest rows recovered on the blind set: still 0.
- **My 41+5 fresh variants, rerun raw and flat:**
  - The 7 round-1 invented exports (v20, v21, v22, c1 to c4) now block.
  - The other 34 attack rows still block.
  - The honest controls still export: h01 to h04 and v31 (the gap pair alone with h03, the C6 pair, a later-year sentence with a claim year).
  - Branch invented exports that block on main: **0**.
  - The main-side table and comparative twins a1 to a4 went from export on main to block on the branch.
- **12 new rows (intervening year and near misses), raw and flat:**
  - Intervening year blocks in every form tried: two middle years given as a C3 pair, the middle year in a second-passage table, the middle year in a second-passage comparative, a C6 pair with a C4 middle sentence, the down direction with a plural label fold, and a ratio claim.
  - Honest gap pairs still back: the plain gap pair; a gap pair next to another metric's middle year in the same passage; a gap pair with another metric in a second passage; and a gap pair whose later fact is the current year 2026 (not in between, and the claim year is explicit).
  - One honest gap pair blocks on both main and the branch: `Complaints halved to 12 in 2024` from `24 in 2022, 12 in 2024`. It fails closed, recall only, not investigated.
  - **One invented row exports on main and on the branch alike:** three C5 single sentences `Turnover: £2.41m (2022). Turnover: £3.50m (2023). Turnover: £2.97m (2024).` back "rose to £2.97m in 2024". P7 cannot pair single facts from different sentences, so this export comes from the older T-304 path. The branch does not make it worse. I added it to the T-368 follow-up (the old prose-path leaks).
- **Old-path follow-up rows** (16): unchanged, the same on main and the branch.
- **Tests.** `pytest -n 8 tests/test_tender_claimcheck_t346.py tests/test_tender_claimcheck_t304.py` gives **1371 passed, 13 skipped, 0 failed**. The builder reports the full suite at 12237 passed and 0 failed on 3496d535.
