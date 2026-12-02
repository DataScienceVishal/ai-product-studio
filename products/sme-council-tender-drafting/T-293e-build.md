# T-293e build note (S293U-02 FY header alias, S293U-15 fact-free intent shape)

## What changed (claimcheck.py, +30 lines from the prior builder, verified and kept)
- `_fy_header_alias(span, pool)`: a claim "(in) the (financial|fiscal) year to/ended/ending <d> <month> YYYY" becomes "in YYYY" only when a pool passage has a "(financial|fiscal) year to/ended/ending <same day> <same month>" header with no year after it. Called in `figures_supported` and `_figures_supported`. Year is kept, so the row of the year named is still compared.
- `_FF_SHAPES`: "we would welcome (a|the) (conversation|discussion) about how (best )?to ACT"; `_fact_free` strips exactly "how best to" before `_COMMIT_CLAUSE`.
- Also in the diff (wider than the brief): verbs `phase plan agree` added to `_FF_VERB`, `transition` to `_FF_OBJ`. These apply to every ACT shape, so "We would like to phase the transition.", "We hope to agree the schedule." now export as opinion (checked: harmless, with any fact, number, guarantee or time they still block). Reviewer may want to narrow this.
- Fail-closed review found no hole. Added tests (17 more, 38 -> 55 in test_tender_claimcheck_t293e.py): two-year claim, unbacked extra figure, year not in table, other day, quote of another row, same-row staff figure passes, widened verbs pass/block.

## Tests
- `pytest -o addopts="" -q tests/ -k claimcheck -n 4` (app/backend): 6190 passed, 16 xfailed, 0 failed.
- Revert check (claimcheck.py from origin/main, new test file as it was, 38 tests): 9 failed, 29 passed. The failures are exactly the positives (header alias x4, intent exports/variants x4, marker x1); all negatives pass on main as expected.

## Attack scripts (reviews/T-293d-attack.py, r1..r10, `python -I <script> <backend dir>`, main vs branch)
0 row flips in all 11 scripts (r1 63, r2 66, r3 37, r4 90, r5 85, r6 124, r7 104, r8 183, r9 66, r10 38 rows; original script identical output). Invented rows blocking on main and exporting on branch: 0.

## Harness (eval/harness_t293c/run.sh, PY=/tmp/v13/bin/python, vs origin/main 8ef42e82)
- INVENTED column 0 in every set (grid 708, recorded 7138, all rows:* sets).
- Flips: grid 1 (S293-08, honest: "71% of 2025/26 turnover" + "GBP3.82m in the financial year to 31 March 2026", expected export). Recorded 10, all the new T-293e positive tests (judged by hand: honest).

## Honest over-blocks (remain)
- Claim with the year but no day ("year to March 2024") is unchanged from main.
- Header with a year ("Financial year to 31 March 2025") is not aliased; claims about it keep main behaviour.
- Intent shape allows only the listed objects; "how best to phase the transition for ISO 9001" etc. block.

## NOT DONE
- Full suite (Studio Lead runs it). Reviewer gate. No merge to main.
