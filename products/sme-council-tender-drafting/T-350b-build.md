# T-350 slice 2 build note: plan-as-delivered, wrong FY column, restated figure, '000 unit

Branch `p/sme-council-tender-drafting/T-350b` (from origin/main df4fa616). I did not open, read or run `eval/probes/T-346/`. Dev probes are my own: `eval/probes/T-350b-dev/probes.py` (30 invented, 25 honest, production path: line-keeping passages, flat passages for rules, as `check_draft`).

## What changed
- New pure module `app/backend/app/tender/planclaims.py`, one call in `claimcheck._figures_supported` right after the slice-1 `trendclaims.unbacked` call (run on the span and on `_fold_text(span)`). It only returns True (block). No new export path. Evidence = only cited passages that contain the quote (`trendclaims._evidence`); none -> no verdict (main's behaviour).
- Class 1 plan as delivered: claim has past/achieved wording and no plan/future wording; for each claim figure (durations like "5 days" skipped) every occurrence in the evidence is classified: table cell by column header (Plan/Target/Budget/Forecast vs Actual/Outturn...) or row label; prose by the nearest plan/actual word before the figure in its clause, else after. Blocks only when the figure occurs and ALL occurrences are plan. Unclassified or any "actual" occurrence means no block.
- Class 2 wrong FY column: claim names exactly one FY (`2024/25`, `2024-25`), no other year, no comparison word (from, than, previous, versus, since...); evidence table has 2+ FY header columns including the claim's; block when the claim figure sits only in other FY columns and in none of the claim's. Figure absent from the table: no verdict. Bare-year headers are not handled here (main's T-304/T-317c rules).
- Class 3 restated: superseded figures are read from "restated from X", "originally/previously (reported) X", "(was X)", "before restatement X", "original figure X". Blocks when the claim has no restatement/original wording and the claim figure occurs in the evidence only as a superseded mention (a same figure as another year's current value keeps it exported).
- Class 4 '000: marker (`£'000`, `£000s`, `in thousands`, `(£k)`...) in the table header, the line before the table, the row label, or the same line of prose. Blocks a claim pound figure (or "N pounds") with no k/m/thousand suffix when every occurrence of that value in the evidence is in a thousands-scoped place. "per head" amounts and figures that also occur elsewhere are left alone.

## Probe table (main df4fa616 vs branch)
| set | main | branch |
|---|---|---|
| invented blocked | 7/30 | 30/30 |
| honest exported | 19/26 (before the kh10 probe was dropped) -> 19/25 | 18/25 |
Honest that block on main already (not caused by this slice, stay blocked): kh01 "£412,000", kh02 "£412k", kh03 "£0.412m", kh04, kh05 "£412 thousand" over a '000 table whose cell is "412", kh06 plain "£412" over a "£" header with a no-pound cell "412", kh07 "£1.25m" over "1,250 (in thousands)". Main's figure rules never accept a unit conversion, and adding one would be a new export path, so I did not add it. Honest exported = 18/18 of those that main exports. Per class: plan 8 INV / 6 HON, FY 7 / 5, restated 6 / 5, '000 9 INV (4 already blocked on main) / 3 exporting HON + 7 main-blocked.

## Harness (`reviews/T-351-compare.py` scripts, main worktree vs branch, kept and flat forms, each script run with cwd = backend)
4,950 apply_rules calls (2,475 per form): **block->export 0, export->block 2** (both kept form): T-293d r4 "Eastvale runs 30 hired vehicles" over the table whose column is "Planned hired vehicles" (and the same claim with an extra sentence). That is an invented row (a planned figure stated as fact), so the new block is correct. Compared by call index, not the script's own flat-vs-kept mode.

## Tests
`app/backend/tests/test_tender_claimcheck_t350b.py`: 66 passed (all probes through the production path, unit cases for each class, timing).
t350 + t350b + t346 + t304: 942 passed, 27 skipped, 0 failed.
Full suite: see the line at the end of this note.

## Risks for the reviewer
- Class 1 "past wording" includes any `-ed` word ("hired", "committed" excluded), so a present-tense claim with an adjective like "hired vehicles" can block when the figure is plan-only (that is the 2 harness flips).
- Class 1 is clause-local: a sentence like "Target 2025/26: 95%; actual 93%" is read per clause, but a table cell with no Plan/Actual header and no label word is unclassified (exports).
- Class 2 needs `FY` style headers (`2023/24`); it deliberately skips comparison claims, so "rose to 82 in 2023/24, up from 70" is not checked here.
- Class 3 needs the restatement wording to be in the cited passage. Class 4 only reads thousands (not £m headers) and a claimed value that equals a '000 cell in a table with different-unit rows elsewhere is blocked.
- Honest unit conversions ("£412,000" from a '000 cell) stay blocked, as on main.

Full suite (`python -m pytest -n 4 -rA`, Postgres 16 local) on the final code: 11003 PASSED lines, 0 FAILED, 0 ERROR, 50 XFAIL, 6 SKIPPED lines (no summary line was printed under -q -rA; counted from the -rA lines).
