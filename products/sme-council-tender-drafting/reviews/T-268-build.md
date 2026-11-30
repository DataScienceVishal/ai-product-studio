# T-268 / T-270 build report

Branch `p/sme-council-tender-drafting/T-268`, all in `app/backend/app/tender/claimcheck.py` (`_uncovered_clause`, new `_HEAD_VERBLESS`, `_outside_brackets`, `_COMMIT_CLAUSE`).

## What changed
- **T-268 (S1).** In the heading pass of `_uncovered_clause`, every line-initial segment (or segment continuing a heading after its own " - " or ":", bullets included) that holds no covered words is tested against `_HEAD_VERBLESS`: generic commitment nouns (freeze/frozen, rate(s), credit(s), penalty, cancellation, refund, discount, rebate, emergency, weekend, bank holiday, call-out, neutral, 24/7, SLA) and `<number> <time unit>` ("one hour", "Two-hour", "12 years"). A hit is returned as an uncovered clause wherever the line sits. Text inside parentheses is ignored, and bare "cover" is not on the list (honest headings such as "Cover for absence and holidays" and "Mobilisation plan (10 weeks to go-live)" appeared as false blocks in the first replay and were taken out). Other heading-shaped lines are still dropped as before.
- **T-270 (S5).** `_COMMIT_CLAUSE` (clause check only) adds: without (any) fees/charges/costs/surcharges, waive/waives/waived/waiving? (waive[sd]?), nil cost/charge/fee, at all times, any time/anytime, all sites/cases/hours.
- **T-270 (S6).** "Within <Capitalised name> ..." in the leading run is no longer a commitment; `within` + the/a/an/number word/digit still blocks.

## Tests (tests/test_tender_claimcheck_t252.py, +33 cases)
Blocking: every example in the task plus two mid-text variants; one blocking case per S5 phrase; within one hour / the hour / 2 hours / One Hour / A Day. Non-blocking: "Use of customer feedback and complaints" with " - " and ":", "Staffing" (newline and " - "), bullet "Staffing and training", case-study heading, and "Within Eastvale ...". Note "Staffing\n<claimed>" still blocks on the older fact trigger (T-262 review, unrelated), so that case asserts only that the partial-clause check does not fire.

## Results
See the head commit message and the handback for suite counts and replay (offline, eval.replay_checker, no model calls):
- E4 seeded caught 40/40 (A and B), unchecked non-seeded 0/0, flagged 49/130 (A) and 31/130 (B): same as main.
- E2 rule-6 unchecked A 37, B 40 (baseline A 37, B 40); partial-clause flags A 1, B 2, same lines as before (row 32 real partial coverage). First attempt gave A 3 / B 4: the two extra were false blocks (headings with "cover" and "(10 weeks ...)"), fixed as above.

## Risk for the reviewer
- The vocabulary is a word list: a verbless commitment that uses none of those words ("Fixed pricing throughout") still passes; and an honest heading using one ("Weekend opening times", "Emergency procedures") now blocks with "No claim covered part of this sentence", which fails closed and needs a claim. No replay heading hit this.
- Not done: running rule 6 per line in `sentence_spans` (handled inside the clause check instead).
