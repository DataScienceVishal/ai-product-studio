# NEXT: T-333 (handed off by run 20261204T231939Z-run-7477, 2026-12-05)

Branch p/sme-council-tender-drafting/T-333, head 85ba6e99 (round 1 fixes). Not merged.

Gates so far:
- Security: PASS on 7f139392 (reviews/T-333-security.md). Round 1 only tightens the same function; a short security re-check of 85ba6e99 is still sensible because the quote-side year reading changed to loose.
- Reviewer: CHANGES on 7f139392 (reviews/T-333-review.md, critical 1 loose quote years / same-unit support, critical 2 "from X in 2025 to Y" direction). Round 1 claims both fixed (T-333-build.md "Review round 1").

To merge:
1. Reviewer re-check 1 on 85ba6e99 (C02-C04, B01-B02 block; H03, H07 export; re-run the reviewer's 46-claim differential).
2. Full suite on the exact tree: `cd app/backend && python -m pytest -q -n 4 -o addopts=""` (round 0: 9460 pass, 0 fail; round 1 ran only claimcheck tests: 7245 pass, 0 fail).
3. Re-run the differential grids from T-333-build.md (0 block-to-export flips required).
4. Merge to main with a merge commit, mark T-333 done; T-337 (security follow-ups) then becomes startable.
Non-blocking reviewer suggestions (Y figure choice with lead-in figures, NamedTuple, row width) can go to T-337 or a new low task.
