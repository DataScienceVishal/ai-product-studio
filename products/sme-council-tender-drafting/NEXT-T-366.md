# NEXT: T-366 part 1 (decimal-factor band)

Done: `trendclaims._ratio_ok` applies the 6% TOL_K3 band only to whole-number multipliers k=3..10; decimal factors (by a factor of 3.4, 3.4 times as) use the strict 2% TOL. New tests: `app/backend/tests/test_tender_claimcheck_t366.py` (10 tests: decimal over 3.58x blocks, "3.4 times" blocks, exact decimal backed, quadrupled at 4.2x backed, five times at 5.2x backed, band unit cases). They fail on old code and pass on the fix.

Note: a numeric-digit integer factor ("by a factor of 4") still gets the wide band; only decimals went strict. Existing rule also blocks a multiplier claim that cites no figure of its own (tests use figure-bearing phrasing).

Tests: see commit report for the `-k "trend or claimcheck or t357 or t350 or t366" -n 3` result.

Still needed: full suite on the exact tree, then reviewer gate. Remaining medium items of T-366: not started.
