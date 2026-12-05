# T-304 round 1 build note (fixes C1, C2, C3 of reviews/T-304-review.md)

Code: `app/backend/app/tender/claimcheck.py`, commit b67cb5d1. Tightening-only property kept: the new helpers only add BACKINGS for a trend word
(fewer blocks than the T-304 head 4ca173b6), never an export path that main did not already have (main exported all of these).

## Changes
- `_t_dated_figs` / `_t_dated_pair_ok` (C1, C3): read years from the RAW folded quote (the old branch read them after `_strip_years`, so it was dead).
  A figure is dated by a year straight before it ("2023 58%", "2023: £2.41m", "(2023: £2.41m)") or after it with in/during/for/of or brackets
  ("£2.41m in 2023", "£2.41m (2023)"). X and Y must be ADJACENT dated figures of the same unit class, with only connector words/punctuation between
  them (and, then, while, in, to, commas...). A metric noun, a full stop or semicolon between them blocks (keeps "Missed bins were 1.2% in 2024 and
  complaints were 4.1% in 2023" blocking). X year < Y year; Y undated is accepted when X is dated ("£2.97m (2023: £2.41m)"). Direction and doubled/halved
  ratio (12%) checked as before.
- `_t_table_pair_ok` (C2): year-column tables. A header row whose digit cells are all plain years ("2023", "FY2024", bold ok) sets column years; in each
  later data row, Y (the claim figure) under year b is backed by X under an earlier year a. Headers like "2024 forecast"/"restated" are not year columns.
  Handles real multi-line tables and flattened rows ("| | |"), and an empty first header cell lost by flattening (right-aligned shift).
- Hooked into `_trend_unbacked` as extra `or` backings next to `_t_pair_backs` (left unchanged).

## Tests (tests/test_tender_claimcheck_t304.py, +39)
18 honest rows export (prose fwd/rev/colon, "24 in 2023, 12 in 2024", "2023 58%, 2024 64%", "2023: x; 2024: y", "(2023: X)" with and without "in 2024",
"(2024) and (2023)", year-column table multi-line/flat/blank-corner/FY header, staff, down tables). 21 wrong-direction / wrong-ratio / wrong-order /
other-metric / forecast-header / single-figure rows block. File: 139 passed.

## Flip harness (scratchpad atk.py: 15 quote shapes x 50 claims = 750 rows, run on main, prev head 4ca173b6, this commit)
- block on main -> export here: **0** (0 invented flips).
- Honest rows (right direction, current figure, pair backed): 74. Blocked on prev head, **exported now: 74 recovered**, 0 honest still block.
- Rows newly blocked vs prev head: 0. All 74 recoveries are on quote shapes whose pair truly shows the stated direction; none on single/mixed/other-metric/forecast quotes.
- `reviews/T-293e-attack.py`, 187 rows, main vs branch: **0 differences**.
- The reviewer's 147-row attack script is not committed, so it could not be re-run verbatim; its INV shapes (single figure, wrong direction/ratio, different metric
  pairs, forecast/budget labels) are covered by the grid and the new blocking tests.

## Known leftovers (pre-existing on main and prev head, not regressions; reviewer S2/S3/S5)
- Different metrics in separate sentences ("Complaints were 4.1% in 2023. Missed bins were 1.2% in 2024.") still export: pair requires adjacency, so they actually
  do not pair here, but the claim is also not blocked by trend rules on main. Label-matching (S2) not done.
- Optional S1 verbs (ballooned, spiked...), "up to X in 2024" cap reading (S3) untouched. S4 contract change (single-figure "down to 4 hours" now blocks) is intended.

## Suite
`cd products/sme-council-tender-drafting/app/backend && /usr/bin/python3 -m pytest -q -n 4 -o addopts=""` on b67cb5d1: **9954 passed, 0 failed, 2 skipped, 50 xfailed** (493 s).

## Round 2 (re-check 1 CHANGES), code a66aa5d5
- R1-C1: `_t_dated_figs` marks a figure unusable (year -1) when forecast/projected/target/budget/plan/estimate/expected/goal words sit in the clause after it (up to the next non-year figure, 40 chars) or just before it; such figures never pair (f04-f06).
- R1-C2: an undated Y pairs only in "Y (YYYY: X)" or when only `.`/`,`/`;`/`)`/end follows it (f01, m02, m06).
- R1-C3: table row label must share a 5-letter word prefix with the claim (t08); a digitless row or a separator after data rows drops the year header (t10, t11); column shift only when the header's first cell is a year, i.e. a lost blank corner (t12).
- Tests: +15 in t304 file (11 block, 5 honest) = 154 in file.
- Reviewer attack `T-304-r1-attack.py` vs c4a88acc: INV rows block->export 0 (was 10); 6/6 HON export; EDGE p06/f07 export, t07 blocks. T-293e: 0 diffs vs main. 750-row grid: 0 block->export vs main, 74 honest recoveries vs c4a88acc kept, 0 new blocks.
- Full suite on a66aa5d5: 9969 passed, 0 failed, 2 skipped, 50 xfailed (549 s).
- Leftover (pre-existing on c4a88acc, not caused by r1): "Turnover 2023: £2.41m; 2024 budget: £2.97m." backs "Turnover rose to £2.97m" via the older `_t_pair_backs` path; m04 and f03 unchanged.
