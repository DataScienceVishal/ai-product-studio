# NEXT: T-347 round 2 (reviewer CHANGES, reviews/T-347-review.md)

State: branch p/sme-council-tender-drafting/T-347, code at 0e12c68f, review 15cf2115. Goal met and tighten-only (T-304-r1 145 rows: 0 block->export, m04/f03/r3x-24/r2-20 now block; T-293e 0 diffs; full suite 10094 pass 0 fail). Not merged because of new honest false blocks.

Fix in round 2 (claimcheck.py `_t_pair_backs` area):
1. `_T_FUT` (~:3206, used ~:3241) matches noun senses (planning, scheduled, pipeline, targets, budget) inside the metric's own label. Strip the claim's own metric words from the span before matching. Add the reviewer's 5 honest council rows (e.g. "Planning applications decided rose from 950 in 2023 to 1,200 in 2024.") as export tests.
2. Metric binding (~:3267) uses `any(...)`: one shared word passes. Require all claim metric content words; an extra qualifier on the earlier label ("Repairs reported" vs "Repairs completed", "Missed collections" vs "Collections") means a different metric. Reviewer's 16 fresh variants in reviews/T-347-variants.py: 4 still export.
3. "by <year>" (~:3249): drop `y > max(others)`; use `y >= now_year`, with now_year passed in so tests pin it. Honest "£2.97m by 2024" must export.
4. Plan leaks via the untouched "quote states the trend itself" route ("rising to 14 by 2027", "should reach ... in 2027"): apply the same future check there, or log as a follow-up if it widens scope.
Bar: attack scripts 0 block->export vs main; reviewer variants all block; honest council rows export; full suite green on the exact tree; reviewer re-check 1; then merge (rebase on main, suite on merged tree).
