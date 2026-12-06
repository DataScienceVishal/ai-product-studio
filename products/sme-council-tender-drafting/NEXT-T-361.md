# NEXT: T-361 (branch p/sme-council-tender-drafting/T-361)

State at run 14b0 end (2026-12-06 ~03:30Z): built (b1517add), reviewer **CHANGES** (reviews/T-361-review.md, 5d8fc219). Suite on branch 11662 pass / 0 failed. Do NOT merge yet.

Good: sealed T346-030/033/068 now block flat; reviewer's 7 fresh invented variants block raw/flat/chunk (main exports all 7 flat or chunked); linear time; no deny words. Fresh sealed set eval/probes/T-361 identical to main (0 regressions, 0 recoveries).

Fix before re-review (builder; do not read eval/probes/T-361 or T-346 attack sets):
1. Unreadable block over-fires on valid GFM tables (honest regressions H1-H4, H7, H10 in the review): read line-form tables per line (pad short rows, drop extra trailing empty cells), let the separator match without a final pipe, treat `\|` as an escaped pipe, and don't block a figure that the prose also backs. Keep "unreadable" only for genuinely ambiguous flat runs. Fix the test at test_tender_planclaims_t361.py:135 that pins a short line-form row as unreadable.
2. Flat header wider than the separator: send the run to unreadable, don't take the last N header cells (shifts columns, blocks honest claims).
3. Add the reviewer's H/I variants as tests (raw, flat, chunk_pages, \f). Full suite green on the exact tree, then reviewer re-check 1, re-run eval/probes/T-361 (Lead or reviewer only), merge.

Fresh-set flat leaks are out of scope here: L1 (bare-pipe table, no leading pipe or separator, the DOCX grammar: 5 rows) goes to T-363; L2 (colon-labelled `Label: value` lines: 3 rows) goes to T-365.
