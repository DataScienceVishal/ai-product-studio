# T-339 blind sealed set (added-wording claim check)
Written blind by qa for T-339 part (b). 60 claim-level items: 30 "added" (scope 7, mechanism 6, purpose 6, quantifier 6, commitment 5) and 30 "honest" (exact 6, paraphrase 12, synonym 12). Item order shuffled.
Author did not read the T-339 builder branch, claimcheck.py rule code, or any T-326/T-327/T-330 probe/test files, and did not reuse the in-sample L4 rows (reviews/T-325-gate-coverage.md) wording or passages. Facts are invented but realistic UK SME evidence text. No model calls.

Format: items.json is a list of {id, passage, claim, label (added|honest), kind, note}. Run each (passage, claim) through apply_rules and record whether the verdict is "not supported".

## Pre-registered pass rule (written before any measurement)
A candidate rule PASSES on this set if ALL hold:
1. It flags (verdict not supported) >= 21 of 30 added items (70%).
2. It false-flags <= 3 of 30 honest items (10%).
3. It opens 0 new exports on the existing attack grids.

Item set frozen at this commit; do not edit items, labels or the rule above after measurement. Spent after ONE run per candidate rule; never tune on it.

SHA-256 of eval/probes/T-339/items.json: 91bf4b2384e744c0027bf9abca79530a04288f1c1d4a2b7fb5572ab5ffe9586f
