# T-347 build note: trend pair must share the claim's metric and be past

Branch `p/sme-council-tender-drafting/T-347` (from main 6eb17fa9). Change is tighten-only, in `app/backend/app/tender/claimcheck.py`.

## What changed
`_t_pair_backs` (the route that lets a trend claim "rose to X" export when the quote holds an earlier figure) got two extra conditions for prose pairs
(both figures in single-cell units; table rows are untouched because their label is in a separate cell). `_trend_unbacked` passes the claim's metric words
(content words before the trend word in its sentence, minus filler such as "our", "total", "rate").
1. Metric binding (`_t_metric_bound`): the clause holding the earlier figure (clauses split on `,` `;` and and/but/while/whereas/then) must contain a stem of
   a metric word, or be a bare continuation (only years, figures, filler). "Costs: £2.41m (2023). Turnover: £2.97m (2024)." fails; "Turnover 2023: £2.41m;
   2024: £2.97m." passes (earlier clause names Turnover; later is a continuation).
2. Future wording (`_t_future`): plan/aim/target/forecast/budget/expect/will/would/projected/going to/... in the clause span of either figure, or "by <year>"
   where year >= current year or later than every other year of the span, means no backing. Unlocatable figures fail closed.
Both can only `continue` past a candidate pair, so they only remove a backing. Why generic: no phrase list of attacks; the rule is "same metric label, past
tense", applied to every pair, so fresh variants of any metric or wording fall out of it. The sole word lists are the future vocabulary and the filler list.

## Measurements
1. m04, f03, r3x-24 now block. New tests `app/backend/tests/test_tender_claimcheck_t347.py`: 5 other-sentence, 6 plan, 5 other-label variants (block), 2 HON
   colon forms incl. p08 (export), 1 unit test of the route. 19 pass on branch; 16 of them fail on main (the 2 HON exports pass on both, plus one block variant that
   already blocked on main).
2. `reviews/T-304-r1-attack.py`, 145 rows: main 140 blocked, branch 144. Block->export: 0. Export->block: m04 (INV), f03 (INV), r3x-24 (INV), r2-20 "known
   leftover '2024 budget:'" (EDGE, a budget row; blocking is the safe side). No honest row newly blocks. p08 still exports.
3. `reviews/T-293e-attack.py`, 187 rows: main 173 blocked, branch 173, 0 flips either way.
4. Full suite on the committed tree (`python3 -m pytest -n 4 -rA -q`, Postgres 16 local): 10094 PASSED, 50 XFAIL (existing recorded xfails), 0 FAILED, 0 ERROR. The doubled -q (addopts has -q) hides the totals line, so counts come from the -rA summary lines.

## Known leftovers
- An honest pair where the earlier figure has its own different label ("In 2023 we made £2.41m. In 2024 turnover was £2.97m.") now blocks (cost, safe side).
- Many HON rows (p01, p10, t01, ...) already blocked on main; not touched, no recoveries added.
- "by <year>" depends on the current year (>= it counts as future); the other triggers are clock-free.
- Table pairs (width > 1) still have no metric binding; the year-column route keeps its T-304 rules.
