# T-305 build: claim checker sign polarity, exotic signed cells, sloppy-range sign

Branch `p/sme-council-tender-drafting/T-305` (from origin/main 8af13459). Code: `app/backend/app/tender/claimcheck.py`. Not merged.

## What changed
- F2 polarity: new `_claim_sign_class(m)` ("-" for minus-like or the word "minus", "+" for plus, None if unsigned) and `_signed_cell_class(text, m)` ("-", "+", "x" or None). A signed cell now backs a claim figure only when the claim carries the same sign class. Used in `_bare_cell` (cell sign must be of the claim's class), `_missing_in_context` (`same` list), the scope check at the old l.1491 (`_cell_backs`) and `_signed_cells_only`.
- `_signed_cells_only` now also blocks a SIGNED claim figure when every source occurrence of its digits is a signed cell of another class, and it now looks at pound figures (claim `£30`, source `-£30`).
- F3: cell classes `±30`, `(30)`, `( 30 )`, `(-30)`, `-£30`, `£-30`, `£ -30`, `(£30)` are signed ("x" for no plain sign: it equals no claim class, so it backs nothing). U+2012, U+2010, U+FE63, U+FF0D are minus-like in cells.
- F1: a symbol sign preceded by whitespace whose previous token is a digit or % is not the figure's own ("12 -30 staff", "12 –30 staff"): `_claim_sign_class` returns None. Unsigned claims are blocked by signed cells, so this only adds blocks.
- `_claim_signed` now just means `_claim_sign_class(m) is not None` (kept for the T-321 differential test).
- Claim-side sign detection was NOT widened (U+2012/2010/FE63/FF0D in a claim still read as unsigned): widening would let such a claim match a signed cell (block -> export). Kept fail closed.
- `tests/test_tender_claimcheck_t321.py` differential vs verbatim old copies: `_claim_signed` must be a subset of the old answer and `_signed_cell` a superset (the 3 failures on the first full run were "minus 30" cells now counted as signed). Intended.
- t287 flake: `test_code_scan_still_linear` on main already uses 7 rounds, both sizes back to back, min of each (T-353). With 4 busy-loop CPU hogs it passed 8/8, so no change was made. The "fails 1/3 on main" in the T-302 review predates T-353 or was measured on an older base.

## Tests
- New `tests/test_tender_claimcheck_t305.py`: 65 tests (block cases for F2, F3, F1; honest cases `-30` vs `| -30 |`, `+30` vs `| +30 |`, unsigned `30` vs `| 30 |`, `£30` vs `| £30 |`, `12-30`, minus-like same class).
- Full backend suite on the final tree (`/usr/bin/python3 -m pytest -q -n 4 -o addopts=""`, local Postgres 16): **14122 passed, 73 skipped, 37 xfailed, 0 failed** (523 s).

## Old-vs-new probe (reviews/T-305-probe.py, reviews/T-305-compare.py)
- T-305 probe: 375 rows x 2 placements (A, B) = 750. **main-block -> branch-export: 0.** New blocks: 278. Honest rows newly blocked: 0.
- T-302 probe (reviews/T-302-probe.py): 116 rows, 232 placements: main-block -> branch-export 0, new blocks 64, honest newly blocked 0.
- Not re-run: the T-293d attack scripts.

## Remaining / for the reviewer
- F1 not covered: `Eastvale —30 staff` (sign after a word, space before, none after) still reads as signed; it cannot be told from `Week -6`. Lopsided `12 -30` with a plain cell is unchanged.
- Honest `30+` claim vs `| 30+ |` and `minus 30` vs `-30` under a mismatched column still block, as on main.
- A signed claim against `(30)` / `±30` cells now blocks (before it could export). Accounting-negative cells no longer back a "-30" claim; fail closed by design.
- Review the `_CELL_L` / `_CELL_R` regexes in `_signed_cell_class` for backtracking on long whitespace runs (lookback is windowed, at most 5 mark hops).

## Review fix (C1, reviewer commit 3abed79c)
- `_counts_ok_in`: when the sign-class filter drops every same-figure candidate, the verdict is now `(False, False)` (block) instead of `None` (skip). This removed the 486 main-block -> branch-export placements (FY spans hid the plain figure from `_signed_cells_only`).
- 40 new tests in `tests/test_tender_claimcheck_t305.py` (`test_c1_...`: the reviewer's reproducers, FY29/30, FY2029/30, 2029/30, 2029-30, other sign classes); all 40 fail without the fix, pass with it. File total 105.
- Re-run probes: T-305 probe 750 placements, main-block -> branch-export 0, 278 new blocks, 0 honest newly blocked. T-302 probe 232 placements: 0, 64, 0.
- Full backend suite on the final tree: **14162 passed, 73 skipped, 37 xfailed, 0 failed** (527 s).
