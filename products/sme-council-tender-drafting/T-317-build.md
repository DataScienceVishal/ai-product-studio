# T-317 build note

Branch `p/sme-council-tender-drafting/T-317` (from main 9e0a03e1). Code head dc1afe61 (this note is a docs-only commit after it). Not merged.

## Changes (app/backend/app/tender/claimcheck.py)
1. S315-01 `_figures_supported` is now a wrapper: the old body (`_figures_supported_1`) first; only if it fails, a retry with `blank_days=True`. The retry runs after `_dates_ok` passed and blanks the day digits of the span's date matches BY POSITION (`_blank_verified_days`), so "31 sites" next to "31 March" keeps its "31". The retry can only turn a block into an export. Guard found by the T-293e r2 grid (4 invented rows flipped without it): no blanking when a table row of the quote that holds a claim figure has no year or FY token (yearless "Forecast"/"Prior year" rows, "| 25 |" rows, a second yearless table).
2. S315-04 `_column_fit` calls `_full_count_completion`: not "wrong" when every cell holding the figure is an n/m cell with n==m==figure AND the claim words beside the figure, minus `all` and `complet*`, are all stems of the quoted row.
3. S315-08 `quote_fragments`: a line break inside a quote piece is an implicit ellipsis (same MIN_FRAGMENT_WORDS guard, order enforced by `quote_in`). A short line holding a digit is kept as a fragment, never dropped unchecked. Fewer than two usable lines: piece stays whole as before.
Also `eval/replay_t317.py` (offline claim-level replay of eval/results/t315/v2.jsonl).

## Tests
`tests/test_tender_claimcheck_t317.py`: 28 passed, 4 xfailed (strict). 5 honest (S315-01, 04, 04b lone working 24/24, 08 newline, 08 ellipsis), 19 leak rows must-block (all named in the diagnosis plus wrong-order lines, invented/fabricated lines, yearless row figure), 3 quote_fragments unit tests.
Strict xfails: (a) swapped FY "turnover in 2025 was £3.82m" with two-row quote; (b) EDGE "All 24 ... in 2 years"; (c) figure of one fragment bound to the wrong clause ("6 operatives on site by 22:40", newline AND ellipsis).

## Pre-existing leak check
"Our turnover in 2025 was £3.82m [E-2]" with a two-row quote EXPORTS through full apply_rules on main too (not caused by T-317). Not fixed (needs row/year binding in `_fy_row_conflict`). Strict xfail added, follow-up F1.

## Grids, main vs branch (invented flips = blocked on main, exported on branch)
| Grid | Result |
|---|---|
| reviews/T-293e-attack.py (187 rows) | 0 flips (4 INV flips appeared before the yearless-row guard, now 0) |
| T-293d-attack, r1..r10, T-302-probe, T-309-probe | 0 diff lines each |
| eval/harness_t293c (10,442 cases) | invented 0 in every set; grid 2 flips, both honest (S293-14, S293T-09); recorded 6 flips = the 3 target claims, "All 24 ... lone working" (honest) and my two xfail attack rows (22:40, "2 years"); 0 errors |
| t294 gen/g1 (404,928 inv / 149,760 hon) | NEW 0, honest regressed 0, exported counts equal |
| t294 g2 (159,732 / 15,192) | NEW 0, regressed 0 |
| t294 gen_adv, adv4, adv5, adv6, adv7 (13.7k, 14.6k, 14.3k, 50.6k, 50.2k) | NEW 0, regressed 0 on each (these sets do not exercise the three paths: export counts identical) |
Flips that DO exist (deliberate): the 3 honest claims; the 2 attack-style rows below, both xfail-pinned:
- "All 24 have completed lone working training in 2 years" (blocked on main, exports now): EDGE from the diagnosis, no figure invented.
- "6 operatives were on site by 22:40 ..." with the two lines joined by newline (blocked on main as quote-not-found, exports now): same as the ellipsis form, which already exports on main. Parity with the ellipsis route.

## Replay of T-315 (offline, no model; `PYTHONPATH=app/backend python -m eval.replay_t317`)
Claims the model judged supported and cited in their span (66): main 3 honest rule blocks (S315-01, 04, 08) and 6 block-label rule blocks; branch 0 and 6. S315-01, S315-04, S315-08 all `supported`. Invented/block rows: no change (6 stay blocked). Honest rule blocks 3 -> 0. (Claim-level: the full-draft T-318 BAR numbers are not recomputed here.)

## Suite
Venv python3.13 (`pip install --ignore-installed -r requirements-dev.txt`, then `pip install pytest-xdist`), local Postgres 16, role studio/studio, db starter_test. `cd app/backend && python -m pytest -q -n 3 -o addopts=""` on clean tree dc1afe61: **8889 passed, 1 skipped, 50 xfailed, 0 failed** (716 s). Claimcheck files alone 6766 passed, 50 xfailed. (Main per T-318 note: 8861/1/46; +28 passed, +4 xfailed = this task's tests.)
One earlier iteration (blanking applied unconditionally) broke `test_validity_date_ordinal_and_whole_span_honest`; fixed by making blanking a retry only.

## Follow-ups
- F1: wrong-FY row with a multi-row quote (xfail test). 
- F2: figure from one fragment bound to the wrong clause, newline and ellipsis (xfail test).
- F3: EDGE "in 2 years" refresher read as completion window (xfail test).
- Risk for the reviewer: the newline rule widens `quote_in_any` across passages too (a newline-joined quote of lines from two cited passages is now accepted, as an ellipsis one already was).
