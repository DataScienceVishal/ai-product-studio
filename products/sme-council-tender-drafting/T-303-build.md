# T-303 build note: table figure must match its column's metric

Branch `p/sme-council-tender-drafting/T-303` (from main 8e01beb9). Tighten-only, in `app/backend/app/tender/claimcheck.py`.

## What changed
`_column_fit` (T-293d C1, used by `_counts_ok_in`) compared the words beside a claim figure with the figure's column header, but it fail-opened ("the
claim names no column") whenever the claim named a metric that no header carried, and `_counts_ok_in` never ran it for pound figures at all.
1. New branch: no header shares a stem with the claim and the claim has a metric noun (`_metric_stems`: up to two raw words each side of the figure
   inside its clause, minus stop words, filler, time words, months, irregular verbs and -ed/-ing forms) that neither the figure's own column header
   nor the row's other text cells (row label) carry -> `wrong` -> the claim is unsupported. No metric noun -> old behaviour (fail open).
2. Header/claim comparison now goes through `_syn_expand`, a small equivalence map (staff/employees/headcount/people/workforce, turnover/revenue/
   sales/income, profit/surplus/earnings, cost/expense/spend, budget, contract(s), customer(s)/client(s)) so honest synonyms do not over-block.
3. `_counts_ok_in` also calls `_wrong_column(..., pound=True)` for pound figures (`_pound_cell_hits` reads "£2.97m", "2.97", "£ 2.97 million"
   cells). Pound figures get the full column test: wrong column named (old rule) or unnamed foreign metric (new rule).
Only ever returns "block"; no path adds a backing. Generic: the rule is "the claim's metric noun must be in the column header or row label", not a
phrase list; the only word lists are filler/synonyms.

## Measurements
1. `tests/test_tender_claimcheck_t303.py`: 9 original rows (r1-28, r1-29, r2-04 each with FY alias, bare "in 2024", no year), 13 fresh column-swap
   variants (other metrics, header in first/last position, upper-case header), 8 honest exports (staff/employees/people/workforce, turnover/revenue,
   FY and metric-after-figure, upper-case header, row-label table), no-metric-noun keeps old behaviour. On main the bare-year and no-year rows and 11 of the
   swap variants export; all pass on the branch.
2. Attack harnesses main vs branch (all `reviews/*attack*.py`): block->export 0 everywhere. Export->block: T-293e-attack t-r4-01 and t-r4-06 (TWIN
   bare-year twins, invented figures from another table/column; blocking is correct). T-293e 187 rows: main 173 blocked, branch 175. T-304-r1 145 rows: 144/144, 0
   flips. T-293d (r1..r10 + base), T-316, T-317c, T-318, T-320: 0 flips. No HON row goes export->block.
3. Full suite on the committed code tree (`python3 -m pytest -n 4 -rA -q`, Postgres 16 local): 10145 PASSED, 50 XFAIL (existing recorded xfails), 0 FAILED, 0 test ERROR (lines starting "ERROR" in the log are captured app log records).

## Known leftovers
- Verb forms that are not -ed/-ing or in the irregular list ("We run 82 sites") count as metric nouns; an honest claim whose only words beside the figure are
  such a word, against a table whose header and row label do not carry it, now blocks (safe side).
- "We employed £2.97m" (an -ed verb as the only word) still exports; the column test sees no metric noun.
- Some honest rows already block on main (FY-alias rows without the header table in the cited passage, "Turnover | £2.97m | £3.41m" row-label table with a year in the claim); untouched.
- Only the two words either side of the figure are read; a metric noun further away is not seen.

## Round 2 (reviewer CHANGES, reviews/T-303-review.md)
1. Tighten-only restored: `_column_fit` compares the header with the claim's words literally again, exactly as main (`hs = {stem(h)} & cs`); `_syn_expand` is gone.
   Synonym families (`_SYN_WORDS`, `_families`) are consulted only in the new no-header-named branch, where they can only spare a figure. a01-a05 block again
   (tests `test_synonym_pair_columns_still_block`).
2. `_pound_cell_hits` is linear: the cell is stripped, a cell over 40 chars is not read, and a fullmatch on a short fixed pattern with no stacked `\s*`.
   Timing test: 5,000-space cell, two calls, under 0.2 s.
3. Narrower new rule: block only when the claim's metric noun is in a KNOWN family, the figure's own column header is in a DIFFERENT known family, and the
   row label does not carry the claim's family. Unknown nouns (team, carers, operatives, cleaners) and unknown headers (Fleet size, Sites) keep main's fail-open.
   Role nouns joined the staff family, and vehicle/fleet, depot/site/premises, order, project families were added so the foreign-header case still blocks.
   h09, h10, h11, h13, h14, h23 added as honest tests (`test_role_and_asset_nouns_export`).

Measurements: `reviews/T-303-attack.py` main vs branch: block->export 0; HON export->block 0; INV export->block a07, a09, a11, a12, a15, a16, a17, a18, a19.
Other harnesses: 0 block->export; export->block t-r4-01 (TWIN). The metric-word window stops at any digit (an early draft read "12 - 30 staff" as 12 staff and broke T-302 tests).
Test file: 46 pass. Full suite: see the line below.
Full suite on the committed tree (round 2): 10157 PASSED, 50 XFAIL, 0 FAILED.
