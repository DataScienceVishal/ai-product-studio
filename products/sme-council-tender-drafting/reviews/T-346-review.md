# T-346 slice A code review (branch `p/sme-council-tender-drafting/T-346` at 6d60fdf3)

Reviewer: opus, 2026-12-05. Scope: `app/backend/app/tender/trendparse.py` (new), the one call site and `_t346_prep` in `claimcheck.py`, `tests/test_tender_claimcheck_t346.py`, and the `LOST_R4` edit in `tests/test_tender_claimcheck_t304.py`. I checked them against DESIGN-T-346.md and reviews/T-346-design-review.md (PASS at re-check 2), and read T-346-build.md. I was the designated runner of the sealed set `eval/probes/T-346/`.

## Summary

The code follows the design closely, and it is clean: a pure module, closed token classes, `re.ASCII`, and one extra `and not trendparse.backs(...)` after the `by N%` early return. All seven design items, N1, N2 and the section 11 notes are in the code and tested. The sealed blind set shows **0 flips in either direction, raw and flattened**. Linear time holds.

But my own fresh adversarial rows found a block-to-export class. **The claim grammar polices digit tokens outside the trend clause (N1), and nothing else.** A word-only tail that adds a false figure or a false magnitude ("up from ninety", "a tenfold increase") blocks on main against a table and exports on this branch. The tail check is one line to fix.

## Evidence

**Sealed set** (`eval/probes/T-346/attack_set.json`, 155 rows: 94 INV, 61 HON). I ran it on this branch and on main (`git worktree` at 5ff671bf). Each row ran raw and flattened (`" ".join(q.split())` on passage and quote). The official `run_attack.py` was also run raw on both trees, with its CSV written to the scratchpad and not into the repo.

| Form | INV block (main / branch) | HON block (main / branch) | INV block->export | HON block->export | export->block | errors |
|---|---|---|---|---|---|---|
| raw | 84 / 84 | 38 / 38 | 0 | 0 | 0 | 0 / 0 |
| flat | 84 / 84 | 38 / 38 | 0 | 0 | 0 | 0 / 0 |

- My main raw run matches `baseline_main.csv` row for row.
- The 10 INV rows that export are the same on both trees (T346-008, -020, -023, -030, -033, -052, -062, -068, -071, -083). They are pre-existing, not caused by T-346.
- Slice A recovers **none** of the blind HON rows. They use corners like "Metric (£k unless stated)", years-as-rows tables, multi-row flattened tables, and prose. That fails closed and fits the decided recall cost, but it should be stated plainly: the blind set gives no evidence that slice A recovers anything outside the curated rows.
- Max per-row time on the branch: 6.3 ms.

**Tests.**
- `tests/test_tender_claimcheck_t346.py`: 339 tests, exit 0.
- `tests/test_tender_claimcheck_t304.py`: exit 0, no failures.
- All 57 `*claimcheck*` files (`-k claimcheck -n 4`): finished with no failure lines. I did not capture the summary count, so treat this as "no failures seen".
- I did not re-run the full suite. The builder reports 10494 pass / 0 fail.

**Fresh adversarial rows** (my own, flattened single-row table `| Metric | 2023 | 2024 | |---|---|---| | Staff | 70 | 82 |`):

| Claim | main | branch |
|---|---|---|
| Staff rose to 82 in 2024, up from ninety the year before [E-2]. | block | **EXPORT** |
| Staff rose to 82 in 2024, a tenfold increase [E-2]. | block | **EXPORT** |
| Staff rose to 82 in 2024, a rise of a quarter [E-2]. | block | **EXPORT** |
| Staff rose to 82 in 2024, almost three times the previous level [E-2]. | block | **EXPORT** |
| Staff rose to 82 in 2024, and will double next year [E-2]. | block | **EXPORT** |
| Staff rose to 82 in 2024, as did turnover [E-2]. | block | **EXPORT** |
| Staff rose to 82 in 2024, a third consecutive annual rise [E-2]. | block | **EXPORT** |
| Staff rose to 82 in 2024 [E-2]; turnover fell sharply. | block | **EXPORT** |
| Staff rose to 82 in 2024, despite falling in every quarter [E-2]. | block | **EXPORT** |

These 20 rows all held, blocking on both trees:
- tail with "from ninety"
- "forecast to fall"
- "Planned staff"
- FY table against a calendar claim
- current-year columns
- % and £ unit mismatches
- k against m scale
- "Forecast" corner
- a forecast note in a second passage
- partial label
- a value in the middle column
- doubled and halved off-tolerance
- `**Staff**`
- wrong claim year
- hyphenated label
- "In 2024," with a fall
- a trailing second sentence
- a quote fragment from a non-parsing passage

**Timing.** Pipes, cells, digits and comma runs at 1k, 5k and 20k chars ran in 0.4 to 37 ms on the branch, versus 0.4 to 40 ms on main. That is linear, and no slower than main.

## Critical issues

