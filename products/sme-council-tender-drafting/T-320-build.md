# T-320 build: block negated completion claims against an n/n cell

## Problem (pre-existing on main)
"16 haven't completed conflict management [E-1]." (also the U+2019 form, "never completed", "did not complete", "without completing") exported when the cited row was "| Conflict management | 16 / 16 |", i.e. everyone completed. The claim contradicts the evidence.

## Change
`app/backend/app/tender/claimcheck.py`: new `_negated_completion_vs_full(span, source)`, called from `figures_supported` (BLOCK direction only, it can only return False, so it can never export a claim). A sentence of the claim holds a figure N governed by a negation (not, n't / n’t, never, yet to, failed to, without; or "none of (the) N", "no N") followed within two words by a completion verb (complete, train, attend, pass, certif, finish). If every n/m cell in the cited quote/passages that contains N is full (n == n), block. A figure that also sits in a partial cell (4/8) is left to the other rules. "16 completed it without attending ..." (completion verb before the negation) is not read as a negated completion.

Many forms already blocked on main (have not, yet to, failed to, none of, no N, all 16 have not); the leaks were haven't, curly haven’t, never, did not, didn't, without, and "N not trained".

## Tests
`app/backend/tests/test_tender_claimcheck_t320.py`: 13 must-block rows (7 of them failed on main, verified by stashing the fix), 8 must-export honest rows (3 original plus the 4 review rows "not only", "never failed to pass", "None of the 16 officers has failed to complete", "cannot work without training", plus coshh), 1 helper test for the partial cell. 21 passed.

## Numbers
- Full suite `cd app/backend && python -m pytest -q -n 4 -o addopts=""` (py3.13, local Postgres 16) on code head 289cebeb: **8878 passed, 1 skipped, 46 xfailed, 0 failed** (396 s).
- replay_t317 (restored from the T-317b branch, eval/replay_t317.py): output identical before and after the change (66 rule claims, 0 verdict changes), so 0 honest export->block flips.
- replay_t318 stage t316 and t318: honest hard 0, BAR1 15/15, BAR2 median 0 (same as T-318).

## Not done / follow-ups
- Mirror case (0/n cell backing a positive "16 completed"): not added. Needs the "complete" column known, not just n/m shape, to be safe; left as a note.
- Honest "All 24 have completed lone working training" against 24/24 and honest rows with extra words ("with no gaps recorded") still block on main (S315-04 accepted cost, T-317b dropped); untouched.
- "without" reading is broad: "16 trained without passing the test" blocks only when the figure also sits solely in full cells; negligible risk but note for the reviewer.
- Reviewer and security gate not yet run on this branch.

## Review fix (T-320-review CHANGES, security L1)
- `(?!\s+only\b)` after the negation; a match is dropped when the gap words hold fail/need/miss/without, or when an earlier negation (not, n't, never, none, no, cannot, without) precedes the negation in the clause. `_NONE_DONE` drops on the same gap words.
- Security L1: the n/m cells of the source are collected once before the per-figure loop (behaviour identical).
- reviews/T-320-attack.py vs main: 0 block->export flips, 0 honest export->block flips, 9 attack rows fixed (same as before).
- Final suite on the exact tree: **8882 passed, 1 skipped, 46 xfailed, 0 failed** (409 s). replay_t318 honest hard 0, BAR1 15/15, BAR2 median 0; replay_t317 output identical to main.
