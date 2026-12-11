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
