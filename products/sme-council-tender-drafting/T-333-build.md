# T-333 build note (prior-year comparison leaks on main, tightening only)

## Finding
On main, `apply_rules` exported invented year-on-year comparisons because both figures sit somewhere in the cited quote. Measured on main with the T-317d grids: "up from £3m / £5m the year before" (band cell of the same row, P33/P34), "the year before 2026 was £3.82m, up from £3.41m" (P26), the same prior figure written twice, "up from £2.97m the year before" against a three-row table, "not up from", "down from" with the wrong direction, a blank cell shifting columns, and `down from £3.41m in 2025` (explicit year, wrong direction). Many other T-317d shapes (plain "up from X the year before" with `the year to 31 March`) were already blocked on main, so they are unchanged. `_row_cells` and `_from_prior` exist only on the killed T-317d branch, not on main; I wrote `_row_cell_texts` (keeps empty cells) for the new rule only. Nothing existing was changed, so no flip toward export is possible.

## Change (app/backend/app/tender/claimcheck.py)
- `_figures_supported` l.1003: `if _prior_cmp_conflict(span, quote): return False`, right after `_year_row_conflict`. Only ever adds a block.
- New block after `_year_row_conflict` (l.~2885-3055): `_prior_cmp_conflict` (claim scan, l.2925), `_quote_cells` (quote parsed once, indexed by digits, reuses `_YR_UNIT`, `_year_keys`, `_strip_years`, `fact_tokens`, `_fy_end_canon`), `_adjacent_rows` (l.3030), `_row_cell_texts` (l.2915, empty cells kept), `_norm_odd` (NBSP and thin spaces, and a space before the scale letter, normalised for this rule only).
- Rule: a comparison cue is "<word> from|on|than|against|versus|compared with X" or a figure followed by a prior-year phrase. It blocks when: the cue is negated (not/no/never within 4 words); the direction word (up/rose/increased/grew/higher/more vs down/fell/decreased/lower/less) disagrees with the values of X and the current figure Y, or they are equal; X is followed by "two years before", "the year before last"; the same prior figure is claimed twice; "year before 2026" style shifted labels; or, for "from" cues and prior-year phrases, X is not in a cell of the row for year k-1 in the same column as Y in the row for year k (a band cell of the current row, a blank-shifted column, a unit of several years or a yearless table row give no support). One sentence of at most one year holding both X and Y counts as the quote stating the pair. "lower than X in 2026" style (no prior-year phrase, not "from") gets the direction check only.
- Cost: figures capped at `_COVER_FIG_CAP` (20 cues); the quote is split once; quote over `_CELL_CAP` (2000 digit cells) blocks (fail closed, only when a comparison cue exists).

## Tests
`app/backend/tests/test_tender_claimcheck_t333.py` (27): 16 leak shapes through `apply_rules` block, blank-cell column shift, `_row_cell_texts`, honest controls export (`£3.82m in 2026, up from £3.41m in 2025` etc.), non-comparison untouched, 30 KB timing (< 1 s; measured 0.03 s), near-cap and over-cap quote. On main 7 of the 26 fail (the real leaks); all pass here.

## Suite
`cd app/backend && python -m pytest -q -n 4 -o addopts=""` (py3.13, local Postgres 16) on the exact code tree 80c6b97f (commit c44727fd; the note commit after it is docs only): **9460 passed, 2 skipped, 48 xfailed, 0 failed** (414 s). xfail count is 48 against 46 in the T-317c note; main's own xfail count was not re-measured (no xfail test touches this rule; the other tests are unchanged). An earlier run on an intermediate tree failed `test_tender_claimcheck_t246.py::test_parenthesis_after_quote_backs_the_figure` ("reduced missed collections from 4.1% to 1.2%": undated "from" comparison needed a row); fixed by requiring the row check only when the claim dates X (prior-year phrase or a year right after X), test added.

## Differential (main origin/main cb32fd6d vs branch, outputs compared)
- T-293e-attack, T-293d-attack and r1-r10, T-302-probe, T-309-probe: byte-identical (0 flips).
- T-317c-attack: 1 flip, W17 (`£3.41m in 2026, up from £3.82m in 2025`, invented) export -> BLOCK. Rest identical (timing lines aside).
- T-317d-attack (from branch T-317d, 103 rows): 3 flips, all INV export -> BLOCK (P26, P33, P34). 0 export-to-block, 0 block-to-export.
- T-317d-security-probe: 7 INV flips main export -> block (prior_current_from_prev, prior_previous_year_2_97, rc_same_x_twice, rc_band_col_x, rc2_not_up_from, rc2_down_wrong_dir, rc2_blank_cell_shift); 0 invented rows flipped to export; worst branch cost 0.22 s.
- Own honest grid (16 comparison claims, main exports 11): 0 export-to-block flips after the second commit. The first commit over-blocked "£3.41m in 2025, lower than £3.82m in 2026" and "down on"; fixed by checking direction only when the cue is not "from" and no prior-year phrase follows.
- Not run: T-316/T-318/T-320-attack.py fail on both trees ("No module named app" / harness args), as in earlier notes.

