# NEXT: T-462 (run 2dd9 hand-off, 2026-12-13T17:05Z)

Branch `p/sme-council-tender-drafting/T-462`, head f50f2d2f (+ this note).
- Round 1: reviewer CHANGES (reviews/T-462-review.md): M1 new fail-open (No chars / ™ inside a word split names), M2 quadratic `_cf_context`, S1-S4.
- Builder fixed M1, M2, S1, S2, S3, S4 in f50f2d2f. Full backend suite on that tree: 13818 passed, 73 skipped, 31 xfailed, 0 failed (builder-reported, see T-462-build.md).
- Next step: reviewer re-check 1 on f50f2d2f (verify the M1 probe list blocks, the `_CAPS_RUN` union at every call site never triggers less than main, timing is linear). On PASS: merge to main, rerun the full suite on the merged tree, push.
- Still open after merge (file as follow-up): L1 `_UC` range, L2 uncomposed combining marks, L5 `_CAPS_RUN` on unfolded text; S5 `Tesco<ZWSP>and` false block (fails closed); S6 evidence-side ™ as space.
