# NEXT T-324 (drafter fix attempt 2: draft:v5)

Pre-registered BEFORE any live call (run 998e, 2026-12-04T07:40Z):
- Set: eval/probes/T-324/items.json (DS19-DS36), written blind by qa (no prompt seen). Spent after ONE live run. Disclosure: the Studio Lead read the qa summary (scope-widening types per item) before applying review C1 to rule A; C1 came from the T-323 failure (5 vs 10 miles), not from the T-324 items.
- Run: v2 and v5, k=2 each, same items, tags t9-v2-t324 / t9-v5-t324 (phase T9, group tuning_v4, cap 0.39, 0.1464 already spent).
- Freeze rule (same as T-323): v5 freezes only if on BOTH repeats it beats both v2 repeats on a8 marker rate on traps and sub-part coverage, and is no worse on scope fidelity and must_not_claim hits. A tie is not a win.
- If v5 fails: stop prompt tuning for the demo (DECISIONS 07:32Z); the demo uses v2 with the L4 drafter limits disclosed.
- If v5 passes: dated EVAL.md amendment, DRAFT_SPEC v2 -> v5 freeze on a reviewed branch, then the L5 scored rerun, which needs Q-22.

Budget (reviewed with the branch): scored_l4 0.67 -> 0.58 (spent 0.5721, finished) and tuning_v4 0.30 -> 0.39; total 6.00 unchanged; ledger APPROVED_GROUPS matched.

## Result (run 998e, 2026-12-04T08:00Z): v5 NOT frozen
- 72/72 calls, 0 failed, $0.1685 (tuning_v4 spent 0.3149 of 0.39). Report: eval/results/t323/report-t324.json (report.json kept as the T-323 report).
- marker rate on traps v2 0.50/0.833, v5 0.667/0.75; sub-part coverage v2 0.806/0.871, v5 0.839/0.839; scope fidelity v2 0.722/0.778, v5 0.722/0.722; must_not_claim 0.
- Reviewer live check PASS (reviews/T-324-live-check.md): hand counts match; by-meaning re-score still DO NOT FREEZE; v2 rep spread 0.33 vs gap +0.04 = noise. Lesson: future sealed sets use short atomic support terms.
- Prompt tuning for the demo stopped; v5 stays INACTIVE; follow-up T-325 (disclose drafter limits, rely on checker + attestation). Q-22 withdrawn.
