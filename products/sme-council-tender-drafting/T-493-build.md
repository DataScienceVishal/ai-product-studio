# T-493 build note (claim checker units)

Branch p/sme-council-tender-drafting/T-493. File: app/backend/app/tender/claimcheck.py.

## What changed
- C-1 stacked scale words: `_STACK`, `_unreadable_end` and `_scaled`/`_fig_text` (~lines 335-400). A pound figure whose scale word is followed by another scale word ("£250 thousand million", "£250k million", "£2 million million", "£250 thousand bn/m/k") is unreadable. `_scaled` returns digits + "?" + a unique counter (`_UNREAD_SEQ`), so it equals no other figure, not even the bare digits, and not another unreadable figure: a claim figure blocks, an evidence figure backs nothing. `_fig_text` now includes those unit words so re-parsing sees them.
- B-492-3/C-3 narrow unread set (`_UNREAD_UNIT`, `_UNREAD`): after a pound figure (glued or spaced) mil, mill, mils, mills, mns, mlns, mios, millón/millon, millones, mm, mms, b, tn, trillion(s), thousandth(s) make the figure unreadable. "£5 per hour", "£5m of turnover", "£250 each" unchanged.
- Decision: "millions", "billions", "thousands" are READ (x10^6, 10^9, 10^3) for pound figures only (`_SCALE`, `_SCALES`). Consequence: "£5m" vs "£5 millions" now exports (was blocked); the one pinned row in test_tender_claimcheck_t490c.py was moved to the t493 export list.
- B-492-2 `_UNIT_ALT` and `_UNIT_MULT` (~1136-1153): mil, mill, mils, mills, mns, mlns, mios, mms, millón, millon, millones added (10**6). Only adds blocks.
- Tests: app/backend/tests/test_tender_claimcheck_t493.py (214 tests: stacked grid both sides, extra-figure spellings glued and spaced, unread units, narrow/read-plural exports, reviewer locks, paired-spelling grid 3 figs x 9 units x 2 spacings + grouped digits, claim unit x evidence unit).
- TESTPLAN.md: U11 (backend grid, COVERED-AUTO) and U12 (e2e no `code:` text, PLANNED).

## Tests
Full backend suite, exact final tree: `pytest -q -n 8 tests`: 15,565 passed, 73 skipped, 55 xfailed, 0 failed, 0 errors (counted from the progress output; no summary line with -q -q). No "Different tests were collected" problem. Earlier run on the previous commit had exactly 1 failure (the pinned "£5m vs £5 millions" row above), fixed.

## Honest-cost
All earlier claimcheck honest/invented grids (t273b..t490c, about 40 files with "honest") pass unchanged except the one row above, which moved from block to export (value-correct). No previously exporting honest row now blocks. New blocks only for stacked/unread-unit pound figures. Not measured: eval/ live sets (no model calls).

## Leftover / notes
- Pre-existing, not touched: a capitalised CLAIM "£5 Mio" blocks even against "£5,000,000" or "£5m" (lower-case "mio" exports). Fail closed; the grid uses "mio" on the claim side.
- Support side still ignores role/year (C-2, out of scope).
- One test run once showed `test_narrow_and_read_plurals_export[£250 thousands-£250k]` failing mid-edit; it passed on every rerun and in both full suites (could not reproduce).
