# T-376 fix 3 (s2c): target header, prose row, target sentence

Branch `p/sme-council-tender-drafting/T-376-s2c`. Block-only change in `claimcheck.py`: new `_row_actual_only(row, key, pool)`, added as one more condition in the two-cell-row branch of `_fy_attached` (next to `_two_col_table`, `_row_in_one_unit`). For every pool passage holding the quoted row it refuses when:
1. the value-column header of the table holding the row (first non-separator row of the contiguous pipe block before it) is not 2 cells or matches `target|forecast|budget|plan(ned)?|projected|projection|estimate(d)?|goal|aim|expected|benchmark` (word-bounded, plural ok);
2. the `_units` unit holding the row has words beyond the two cells (prose row);
3. a non-table sentence of the passage naming the same FY says target/forecast/plan (`targets`, `planned`, ...).

## Probe (probe_t301b.py, invented exporting / honest blocked)
| item | before | after |
|---|---|---|
| a | 0/4 | 0/4 |
| b | 18/38, honest 0/6 | 18/38, honest 0/6 |
| c | 3/4 | 0/4 |
| d | 1/3 | 0/3 |
| e | 0/14, honest 0/3 | 0/14, honest 0/3 |
| f | 0/30 | 0/30 |

## Fresh honest probes (10 sentences, tests HONEST list + 4 extras)
main: 0/10 blocked. Branch: 1/10 blocked. The one block is "Year | Target vs actual" quoting a 2-cell row (fail closed by design). Passing: Year|Actual, Year|Completed (2 rows), Year|Completion newline table, Year|Outturn, prose "In 2025/26 we completed 88%", Actuals+Targets two-table passage quoting the actual table, "Fiscal year | Actual outturn", table with an unrelated lead sentence, table with a 2023/24 row.
Accepted cost: any passage sentence naming the same FY with target/forecast/plan next to an honest actual row blocks.

## Tests
`app/backend/tests/test_tender_claimcheck_t376_s2c.py` (invented rows block, honest rows pass, helper unit checks).
Command: `cd app/backend && /home/user/venv-t379/bin/python -m pytest -q -n 3 tests/test_tender_claimcheck*.py tests/test_tender_trendclaims*.py`
Result: 10356 passed, 59 skipped, 30 xfailed, 0 failed (-n 3).

## Round 2 (reviewer CHANGES on 3ac88744)
- Rule (ii) now only for pipe-bearing units (prose restating the row passes: h2).
- Rule (iii) blocks only when the target/forecast/plan sentence also says below|above|table|figures?|following|these|shown or holds the row's value. "We met the 2025-26 target", "exceeded our target of 85%", "measured against a target of 85%" now pass (h1, h6, h12).
- S1: every non-separator header row of the contiguous pipe block above the quoted row is checked (stacked tables, i5 closed). S2: `_TARGET_WORD` uses stems and adds required|sla|commitment|ambition|anticipated|predicted|proposed (i4 closed). A value-column cell with a digit is not read as a header.
- Probe_t301b: a 0/4, b 18/38 (honest 0/6), c 0/4, d 0/3, e 0/14 (honest 0/3), f 0/30.
- Reviewer rv.py 24 probes x own/whole, branch vs main: 0 honest newly blocked; invented newly blocked i4, i5, i10, i11 (own). Still exporting (gaps): i6 (no FY in sentence), i7, i8 (budget/projected sentences, S3), whole placement (fix 4).
- Tests: 4 honest rows added (h1, h2, h6, h12) plus helper asserts. `-n 3 -o addopts="" -q` claimcheck+trendclaims: 10360 passed, 59 skipped, 30 xfailed in 179.98s.

## Round 3 (reviewer re-check 1)
- (a) `_TARGET_WORD` header blocks only without an outcome word (`_OUTCOME_WORD`: completed, achieved, met, compliance, compliant, delivered, within, done, spent); "actual" is not one, so "Target vs actual" still blocks. Honest: SLA compliance, SLA met, Repairs within required time, Required outcome achieved, Commitments met, Proposed works completed, Planned maintenance completed. Invented `| Year | SLA |` blocks.
- (b) rule (iii) is skipped when a header row says actual/outturn/achieved/completed/delivered (`_ACTUAL_WORD`). Accepted cost: an Actual-headed table plus a sentence stating the row value as a plan now passes.
- Nit: only purely numeric cells are skipped as headers.
- Probes branch vs main (rv, rv2, rv3, probe_t301b): 0 honest newly blocked, 0 invented newly exported; probe_t301b c 0/4, d 0/3, others unchanged.
- Suite claimcheck+trendclaims `-n 3 -o addopts=""`: 10370 passed, 59 skipped, 30 xfailed in 264.90s (an earlier run had 1 failure, my own round-2 assert contradicting (b); fixed).
