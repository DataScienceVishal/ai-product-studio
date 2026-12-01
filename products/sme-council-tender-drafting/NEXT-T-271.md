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

## Round 4 (run 97d2, 2026-12-01): reviewer CHANGES at e57b3af7 -> FALLBACK DECIDED

Round 4 (d795e4d2) fixed every round-3 probe (suite 2762/1/2xf/0, replay unchanged) but the reviewer found 504 of 1,500 grid probes
that block on main and pass on the branch: a heading-shaped line between label and value spends the lone label
(`## Rates\n\n### Overview\n\n- fixed for the term`, `**Rates**\nOverview:\n- fixed`, `Rates\n(see below)\n- fixed`).
Four rounds, four new false passes, all from the finding-1 relaxation. Studio Lead decision (DECISIONS 2026-12-01, run 97d2): fallback.

NEXT (one run's work):
1. New branch p/sme-council-tender-drafting/T-271b from main. Port ONLY findings 2-4 and 6 (bracket text and trailing runs after a cite
   block, "Within Every Site" exemption fix, waiv*/around the clock vocabulary, Staffing test asserts the reason) and the round-3/4
   strong terms that are pure additions (uplift/increases none|nil, no price increase, fees none|nil). Do NOT port the weak/strong
   tier, `_uncovered_clause` line-unit block or `_line_unit_hit`: honest headings fail closed again, as on main.
2. Tests: every probe that blocks on main must still block (use the reviewer's round-3 and round-4 lists as regression tests);
   drop the finding-1 "honest heading passes" assertions or mark them xfail with reason "known limitation, T-271 fallback".
3. Full suite on the exact tree, replay unchanged, reviewer PASS, merge.
4. Log the honest-heading false-block as a known limitation in HURDLES / the next live eval notes.
This branch (T-271) stays as the record; do not merge it.
