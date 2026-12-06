# Review: T-366 part 1 (decimal-factor tolerance band)

Branch `p/sme-council-tender-drafting/T-366` @ 8cd9bdec, base main d52d21f9. Reviewer, 2026-12-06.

## Verdict: PASS

## Summary
`trendclaims._ratio_ok` now uses the 6% `TOL_K3` band only when the multiplier k is a whole number from 3 to 10 (`3 <= k <= 10 and k == k.to_integral_value()`). Decimal factors ("by a factor of 3.4", "3.4 times as high") go back to the strict 2% `TOL`. This closes the T-357 hole where `unbacked()` let a decimal factor through over a ratio up to 6% away from it. The change is 3 lines and keeps the at-least path as it was.

## Evidence
1. **New tests fail on old code, pass on new.** I copied `tests/test_tender_claimcheck_t366.py` into a main worktree (d52d21f9): 3 failed (`test_decimal_factor_over_slightly_different_ratio_blocks`, `test_decimal_times_over_slightly_different_ratio_blocks`, `test_ratio_ok_band[3.4-3.58-False]`) and 7 passed. These are the honest-path guards, which is expected. On the branch: 10/10 pass.
2. **Fresh generic probes, main vs branch** (`reviews/T-366-probe.py`: 12 invented and 10 honest variants, new, not drawn from the sealed T-346 or T-361 sets). Each was run through `tc.unbacked()` and through the full `cc.apply_rules` path with kept lines:
   - Invented block->export: **0** (unbacked and apply_rules).
   - Invented export->block in `unbacked()`: 7 (v01 3.4 over 3.55x, v03 6.5 over 6.85x, v04 4.5 over 4.7x, v05 7.25 over 7.6x, v09 12 over 12.6x, v10 3.2 over 3.35x, v11 9.9 over 10.4x). This is the intended fix. Full apply_rules already blocked all of them on main through another rule, so the end-to-end result does not change.
   - Honest flips: **0** in either direction, in both layers (exact decimal, 3.4 at 3.45x, quadrupled at 4.2x, factor 4 at 4.2x, five times at 5.2x, tenfold at 10.4x, doubled at 2.03x).
3. **T-351 compare harness, main vs branch.** I ran `reviews/T-351-compare.py --child <script> kept` against each backend for all 21 attack scripts present and compared block/export per call: **2,475 calls, 0 block->export, 0 export->block**.
4. **Targeted suite on branch:** `pytest -n 1 -k "trend or t357 or t350 or t366 or multiplier" tests/` gives **560 passed, 7 skipped, 0 failed** (exit 0).

## Builder's choice: digit integer factors keep the wide band
The task text says "whole-word factors 3-10". The builder applies the band to any integral k from 3 to 10, which includes digits ("by a factor of 4", "4 times as high"). **I accept this.** "By a factor of 4" claims the same rounding precision as "four times" or "quadrupled". The risk the task named was decimals, which imply precision, and decimals are now strict. If the band followed the spelling of the number instead of its value, "four times" and "4 times" would be judged differently for no reason. A digit form also cannot widen anything beyond what the word form already allows, because the band is capped at k <= 10.

## Critical issues
None.

## Suggestions (low, not blocking)
- `trendclaims.py:103`: `Decimal("4.0") == Decimal("4.0").to_integral_value()`, so "by a factor of 4.0" still gets the 6% band (probe h08: exports at 4.2x on both main and branch). A trailing ".0" signals precision. Fix: also require `k.as_tuple().exponent >= 0`. Add a test for "factor of 4.0 over 4.2x". This is an edge case and fails open only within 6%.
- Behaviour change: on main, integral digit factors above 10 ("by a factor of 12") got the 6% band. Now they are strict 2% (probe v09). This fails closed, so it is acceptable, but an honest "factor of 12" at 12.3x will now block. Record it in DECISIONS when the work merges.
- `NEXT-T-366.md` says "see commit report" for the test result. Paste the actual count there so the next run does not have to look for it.

## Commands
```
git -C <wt> worktree add --detach <scratch>/wtmain366 d52d21f9
pytest -q -p no:cacheprovider tests/test_tender_claimcheck_t366.py        # branch 10 pass; main copy 3 fail
python3 -I reviews/T-366-probe.py <backend>                               # each backend, diffed
python3 -I reviews/T-351-compare.py <backend> --child <script> kept out   # 21 scripts x 2 backends, diffed per call
pytest -p no:cacheprovider -n 1 -k "trend or t357 or t350 or t366 or multiplier" tests/   # 560 passed, 7 skipped
```
