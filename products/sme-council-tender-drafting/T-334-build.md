# T-334 build: claim checker wide-row cap

## Problem
A cited quote with two table rows of 7000 cells each took 32 s (109 s under cProfile) in `apply_rules` on main. Profile: `quote_cell_row` (inner `joined` run loop, quadratic in cells because the quote is long so the early break never fires) and `negating_cell`, which calls it. On main this crafted claim did not even block.

## Change (app/backend/app/tender/claimcheck.py)
- `_QUOTE_ROW_CELL_CAP = 64` and `quote_row_too_wide(quote)`: linear check, true if any row of the quote (split by `_ROW_SPLIT`) has more than 64 cells (`_CELL_SPLIT`).
- In `apply_rules`, right after the rule-2 check (quote is in the cited passages) and before every per-cell scan, a too-wide quote makes the verdict unsupported (fail closed) with reason "The quoted table row is too wide to check (more than 64 cells); quote the relevant cells only."

## Timings (7000+7000 cell quote, one apply_rules call)
- before: 32 s (109 s profiled)
- after: 0.03 s, blocks

## Tests
- tests/test_tender_claimcheck_t334.py: 3 passed (7000-cell case under 1 s and blocks; cap boundary 60 vs 70 cells; honest 2-row table claim not blocked, as on main).
- `-k claimcheck`: result recorded in the commit message / final report.

## Known limits
- Only the quote is capped. A passage with a very wide row and a short honest quote is not slowed (the run loop breaks once `joined` reaches the quote length). A quote genuinely wider than 64 cells (a whole spreadsheet row) is now blocked: an intended over-block.
- The quadratic loop inside `quote_cell_row` itself is unchanged (it is only reachable with a quote of at most 64 cells per row now, or via other callers with passage rows).
