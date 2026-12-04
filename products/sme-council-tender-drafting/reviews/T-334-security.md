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
