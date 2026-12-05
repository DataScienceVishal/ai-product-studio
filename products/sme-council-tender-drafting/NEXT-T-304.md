# NEXT: T-304 round 3 (re-check 2 CHANGES, reviews/T-304-review.md "Re-check 2")

State: branch p/sme-council-tender-drafting/T-304. Code a66aa5d5 (round 2), review f80cbb20. Full suite on a66aa5d5: 9969 pass, 0 fail. T-293e 187 rows: 0 diffs vs main. Honest recoveries (C1-C3) all hold; the reviewer's original 39 attack rows are clean.

Problem: rounds 1-2 patched literal examples, so the reviewer's 16 fresh variants find 11 invented rows that block on c4a88acc and export here. Round 3 must close the SHAPES. Switch from deny-lists to allow-lists:
- Undated current figure Y: pair it only if Y is followed by end of text, '.', ';' or ')', or is in the "Y (YYYY: X)" shape. Anything else, including ", which ...", blocks.
- Dated figure: count a year only if no non-actual qualifier sits within ~4 tokens on either side or in the table row label/column header. Use a broad lexicon (forecast, projected, projection, target, budget(ed), plan(ned), estimate(d), est., expected, anticipated, proposed, aim, goal, ambition, hope, outlook, f/c, E suffix like 2026E).
- Table label check: ignore generic words (total, number, no., count, amount, value, figure, overall, all, annual) when matching the row label to the claim metric; require a content-word match.
- Table year header: reset the header state at every new header row (any row followed by a |---| separator, or the first row after a blank/non-table line). Only a header whose cells are years carries years.
- Add each of the reviewer's 16 fresh variants (reviews/T-304-r1-attack.py, now 59 rows) as block tests, plus 2-3 new variants of each shape. Keep honest 6/6 and the 74 grid recoveries.
Bar: attack script 0 invented block->export against c4a88acc (all 59 rows plus new variants); T-293e 0 diffs vs main; full suite green on the final code commit. Then reviewer re-check 3, then merge to main (rebase onto main, full suite on the merged tree).
Follow-ups (export on c4a88acc/main too, not blockers; raise as a new task at merge): "Turnover 2023: £2.41m; 2024 budget: £2.97m." (older _t_pair_backs path), m04 metric-label gap, f03 plan read as past rise; honest "70 staff in 2023 and 82 in 2024" blocks.
If round 3 still fails re-check, cut scope: ship only C3 "(YYYY: X)" and C2 year-column tables with strict allow-lists, and drop the C1 prose-pair recovery.
