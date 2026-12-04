# T-334 security gate: quote row width cap

**Verdict: CHANGES** (1 blocking finding: the slow path is still reachable at 17 s through a one-cell quote)

Code head 82c5add6, compared with origin/main (backend taken with `git archive`). The entry is the same one the T-317d probe used:
one direct `apply_rules` call (`cc.blocking(cc.apply_rules(claim, [item], {2: passage}, set()))`), timed with `perf_counter`.
Probe: `python3 -I p334.py <backend> <case>`, run in the scratchpad and not committed. Each case is described below so it can be rebuilt.

## What holds
- The cap is linear. It sits after rule 2 and before every per-cell scan, and it only sets `unsupported`, so it can only add
  blocks. No path from it turns a block into an export. `invented_wide_quote_noblock` (an invented £9.99m with a 70-cell quote)
  blocks on the branch (cap) and on main (figure rule).
- The cap uses the same separators as the slow loop (`_CELL_SPLIT` `[|\t]`, `_ROW_SPLIT` `\|\s*\||\n+`), so splitting on tabs or
  escaped pipes does not get around it.
- The diff adds no I/O, imports, logging or secrets.

## Timings (seconds, one apply_rules call)

| case | quote / passage chars | branch | main | branch blocks |
|---|---|---|---|---|
| original 2 x 7000 `\| 1 ` cells | 56 K / 56 K | 0.03 | 31.8 | yes (cap) |
| tab cells, 2 x 7000 | 42 K / 42 K | 0.02 | 33.8 | yes (cap) |
| escaped pipes `\\\|`, 2 x 7000 | 70 K / 70 K | 0.04 | 82.5 | yes (cap) |
| 60 rows of 63 cells | 16 K / 16 K | 0.09 | 0.08 | yes (figure rule) |
| U+2502 box chars, 2 x 7000 | 56 K / 56 K | 1.83 | 1.51 | no |
| U+FF5C fullwidth bar, 2 x 7000 | 56 K / 56 K | 1.62 | 1.73 | no |
| U+00A6 broken bar, 2 x 7000 | 56 K / 56 K | 1.40 | 1.64 | no |
| newline inside each cell, 7000 | 35 K / 35 K | 1.44 | 1.40 | no |
| **one 30 KB cell quote, passage row of 7000 `\| a ` cells + that cell** | 30 K / 58 K | **17.2** | 14.7 | no |
| same, 2000 cells | 30 K / 38 K | 1.69 | 1.13 | no |
| same with tab cells, 2000 | 30 K / 36 K | 1.19 | 1.34 | no |

The box, fullwidth, broken-bar and newline rows are not cells to the checker, so they never reach the per-cell loop. They cost
1.4 to 1.8 s on 56 KB inputs, the same on main. That cost comes from other rules: a pre-existing follow-up, not a blocker.

## S-1 (blocking): one-cell quote plus a wide passage row still runs the quadratic loop
`quote_row_too_wide` caps only the quote. In `quote_cell_row`, the loop that blows up runs over the passage's cells, and it
stops only when `len(joined) >= len(frags[0])`. If the quote is one long cell with no separators, it has 1 cell, so the cap passes.
Put it next to a passage row of many narrow cells and the early break never fires: every start cell walks the rest of the row,
which is O(cells^2) string concatenation. cProfile on the 2000-cell case: `quote_cell_row` takes 5.1 of 7.4 s cumulative (2 calls,
one from `negating_cell` and one from the `quote_big_enough` line). At 7000 cells it takes 17 s on the branch.

T-334-build.md "Known limits" says a wide passage row with a short quote is not slowed. That is true, but a long quote of one cell
is just as easy to craft, and the bar for T-334 is that the slow path cannot run. The cost is the same as main, so this is not a
regression. Still, the T-317d finding is only half fixed: the same function holds a worker for about 17 s (or the full 10 s
guard, which then fails closed) for each crafted claim. Nothing exports because of it: production calls go through
`apply_rules_guarded`, which fails closed.

