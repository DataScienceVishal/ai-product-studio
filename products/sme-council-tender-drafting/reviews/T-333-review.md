# T-333 code review: `_prior_cmp_conflict` (prior-year comparison claims)

- Branch: `p/sme-council-tender-drafting/T-333`, head 7f139392; merge base and origin/main product code = cb32fd6d (origin/main head 72850ef8 is board-only for this product).
- Diff: `app/backend/app/tender/claimcheck.py` +167 (one call at l.1003, new block l.2884-3047), new test file (27 tests), build note.
- Reviewer: reviewer agent, 2026-12-04.

## Verdict: CHANGES

The safety property holds: in every probe, the new code never turned a block into an export. It is tightening only, and no honest claim that main blocks now exports. Two things in the new adjacency logic fall short of what the build note says it does. Invented wrong-direction and wrong-year comparisons in very common shapes still export on the branch (rows B01, B02, C02, C03, C04 below). Both fixes are small and stay inside the new block.

## Evidence

### Tests
- `cd app/backend && python -m pytest -q -o addopts="" tests/test_tender_claimcheck_t333.py`: **27 passed in 3.41 s**.
- `python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_tender_claimcheck*.py` (50 files, branch): **7238 passed, 48 xfailed, 0 failed (489 s)**.

### (1) Can the new code make main's block export? No.
- `_figures_supported` l.1003: `if _prior_cmp_conflict(...): return False`. The helper only adds a `return False` path and has no other side effect. It has no try/except that returns a passing value. The only `except` is inside `_val` (ValueError/KeyError, returns None). A None value skips the direction check but still reaches the adjacency check. Any other exception propagates. `apply_rules_guarded` (l.4181-4225) fails closed on exceptions.
- `_quote_cells` over `_CELL_CAP` returns None, and `_adjacent_rows(None)` returns False, so the claim blocks (fail closed).
- Differential: 46 rows of my own, run through `apply_rules` on a worktree of origin/main and on the branch (scripts in the scratchpad, `h/probe.py`, `h/probe2.py`, `h/probe3.py`). **0 rows went from block to export.**

### (2) Differential rows (INV = invented, HON = honest)
| id | kind | claim (quote) | main | branch |
|---|---|---|---|---|
| A06 | INV | 2026 £3.82m, up from £3m last year (band cell) | EXPORT | **BLOCK** |
| A14 | INV | Turnover fell from £3.41m to £3.82m | EXPORT | **BLOCK** |
| B07 | INV | Turnover dropped from £3.41m to £3.82m | EXPORT | **BLOCK** |
| A01-A05, A07-A12, A15, A17-A25, B03-B06, B08, C01 | INV | preceding/prior/earlier phrasing, "(2025: £2.97m)", FY2024, never/hardly, blank-cell shift, far years, NBSP, two-sentence split, "more than double" | BLOCK (C01: EXPORT) | BLOCK |
| **B01** | INV | Turnover **rose** from £3.82m in 2025 to £3.41m in 2026 (Q2 table) | EXPORT | **EXPORT** |
| **B02 / A13** | INV | Turnover **fell** from £3.41m in 2025 to £3.82m in 2026 (Q2 table) | EXPORT | **EXPORT** |
| A16 | INV | up from £3.41m the year before (quote: "£3.82m in 2026 compared with £3.41m in 2023") | EXPORT | EXPORT |
| **C02** | INV | £3.82m, up from £3.41m the previous year (quote: "... up from £3.41m in 2021.") | EXPORT | **EXPORT** |
| **C03** | INV | same claim (quote: "Over five years turnover grew to £3.82m from £3.41m.") | EXPORT | **EXPORT** |
| **C04** | INV | In 2026 £3.82m, up from £3.41m the year before (quote: "2021 turnover was £3.41m and 2026 turnover was £3.82m.") | EXPORT | **EXPORT** |
| H01, H03, H05, H06, H08, H11, H12, H13 | HON | standard honest shapes | EXPORT | EXPORT |
| H02, H04, H09, H10 | HON | "the year before" with header only in passage, "rose 12% from", "With 100 staff, ... rose from", "higher than" | BLOCK | BLOCK |
| **H07** | HON | In 2026 turnover was £3.82m, up from £3.41m in 2025 (quote: "In 2025 turnover was £3.41m. In 2026 turnover was £3.82m.") | EXPORT | **BLOCK** (honest over-block) |

Flips: 3 INV rows went from export to block, 1 HON row went from export to block, and 0 rows went from block to export.

