# T-293d state (branch p/sme-council-tender-drafting/T-293d), run e0dd 2026-12-02T19:05Z

## Done
- Review C1/S1 (reviews/T-293d-review.md): `_column_fit`/`_wrong_column` bind a bare-cell figure to its column header (row-restricted to
  the quote; years and n/m tokens skipped); ref digits fail closed when the code is followed by a source count noun (S1) or when
  another counted figure is weakly backed. Re-check 1 fixes: `_ref_row_fit` (code's own row, whole-token code match, positional
  cells via `_pcells`, header via shared `_header_unit`, single-figure cell, claim names must be in that row).
- Tests: sections 3-4 of tests/test_tender_claimcheck_t293d.py (fail on the pre-fix trees).
- Suite at 0978e1a4: 7963 passed, 1 skipped, 16 xfailed, 0 failed (exit 0). Harness vs origin/main: 0 invented flips in every set;
  grid flips = the known honest M3-11, M3-35, S293-06; recorded flips = the intended honest ref-code rows.

## Open (reviewer Re-check 2 at 0978e1a4: CHANGES)
- C3: `_ref_row_fit` picks a column on ANY shared word after the figure, so a modifier selects it: attack-r2 row 12
  `Eastvale (REF-0042) runs vehicles, 30 in total` (headers Vehicles | Total staff) and row 13 `runs 30 hired staff`
  (Owned vehicles | Hired vehicles) export. Fix: require the figure's head noun (first non-stop word after it, else last before)
  in the header, and fail closed when another claim word names a different column. Add both rows to R1_BLOCK.
- Smaller: row 52 `has 30 hired vehicles` over-blocks (two columns match "vehicles": prefer the column matching more words);
  row 64 label form `vehicles 12, staff 30` over-blocks; rows 55/56 capitalised header words treated as names.
- Then: full suite on exact tree, harness `PY=<venv python> bash eval/harness_t293c/run.sh <dir> origin/main`, reviewer re-check 3
  (attack scripts reviews/T-293d-attack.py, -r1.py, -r2.py), merge on PASS.

## Env (fresh container)
`uv venv -p 3.13 /tmp/v13 && uv pip install -p /tmp/v13/bin/python -r app/backend/requirements-dev.txt pytest-xdist`;
`service postgresql start`; create role studio/studio superuser and db starter_test.
