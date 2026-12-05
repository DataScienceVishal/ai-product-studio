# NEXT: T-350 slice 1 round 3 (branch p/sme-council-tender-drafting/T-350)

Round 3 done (see T-350-build.md "Round 3"): reviewer must-fix 1-4 (multiplier pairs bound to claim years and "more than" >= k; unit-word dated prose and "FIG in YEAR (YEAR-1: FIG)"; all brackets of a sentence; verb forms) plus "in half an hour" no longer "halved". Tests: t350 + t346 + t304 = 853 passed, 27 skipped, 0 failed. Harness T-351-compare (2,475 calls): block->export 0, export->block 0.

NOT DONE: full backend suite on this head (lead runs it). Should-fix G6 (library/hub/yard nouns), G7 (twice what it was, half their level), G8 (combining marks), S1 bracket follow-up; low G4, G9, G10. Known gap: figure-less "The budget doubled" over a table whose 2x pair sits on a different row label still exports.

Remaining:
1. Reviewer re-check (fresh variants; sealed eval/probes/T-346 raw and flat; harness).
2. On PASS: merge to main, full suite on the merged tree, then slice 2 (030, 033, 052, 068).

## Round 4 (r4)
Done: the three Re-check 3 must-fix items (since/years-to anchors, at_least without cap, bounded figure regex + timing test). t350+t346+t304: 876 passed, 27 skipped. Left: reviewer re-check; G8 combining marks and G9 flat multi-row tables remain should-fix; full suite still to run by the reviewer/lead.
