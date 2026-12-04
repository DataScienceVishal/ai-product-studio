# NEXT: T-331 (run 6052 hand-off, 2026-12-04T22:10Z)

Branch head: 3970531f. History this run: round 2 (64255546) fixed C1/C2; re-check 1 found C3 (noun-verbs dropped as clauses); round 3 (c81e9e0f) applied the reviewer's subject-check condition, suite 9416 pass / 0 fail, t326_measure + probe327* byte-identical to main (qa-honest 0/168). Re-check 2: CHANGES, C4 only.

C4 (blocking, claimcheck.py:2221-2224): any plural-looking word before a bare verb counts as a subject, so invented `sales review monthly`, `accounts review monthly`, `systems audit quarterly`, `contracts review monthly`, `claims review weekly`, `parts audit monthly` pass (main flags them).

Do next (one builder round, then a narrow re-check, then merge):
1. Take reviewer option 1 (decided, run 6052): split `_FOR_BARE_VERB` into
   - rarely-nouns (collect, deliver, inspect, attend, refill, restock, send, run): plural -s subject is enough;
   - noun-verbs (audit, review, report, visit, hire, clean, train, brief, return, pay, patrol, meet): require a pronoun, staff/team/crew/people, or an agent plural (-ers/-ors/-ists, crews/teams/officers/operatives).
2. Add the C4 rows above to the must-flag test; add `drivers collect weekly`, `cleaners review weekly` to the honest test.
3. Full suite, t326_measure, probe327* vs main 083ba0c5; append Round 4 to T-331-build.md.
Follow-ups (non-blocking): `for resale and vans service weekly` passes (flagged on main; `service` not in list); plus the earlier list in this file's history and reviews/T-331-review.md.
