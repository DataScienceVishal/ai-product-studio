# T-244 offline replay (no model call, no spend)

Changes: (1) neighbour-word test on the row/sentence figure fallback (`claimcheck._missing_in_context`, bare table-cell exemption `_bare_cell`); (2) full-count sibling clause in `partial_count_missing` (`_full_sibling`); (3) strict xfail for "Our fleet is all electric and Euro 6".

## Commands
- `PYTHONPATH=$PWD:$PWD/app/backend python3.13 -m eval.replay_sheet --rows` (before and after: byte-identical output).
- `eval.replay_checker` with RESULTS = eval/results/L3, as T-239 to T-243 (E4 and E2 on L3).

## Numbers
| Measure | Before | After |
|---|---|---|
| L2 A6c caught by rules alone (replay_sheet t242, S and F) | 15/28 | 15/28 |
| New flags on 72 L2 / 94 L3 qa-supported rows | 0 / 0 | 0 / 0 |
| L3 A6c | 6/6 | 6/6 |
| A6a (replay_checker L3) | 40/40 | 40/40 |
| E4 false-flag (L3) | 10/130 = 0.0769 | 10/130 = 0.0769 |
| replay_checker E2 L3 flags (scenario A and B) | 47 | 47 |

## Honest limits
- `replay_sheet` does not reach the figure fallback (0 calls to the new function), so it cannot show part (1). The figure change is measured by replay_checker (E2/E4 on L3) and by synthetic tests.
- A first version flagged 7 true claims on L3 E2 (S01 1.3, "Week -6 ... Week 0", E-16 table `| -6 | Contract kick-off ... |`): the number is a row label cell with no neighbour word. Fixed with the bare-cell exemption; the delta is then 0. A second existing-test failure (T-230 "95% are local suppliers" vs "95% of suppliers are local") and T-232 (a `94%` table cell, header "Complete" elsewhere) led to two more rules: function words (of, are, and, the, ...) are skipped when finding a neighbour, and a percentage that is a whole table cell is exempt like a bare number. Pound figures and figures in prose are never exempt.
- replay_checker on the default eval/results (not L3) uses sentinel quotes for rule-downgraded claims, so the whole passage is the scope; it shows extra figure flags there (E4 A 49 to 53 of 130, B 30 to 35) that are an artefact of the lost quote (all 32 distinct flagged calls carried a sentinel quote; no real quote reached the fallback). Not a measure of the rule.
- Part (1) is in-sample for the cell exemption (written after seeing the L3 week table). Cost: a figure written in a different order than the source ("vans: 12" for "12 vans") now flags; an unrelated verb next to the number ("We run 12 depots" against "We run 12 vans") still passes.
- Part (2): "All bin complaints were resolved" with the same evidence is still flagged (the "bin" word belongs to the partial clause only).
