# T-301 state (branch p/sme-council-tender-drafting/T-301)

## Done (slice 1)
- Re-check 5 M2b: `_two_col_table` in `app/backend/app/tender/claimcheck.py`. `_fy_attached` takes `pool`, and a table row counts only when
  every passage table holding it has exactly 2 cells in every row. Truncated 3-column rows and empty cells now block.
- Re-check 5 L7: the one-way prefix compare is word-bounded (`re.match(re.escape(sn) + r"(?!\w|%|[.,]\d)", rest)`).
- Tests: 5 M2b rows and the L7 row are in `slice2_cases.MULTI` (so `test_recheck4_h3_m2_rows_block` covers them), plus 2 honest
  2-column controls in `MULTI_HONEST`, plus `test_t301_*` in `tests/test_tender_claimcheck_t293c2.py`. 15 of the new tests fail with
  the claimcheck.py change reverted; the honest control passes either way.

## Numbers
- `tests/test_tender_claimcheck_t293c2.py`: 128 passed.
- Full suite (app/backend, `-n 4`): 7917 passed, 1 skipped, 16 xfailed, 0 failed.
- Harness vs old main b5490874 (`run.sh <dir> b5490874`): 0 invented flips in every set. grid 3/708, honest 80, honest_r2 72, recorded 31
  flips (29 before, +2 from the new honest tests), slice2 10/111 (8 before, +2 are the new honest controls). Vs current main: 0 flips
  anywhere except 6 new blocks in recorded and slice2 (the 6 new invented rows).

## Left for T-301
- FY taken from another sentence of the quote (draft FY attached to a figure in a different sentence).
- The re-check Lows (L2, L5 incl. h3_comma_label and h3_prefix_longer_qual, L6).
- VOCAB_ONLY third-party rows.
- Other-item date case.
- Trailing-FY draft against a table row over-blocks (fail closed, same on main); optional.

## Verify
`cd app/backend && /tmp/v13/bin/python -m pytest -n 4 -o addopts="" -q`, then
`PY=/tmp/v13/bin/python bash products/sme-council-tender-drafting/eval/harness_t293c/run.sh <new dir> b5490874`.
