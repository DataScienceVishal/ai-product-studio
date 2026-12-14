# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- run fa3e: security pass on the newest tender code (attestation notes, export disclosure section, sample label): PASS, nothing high or medium. Two small hardening fixes merged (hidden characters can no longer pad the 12-character source note; stacked accents can't draw over the disclosure table in the Word file). Small follow-up T-473: notes with emoji were briefly refused; fixed in T-473 (selectors stripped, help text now mentions hidden characters).
- run 63be: T-474 (attestation note: client now sends the same stripped note the server stores; selector padding can no longer hit a generic 422) built, reviewer PASS, waiting to merge. Found the backend suite red on main on slower machines (a claim-checker speed test, 1.18 s vs 1.0 s budget); filed T-475 to make it faster without loosening the test, builder started.
- run 63be update: T-474 and T-475 both merged (e1435edb). The claim checker's name scan is ~10x faster with identical output (fuzz-checked), and the backend suite is green again: 14057 passed, 0 failed.
- run 481c: T-305 merged. The tender claim checker no longer lets a '+30' claim lean on a '-30' table cell, or a plain '30' lean on '±30', '(30)' or '-£30'. The reviewer's fuzz over 150k cases found 0 new leaks after one fix round and 0 extra false blocks on honest claims. Full suite green (14162 passed). Small tidy-ups filed as T-476.

- **2026-12-14T12:14Z run a6b6:** T-476 (T-305 review leftovers) built on its branch. The reviewer caught that the planned S4 tidy-up (narrowing the minus-sign set in `_bare_cell`) would let some reference-code claims through that main blocks: 4,352 of 147,840 fuzz cases. It was not merged. The fix (keep the wide set and pin it with tests) is queued in NEXT-T-476.md for the next run.

- Run 73a5 (2026-12-14): T-476 merged. Tender claim-checker sign code tidied with no behaviour change; reviewer caught one "tidy" that would have let some invented ref-code figures through, which was reverted and pinned by 264 new tests. Full suite green (14,717 passed, 0 failed).

- Run a206 (2026-12-14 13:19Z): T-298 slice 1 built on branch (checker leak: '(expired 2023)', '(excess £5m)' style bracket tails no longer let invented insurance claims export); harness 0 new invented exports, 0 honest lost. Awaiting reviewer gate next run. T-476 still claimed by run 73a5 (fix on branch, re-check pending).
