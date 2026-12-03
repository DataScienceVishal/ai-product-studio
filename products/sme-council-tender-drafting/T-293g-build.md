# T-293g build note (slice 1: row-trim of a glued list item, min/hr unit abbreviations)

## What changed (claimcheck.py, +9 lines)
- `_TRAIL_BLOCK` + `_units`: a trailing "- x", "* x", "+ x" or "## x" right after a `|` is cut off the table row unit. It must start with a marker followed by whitespace and a letter, and hold no further `|`. "| - |", "| -5 |", "| - 5 |", "| - n/a | 3 |" are not split. Fixes the shifted columns of the last E-2 row (S293V-02 claim 2).
- `_UNIT_NORM`: `(?<=\d)\s*mins?\b\.?` -> " minutes" and `(?<=\d)\s*hrs?\b\.?` -> " hours". Digit-bound (so "min fee", "hr team" are untouched), applied to claim and source alike through `_norm_words`. Fixes S293V-06. "averaging" vs "average" is NOT loosened: no change was needed once "min" is normalised, and the same-wording negatives still block.

## Tests: `app/backend/tests/test_tender_claimcheck_t293g.py`, 30 tests, real library passages E-2 and E-26 (collapsed)
- Positives: last row "an average of 100 employees" (+ "in the financial year 2026"), "and had 64 call-outs, averaging 22 minutes", hr/hrs.
- Negatives (block): 91, 82, 3, 101, 99 employees; wrong row (2025/2024 with 100, 91 in 2026); wrong column ("a turnover band of 100"); 22 hours, 22 hrs, 23 minutes, 2 minutes, 65 call-outs, swapped 22 call-outs/64 minutes; hr: 3 minutes, 4 hours.
- Branch: 30 passed.
- Revert check (claimcheck.py from origin/main, same test file): 12 failed, 18 passed. Failing: split-unit tests (6), both last-row employee positives, 64 call-outs positive, hr/hrs, digit-bound norm, and `test_wrong_column_blocks` (see below). Negatives otherwise pass on main.

## Finding worth a reviewer's look
On main, the shifted column made the wrong-column claim "a turnover band of 100" against the last E-2 row EXPORT (100 sat under "Band"). On this branch it blocks. That is the only export-to-block flip in the harness, and it is a fix.

## Attack scripts (`python -I reviews/<s>.py <backend>`, origin/main copy vs branch)
T-293d-attack, r1..r10 and T-293e-attack: 12 scripts, output byte-identical main vs branch, 0 flips. Invented rows blocking on main and exporting on branch: 0.

## Harness (eval/harness_t293c/run.sh vs origin/main, offline)
INVENTED m-blk/b-exp: 0 in every set (grid 708, recorded 7236, rows:* sets, slice2 111). Flips in recorded: 4 block-to-export, all the new honest positives (rec 1312, 1313, 1323, 5724); 1 export-to-block ("a turnover band of 100", above).

## Full suite
`bash scripts/test-env.sh` then `cd app/backend && /usr/bin/python3 -m pytest -n 4 -o addopts="" -q` on the final tree: 8335 passed, 1 skipped, 16 xfailed, 0 failed, 0 errors (322 s).

## Not done
Reviewer gate. No merge to main. FY alias (S293V-02 claim 1) is a separate slice.

## Fixes after review (criticals 1-2)
- C1: the trailing-block split is now decided per passage (`_trim_trailing_block`): only the text after the passage's last `|`, starting `- x`/`* x`/`+ x`/`## x`, and only when the last row counted with it has more cells than the header. Middle-row and final-row (no closing pipe) real cells stay intact. E-2 and E-26 positives still export.
- C2: `hr`/`hrs` lower case only. `min` (`_min_sub`) is not minutes after a currency figure, after `orders of`/`fee`/`spend` etc., before `max`/a countable noun, before `. word` (abbreviation), or when the row/sentence also holds `max`.
- Tests: t293g now 44 passed (14 added: Depot/HQ table all rows, 64 minutes both shapes, six review min/hr rows, norm unit checks).
- Full suite on the merged tree: 8416 passed, 1 skipped, 16 xfailed, 0 failed, 0 errors (493 s).

