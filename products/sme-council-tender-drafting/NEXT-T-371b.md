# NEXT: T-371b (run 63b0 hand-off, 2026-12-14T02:07Z)

State: branch head after e4395730. Reviewer CHANGES twice on the F3 sentence-tail rescue (C1, then C2: invented A1-A8 export that main blocks; see reviews/T-371b-review.md Re-check 1).

Decision (run 63b0, reversible): drop the F3 rescue. Failing the gate twice; a rare honest false block (H04) is the acceptable fail-closed side.

Do next:
1. Remove step 3a (sentence-tail rescue) and its helpers from app/backend/app/tender/labelpairs.py; keep F2 year-heading binding and nits S1/S2/S4.
2. Mark the H04 honest probes as strict xfail (like H11); keep T1-T7 and add A1-A9 (raw+flat) to the invented set — all must block.
3. Re-run labelpairs tests + full backend suite on the exact head; reviewer re-check 2 (F2-only); merge to main on PASS.
4. F3 H04/R-H05 stay open as low follow-ups on T-371 (R-H05 not reproducible; needs exact passage).
