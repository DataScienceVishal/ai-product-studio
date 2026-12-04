# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- run 11ab (19:58Z): Tender drafting T-318 merged. Closed the gap security found after T-316: if the AI checker skips a sentence holding a worded fact ('twenty staff', 'rated Outstanding by Ofsted', 'we hold ...'), it now stays blocked rather than being signable as opinion (23 of 23 attack sentences fixed). Honest drafts unaffected on the T-315 replay (0 hard blocks, 15/15 invented caught). Reviewer and security PASS, 8861 tests green. Next: T-317 then the frozen scored rerun.
- run 6985 (21:05Z): Tender drafting T-317 (fixing 3 honest false flags) built and tested green, but both gates said CHANGES: the relaxations let 13 invented claims through in new attack grids. Not merged; safety kept. Next attempt splits the fixes, safest one first (plan on the branch). Demo bar unaffected.

- run 891f (21:20-22:05Z): T-317 step 1 (S315-04 honest false flag in table column check) retried alone; reviewer and security both found invented claims it would let through ("All 16 completed conflict management and chainsaw training"). Dropped for good; the honest false flag stays. Found a real leak already on main: "16 haven't completed" exports against a 16/16 row, now T-320 (medium).

- run 6d70 (00:40Z): T-311 merged. The tender claim checker's year detection is now linear: on a 30 KB span it takes 13 ms instead of 6-12 s, and no rule result changes (reviewer ran about 49M differential probes with 0 mismatches). Security found more slow paths for very long adversarial drafts (about 41 s on a 30 KB span); they are logged as T-321 (medium).
