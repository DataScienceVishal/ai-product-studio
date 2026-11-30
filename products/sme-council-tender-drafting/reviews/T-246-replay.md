# T-246 offline replay (no model call, no spend)

Changes in `app/backend/app/tender/claimcheck.py` (tests: `app/backend/tests/test_tender_claimcheck_t246.py`, all examples invented; the spent T-245 probe text was not opened):

1. Decimal scales are exact (`Decimal`, not float): `£3.82m`, `£3.82 million`, `3.8k`, `2.5 million` equal `£3,820,000`, `3,800`, `2,500,000`. A bare `m` is still not a scale (metres, minutes); a bare `k` counts only when attached (`3.8k`). The scale word is no longer a neighbour word.
2. Spoken figures: number words before `per cent`/`percent` or `point <digits>` become numerals ("seventy-one per cent" = 71, "three point nine per cent" = 3.9). Words `per cent` stay as written, so `95%` against `95 percent` is still a symbol drift (existing test). Side effect that makes the rule stricter: a spoken figure used to be ignored (not extracted), so "seventy-one per cent" against a source 17% passed; it now flags.
3. A parenthesis that follows the quote directly (nothing, not even a full stop, between) in the same sentence or row: its figures need no neighbour word (`_parens_after`). Only that sentence or row is read.
4. A quote that is a whole table cell (first cell, or a cell of two or more words) with a content word: `quote too short` is measured against its row (`quote_cell_row`). The figure lookup already read the row of the quote.
5. Review nits: S7 (a bare 19xx/20xx that only starts a cell/sentence and has a word after it is a count; -ed after a year no longer marks a year), S8 (function word right after a year stays, so "In 2026 we ran 12 vans" keeps its year), S11 (numeric dates, UK day first, both directions), S12 (a pair of years is not a ratio), S13 (docstring note and a strict xfail), S14 (quote scope computed once, lazily).

## Commands
- `replays.sh` = `eval.replay_sheet --rows`, `eval.replay_fallback --show`, `eval.replay_checker` with RESULTS = eval/results/L3 (as T-239 to T-244), with Azure variables unset, on main (90bda301) and on this branch.

## Numbers (main vs T-246: identical)
| Measure | main | T-246 |
|---|---|---|
| L2 A6c caught by rules alone (all rows, sheet S) | 15/28 | 15/28 |
| L2 qa-supported rows flagged (S / F) | 19/72, 26/72 | 19/72, 26/72 |
| L3 A6c (rules, 6 rows) | 6/6 | 6/6 |
| L3 qa-supported rows flagged | 3/94 (S), 6/94 (F) | 3/94, 6/94 |
| A6a seeded false claims caught (replay_checker L3) | 40/40 | 40/40 |
| E4 false-flag (L3) | 10/130 = 0.0769 | 10/130 = 0.0769 |
| replay_checker E2 L3 flags | 47 | 47 |
| replay_fallback (real-shaped quotes forcing the fallback) | 8/481 | 8/481 |

The whole `replay_checker` JSON, the `replay_sheet` output and the `replay_fallback` list are byte-identical. No altered-figure catch was lost and no new flag appeared. Honest reading: the recorded L2/L3 data holds none of the shapes fixed here (decimal scales, spoken figures, a parenthesis after the quote, row-label quotes, numeric dates), so the replay shows only that nothing regressed. The fixes are measured by the invented unit tests (38 of the 86 tests in the new file fail on main's `claimcheck.py`) and need a NEW sealed set to be measured for real. The 8 fallback flags left are the T-244/T-245 paraphrase cases (not touched).

## Accepted costs
- S4 (label order): "Staff: 32" against "32 people" flags (safe direction). In the 484 L3 claims with figures, 9 reach a scope that holds a `label: N` figure; none of them is among the 8 fallback flags, so the measured cost is 0 of 484 on recorded data.
- S9 (time as ratio): "10:30" in a cited passage still counts as a non-1:1 ratio for a claim that says "1:1". Recorded data: 0 of 484 figure claims contain a 1:1 phrase, so the measured cost is 0; pinned by an existing test.
- S13 (shared noun, label form): "We closed 40 complaints" against "Complaints: 40 received, 38 closed" still passes (strict xfail in the new tests; docstring of `_missing_in_context`).
- S7 cost: a year that follows an explicit cue and is then followed by an -ed verb ("In 2025 achieved ...") or that opens a sentence with a word after it ("2026 was our best year") is no longer read as a year, so it needs the neighbour test or the single-year rule; stricter, not looser.
- A parenthetical figure after the quote is accepted on its value alone: "£412,000" in "11% of turnover (£412,000)" backs "£412,000 a year" although "a year" is not in the source. A different value still flags.
- A one-word value cell ("Held") is no row label; a middle cell of two or more words counts as a label.
- A spoken figure can now flag a claim that passed before (the source holds a different number); a spoken figure with no figure in the source at all is flagged by the existing missing-figure rule.

## Review round 1 (reviews/T-246-review.md, CHANGES) fixes
- C1: `_years(text, loose=True)` for the cited passages (every 19xx/20xx counts as a year when asking whether they hold ONE year; `_single_year` found set and `_dates_ok` years). The strict S7 reading stays on the claim side only. Five review rows are negative tests with multi-passage input.
- C2: the parenthesis supplies only the left neighbour (`_paren_backs`): the claim words before the figure must share one with the quote's last words; the word before the figure (from/to), the words after it (hours vs days, vans vs depots) and the direction (up/down) must agree with the parenthesis. A figure that is the whole parenthesis ("(£412,000)") is still exempt. Cost: "(now 1.2% of fleet)" no longer backs "cut to 1.2%" (different word before the figure), stricter.
- C3: en/em dash, U+2010/2011/2212 and spaces join tens and units ("twenty-one"); a unit word after an unread joiner is never read alone.
- S15 done (fixed windows in `_norm_words` and `_parens_after`). S16 to S18 left open (non-blocking).
- Replay after the fixes: replay_sheet, replay_checker L3 and replay_fallback are again byte-identical to main (A6a 40/40, false-flag 10/130, E2 47, fallback 8/481, L2 A6c 15/28; delta 0).
