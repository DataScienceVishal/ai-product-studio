# NEXT: T-483 (handed off by run d5e3, 2026-12-14)

Branch `p/sme-council-tender-drafting/T-483`, head 205f6ef0. Not merged.

## Done
- Digit-group separators (space, NBSP, thin, narrow NBSP, apostrophe, right quote) normalised in `_same_fig_other_role`; unparseable groupings fail closed (review suggestion 1).
- Comment fixed and continental pattern compiled at module level (suggestion 2); grid_c1 oracle tightened (suggestion 3); ambiguity pins in t483 (suggestion 4).
- C1 (stray comma before unit/digit, 168 leaks) fixed by `_STRAY_SEP_AFTER`; full suite on that app tree 15,016 passed, 0 failed.

## Left (reviews/T-483-review.md Re-check 1, C2)
1. `_STRAY_SEP_AFTER` allows no whitespace before the unit: `(excess £5, m)`, `5, m`, `£5,<NBSP>m`, `£5,<tab>m`, `£5,000, k` export (block on main). Reviewer's fix: `[,.]+(?:\d|\s*(?:m|k|bn|million)\b)`; check that honest `£5m, which ...` style tails don't newly block (448-row honest set).
2. Add those 5 tails x 24 opener/word combos as must-block rows in t483.
3. Targeted tests, full backend suite on the final code sha, reviewer re-check 2 (its 1,752 + 720-row probes), then merge.

Builders: work in your own git worktree; do not commit in the shared checkout.
