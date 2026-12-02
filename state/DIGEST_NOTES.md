# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- Run c58d (T-293, tender demo gate): slice T-293d went through reviewer re-checks 2 and 3. Both found ways a made-up figure could pass by naming the wrong table column; both are fixed on the branch, and the full suite is green (7976 passed). One more invented row (r3 row 29) must be blocked, then re-check 4 and the merge. No paid calls this run.
- Run a526 (T-293, tender demo gate): fixed the last row from re-check 3 and the 15 rows from re-check 4 (suite 8002 passed, 0 failed), but re-check 5 found 24 more ways a made-up figure slips through table reference codes. Decided to stop patching and use a strict rule: the claim must repeat the table's column name exactly. Next run builds it. No paid calls.
