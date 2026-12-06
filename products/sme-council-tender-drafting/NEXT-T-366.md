# NEXT: T-366 part 1 (decimal-factor band)

Done: `trendclaims._ratio_ok` applies the 6% TOL_K3 band only to whole-number multipliers k=3..10; decimal factors (by a factor of 3.4, 3.4 times as) use the strict 2% TOL. New tests: `app/backend/tests/test_tender_claimcheck_t366.py` (10 tests: decimal over 3.58x blocks, "3.4 times" blocks, exact decimal backed, quadrupled at 4.2x backed, five times at 5.2x backed, band unit cases). They fail on old code and pass on the fix.

Note: a numeric-digit integer factor ("by a factor of 4") still gets the wide band; only decimals went strict. Existing rule also blocks a multiplier claim that cites no figure of its own (tests use figure-bearing phrasing).

Tests: full suite on 8cd9bdec (run f9de, -n 3): 11799 pass, 28 skip, 30 xfail, 0 fail, exit 0. Reviewer PASS (reviews/T-366-review.md).

Part 1 MERGED. Remaining medium items of T-366: not started.
