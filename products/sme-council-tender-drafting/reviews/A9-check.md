# A9 speed check (T-219, qa)

Verdict: **PENDING** (stopwatch not run). Machine part 186.8 s on one 5-question pack (20.8% of 900 s); the A9 bar as defined (user time, stopwatch) is not yet measured. (Amended after reviewer CHANGES, reviews/T-219-results-review.md.)

## Definition (SPEC section 6)
A9: "one pack from upload to reviewed draft in under 15 minutes of user time on the seed firm". Method: stopwatch.

## Measurement
`eval/results/R2.jsonl`, run 5f6a, 6 rows, all on S04-cleaning-halls-and-toilets (a demo pack): extract 30.79 s; drafts 30.55, 38.42, 31.66, 23.15, 32.23 s (drafting with claim check). Sum 186.8 s (3.1 min), recomputed by me. That is 20.8% of the 900 s bar. The sum equals EVAL's 186.8 s, so it is sequential model time. No `wall_seconds` phase summary for R2 was found in `eval/results/*.json`; `eval/run.py:420` writes one per phase.

## Gap
- Covers machine time only (extract plus draft plus claim check). Not user time: the checklist confirmation (limits, mandatory items), reading and fixing flagged claims, and the export step are not in it. No stopwatch run exists.
- One pack, 5 questions. A real pack has more questions; extrapolate about 30 s a question, so 20 questions is about 10 min of machine time before any human step.
- Claim-check false-flag rate is 0.443 (EVAL caveats), so review time for the user may dominate.
- Headroom is 11.9 min for the human part on this pack, which is plausible but unproven.

## Honest verdict
Machine part PASS (186.8 s). A9 as defined: PENDING a stopwatch run by a person (upload to reviewed draft, with the export step noted). Do not claim A9 PASS without it.
