# T-304 build note (tender claim checker: invented trend words on a single figure; yearless/labelled rows behind a bare-year claim; tightening only)

Branch `p/sme-council-tender-drafting/T-304`, from main (T-344 merged). Code: `app/backend/app/tender/claimcheck.py`. Every new rule only returns "block"; no export path added.

## Changes
1. **A. `_trend_unbacked` (called in `_figures_supported`, after `_dates_ok`)**. `_trend_bound` finds trend words bound to the first non-year figure after them in the same clause (70-char window): rose/risen/grew/climbed/jumped/surged/soared/increased/rising..., fell/dropped/declined/decreased/reduced/falling..., doubled/tripled/trebled/quadrupled/halved, "went up/down", bare "up/down [to/by/at] X". The claim text is read folded (`_fold_text`, `_norm_odd`). A trend word is backed only if (a) the quote scope itself has a trend word of the same direction (same ratio word for doubled/halved) bound to the same figure ("rose to £2.97m"), or (b) `_t_pair_backs`: a second figure of the same unit class (£, %, bare) in the same table column from an EARLIER year row (year cells via `_quote_cells`, reusing `_holders`, `_prior_year_start`, `_year_keys`), or in the same prose unit dated as earlier ("up from X", "than X", "X in 2023" with an earlier year), shows the direction (X<Y up, X>Y down) and, for doubled/tripled/halved, the ratio within 12%. "by N%/£N" needs (a) (the quote must state the size with a direction). Skipped on purpose: "from X" figures (T-333/T-338 rules own them), noun/adjective uses (word after a determiner or preposition: "an increase in...", "the rising cost", "with reduced capacity", "growth plan"), phrasal verbs before bare up/down ("made up 82", "set up"), and "up to X" unless the clause has a metric lead ("turnover/staff/numbers (was) up to") or a year/"previous year" follows the figure ("up to £5m cover" stays a cap). Existing helpers `_prior_cmp_conflict` and the direction rules are untouched.
2. **B. `_year_cell_conflict` (called before `_year_row_conflict`)**. A claim with one bare year, a quote with table rows holding figures and either a row whose year cell is exactly that year (also "FY2024", "Year to 31 March 2024") or a labelled row ("2024 (H1)", "2024 budget"): a claim figure held only in rows with no exact-year cell (Forecast, Prior year, "25", a second yearless table, labelled rows) blocks. Header rows with no figure prove nothing (column-oriented tables still export).

## Tests
`app/backend/tests/test_tender_claimcheck_t304.py`: 100 tests (trend verbs x dates on a single row, variants incl. zero-width/bold, wrong direction/ratio against two-row and prose quotes, honest controls (two-row tables up/down, later row present, prose "up from", quote's own wording, doubled/halved with right ratio, plain non-trend claims, noun uses, "up to" cap, "made up"), linear-time test, item B attack rows r2-01/02/05/11, r3-19/20 and honest rows). On main: 38 of the 100 fail (the leaks); all pass here.

## Harness (own grid in the scratchpad, run on a main worktree and the branch, outputs diffed)
2,592 rows: 6 quote shapes (single row, two-row up table, two-row down table, three-row table, prose up-from, prose down-from) x 32 trend verb forms x 3 figures x 5 date forms (trend rows), plus 12 plain honest claims per quote. Ground truth computed per row.
- Invented trend rows that export on main and block on branch: **946**. Invented rows still blocking on both: 1,209. Invented rows still exporting on the branch: **0**.
- Honest trend rows (right direction, figure of the later row, no ratio): 294 export on both, 71 block on both (FY-wording "in the year to 31 March 2024" with no FY header; pre-existing on main), **newly blocked 0**.
- Plain honest non-trend rows (36 per...12 claims x 6 quotes, incl. noun uses, "up to £2.97m cover", "made up"): **newly blocked 0**.
- `reviews/T-293e-attack.py` (187 rows) main vs branch: **0 flips**. Its FY-worded r2-07/r2-08 already block on main (FY header rules); the leak is the bare-year twin, which the grid and tests cover.
- Item B probe (8 invented rows r2-01/02/05/11, r3-19/20 and variants, bare year): all export on main, all block here. Honest probes (single row, two rows, FY2024 cell, "Year to 31 March 2024" cell, column-oriented table, year column) 0 newly blocked. Over-block: honest "2024 (restated)" row now blocks (fail-closed, as S7 asks).

## Not done / leftovers
- r3-17 ("and every year since") and r3-22 (fractions: "half of turnover") out of scope, untouched.
- "Staff up to 82" with no year after and no metric lead is read as a cap, so it exports; with a metric lead it blocks.
- Same-prose-sentence pairs of two different metrics ("turnover £2.97m, profit £0.4m ... rose to £2.97m") need X dated as earlier, but the metric label of X is not checked (same unit class only). Table pairs use the same column.
- Trend wording not covered: nouns ("a rise to £X"), "growth of 12%", "increase of", "threefold", "up by half", "more than doubled by".
- A trend word whose figure is more than 70 characters away or after a "from" is left to the other rules.
- "by N%" backed by two figures whose change equals N is not accepted (needs the quote to state it).
- B: the second table's rows are judged by the exact-year cell only; claims for FY-slash years ("2024/25") are not touched.
- No ReDoS: `_T_WORD` is a plain alternation, each hit scans a 70-character window; pair search is capped (50 holders x 400 cells x 12 figures); long-input timing test (0.3 s).

## Suite
Command: `cd products/sme-council-tender-drafting/app/backend && /usr/bin/python3 -m pytest -q -n 4 -o addopts=""` (scripts/test-env.sh, local Postgres 16).
Result: SEE_BELOW
