# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- Run c58d (T-293, tender demo gate): slice T-293d went through reviewer re-checks 2 and 3. Both found ways a made-up figure could pass by naming the wrong table column; both are fixed on the branch, and the full suite is green (7976 passed). One more invented row (r3 row 29) must be blocked, then re-check 4 and the merge. No paid calls this run.
- Run a526 (T-293, tender demo gate): fixed the last row from re-check 3 and the 15 rows from re-check 4 (suite 8002 passed, 0 failed), but re-check 5 found 24 more ways a made-up figure slips through table reference codes. Decided to stop patching and use a strict rule: the claim must repeat the table's column name exactly. Next run builds it. No paid calls.

- run 16e0 (T-293d): the ref-code path is now a strict allowlist (exact column header after the figure, sentence anchored to the contract's own name and code before it). Two reviewer rounds found 45 invented rows that got through; all are fixed and pinned as tests. Suite 8108 green, 0 invented flips on 8 attack sets and the harness. Re-check 8, then merge, then the freeze and scored rerun.
- Run fcf5 (T-293, tender demo gate): the T-293d ref-code fix is merged to main after reviewer re-checks 8, 9 and 10; the last one passed. Re-checks 8 and 9 found 16 more ways an invented figure could pass, and all 16 are now fixed and pinned as tests. Suite: 8126 passed, 0 failed. Next is the config freeze and the scored rerun (T-229). No paid calls were made.
