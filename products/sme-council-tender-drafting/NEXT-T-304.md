# NEXT: T-304 round 1 (reviewer CHANGES, reviews/T-304-review.md)

State: branch p/sme-council-tender-drafting/T-304, code 4ca173b6, review c527bd86. Full suite on 4ca173b6: 9915 pass, 0 fail (reviewer). No leaks: 0 invented block->export flips (T-293e 187 rows, reviewer's 147-row attack, builder's 2,592-row grid).

Round 1 must fix honest over-blocks (all exported on main):
- C1 `_t_pair_backs` prose-year branch (`elif ya:`) is dead: `_strip_years` runs before `_YEAR_AFTER.match`. Read years from unstripped text; accept year before or after the figure ("£2.41m in 2023 and £2.97m in 2024", "24 in 2023, 12 in 2024", "2023 58%, 2024 64%").
- C2 year-column tables (`| Metric | 2023 | 2024 |` and FY2023/FY2024 headers): pair cells in the same data row in column-year order.
- C3 UK accounts style "£2.97m (2023: £2.41m)": treat "(YYYY: X)" as X dated YYYY.
- Each with honest tests and wrong-direction tests that block. Rerun reviewer's 118 invented rows + T-293e 187: still 0 flips. Full suite on the final code commit.
Optional (reviewer suggestions): more single-figure verbs (ballooned, spiked, leapt, plunged, shrank, rise to/increase to...), metric-label check for prose pairs, "up to N in 2024" cap reading.
Then: reviewer re-check 1, then merge (state on main).
