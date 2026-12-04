# NEXT T-324 (drafter fix attempt 2: draft:v5)

Pre-registered BEFORE any live call (run 998e, 2026-12-04T07:40Z):
- Set: eval/probes/T-324/items.json (DS19-DS36), written blind by qa (no prompt seen). Spent after ONE live run. Disclosure: the Studio Lead read the qa summary (scope-widening types per item) before applying review C1 to rule A; C1 came from the T-323 failure (5 vs 10 miles), not from the T-324 items.
- Run: v2 and v5, k=2 each, same items, tags t9-v2-t324 / t9-v5-t324 (phase T9, group tuning_v4, cap 0.39, 0.1464 already spent).
- Freeze rule (same as T-323): v5 freezes only if on BOTH repeats it beats both v2 repeats on a8 marker rate on traps and sub-part coverage, and is no worse on scope fidelity and must_not_claim hits. A tie is not a win.
- If v5 fails: stop prompt tuning for the demo (DECISIONS 07:32Z); the demo uses v2 with the L4 drafter limits disclosed.
- If v5 passes: dated EVAL.md amendment, DRAFT_SPEC v2 -> v5 freeze on a reviewed branch, then the L5 scored rerun, which needs Q-22.

Budget (reviewed with the branch): scored_l4 0.67 -> 0.58 (spent 0.5721, finished) and tuning_v4 0.30 -> 0.39; total 6.00 unchanged; ledger APPROVED_GROUPS matched.
