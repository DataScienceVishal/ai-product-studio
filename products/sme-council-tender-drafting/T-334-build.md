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

## Fix round 1 (run 6a72, after security S-1 and reviewer S2)
- (superseded by fix round 2) `quote_cell_row` skipped passage rows over the cap; security re-check 1 S-2 showed that lets an Expired credential claim export, so round 2 bounds the run loop instead.
- `quote_row_too_wide` now counts non-empty cells (`_row_cell_count`), the same way `quote_cell_row` reads them, so "more than 64 non-empty cells" in the block message is literally true for outer-pipe, inner-pipe and tab rows. Boundary pinned at 64/65 for all three styles.
- `test_passage_row_at_cap_still_read`: a 64-cell passage row is still read; 65 is skipped.
- Behaviour change: a wide passage row (>64 cells) is no longer the evidence row for a cell quote; the quote itself is then the evidence (stricter, never looser for the length test).

## Fix round 2 (run 6a72, after security re-check 1 S-2)
- Wide passage rows are read again; the inner run loop in `quote_cell_row` spans at most `_QUOTE_ROW_CELL_CAP` cells from each start, so the loop is O(cells x 64), not quadratic. A wide credential row's 'Expired'/'Pending' cell still negates the claim.
- Tests: `test_wide_row_negating_cell_blocks` (Expired/Pending x 64/66/300 extra cells x pipe/outer-pipe/tab must block), `test_wide_passage_row_still_read`.

## Fix round 3 (run 6a72, after reviewer re-check 1 R1-R3)
- R1: `_quote_cell_rows` returns `(rows, capped)`; `capped` is set when a run reaches 64 cells while it still matches the start of the quote. `apply_rules` blocks with the T-334 "too wide" reason when `quote_row_too_wide(quote) or quote_run_capped(quote, cited passages)`. The row is not returned, so the length test is not loosened. `quote_cell_row` keeps its behaviour.
- Tests: `test_prose_quote_of_wide_row_blocks` (a prose quote of a 65/72/122-cell Expired row must block), `test_honest_wide_row_cell_quote_not_capped`; R2 restored `test_honest_table_claim_still_supported`; R3 removed the unused `blocked`. 8 pass.
- R4 (a 65+ cell row in an attack grid): follow-up.
