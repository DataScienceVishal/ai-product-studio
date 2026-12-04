# T-317d build note (T-317 step 2b, S315-01 day blanking)

## Change (app/backend/app/tender/claimcheck.py)
- `_figures_supported`: after `_dates_ok` passes and the normal figure tests fail, retry once with `_blank_verified_day(span, quote, pool)`. The tests moved unchanged into `_figures_rest`. The retry only ever adds exports.
- `_blank_verified_day` removes the day digits (by position) only when ALL hold: exactly one textual date in the span (also one after numeric-date normalisation), it has a year, ASCII digits, no ordinal (31st stays blocked); its day+month equal a "Financial year to 31 March" header CELL (`_header_fy_ends`: exact cell shape, read from the cells before a table separator, only when every quote fragment is in the table rows after that separator, trailing glued block trimmed; never `**Date:**`, `Version:`, document-ref cells); the quote holds a row of the claimed year (2026 or 2025/26); and `_figs_in_year_rows`: every other non-year claim figure sits in a quote unit carrying that year (yearless "Forecast"/"25" rows back nothing). A figure written "from £X" with "the year before" in the claim may sit in the previous year's unit.
- `_year_row_conflict` (T-317c) learned the same "up from £X the year before" allowance (`_PRIOR_YEAR`, `_prev_year_key`): without it 2a blocked S315-01 itself (3.41m sits in the 2025 row). Only that one figure shape is loosened; "was £3.41m" for 2026 still blocks.
- Bounded: separators read per passage capped at 24; one split of the quote; figures capped at `_COVER_FIG_CAP`.

## Tests: app/backend/tests/test_tender_claimcheck_t317d.py (35)
Through `apply_rules`: honest S315-01, no-metadata variant, employees variant; leaks: all F1 rows (day_14oct_employees, _main_ref, _turnover_q2, day_invent_14, no-header variant), the probe's day_* rows (fullwidth, Arabic-Indic, two dates, 30 March, 31st, dated count, 31 sites/contracts, net assets, 31 Oct, 14 Nov), invented 3.14m/2.97m/101 staff, year swapped by date (2025 + 3.82m, 2026 + 3.41m), year with no row, single row, yearless Forecast and "25" rows, numeric 14/10/2026; header-cell shape; 30 KB timing (< 1 s) x2.
Full suite on exact code tree 9793dde2 (this note is docs only after it): `python -m pytest -q -n 4 -o addopts=""` in app/backend, py3.13, Postgres 16: **9361 passed, 2 skipped, 46 xfailed, 0 failed** (358 s). Baseline 9326 + 35 new.

## Differential (main vs branch, byte for byte)
| set | result |
|---|---|
| T-293e-attack, T-293d-attack, -r1..r10, T-302-probe, T-309-probe | identical (0 flips) |
| T-317c-attack | identical except timing lines |
| T-317 security probe (47 cases, from branch T-317) | 0 flips |
| eval.replay_t318 --stage t318 | honest hard 0, 8 need 0 / 14 need <=2, BAR1 15/15, BAR2 median 0 |
| own grid (HONEST+LEAKS of the t317d tests, 33 rows) | 3 block-to-export flips: S315-01, S315-01 no metadata, S315-01 employees (all honest); 0 on invented rows |

## Findings during the work (kept out)
- A first version also exported single-row quotes (date verified by header alone, no `_dates_ok`). The T-309 differential showed ~40 invented rows (half-year/part-year "to 31 March") flip to export, because their old block was this very stray-day flag. Removed; single-row quote stays blocked (known limit, test pins it).
- A first version without `_figs_in_year_rows` flipped 3 T-293e INV rows (yearless Forecast / Prior year / "25" rows). Fixed by that requirement.
- A date written in the quote itself is not blanked (its day is already in the quote; blanking only flipped "By 25 November 2024 ... 11 days", which already exports on main).

## Known limits
- Single-row quote of S315-01 still over-blocks (fail closed).
- "31/03/2026" numeric form not blanked (optional, not done).
- A quote from prose after a table that is not trimmed as a glued block can borrow that table's header; it must still hold the claimed year and the date's figures, so no new invented export found.
- "financial year to 31 March 2026" in the claim is canonicalised to 2025/26 on main and is outside this path.
