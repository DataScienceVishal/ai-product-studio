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