## Known limits
- Honest "up from X the year before" with the year header only in the passage stays blocked as on main (T-317d's allowance is deliberately not added).
- Honest comparisons blocked newly: those where the quote is a year-less table row or a multi-year sentence unit and the claim uses "from X" (cannot prove adjacency). Seen on the grid: `In 2026 turnover was £3.82m, up from £3.41m in 2025` with a three-row table already blocked on main, so no flip.
- A claim with a comparison cue but no figure before it (`more than the year before`) is left to main's rules.
- R21t/R22t/R23t (half-year words with plain year) and other non-comparison leaks are out of scope.
- Direction vocabulary is small and English only; "up" read from the nearest word before the cue.

## Review round 1 (reviews/T-333-review.md, Critical 1 and 2)
- Critical 1: `_quote_cells` now reads quote years with the loose reader (`_year_keys(u, loose=True)`), so "In 2025 turnover was £3.41m." carries 2025 and a two-year sentence is a several-year unit (no support). In `_adjacent_rows` a same-unit pair no longer supports a DATED X (prior-year phrase, or a year right after "from X") when the unit has no year (C02-C04). H07 (year-first prose rows) now exports through the k-1/k test.
- Critical 2: after the year-stripped tail of X, the dating phrase may precede "to" (`from X in 2025 to Y`), so Y is found and direction plus adjacency run (B01, B02 now block; H03 still exports).
- Tests added: C02, C03, C04, B01, B02 (block), H03, H07 (export); `test_30kb_many_figures_is_fast` now asserts the block. T-333 file 34 passed.
- Run: tests/test_tender_claimcheck*.py with `-n 4`: 7245 passed, 48 xfailed, 0 failed. The FULL suite was NOT re-run after this round. Differential grids were not re-run either; the change only adds blocks except H07 (an honest over-block removed).
- Not done (suggestions): prefer "to Y" over the figure before X, row-width check, NamedTuple, helper dedupe.

## Review round 2 (C02: one-year unit dating X)
- Fix (`claimcheck.py`, `_adjacent_rows` same-unit branch, plus `_quote_cells` now returns the unit texts and a new `_unit_year_dates`): when a one-year quote unit's only year comes straight after the X figure (it dates X), the unit supports the pair only if (a) the claim dates X with an explicit year and the unit's year equals it, or (b) the claim uses a prior-year phrase, names exactly one other (current) year, and the unit's year is that year minus one. A prior-year claim with no year of its own is blocked. Generic, no product strings.
- Tests (`tests/test_tender_claimcheck_t333.py`): C02 now uses the one-year quote "Turnover was £3.82m, up from £3.41m in 2021."; added 4 block rows (no-claim-year vs 2025 unit, claim 2026 vs 2021 unit, claim 2022 vs "2022 ... up from 2020", explicit-year claim 2025 vs 2021 unit) and 2 honest export rows (explicit "in 2025" claim vs same quote; yearless-Y quote with a prior-year claim). T-333 file: 40 passed.
- Differential vs previous head aee93009 (old worktree vs new, same scripts): T-293e-attack, T-293d-attack and r1-r10, T-302-probe (116 rows), T-309-probe (300 rows), T-317c-attack (47 rows), T-317c-security-probe: identical output (0 flips, timing lines aside). The reviewer's 46-claim scripts (scratchpad h/probe*.py) no longer exist; replaced by a new 1,599-row grid (123 YoY claims x 13 quotes, `_prior_cmp_conflict`): **0 block-to-export flips**, 129 export-to-block, all against the three one-year quotes whose single year dates X ("... up from £3.41m in 2021/2025", "down from ... in 2025").
- Not done: the honest two-year unit "£3.82m in 2022, up from £3.41m in 2021" with a "previous year" claim (reviewer's L16) still blocks. An attempt to export it (X dated k-1, Y dated k) gave 93 block-to-export flips on the grid, so it was reverted to hold the 0-flip bar.
- Full suite on the exact tree: `python -m pytest -q -n 4 -o addopts=""`: **9473 passed, 2 skipped, 48 xfailed, 0 failed** (397 s); the t287 linear-timing test passed this time.
