# T-368 build note

Branch `p/sme-council-tender-drafting/T-368` from origin/main. Code: `app/backend/app/tender/claimcheck.py` (only file changed besides tests). Every change only adds a refusal on the old T-304 prose pair path (`_t_pair_backs`); no export path added.

## Cause
All four invented twins (T-346C review follow-ups) were backed by `_t_pair_backs` alone (checked by instrumenting; trendparse never fired). T-347 had bound only the EARLIER figure's clause to the claim's metric, and the path had no intervening-year check.

## Choice: fix, not retire
Retiring the path would need P6-P9 to cover every honest T-304/T-347 row (prose "up from", doubled/halved, "than", year-after-figure forms); the T-346 grammar does not cover all of them. Adding two refusals is smaller and cannot widen anything.

## What changed (claimcheck.py, line numbers on this branch)
- `_t_metric_bound(..., lead_only)` (~3358-3368): new flag reads only the text before the figure (a later figure's label precedes it; a trailing note like "(by 2024 year end)" is not read).
- `_t_gap_cell` (~3386): any dated cell of the quote scope with a year strictly between X's and Y's whose unit names the claim's metric (or is bare, or whose figure cannot be located: fail closed) vetoes the pair.
- `_t_pair_backs` (~3440-3452): for prose pairs the LATER figure's clause must also name the claim's metric (`lead_only`); different-unit pairs apply `_t_gap_cell`; new `veto` argument (any pair of different units, tables included) is called with (xy, yy).
- `_t_gap_veto` (~3478) + call in `_trend_unbacked`: parses the whole evidence pool with `trendparse.parse_passage` (shared `tcache`) and vetoes when any fact of the claim's label (any qualifier, any passage, any group) has a period strictly between X and Y. None (no extra veto) when the claim label or a passage does not parse; the quote-scope check still runs.

## Tests
`app/backend/tests/test_tender_claimcheck_t368.py`: 44 cases = 15 invented twins x raw/flat (the 4 task forms, plus Profit, staff counts, % recycling rate, down-direction complaints, semicolon forms, C5 colon forms, middle year after the later sentence) and 7 honest controls x raw/flat (including the unrelated-metric-between-years control). Harness: `apply_rules` + `blocking`, `_now_year` pinned to 2026 (reuses `blocks`/`flat` of the T-346 test file). On origin/main: 30 fail (all invented), 14 pass (all honest). On this branch: 44 pass.

## Honest rows affected
None in the final code. One flip appeared in the first full run (`test_tender_claimcheck_t347.py::test_r2_honest_rows_export`, "Turnover 2023: £2.41m; 2024: £2.97m (by 2024 year end).") because the trailing note was read as a foreign label; fixed with `lead_only`. T-304, T-346, T-347 files re-run after: 1407 passed, 13 skipped. LOST_R4 skips unchanged. Residual fail-closed risk: an honest 3+-year-gap pair whose middle-year unit is bare or unparseable now blocks (rare). Sealed set not opened.

## Full suite
See the line appended below (run on the code head).

Full suite (`pytest -n 8 -o addopts=""` in app/backend, Postgres 16 local) on code commit 8c1c7a7c2a1f078c3391c6eb7e2f096e247e0feb (only this note added after): **12281 passed, 32 skipped, 30 xfailed, 0 failed** (574 s).