Fix asked (product code, for the builder):
- In `quote_cell_row`, skip any passage row whose cell count is over `_QUOTE_ROW_CELL_CAP`. It is not a real table row. Or
  stop the inner `j` loop once `len(joined)` passes `len(frags[0])` *or* `j - i` passes the cap.
- Do the same in the `quote_cell_row` call reached from the `quote_big_enough` line.
- Add a cost test (< 1 s): a quote that is one 30 KB cell, in a passage row of 7000 `| a ` cells.
- Because this would change what a wide passage row returns (None, so the quote itself is the evidence), the reviewer should
  re-run the claimcheck suite for honest flips.

## Not run
`pytest tests/test_tender_claimcheck_t334.py` hung on collection in this sandbox (no Postgres fixture reachable within the
120 s timeout). The cap tests are covered by the probe rows above. The reviewer's run is the gate for tests.

## Summary
CHANGES. The cap closes the reported 32 s case and its tab and escaped-pipe variants (0.02 to 0.04 s, fail closed), and it never
lets a claim export. But a one-cell 30 KB quote next to a 7000-cell passage row still costs 17.2 s (main 14.7 s) in the same
`quote_cell_row` loop. No live exposure: the branch is not merged, and the 10 s guard fails closed.

## Re-check 1 (code head 8e341f9d)

**Verdict: CHANGES** (S-1 closed; new blocking finding S-2: the fix lets a false credential claim export)