### (3) Cost (30 KB inputs, `_prior_cmp_conflict` / full `apply_rules`)
- 1,000 repeated cues against a 2,100-cell quote: 0.028 s / 0.020 s. A 6,000-word run of direction words: 0.038 s. A 29 KB single "word" (tests the `_CMP` backtracking): 0.029 s. Worst holder loop (1,900 same-digit cells at the cap): 0.035 s. All well under 1 s. The `_CMP` regex is bounded (`{0,25}?`), so it cannot backtrack catastrophically.

## Critical issues

1. **The quote is read with the claim-side strict year reader, so the "same unit" allowance accepts wrong-year pairs** (claimcheck.py l.3005 `keys = _year_keys(u)` and l.3041-3043 `if xu == yu: if xy != -1 ...: return True`).
   - `_year_keys` uses the strict `_years`. Its own docstring (l.274-277) warns that the strict reading is for the claim only: "a false 'one year' on the source would lend last year's figure to this year's claim". The new code does exactly that.
   - Measured: `_year_keys("In 2025 turnover was £3.41m.")` returns `set()`, and `_year_keys("Turnover was £3.82m in 2026 compared with £3.41m in 2021.")` returns `{'2021'}`.
   - Result: a sentence with two years reads as a single-year or year-less unit. The same-unit rule ("one sentence of at most one year holding both X and Y") then backs "the previous year" whatever the year in the quote (C02, C04, A16). A year-less unit (C03, "over five years") also counts as support, because `xy != -1` lets None through.
   - The same flaw causes the honest over-block H07: prose rows with the year first get yr None, so the k-1/k test never fires.
   - Fix:
     - Read the quote's years with `_years(..., loose=True)` (or `_year_keys` built on it) inside `_quote_cells`.
     - In the same-unit branch, require the unit to hold no year, or only X's year (k-1) next to Y's year (k). When the claim dates X with a prior-year phrase, reject `xy is None` units.
     - Add C02, C03, C04 as block tests and H07 as an export test.
2. **Wrong direction in the canonical "from X in YEAR to Y in YEAR" shape is never checked** (l.2976-2982).
   - When no figure comes before X, Y is looked up with `re.match(r"\s*to\s+(?=£?\d)", after)`. After `_strip_years`, the text after X is `" in  to £3.82m in "`, so the match fails, `cft` stays None and the cue is skipped (`continue`). That skips the direction check and the adjacency check.
   - B01 (rose, values fall) and B02 (fell, values rise) both export. The build note lists "wrong direction" as closed, and this is the most common way to write a year-on-year change.
   - `test_no_comparison_claim_unaffected` passes only because of this skip.
   - Fix: allow an optional dating phrase before "to", e.g. `r"\s*(?:(?:in|during|for)\s*)?(?:fy\s?)?\s*to\s+(?=£?\d)"` on the year-stripped tail. Then run the direction and adjacency checks. Add B01 and B02 as block tests and keep H03 ("rose from £3.41m in 2025 to £3.82m in 2026") as an export test.

## Suggestions (non-blocking)

- Y is picked as "the nearest figure before X". With a lead-in figure ("rose 12% from X to Y", "With 100 staff, turnover rose from X ..."), Y is the wrong number and the direction check blocks honest claims (H04, H09; main blocks them too, so no flip). Prefer the "to Y" figure when one follows X, and fall back to the figure before.
- `_quote_cells` type hints declare 5-tuples but build 6-tuples (with `# type: ignore`). Use a small NamedTuple (`year, col, width, qn, qc, unit`) for readability.
- `_adjacent_rows` compares column index but not row width. A 4-cell row and a 3-cell row can align by index by accident. Consider requiring `xw == yw`.
- `test_30kb_many_figures_is_fast` does not assert the result. Assert that it blocks, so the timing test also guards behaviour.
- `_holders` and `_year_row_conflict` duplicate the token-matching comprehension. Extract it into one helper when this block is next touched.
- The `[:200]` slices in `_adjacent_rows` can, in theory, cut off a supporting cell. That is fail closed, so it is fine, but say so in a comment.

## What is good
- It is strictly additive and well commented. The fail-closed cap is tested. Empty cells are kept so a blank cell cannot shift a column, and that is tested. Cost is linear.
- The leak shapes the build note claims to close (band cell, two years back, negation, swapped or equal values, the same figure twice, a shifted year label) are all blocked, and all 16 parametrised leak tests fail on main and pass here.
