# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- 2026-12-01T08:10Z run 9597: tender tool, T-280 merged after review: tests and comments now lock in why the faster checker from T-278 is safe, and a test fails if anyone edits one list of time units without the other. Backend: 4658 passed, 0 failed.
- 2026-12-01T08:38Z run bf94: tender tool, T-261 merged after review. When a pack's checklist is full, the screen now says that some items were not added instead of looking like nothing was found, and removed rows can no longer pile up without limit. Backend: 4664 passed, 0 failed. Frontend: 269 passed.
- 2026-12-01T08:56Z run bf94: tender tool, T-281 merged after review: a pack that hits its stored-items limit now gets its own message, and a stale note can no longer carry over when a worker takes over a task. Backend: 4673 passed, 0 failed.
- 2026-12-01T09:55Z run 77db: tender tool, T-279 merged after review: the claim checker now also blocks vague commercial words tucked after a citation with a comma, 'and', '/' or brackets (e.g. '[E-1], weekend rates.'), while honest wording still passes. Backend: 4701 passed, 0 failed.
- 2026-12-01T10:15Z run 77db: tender tool, T-282 merged after review: checklist rows cut off by the pack's overall item limit now say so, instead of wrongly saying the checklist is full. Backend: 4702 passed, 0 failed. Frontend: 271 passed.
- 2026-12-01T10:16Z run 77db (observation for Vishal): the last ~15 tender tasks are low-severity review follow-ups that each spawn the next (T-277 -> T-284). The demo gate (A6c) and G1 for any idea are still open. Recommend the next Desk weigh capping nit chains and steering runs to T-262/T-257 (demo quality) or Always-On scouting.