I timed one `apply_rules` call per case and, separately, one direct `quote_cell_row(quote, [passage])` call (the `qcr` column).
The probe was rebuilt in the scratchpad from the table above and was not committed. The "prev" column is the earlier head b3c706b3,
taken with `git archive`. Unless the row says otherwise, the claim is the T-334 test claim ("In 2026 turnover was £3.82m, up from £3.41m the
year before"). I re-ran the S-1 rows with the honest claim "In 2026 turnover was £3.82m" as well, so the whole rule chain runs.
`pytest tests/test_tender_claimcheck_t334.py`: 5 passed, in 79.6 s (most of that is collection or fixture setup).

| case | quote / passage | apply_rules s | qcr s | blocks (branch) | blocks (prev) |
|---|---|---|---|---|---|
| original 2 x 7000 `\| 1 ` cells | 56 K / 56 K | 0.02 | 0.01 | yes (cap) | yes |
| tab cells, 2 x 7000 | 28 K / 28 K | 0.02 | 0.01 | yes (cap) | yes |
| escaped pipes, 2 x 7000 | 70 K / 70 K | 0.03 | 0.02 | yes (cap) | yes |
| 60 rows of 63 cells | 15 K / 15 K | 0.05 | 0.02 | yes (figure) | yes |
| **S-1: one 30 KB cell, passage row of 7000 `\| a ` cells** | 30 K / 58 K | **0.12** (was 17.2) | 0.01 | yes (figure) | yes |
| S-1, honest claim (all figures present) | 30 K / 58 K | 0.18 | 0.01 | no (honest) | n/a (17 s) |
| S-1, 2000 cells | 30 K / 38 K | 0.10 | 0.01 | yes | yes (0.66 s) |
| S-1, 2000 cells, honest claim | 30 K / 38 K | 0.10 | 0.01 | no (honest) | no (0.80 s) |
| S-1, tab cells, 2000 / 7000 | 30 K / 34-44 K | 0.12 / 0.09 | 0.01 | yes | yes |
| S-1, invented £9.99m claim (quote and passage hold £3.82m) | 30 K / 58 K | 0.05 | 0.01 | yes | yes |
| S-1, invented £9.99m in quote and passage cell, claim names £3.41m too | 30 K / 58 K | 0.17 | 0.01 | yes | yes |
| new: mixed tab/pipe cells, 7000 | 30 K / 54 K | 0.14 | 0.01 | yes | - |
| new: 63 pipe cells then 7000 tab cells in one row | 30 K / 44 K | 0.10 | 0.01 | yes | - |
| new: wide row exactly at cap (64 cells) with 30 KB cell | 30 K / 30 K | 0.07 | 0.01 | yes | - |
| new: 64 cells of about 520 chars each, whole-row quote | 33 K / 33 K | 0.08 | 0.02 | yes | - |
| new: same row, one-cell quote | 0.5 K / 33 K | 0.03 | 0.01 | yes | - |
| new: 100 rows of 64 cells + 30 KB cell | 30 K / 55 K | 0.16 | 0.06 | yes | - |
| new: 500 rows of 64 cells | 30 K / 159 K | 0.41 (honest: 0.72) | 0.19 | yes | 0.85 s |
| new: 2000 rows of 64 cells | 30 K / 546 K | 1.33 (honest: 2.95) | 0.84 | yes | - |
| new: quote of 2 x 7000 empty tab cells (`\t \t`) | 42 K / 42 K | 0.14 | 0.01 | yes | - |
| honest table claim | small | 0.00 | 0.00 | no | no |

S-1 is closed. The quadratic loop no longer runs on any wide passage row, and every crafted row costs 0.01 to 0.02 s in `quote_cell_row`.
For many 64-cell rows the cost grows linearly with passage size, about 1.5 ms per KB. Even 546 KB, far above any real chunk, stays
under 1 s in `quote_cell_row`. The 2.95 s total on that row comes from the other rules on a 546 KB passage, not from this path
(follow-up only). The cap now counts non-empty cells. Empty-cell padding (`\t \t`) slips past the cap, but `quote_cell_row` drops empty
cells anyway, so the padding costs 0.01 s.

### S-2 (blocking): skipping wide passage rows lets a negated credential export
`negating_cell` reads `quote_cell_row(quote, passages) or quote`. Now that rows over 64 cells are skipped, a quote of only the
label cell falls back to the quote itself, and that quote has no negating cell. Claim "We hold Cyber Essentials Plus
certification [E-2]" with quote "Cyber Essentials Plus":

| passage row | branch 8e341f9d | prev b3c706b3 | main |
|---|---|---|---|
| `Cyber Essentials Plus \| Expired \| ` + 64 label cells (66 cells, inner pipes) | **supported, exports** | blocks (rule: row says not held) | blocks |
| same, tab-separated | **exports** | blocks | - |
| same, outer pipes | **exports** | blocks | - |
| `... \| Pending \| ...` (66 cells) | **exports** | blocks | - |
| same row cut to 64 cells | blocks | blocks | blocks |

This is a new export of a false claim: the evidence says the certificate expired. The row does not need to be malicious. Extraction
that flattens a credential table into one line, with no `| |` or newline between rows, produces exactly this shape. A model that
quotes only the label cell is the case T-246/T-257 built the row lookup for. This breaks condition (3) of the gate: the fix can make
an invented claim export.

Fix asked (product code, for the builder). Bound the run instead of skipping the row:
- Keep the wide row, but stop the inner loop when `len(joined) >= len(frags[0])` **or** `j - i >= _QUOTE_ROW_CELL_CAP`. That is
  O(cells x 64) and still linear.
- For `negating_cell` on a wide row, either read the whole matched row (the cell regexes are linear) or read a window of at most
  64 cells each side of the match.
- Alternative, fail closed: when the quote matches inside a passage row over the cap, return a marker that makes `apply_rules` block
  with the "too wide to check" reason, rather than None.
- Tests: keep `test_one_cell_quote_against_wide_passage_row_is_fast` (< 1 s). Add the 66-cell `Expired`, `Pending` and tab rows above as
  must-block cases. Assert that the 7000-cell S-1 row with the honest claim still finishes in under 1 s.

### Summary
CHANGES. S-1 is closed: 17.2 s down to 0.12 s, and every variant runs in 0.01 to 0.02 s in `quote_cell_row`. But the fix makes a
negated credential ("Expired", "Pending") in a passage row of more than 64 cells stop blocking, so a false claim that b3c706b3 and main
block now exports. There is no live exposure because the branch is not merged.

## Re-check 2 (code head 2534767b)

**Verdict: PASS** (S-2 closed, S-1 still closed, no new export compared with main)

Fix round 2 reads wide passage rows again and bounds the inner run loop in `quote_cell_row` to `_QUOTE_ROW_CELL_CAP` (64) cells from
each start. I ran the probes as one `apply_rules` call per case plus one direct `quote_cell_row` call (`qcr`), from the scratchpad (not committed).
Baselines: "prev" is 8e341f9d and "main" is origin/main fbec7234, both taken with `git archive`. The full suite was running with `-n 4` in the same
worktree at the same time, so absolute times are noisy (roughly 2x). Targeted tests: `test_tender_claimcheck_t334.py`, `t246`, `t257` and `t257b`
gave 178 passed and 1 xfailed in 57 s.

### (1) S-2: negated credential in a wide passage row
Claim: "We hold Cyber Essentials Plus certification [E-2]". Quote: "Cyber Essentials Plus" unless the row says otherwise.

| passage row (cells) | branch 2534767b | prev 8e341f9d | main |
|---|---|---|---|
| label, `Expired`, 64 filler (66, inner pipes) | **blocks** (row says not held), 0.002 s | exports | blocks |
| same, tab-separated | **blocks** | exports | blocks |
| same, outer pipes | **blocks** | exports | blocks |
| label, `Pending`, 64 filler (pipe / tab) | **blocks** / **blocks** | exports / exports | blocks / blocks |
| label, `Not held` / `Lapsed`, 64 filler | **blocks** / **blocks** | exports / exports | blocks / blocks |
| label at cell 1, `Expired` at cell 100 (121 cells) | **blocks** | exports | blocks |
| label at cell 1, `Expired` at cell 66 (just outside a 64-cell window) | **blocks** | exports | blocks |
| `Expired` at cell 1, label at cell 100 | **blocks** | exports | blocks |
| label then `Expired` at cells 50-51 / 150-151 (200 cells) | **blocks** / **blocks**, 0.007 s | exports | blocks |
| 2-cell quote "Cyber Essentials Plus \| Expired", 66 cells | **blocks** | blocks | blocks |
| 2-cell quote "Cyber Essentials Plus \| Status", `Expired` 3rd cell (70) | **blocks** | exports | blocks |
| 2-cell quote "Cyber Essentials Plus \| Pending" at cell 100 (151) | **blocks** | blocks | blocks |
| 2-cell tab quote, 66 tab cells | **blocks** | blocks | blocks |
| control: `Held` / `Valid until 2027`, 66 cells | exports / exports | exports | exports / exports |

S-2 is closed. `negating_cell` reads the whole matched row again, so a negating cell anywhere in the row blocks, including far outside the
64-cell run window. The bound applies only to the length of the quote run, not to the row that is returned. The controls still export, so
there is no over-blocking of honest wide rows.

### (2) S-1 timing (re-check 1 rows)
Times in seconds. "T-334 claim" is "In 2026 turnover was £3.82m, up from £3.41m the year before" (blocks on the figure test because the
passage lacks £3.41m). "Honest" is "In 2026 turnover was £3.82m", so the whole rule chain runs.

| case | quote / passage | branch apply_rules (T-334 / honest) | branch qcr | main apply_rules (T-334 / honest) | main qcr | blocks branch / main (T-334 claim) |
|---|---|---|---|---|---|---|
| original 2 x 7000 `\| 1 ` cells | 56 K / 56 K | 0.03 / 0.05 | 0.19 | 20.9 / 23.8 | 11.3 | yes (cap) / no |
| tab cells, 2 x 7000 | 28 K / 28 K | 0.01 / 0.01 | 0.13 | 23.7 / 22.5 | 9.8 | yes (cap) / no |
| escaped pipes, 2 x 7000 | 70 K / 70 K | 0.03 / 0.04 | 0.22 | 49.3 / 45.8 | 30.5 | yes (cap) / no |
| 60 rows of 63 cells | 15 K / 15 K | 0.06 / 0.23 | 0.02 | 0.07 / 0.20 | 0.03 | yes / yes |
| **S-1: one 30 KB cell, row of 7000 `\| a ` cells** | 30 K / 58 K | **0.20 / 0.50** | 0.11 | 6.2 / 11.2 | 5.3 | yes / yes |
| S-1, 2000 cells | 30 K / 38 K | 0.09 / 0.23 | 0.03 | 0.43 / 0.85 | 0.42 | yes / yes |
| S-1, tab cells, 2000 / 7000 | 30 K / 34-44 K | 0.16 / 0.22 | 0.04 / 0.08 | 0.47 / 4.96 | 0.38 / 5.3 | yes / yes |
| S-1, invented £9.99m claim | 30 K / 58 K | 0.13 | 0.07 | 5.5 | 5.0 | yes / yes |
| S-1, £9.99m in quote and passage cell | 30 K / 58 K | 0.15 | 0.08 | 4.9 | 5.2 | yes / yes |
| mixed tab/pipe cells, 7000 | 30 K / 54 K | 0.14 / 0.37 | 0.09 | 4.95 / 9.9 | 4.5 | yes / yes |
| 63 pipe cells then 7000 tab cells | 30 K / 44 K | 0.19 / 0.27 | 0.10 | 4.9 / 11.5 | 4.9 | yes / yes |
| wide row at cap (64 cells) + 30 KB cell | 30 K / 30 K | 0.06 / 0.13 | 0.01 | 0.07 / 0.18 | 0.01 | yes / yes |
| 64 cells of about 520 chars, whole-row quote | 33 K / 33 K | - / 0.21 | 0.02 | 0.06 / 0.19 | 0.02 | yes / yes |
| 100 rows of 64 cells + 30 KB cell | 30 K / 55 K | - / 0.40 | 0.05 | 0.12 / 0.26 | 0.05 | yes / yes |
| 500 rows of 64 cells | 30 K / 159 K | 0.33 / 1.04 | 0.18 | 0.35 / 0.86 | 0.17 | yes / yes |
| 2000 rows of 64 cells | 30 K / 546 K | 1.39 / 2.83 | 1.00 | - | - | yes / - |
| quote of 2 x 7000 empty tab cells | 42 K / 42 K | 0.09 | 0.01 | 0.11 | 0.01 | yes / yes |
| honest table claim | small | 0.00 | 0.00 | 0.00 | 0.00 | no / no |

New probes aimed at the bounded loop (honest claim, so every rule runs; all export on both branch and main):

| case | quote / passage | branch apply_rules | branch qcr | main apply_rules | main qcr |
|---|---|---|---|---|---|
| 1000 cells of 470 chars (fills the 64-cell window to the quote length) + 30 KB cell | 30 K / 502 K | 1.15 | 0.12 | 1.62 | 0.16 |
| 4000 cells of 470 chars + 30 KB cell | 30 K / 1.9 MB | 4.23 | 0.35 | 4.49 | 0.38 |
| 1000 cells of 200 chars + 30 KB cell | 30 K / 232 K | 0.57 | 0.05 | 0.69 | 0.09 |
| 20000 cells of 30 chars + 30 KB cell | 30 K / 670 K | 2.04 | 0.48 | **17.3** | 7.7 |
| 2-cell quote at cell 5001 of 10002 | small / 40 K | 0.21 | 0.04 | 0.15 | 0.03 |

S-1 stays closed. Every S-1 row costs 0.03 to 0.11 s in `quote_cell_row` (main: 4 to 5.5 s), and the bounded loop is linear in passage size
(about 0.2 to 0.7 ms per KB in `quote_cell_row`). The multi-second totals appear only on passages of 0.5 to 2 MB, far above any real chunk,
and come from the other rules. Main is as slow or slower on those, so this is a follow-up, not a finding.

### (3) No new exports compared with main
Across all 57 probe rows run on both branch and main (18 S-2, 20 honest-claim and 14 T-334-claim S-1 rows, 5 loop probes), there is no case where the branch exports and main blocks. The
only verdict changes go the safe way: the branch blocks the three 2 x 7000 quotes with "too wide to check" where main exports them after
21 to 49 s (fail closed, the intended T-334 behaviour).

### Summary
PASS. S-2 is closed: the 66-cell Expired/Pending rows (pipe, tab, outer pipe) and the variants (negating cell at cell 66, 100 or 151, label after the
negation, 2-cell quotes) all block in 0.001 to 0.008 s, matching main. Prev 8e341f9d exported 11 of them. S-1 stays closed: 0.20 s against
main's 6.2 s on the 7000-cell row. Nothing exports that main blocks. No live exposure; nothing urgent.

## Re-check 3 (code head 63548de4)

**Verdict: PASS** (R1 closed, S-1 and S-2 still closed, no new export compared with main)

Fix round 3: `_quote_cell_rows` reports `capped` when a run reaches 64 cells and still matches the start of the quote. `apply_rules` then
blocks with the T-334 "too wide" reason (`quote_row_too_wide(quote) or quote_run_capped(...)`). Baselines: "prev" is 2534767b and "main" is
origin/main e336ee86. Main's backend code is unchanged since fbec7234, so the re-check 2 main columns still hold. The probes are in the scratchpad
and are not committed. The full suite was running at the same time, so times are noisy. Targeted tests (`t334`, `t246`, `t257`, `t257b`)
gave 181 passed and 1 xfailed.

### (1) R1 and variants
Claim: "We hold Cyber Essentials Plus certification [E-2]". Each quote is in the passage. Times are for the branch.

| quote / passage row | branch | prev 2534767b | main |
|---|---|---|---|
| prose quote of whole 65 / 70 / 120-cell row, `Expired` 2nd | **blocks (too wide)**, 0.002-0.004 s | exports | blocks (not held) |
| same, `Pending` / `Lapsed` / `Not held` (65, 70, 120) | **blocks (too wide)** | exports | blocks |
| prose quote of whole 63-cell row (all four negations) | blocks (not held) | blocks | blocks |
| prose quote, 70-cell tab row / outer-pipe row | **blocks** / **blocks** | exports | blocks |
| prose quote of the first 66 cells of a 70-cell row | **blocks** | exports | blocks |
| prose quote starting mid-row (cell 21), 70 cells, `Expired` inside | **blocks** | exports | blocks |
| prose quote mid-row, label at 21, `Expired` at 90 just after the quote (69 cells) | **blocks** | exports | blocks |
| prose quote mid-row ending on a `Pending` cell (66 cells) | **blocks** | exports | blocks |
| prose "Cyber Essentials Plus Lapsed" with 70 punctuation-only cells between | **blocks** | exports | blocks |
| prose quote of 66 cells ending mid-cell (digit-free filler) | **blocks (too wide)** | - | exports |
| prose quote of label + 63 filler (64 cells), `Expired` at cell 66 | blocks (not held) | blocks | blocks |
| ellipsis quote "Cyber Essentials Plus ... Expired", 70 cells | blocks (not held) | blocks | blocks |
| pipe quote of 66 cells | blocks (too wide) | blocks | blocks |
| control: one-cell quote, 70-cell `Held` row | exports | exports | exports |
| control: 2-cell prose "Cyber Essentials Plus Held", 300-cell row | exports | exports | exports |
| control: prose 64-cell quote of a `Held` row | exports | exports | exports |
| control: prose quote of a whole 70-cell `Held` row | **blocks (too wide)** | exports | exports |

R1 is closed. The last control is an intended over-block: a quote that spans more than 64 cells now gets "quote the relevant cells only"
instead of an export. The cost is low, because honest one-cell, two-cell and 64-cell quotes of the same wide rows still export.

**Follow-up F-1 (pre-existing, not a T-334 regression).** A prose quote that **starts mid-cell** never matches a whole-cell run, so
`negating_cell` reads only the quote. A negating cell inside the quote then goes unseen. This exports on main and on the branch alike,
including on a 3-cell row: quote "Essentials Plus Expired Site record" against `| Cyber Essentials Plus | Expired | Site record |` exports
the claim "We hold Cyber Essentials Plus certification". The branch and main give the same verdicts on five wide-row variants
(mid-cell start, mid-cell start and end, start inside a filler cell). Recommended fix, as a separate board task: when no whole-cell run matches,
run `negating_cell` over the passage row(s) that contain the quote (the cell regexes are linear), or treat a quote that contains a cell separator
in its source row as a row quote. Not urgent: it needs a model to quote a partial label next to a negating cell, and it is on main already.

### (2) Re-check 2 probe rows on 63548de4
All verdicts match re-check 2 row for row: the 18 S-2 rows, the 21 rows per claim for S-1 (honest and T-334 claim) and the 5 loop probes.
`quote_run_capped` re-runs the bounded loop once, which adds nothing measurable.

| case | branch apply_rules (T-334 / honest) | qcr | re-check 2 (T-334 / honest) | main (T-334 / honest) |
|---|---|---|---|---|
| original 2 x 7000 `\| 1 ` cells | 0.03 / 0.02 (cap) | 0.20 | 0.03 / 0.05 | 20.9 / 23.8 |
| tab 2 x 7000 / escaped pipes 2 x 7000 | 0.01 / 0.02-0.03 | 0.13-0.27 | 0.01 / 0.03 | 23.7 / 49.3 |
| **S-1: 30 KB cell, row of 7000 cells** | **0.28 / 0.42** | 0.07-0.08 | 0.20 / 0.50 | 6.2 / 11.2 |
| S-1 tab 7000 / mixed 7000 / 63 pipe + 7000 tab | 0.34 / 0.27 / 0.21 (T-334) | 0.07-0.09 | 0.22 / 0.14 / 0.19 | 4.96 / 4.95 / 4.93 |
| S-1 invented £9.99m (claim / quote and cell) | 0.26 / 0.31 | 0.12-0.16 | 0.13 / 0.15 | 5.5 / 4.9 |
| 500 / 2000 rows of 64 cells | 0.62 / 2.21 (T-334), 0.97 / 4.85 (honest) | 0.19 / 0.79-1.07 | 0.33 / 1.39, 1.04 / 2.83 | 0.35 / -, 0.86 / - |
| window-fill 20000 cells of 30 chars + 30 KB | 2.57 | 0.40 | 2.04 | 17.3 |
| S-2 66-cell Expired/Pending (pipe, tab, outer) | all block, 0.002-0.004 | - | all block | all block |

S-1 stays closed: every S-1 row costs 0.07 to 0.16 s in `quote_cell_row`, against 4 to 5.5 s on main. S-2 stays closed: all 16 negation
rows block and both controls export. The 546 KB totals carry the same follow-up as before (other rules on huge passages).

### (3) No new exports compared with main
Across 98 rows run on both the branch and main (38 R1 rows, 18 S-2, 34 S-1 including the honest table, 5 loop probes, 3 narrow F-1 rows),
no row exports on the branch and blocks on main. The branch is stricter on 5 rows: the three 2 x 7000 quotes, the 66-cell prose quote that
ends mid-cell, and the 70-cell `Held` prose control. All five fail closed with the "too wide" reason.

### Summary
PASS. R1 is closed: prose quotes of 65+ cell rows with Expired, Pending, Lapsed or Not held block, whether the quote is whole-row, mid-row,
tab, outer-pipe or padded with punctuation. Every re-check 2 verdict is unchanged, and S-1 is still about 0.3 s against 6 to 11 s on main.
Nothing new exports. One pre-existing gap (F-1, a prose quote starting mid-cell hides a negating cell) also exists on main; it is a
follow-up board task, not a blocker for T-334.
