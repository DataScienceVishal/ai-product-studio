# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- run 11ab (19:58Z): Tender drafting T-318 merged. Closed the gap security found after T-316: if the AI checker skips a sentence holding a worded fact ('twenty staff', 'rated Outstanding by Ofsted', 'we hold ...'), it now stays blocked rather than being signable as opinion (23 of 23 attack sentences fixed). Honest drafts unaffected on the T-315 replay (0 hard blocks, 15/15 invented caught). Reviewer and security PASS, 8861 tests green. Next: T-317 then the frozen scored rerun.
- run 6985 (21:05Z): Tender drafting T-317 (fixing 3 honest false flags) built and tested green, but both gates said CHANGES: the relaxations let 13 invented claims through in new attack grids. Not merged; safety kept. Next attempt splits the fixes, safest one first (plan on the branch). Demo bar unaffected.
