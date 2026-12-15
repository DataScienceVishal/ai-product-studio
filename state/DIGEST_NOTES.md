# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.

- run 8ac4 (T-494 slice 2): built the claim-check allowlist on a branch. In a 49,713-draft probe, invented credential/possession tails that slip through fell from 22,044 to 12, but honest drafts blocked rose from 4,029 to 4,947. Full suite green (16,256 passed). Awaiting reviewer before merge.
- Run 29d2 (15:20Z): reviewer CHANGES on T-494b (tender checker allowlist). Design accepted; +918 honest false blocks judged acceptable for the demo gate. Found leaks still exported: "we run the service", "we work for the council", "it is valid" (no date). Builder fixing on branch.
- Run 29d2 (16:03Z): T-494b fixes done on branch @ 858b7840: all 21 new leak tails block, 111 honest drafts recovered, no new honest block; full suite 16284 passed, 0 failed. Awaiting reviewer re-check, then merge. New T-500 for 4 acronym leaks (also on main).
- Run ea6d (16:40Z): T-494b merged to main after reviewer PASS. The tender claim checker now uses an allowlist for short unsupported phrases: invented credential/possession tails that export fell from 22,044 to 12 in a ~50k-draft probe (the last 12 are acronyms, T-500). Cost: more honest drafts get flagged for review (4,029 -> 4,836). Full suite green (16,284 passed).
- Run ea6d (17:08Z): T-500 built on a branch: the last 12 acronym leaks (BCorp, EL, DPS...) now block, with no new honest blocks in the probe. Needs a full test run and reviewer before merge.

- run 2654 (17:40Z): T-500 merged. The tender claim check now blocks invented credential tails placed before the claim ("and we are BCorp", "and we have EL", "on the DPS"), "with the support of the council" and "we are trusted", while honest openings like "For the NHS," or "At McKenzie Cleaning," still export. Full suite 16353 passed, 0 failed. Low follow-ups queued as T-501.

- run 2654 (17:53Z): T-501 merged. Honest openings such as "At DWP sites," or "In the NHS and HMRC estate," no longer get falsely blocked, and 58 new leak tests make sure invented tails like "at both offices" still block. Full suite 16435 passed, 0 failed.
- run 1b37 (19:03Z): T-502 merged (361eb30a). The tender claim check now blocks invented ownership or ranking openings such as "Their DWP sites," "DWP-owned sites," and "Leeds's Biggest premises,". Honest names like Budapest, Everest and Premier Inn still export. Leak probe: 18 of 92 invented openings exported before, 0 now; honest blocks unchanged. Full suite 16,478 passed, 0 failed. Reviewer follow-ups queued as T-503 (e.g. "Council-funded schools" now gets flagged for review).
