# T-338 build note (FY-style years and year lists in the prior-year comparison check, tightening only)

## Changes (app/backend/app/tender/claimcheck.py)
- `_prior_cmp_conflict` is now a wrapper: it runs the T-333 rule as on main (`_prior_cmp_conflict1(..., fy2=False)`) and, only when a two-digit FY ("FY24") appears in claim or quote, a second time with `FY24` read as `FY2024` (`_norm_odd(..., fy2=True)`). Either True blocks. The second reading can only add blocks, so nothing blocking on main can export.
- The "to Y" lookup regex after "from X in <year>" was case-sensitive and did not allow `FY` followed by the blank left by year stripping, so FY forms never found Y and the cue was skipped (the T-333 review's FY leak). It is now `(?i)\s*(?:(?:in|during|for|fy|and|&|to)\s*)*?to\s+(?=£?\d)`, so FY forms and year lists reach the direction and year-binding checks.
- New `_YEAR_LIST`: after "from X", a dating phrase listing several years ("in 2025 and 2024", "in 2024 to 2025", "in FY2025 and FY2024", "in 2024-25 to 2025-26") blocks (fail closed). The check sits before the "no Y found" skip, so "rose from X in 2025 and 2024 to Y" no longer skips.
- FY2024, FY 2024, FY2024/25, 2024/25, 2024-25 were already read as years by `_year_keys`; FY24/FY25 are handled by the fy2 pass.

## Tests
`app/backend/tests/test_tender_claimcheck_t338.py`: 113 tests. 12 attack shapes x 7 label styles block (wrong direction, swapped years, X bound to the wrong year, year lists, review examples), year-list rows block against three quote shapes, honest controls export (plain claims; "rose from X in A to Y in C" and "up from X in A" against a table in every style), main-parity test for FY24 "the year before", timing test. On main: 56 of the 113 fail (the leaks), all pass here.

## Grids (main origin/main vs branch, same scripts, outputs compared; scratch in the session scratchpad)
- Existing: T-293e-attack, T-293d-attack and r1-r10, T-302-probe (116), T-309-probe (300), T-317c-attack (53), T-317c-security-probe (84): identical output (0 flips; timing lines aside). T-317d-attack is not on main and was not run.
- New own grid (1,720 rows = 8 label styles x 5 quote shapes x 43 claims, tagged by construction): invented rows newly blocked 778 (every invented row that exported on main; 0 invented rows still export). Blocked rows newly exporting: 0. Honest rows newly blocked: 52, in two groups: 32 are FY-style "rose/grew/increased from £3.41m in FY2024 to £3.82m (in FY2025)" against a one-sentence quote that states both years; the calendar and 2024/25 twins of these already block on main (parity, not a new class). 20 are my artificial "2024 to 2025" label style, which makes the honest claim itself an ambiguous year list. Target of 0 honest newly blocked is therefore not met strictly.
- The 1,720-row grid's honest controls: 217 export on both trees.

## Not done
- Item B (quote years not straight after X: "in the year to March 2021", "back in 2021"; full-figure quotes "£3,820,000, up from £3,410,000 in 2021") was not started.
- Honest "Turnover in FY25 was £3.82m, up from £3.41m the year before" against a FY24/FY25 table still blocks as on main (the raw reading is kept first; exporting it would be an unblock).
- The honest FY one-sentence pair above (parity with calendar years) still over-blocks.

## Suite
Command: `cd products/sme-council-tender-drafting/app/backend && python -m pytest -q -n 4 -o addopts=""` (py3.13 venv, local Postgres 16). Result and SHA: see below.
Result on code tree c64a00bd (this note is the only later change): **9634 passed, 2 skipped, 48 xfailed, 0 failed** (609 s). The t287 timing test passed. SHA of the code commit: c64a00bd7e71d61161b2db83ff5e1c886bc04081.

## Round 1 (reviews/T-338-review.md C1, C2; reviews/T-338-security.md PASS)
- C1: `_FY_SHORT` now reads FY24, FY-24, F.Y.24, FY-2024, FY24/25, FY24-25, FY 24 - 25 and rewrites them (fy2 pass only) to `FY2024` or `FY2024/25` via `_fy_short_sub`. A second part that is not the first plus one is left as written; FY50-FY99 are left alone (S4, in the comment). The fy2 pass runs only when the rewritten text differs. `rose from £3.82m in FY24/25 to £3.41m in FY25/26` blocks against a table and a prose quote.
- C2: `_YEAR_LIST` takes a dash separator only with whitespace before it ("2024 - 2025"), so tight `2024-2025` and `2024–2025` are one financial year, not a list. Honest `rose from £3.41m in 2024-2025 to £3.82m in 2025-2026` exports against the table as on main. "2024 - 2025", "2024 – 2025" and "2025 and 2024" lists still block.
- Tests (t338 file): label styles now include FY24/25, FY-2024, FY24-25, F.Y.24, FY-24, 2024-2025 and the en-dash form. Honest "rose from ... to" and "up from ..." exports run over every style. C1 rows, C2 honest rows, spaced-dash and "and" list rows added. Two strict xfails record the S1 one-sentence over-block (FY2024 and its calendar twin).
- Grids vs main (same scripts): existing grids (T-293e, T-293d and r1-r10, T-302, T-309, T-317c-attack, T-317c-security-probe) identical, 0 flips. Own grid now 3,440 rows (16 label styles): invented newly blocked 1,702 (all that exported on main), invented still exporting 0, blocked rows newly exporting 0, honest newly blocked 136. The 136 are calendar-parity one-sentence pairs, FY-prefixed no-current-year claims (the FY2024/25 form of these blocks on main, so FY24/25 and FY-24 now match it), and my "2024 to 2025" and "2024 - 2025" label styles, where the claim is itself an ambiguous year list.
- Security grid (s338/grid.py, 11,088 rows): block-to-export 0 vs main and vs c64a00bd; export-to-block 1,211 vs main, 320 vs c64a00bd (the FY24/25, FY-24, F.Y.24 families). Obfuscated rows (bold, ZW, homoglyph, fullwidth) that export on main still export; out of scope.
- Full suite on code commit 41103167 (this note is the only later change): `python -m pytest -q -n 4 -o addopts=""` gave 9748 passed, 2 skipped, 50 xfailed (the 2 new are the strict S1 xfails), 0 failed, 474 s. The t287 timing test passed.