## Re-check 1 fix (critical 2): fail-closed allowlist
- `_MIN_NOUN` and `_MIN_LEAD` removed. Lower-case digit-bound `min/mins/hr/hrs` read as minutes/hours only on time evidence: a time word (response, average, wait, arrival, attendance, time, duration, turnaround, call-out) in the same table cell or sentence, or a column header naming minutes/mins/time/response. Else unchanged. `HR`/`Min`/`MIN` never normalise. Currency-bound and same-segment `max` still block normalisation.
- E-26 "64 call-outs, 22 min average" still exports (time word in the cell). Cost: bare "22 min" with no time word anywhere now over-blocks (e.g. `22 min\nacross all sites`).
- Tests: t293g 64 passed (19 re-check-1 attack rows must-block, plus 2 allowlist positives; earlier 14 kept).
- Full suite on the exact tree: 8436 passed, 1 skipped, 16 xfailed, 0 failed, 0 errors (469 s).

## FINAL SCOPE (decision 07:00Z): row-trim only; unit normalisation dropped (supersedes the min/hr sections above)
- Removed: `_MIN_RX`, `_TIME_CTX`, `_TIME_HDR`, `_MIN_MAX`, `_header_says_time`, `_min_sub`, the `_UNIT_NORM` min/hr entry, and the duplicate `_SEP_ROW` definitions. Unit handling is byte-for-byte main's. `git diff origin/main` on claimcheck.py touches only `_TRAIL_BLOCK`, `_TRIM_SEP`, `_cells`, `_trim_trailing_block` and `_units`.
- `_SEP_ROW` is now defined once (main's). The row-trim uses its own `_TRIM_SEP` with `fullmatch`. The old trim pattern was silently shadowed by main's `_SEP_ROW` (review C2-b), so it had compared against the previous data row. It now compares the last row (plus the glued block) with the separator row's width, because the header piece can carry prose before the table (E-2 does).
- Tests (t293g): all Critical 1 tests and E-2 "100 employees" positives kept; every re-check 1 and re-check 2 unit attack row is a must-block test; a third-row/ragged-table trim test added. Unit positives ("averaging 22 minutes" from "22 min", "22mins", "3 hrs", "wait 3 hr", time-evidence exports) are strict xfail, reason "T-306".
- Tests: t293g 83 passed, 6 xfailed (T-306). Full suite on the exact tree: 8455 passed, 1 skipped, 22 xfailed, 0 failed, 0 errors (484 s).

## Re-check 3 fixes (2026-12-03)
- `claimcheck._trim_trailing_block` rewritten fail-closed: walks back from the last row to ITS OWN nearest separator (any GFM cell `:?-+:?`, one dash is enough; `_TRIM_SEP` removed). Trims only if header width == separator width, every row between is exactly that wide, the last row is exactly that wide and is wider with the tail. Anything else: no trim.
- E-2 kept: its header piece carries prose with pipes ahead of the header, so the header may be wider only when it is the passage's first piece, does not start with `|`, and at least one full data row sits between separator and last row.
- Tests: all 31 re-check-3 rows (two-table `--`/`-` separators, 3-cell separator under 4-cell header in final-row/ragged/two-table shapes) plus colon/5-cell/one-row shapes x 5 markers x 2 claims are must-block. Two shapes with no separator for the last table (prose header + narrow sep, second table with no separator) export on main too; strict xfail "pre-existing".
- Residual risk: prose-before-header + narrower separator + a data row whose empty cell merges into the row splitter could still trim (contrived).
- Full backend suite: `pytest -o addopts="" -q tests/ -n 4`: 8546 passed, 1 skipped, 42 xfailed, 0 failed.

## Re-check 4 fix
- Removed the E-2 wide-header exception in `_trim_trailing_block` (claimcheck.py): a header piece wider than the separator now leaves the passage alone. Strict own-table trim kept.
- E-2 "average of 100 employees" export tests, `test_units_split_trailing_bullet` are strict xfails (T-307: honest over-block accepted, fail-closed). `test_wrong_column_blocks` ("turnover band of 100") is a strict xfail: it only blocked thanks to the E-2 trim and exports on main too.
- New must-block tests: `test_recheck4_prelude_narrow_sep_wrong_column_blocks` (prelude `Rev 2. ` / `## Sites `, 3-cell separators `---`, `-`, colons, ragged / empty-Note / two-ragged / full middle rows, 5 markers; "The Depot has 14 vans" blocks).
- Full backend suite on the final tree: 8662 passed, 1 skipped, 46 xfailed, 0 failed.