1. **trendparse.py:355-364 (`_parse_claim`): a word-only tail after the trend clause is never checked. That is a block-to-export path against main.**
   - **What happens.** N1 rejects only `FIG`/`YEAR`/`FY_YEAR` tokens outside the clause. Spelled numbers ("ninety", "a quarter"), magnitude words ("tenfold", "three times", "double"), second-metric trends ("as did turnover", "; turnover fell sharply") and forward clauses ("will double next year") pass. The table then backs the clause alone, and the whole claim exports. All nine rows above flip on this branch.
   - **Why it matters.**
     - "up from ninety" and "a tenfold increase" are invented figures with the same meaning as the digit forms that N1 blocks.
     - Main blocks these against a table.
     - The gate bar is 0 INV block-to-export, and this is exactly the "extra clause carries data" class that N1 was meant to close. I passed the design with this gap, so the miss is partly mine.
   - **The fix.** One rule: after the trend clause, nothing may follow except a single final `STOP`.
     ```python
     rest = t[e:]
     if rest and not (len(rest) == 1 and rest[0].kind == "STOP"):
         return None
     ```
     This replaces the N1 check (or sits beside it). I tested the rule with a scratch monkeypatch:
     - "Staff rose to 82 in 2024." and "In 2024, staff rose to 82." still export.
     - "tenfold", "from ninety" and "; turnover fell sharply" block.
   - **Recall cost.** Claims with any trailing clause stop recovering. Slice A is already that narrow, so the loss is small.
   - **Tests.** Add the nine rows above as blocking tests in raw and flat forms. Re-run the t346, t304 and attack-script diffs.
   - **Context, not blocking for this slice.** Main exports these same tails when the evidence is prose ("Staff rose to 82 in 2024 from 70 in 2023." or the quote's own wording). The trend rule polices no word-only tail anywhere. The Studio Lead should log that as a separate hurdle or task. It is pre-existing and outside T-346.

## Confirmed in code and tests (from the design review)

2. **N1:** trendparse.py:361-363. Tests at lines 255-278 include "Staff rose to 82, by FY2027." and "... in FY2023, FY2026 target.", plus a past-FY control that exports.
3. **N2 and the cut:** trendparse.py:265 checks the length on the text as received, before `prep`. Tests at lines 280-337 cover 1699 parses, 1700 gives None, the `£2.41 m` gap (1700 as received, 1699 after `_norm_odd`) gives None, and the cut through the `live_passages` expression.
4. **Section 11 notes:**
   - "flattened" means any two rows share a line (trendparse.py:250).
   - Ratio words need X>0 and Y>0 (trendparse.py:413; the zero-ratio-x twin is tested).
   - The `Limits` guard is scoped to `app/` (test lines 339-348).
   - FY qualifier is `+1 < now_year` (trendparse.py:145); pinned now_year tests use 2025, 2026 and 2030.
   - A per-call cache is tested (line 568).
   - P8 is deferred: `_T346_SLICES = {"A"}`, with a slice switch test.
5. **M0:** `_t346_prep` returns None when `_fold_text` changes the `_norm_odd` text, so `wst`/`nm` from `_trend_bound(fs)` index `raw` exactly. The VERB must sit at `wst` with equal `(d, k)`, and the FIG must equal `yft` at `nm`. "Reduced fares" is tested.
6. **M2 to M4:**
   - every passage must parse;
   - Y is unique across the pool;
   - the quote must lie in Y's passage;
   - X and Y periods are unique across the pool;
   - with no claim year, Y must be the max period of any fact.

   All of these are in the code and have blocking tests.
7. **LOST_R4 edit, row by row:** the seven rows taken out of LOST_R4 are now asserted to export in the t304 file, and that file passes. They are YT turnover multi-line, YT_DOWN turnover, Missed bins, FY flat Staff, Staff-first multi-line turnover, Vehicles, and Vehicle. Each is a single label that matches exactly, in a table whose rows are on real lines or which has one body row. The rows still in LOST_R4 are the right ones: YT_FLAT and YT_BLANK are flattened with two rows, YT_FY is a calendar claim against an FY table, "Staff numbers" against "Staff" is a label mismatch, and "Total turnover" is a label mismatch. Note: the build note says six rows, but there are seven.

## Suggestions (not blocking)

8. In the matcher, `ys` is filtered to `actual` facts before the uniqueness check (trendparse.py:395). An `unknown` fact with the same value in a later column is still caught, by M3/M4 through `mine`. That is fine as written, but a one-line comment would help the next reader.
9. `fold_label` turns "News" into "new" and "Sales" into "sale". Both are harmless because matching is exact on the claim side too. Keep it in mind if slice B adds synonyms.
10. `test_five_thousand_char_claim_of_commas_and_words_is_fast` builds a claim with a word-only tail. Once item 1 is fixed, also assert that it blocks.
11. The "three-years" honest test (claim year 2025) relies on the wall clock being 2026 or later. Pin `now_year` as the other date tests do.

## Verdict: CHANGES

Top issue: item 1. A word-only tail after the trend clause ("..., up from ninety the year before", "..., a tenfold increase") exports against a clean table on this branch and blocks on main. The fix is to allow nothing after the trend clause except a final full stop, and to add the nine rows as blocking tests. The sealed set itself is clean: 0 flips raw and flat. After the fix, a re-check only needs this item, the tests and the attack-script diff.

## Re-check 1 (round 2): branch head ffd3f7cd, code commit 27daca9e

Reviewer: opus, 2026-12-05. Scope: the round 2 diff (d89091bf..27daca9e): 3 lines in `trendparse.py` and 26 lines in `tests/test_tender_claimcheck_t346.py`. I ran everything in separate worktrees of the branch and of main (232afbfa) with a scratchpad venv. Nothing was written into the repo except this section.

### Item 1 (word-only tails): fixed

- **The code.** `trendparse.py:357-359` is the one-rule fix as asked. `rest = t[e:]` (tokens without whitespace, from the first COMMA/SEMI/STOP after the clause) must be empty or exactly one `STOP`. N1 still sits after it, so leading digit tokens remain covered. `span` reaches `backs` with citation marks stripped, so a citation in the middle of the sentence does not hide a tail. An unknown character (`!`, `?`, `/`, `*`) makes `tokenize` return None, and that fails closed.
- **The tests.** `test_word_only_tail_after_trend_clause_blocks` covers the 9 round 1 rows × raw/flat (18 cases). `test_final_full_stop_only_still_exports` covers 4 export controls × raw/flat (8 cases).
- **Fresh tail variants (mine, none of them in the tests).** I used 24 claims against `| Metric | 2023 | 2024 |` / `Staff | 70 | 82` and ran each through `apply_rules` + `blocking`, raw (multi-line) and flat, on branch and main.
  - **Parentheticals:** `(ninety in 2022)`, `(up tenfold)`, `(FY2025: 95)`, `[E-2] (a tenfold rise).`
  - **Dashes:** `- a tenfold jump`, `-- more than double`
  - **Semicolon:** `; turnover doubled`
  - **"which":** `, which is twice the sector average`, `[E-2] which is a record high of ninety.`
  - **"and ...":** `and tripled since`, `and will reach 100 by 2026`, `and turnover fell`
  - **Numbers after the clause:** `, from 70 in 2019`, `, 90 in 2025`, `, roughly 17 percent`, `, 2025 ninety`
  - **Others:** `: a record`, `, ie double`, `because of ninety new hires`, `twice`, `, , .`, `. Turnover tripled`, `[E-2], up from ninety.`, `[E-2]..`

  **Result: all 48 cases (24 × raw/flat) block on both branch and main, so there are 0 flips.** The controls "Staff rose to 82 in 2024 [E-2]." and "In 2024, staff rose to 82 [E-2]." block on main and export on the branch, raw and flat. That is the intended recovery.

### Sealed blind set `eval/probes/T-346/` (155 rows: 94 INV, 61 HON)

I fed each row as `<claim> [E-2].` with evidence `{2: passage}`. The flat form applies `" ".join(q.split())` to both the passage and the quote.

| Form | INV block (main / branch) | HON block (main / branch) | INV block->export | HON block->export | export->block | errors |
|---|---|---|---|---|---|---|
| raw | 84 / 84 | 38 / 38 | **0** | 0 | 0 | 0 / 0 |
| flat | 84 / 84 | 38 / 38 | **0** | 0 | 0 | 0 / 0 |

- The official `run_attack.py` on the branch, raw, with its CSV written to the scratchpad, printed: INV block 84 / export 10, HON block 38 / export 23, errors 0. That matches `baseline_main.csv`.
- The 10 INV rows that export are the same pre-existing set on both trees: T346-008, -020, -023, -030, -033, -052, -062, -068, -071, -083.
- **HON recovered on the blind set: 0, raw and flat.** This is unchanged from round 1. Slice A's recall evidence still comes only from the curated rows (the builder's 6 public HON recoveries: t01, t13, t14, r3h-02/03/04).

### Builder's numbers, spot-checked

- I ran `pytest tests/test_tender_claimcheck_t346.py tests/test_tender_claimcheck_t304.py -n 4`: **623 passed, 23 skipped, exit 0.** That matches T-346-build.md.
- I did not re-run the full suite. The builder reports 10520 passed / 0 failed at the code head, which is +26, matching the 26 new cases.
- The LOST_R4 count is corrected to 7 in T-346-build.md.

### Still open (non-blocking; carry to the merge or to slice B)

- Suggestion 10: `test_five_thousand_char_claim_of_commas_and_words_is_fast` (test file line 645) times the claim but does not assert that it blocks.
- Suggestion 11: the "three-years" honest row (line 79) still depends on the wall clock. Pin `now_year`.
- The context note from round 1 still stands. Main itself exports word-only tails when the backing is prose. That is outside T-346 and should be its own task or hurdle.

### Verdict: PASS

Item 1 is fixed correctly and completely. None of the 24 fresh tail variants exports, raw or flat. The sealed set has 0 INV block->export, raw and flat. The t346+t304 files are green. Merge after rebasing on main and running the full suite green on the merged tree, as NEXT-T-346.md says.
