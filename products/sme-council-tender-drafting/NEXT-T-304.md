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

## Round 3 state (code + tests commit f59584a3, this note after)
Done (no scope cut): allow-lists in claimcheck.py. (1) `_t_nonactual`: broad qualifier lexicon (forecast, f/c, projected, target, budget, plan, est, estimate, expected, anticipated, proposed, provisional, indicative, intended, scheduled, predicted, aim, goal, ambition, hope, outlook, should/would/will, subject, stretch, 2026E-style suffix) within 5 tokens before / 6 after a figure, inside its clause; applied to prose figures and to table rows (label and cells). (2) Undated Y pairs only before end of text, '.', ';', ')' or in "Y (YYYY: X)"; comma no longer allowed. (3) Tables: header state resets at every row with no money/percent/count cell (any label-only header, Q1, Unit A, Zone 1) and a new year header replaces the old; only all-year-cell rows carry years; row label content words (generic words total/number/count/amount/overall/average/annual/council and trend verbs dropped) must all be in the claim, and there must be at least one.
Measured: attack script (now 73 rows incl. 14 new r3-NN) vs c4a88acc: 0 INV block->export; HON 8/9 export (r2-17 still blocks, known); T-293e 187 rows 0 diffs vs main; full suite 10005 passed, 2 skipped, 50 xfailed.
Not re-measured: the 750-row scratchpad grid (74 recoveries) was lost with the scratchpad; honest recoveries are covered by the t304 honest tests (all pass).
Known leftovers (export on c4a88acc/main too): m04, f03, f07 "(2026: X)" later-year compare, EDGE p06, r2-20, "70 staff in 2023 and 82 in 2024".

## Round 4 state (scope cut applied; ready for reviewer re-check 4)
Code commit 7fec2121 (code 7fec2121 holds claimcheck.py change from the r4 code commit plus tests). Done per the planned scope cut:
- C1 prose-pair recovery removed entirely (nothing recovers vs c4a88acc for "X in 2023 and Y in 2024").
- C3 "Y (YYYY: X)": only when year < current year, the whole sentence has only figures, years, function words and the claim's own content words (allow-list), and no qualifier/footnote marker (*, dagger, note, see, restated, ...) or non-actual word follows in the passage or sits in the sentence.
- C2 year-column tables: header cells (after the label) must all be years <= current year, distinct; a blank or non-table line ends the table (the row split no longer eats newlines, so no header carry-over); row label content words == claim content words (whole words, singular/plural fold only); label has no marker or digit; no qualifier word or * dagger anywhere in the table; the next non-blank line after the table must not mention a year, qualifier or marker; used data cells must be bare figures; row length must equal header length.
Measured: attack script (107 rows) vs c4a88acc: 0 INV block->export. T-293e (187 rows): output byte-identical to main, 0 diffs. Full suite 10038 passed, 14 skipped, 50 xfailed (-n 4).
Honest recoveries kept: "Turnover £2.97m (2023: £2.41m)." (+ trailing unrelated sentence), year-column tables (t01, t13, t14 FY header flat, singular/plural labels). Attack HON rows exporting: 6 of 9 shown (p08 colon form, p10, t01, t13, t14, r2-18).
Honest recoveries lost (block again, as c4a88acc; tests in LOST_R4 / test_r4_lost_recoveries_block): all prose pairs ("in 2023 and ... in 2024", "Turnover: £2.41m in 2023, £2.97m in 2024", "2023 58%, 2024 64%"), "Y in 2024 (2023: X)", "Y (2024) and X (2023)", undated "X in 2023 and Y.", table with claim wording broader than label ("Missed bin collections" vs "Missed collections").
Note r3x-24 exports on c4a88acc and main too (known leftover, not in the block tests).
Ready for reviewer re-check 4.
