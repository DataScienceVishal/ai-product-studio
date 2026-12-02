# T-293d state (branch p/sme-council-tender-drafting/T-293d), run e0dd 2026-12-02T19:05Z

## Done
- Review C1/S1 (reviews/T-293d-review.md): `_column_fit`/`_wrong_column` bind a bare-cell figure to its column header (row-restricted to
  the quote; years and n/m tokens skipped); ref digits fail closed when the code is followed by a source count noun (S1) or when
  another counted figure is weakly backed. Re-check 1 fixes: `_ref_row_fit` (code's own row, whole-token code match, positional
  cells via `_pcells`, header via shared `_header_unit`, single-figure cell, claim names must be in that row).
- Tests: sections 3-4 of tests/test_tender_claimcheck_t293d.py (fail on the pre-fix trees).
- Suite at 0978e1a4: 7963 passed, 1 skipped, 16 xfailed, 0 failed (exit 0). Harness vs origin/main: 0 invented flips in every set;
  grid flips = the known honest M3-11, M3-35, S293-06; recorded flips = the intended honest ref-code rows.

## Done (re-check 2 fix)
- C3: `_ref_row_fit` now needs the figure's head noun (`_head_noun`: last word of the noun phrase after the figure, else last content
  word before it) in the chosen column header; several headers holding it: the one sharing most claim words, a tie is not backed;
  fails closed when another claim word (not the head) names a different column. attack-r2 rows 12/13 block; row 52 now exports.
  Tests: TOT/OWN rows in R1_BLOCK / R1_HONEST (4 fail with the fix reverted).
- Suite 7969 passed, 1 skipped, 16 xfailed. Attack scripts: r2 0 invented exports; r1 5 and original 1 export, all identical to main
  (no ref code, pre-existing `_bare_cell` hole, not newly exported). Harness (/tmp/h293d_r2, origin/main): 0 invented in every set.

## Done (re-check 3 fix)
- `_ref_row_fit`: the claim's head noun must equal the column header's own head (last content stem; "Hired vehicles" is vehicles), so a
  modifier taken as head (trim, before-figure head) matches no column. r3 rows 1-3, 11, 12, 14, 15 added to R1_BLOCK (7 fail with fix reverted).
- Run: claimcheck test files 5976 passed, 16 xfailed; attack, -r1, -r2, -r3 scripts: no new invented export vs main (r3 row 29
  `30 hired staff vehicles` still exports, borderline per reviewer; r1 5 / original 1 are the pre-existing no-ref-code holes).

## Open (still to do)
- Full suite on the exact tree (`pytest -o addopts="" -n auto`), harness (`PY=/tmp/v13/bin/python bash eval/harness_t293c/run.sh <dir> origin/main`),
  reviewer re-check 4, merge on PASS.
- REQUIRED before merge (run c58d decision): r3 row 29 `Eastvale (REF-0042) runs 30 hired staff vehicles` (OWN table) exports on the branch and blocks on main, so it is a new invented export. Fix: require every word of the head-noun run in the chosen header (over-blocking like `12 vehicles daily` is acceptable), add to R1_BLOCK.
- Optional: row 64 label form; rows 55/56 capitalised header words.

## Env (fresh container)
`uv venv -p 3.13 /tmp/v13 && uv pip install -p /tmp/v13/bin/python -r app/backend/requirements-dev.txt pytest-xdist`;
`service postgresql start`; create role studio/studio superuser and db starter_test.
