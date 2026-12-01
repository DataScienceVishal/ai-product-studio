# NEXT: T-271 (branch p/sme-council-tender-drafting/T-271, head 443bd4ed)

Status: round 4 done, awaiting reviewer (reviews/T-271-review.md round 3 blocker fixed). Do not merge before reviewer PASS.

## Round 4
- `_line_unit_hit` in app/backend/app/tender/claimcheck.py replaces the line-unit block. A line whose last segment is a lone weak noun
  (or a label noun such as Pricing/Fees/Uplift) is judged joined with the next non-empty uncovered line, list marker stripped
  ("-", "*", bullet, "1.", "1)", "a)"), through `_verbless_hit`. No next line: accepted. One right-to-left pass, linear.
- Optional: strong terms added for "Uplift: none", "Increases: none", "Pricing: no increases", "Fees: nil".
- Tests: tests/test_tender_claimcheck_t271.py (round 4 section). Known pre-existing: "Rates\n<claimed>" is flagged by a different rule
  ("No claim covered the facts in this sentence"), same on main, so honest lone-heading controls there are not asserted.
- Fallback from the Studio Lead still applies if round 4 fails review.

## What is on the branch
- Findings 2-4 and 6 from reviews/T-268-review.md fixed: bracket text and trailing runs after a cite block, "Within Every Site" blocks, waiv*/around the clock, Staffing test asserts the reason.
- Finding 1 (honest headings no longer block) done through a strong/weak word tier that fails closed, plus same-line label:value judging.
- Suite at f195a0b9: 2729 passed, 1 skipped, 2 xfailed. Replay unchanged (E4 40/40; rule-6 A 37/B 40; partial A 1/B 2).

## Remaining blocker (round 3)
Label and value on separate lines pass, though they blocked on main:
"Rates\n- fixed for the term", "Rates:\nfixed for the term", "Rates\n- held", "Discounts\n- available on renewal", "Emergency\n- on call".
Fix: a line that is only a weak heading noun (optionally with ":") is judged together with the next line, bullet marker stripped; add tests for all five with "-", "*", "1." and plain next lines.

## Studio Lead recommendation (run 14dc)
Three review rounds each found a new false pass, all from the finding-1 relaxation. If round 4 also fails, take the fallback: drop the finding-1 relaxation (honest headings fail closed again, as on main and accepted in T-268) and merge only findings 2-4 and 6, which were never the source of a blocker. Log the honest-heading false-block as a known limitation for the next live eval.
