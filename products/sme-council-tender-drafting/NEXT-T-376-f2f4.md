# NEXT: T-376 slice F2/F4/F5 (run 898e hand-off, 2026-12-11)

Branch head 6bdea0ed (code e1cc6f2f, full suite exit 0). Reviewer: CHANGES (reviews/T-376-f2f4-review.md, probe reviews/T-376-f2f4-review-probe.py: 10 honest rows main exports now block).

Do next (round 2):
1. C1 high: `_t301b_trade` (claimcheck.py ~1059/1066/1085) matches "trade" anywhere ("trade association" blocks honest fleet insurance). Match phrases only: motor trade, motor traders, road risks.
2. C2 high (~1134): the type clash runs over all same-date sentences; keep liability-vs-insurance across sentences but run the motor-trade check per sentence.
3. C3 medium (~1056): "about insurance" clause words lack insurer, underwriter, premium; table rows lose the "Policy | Insurer" header when split, so "| Motor fleet | Aviva | 31 March 2027 |" and "insurer Aviva, renewal date ..." block honest claims.
4. Re-run all five probe scripts (4 in T-376-f2f4-build.md + the review probe): 0 honest newly blocked vs main; then full suite -n 3 on the exact tree; reviewer re-check 1; merge.
F2 trigger gaps (plurals, underwritten, premium, 'security policy', 'covered by FORS') also export on main: follow-up, not merge blockers.
