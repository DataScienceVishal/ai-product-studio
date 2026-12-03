# T-293v cap move review (reviewer, 2026-12-03)

Commit 1b48b1ea. PASS.
- Diff touches only eval/budget.json, eval/ledger.py and four test files; no app code.
- recording_l3 1.10 -> 1.00, sealed_m3 0.35 -> 0.45 in both config files; caps sum to exactly 6.00.
- Ledger settle rows: recording_l3 (L3R1+L3R2) $0.2046 of $1.00; sealed_m3 $0.261 of $0.45; total spent $4.79; no group over cap.
- Fixtures moved to the new cap with the same margins; nothing weakened. Four test files: 363 passed. Builder full suite: 8305 passed, 0 failed, 1 skipped, 16 xfailed.
- Nits (not blocking): notes say $0.204 (ledger $0.2046); stale comment test_tender_l3.py:27 "R1 alone (1.20) fits".
