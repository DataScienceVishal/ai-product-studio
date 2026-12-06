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
Round 1 line below; round 2 suite line is in the Round 2 section.

Full suite (`pytest -n 8 -o addopts=""` in app/backend, Postgres 16 local) on code commit 8c1c7a7c2a1f078c3391c6eb7e2f096e247e0feb (only this note added after): **12281 passed, 32 skipped, 30 xfailed, 0 failed** (574 s).

## Round 2 (review CHANGES, C1 to C3), code commit d05f40bb
- C1: `mw` in `_trend_unbacked` now comes from the trend own clause (`_T_CLAUSE.split(sentence)[-1]`, whole sentence only as a fallback when that clause has no content word). "..., and 2024 turnover rose" gives `[turnover]`.
- C2: `_t_metric_bound` (earlier and later figure) returns False when the label (clause text up to the figure) holds a content word that is not a metric stem, filler, trend verb, or a word the claim itself uses (`cw`; so "Restated 2023 turnover was ..." backing a claim that says it stays honest). Structural, no word list. The old previous-word-qualifier rule also skips words the claim uses.
- C3: `_t_gap_veto` no longer fails open. It (a) runs `_t_gap_cell` over the cells of EVERY pool passage, (b) uses trendparse facts of the claim label (or the claim metric stems when the claim is outside the T-346 grammar, such as the sealed `. [E-n].` form), (c) when a passage does not parse and the pool holds a table, refuses any pair with a year gap. Chosen over refusing every gap pair, which flipped honest h05/h08/h14/h15 in the sealed mark form.
- Tests (80 in the T-368 file now): v01, v06, v21, v25, x01, x06 (raw and flat), v23 and v26 in production and sealed mark forms, h09 and honest twins, other-metric and earlier-year second-passage controls.
- Reviewer variants (variants.json, variants2.json; raw/flat; production and sealed marks): every INV row blocks; every HON row exports except h10, which also blocks on main (pre-existing). t304, t346, t347, t368 files green. Sealed eval/probes/T-346 not opened.
- Full suite on code commit d05f40bbda0724945d2b00174319d61896c8700e (`pytest -n 8 -o addopts=""`, Postgres 16 local): **12317 passed, 32 skipped, 30 xfailed, 0 failed** (541 s).

## Round 3 (re-check 1 R1), code commit e2e82159
- Cause: `cwords` was every content word of the claim, applied to both figures' labels. Now `_t_claim_fig_words` maps each figure the claim states (other than the trend's own figure) to the content words of the claim clause holding it; `_t_pair_backs` takes that map and `_t_cw_for(cw, xft)` exempts a label word of the EARLIER evidence figure only when the claim attaches that word to that same figure ("Restated 2023 turnover was 2.41m"). The later figure's label (`lead_only` call) gets no exemption beyond the trend clause's own metric words. Generic, no word list.
- Tests (T-368 file, 108 now): w07, w08, w11 as block tests (raw/flat x production `[E-2].` / sealed `. [E-2].` marks) and 4 honest twins incl. the h09 form. w08 fixed too (no xfail).
- Targeted t368+t346+t304+t347: 1515 passed, 13 skipped, 0 failed.
- Full suite (`pytest -n 8 -o addopts=""`, Postgres 16 local) on e2e82159: **12345 passed, 32 skipped, 30 xfailed, 0 failed** (487 s).
- Sealed set and reviewer variants not re-run by the builder; reviewer re-check 2 pending.

## Round 4 (re-check 2 R2, R3, S4), code commit 1eff1feb
- R2: `_t_claim_fig_words` keeps only the words common to every clause that states the same figure value (f11, f02 now block).
- R3 (option a, Studio Lead): the earlier-figure exemption applies only to the module-level `_T_BASIS` list (restated, audited, unaudited, adjusted, underlying, reported, revised, provisional, final, statutory, preliminary, draft, published, certified, verified, estimated). Comment in code: f14/f05/f12 have the same structure as honest h09/T346-149, so only the word's meaning can separate them. f14, f05, f12 block; h09, h02, k01, T346-149 export.
- S4: clause cuts computed once, looked up with `bisect` (linear). Timing test at 800 figures (< 1 s; was 0.99 s, now milliseconds).
- Tests: f11, f14, f05, f12, f02 block (raw/flat x both mark forms) plus honest twins (k01, plain staff/vehicles repeated-figure forms) in the T-368 file. Reviewer v4.json via drv.py: all f01-f15 block, h02/h09/k01/k02 export (f16 out of scope; k03/k04 pre-existing recall blocks on main).
- Targeted t368+t346+t304+t347: 1548 passed, 13 skipped, 0 failed.
- Full suite on 1eff1feb: **12378 passed, 32 skipped, 30 xfailed, 0 failed** (487 s).
