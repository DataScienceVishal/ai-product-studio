# T-304 review (branch `p/sme-council-tender-drafting/T-304`, head ab84657c, code commit 4ca173b6, against origin/main ed7d7c68)

**Verdict: CHANGES**

## Summary
The branch only tightens the checker. `_trend_unbacked` and `_year_cell_conflict` can only return "block", and I found **no invented claim that blocks on main and exports on the branch**. The full suite is green. The T-293e attack set is unchanged. Timing stays linear.

The problem is the honest side. The trend rule says the two-figure backing works for prose ("£2.97m in 2024 and £2.41m in 2023"), but that branch is dead code, so it never fires. The rule also fails to recognise year-column tables (`| Metric | 2023 | 2024 |`) and the statutory-accounts form "(2023: £2.41m)". Those are the most common ways a tender states a trend, so honest claims such as "Turnover rose to £2.97m in 2024" now block when they are cited against them. That makes this a product regression: users would see false flags on their real financial evidence.

## Evidence
- Full backend suite on the 4ca173b6 tree (worktree at ab84657c, where the only later change is the build note). Ran `bash scripts/test-env.sh`, then `cd products/sme-council-tender-drafting/app/backend && /usr/bin/python3 -m pytest -q -n 4 -o addopts=""`. Result: **9915 passed, 0 failed, 2 skipped, 50 xfailed in 529.54s**, exit 0. This time `t287::test_code_scan_still_linear` passed under -n 4. That fits the builder's report that it is a load-sensitive wall-clock ratio test, and it covers code this branch does not touch. Not a blocker.
- `python -I reviews/T-293e-attack.py <backend>` on main and on the branch: 187 rows each, **0 differences**.
- My own attack, 147 rows run through the full `apply_rules` and `blocking` path on main and on the branch (the script and rows are in the reviewer scratchpad and are not committed):
  - **118 INV rows. New leaks (block on main, export on the branch): 0.** The branch newly blocks 59 of them (25 block on both, 34 export on both: pre-existing, see S1 and S5). Among them are obfuscated verbs (zero-width space, soft hyphen, Cyrillic "о", NBSP, em dash, a newline inside "went up"), "rose (to", "rose to a record", "more/nearly doubled", "grew by a third to", "was up at", "is up to", and "by N%" against a quote that only has a single figure. Two pairings of different metrics also block now: "Turnover ... and profit was £0.40m in 2023" with "Turnover rose to £2.97m", and "41 vans in 2023 and 82 staff" with "Staff doubled to 82". So do comparisons against a budget or target in the same sentence ("compared with a budget of £2.41m"), a later row in reverse order, and Item B labels (Forecast, Target, Budget, Plan, 2024e, 2024*, "2024 (est.)", "2024 restated", H1/Q4 2024, YTD, "Jan 2024", "Next year").
  - **29 HON rows: 9 newly block, 20 export on both.** A further 10-row prose and table probe added the "(2023: £2.41m)" and year-column cases. All are listed under C1 to C3 and S3 and S4.
- Linear time: a prose quote with n = 500/1000/2000 figures took 0.14/0.22/0.38 s on the branch, against 0.24/0.56/1.0 s on main. A 2000-row year table took 0.18 s. An Item B table with 2000 labelled rows took 0.21 s. `_T_WORD` is a plain alternation, each window is capped at 70 characters, and the lead regexes look at 30 to 40 characters. The `exact` cell regex is anchored. No ReDoS.
- **T-257 contract change: accepted.** "Missed bins fell to 1.2% last year" cited against "were 1.2% last year" states a trend the source does not state. That is exactly the single-figure leak T-304 exists to close. The new test documents it.

## Critical issues

**C1. The year-matching branch of the prose pairing is dead code** (`claimcheck.py`, `_t_pair_backs`, the `elif ya:` branch, roughly 70 lines into the new block).
`st = _strip_years(units.get(yu, ""))` removes every year before `_YEAR_AFTER.match(post)` runs, so `ya` is always `None`. For example, `_strip_years("Turnover was £2.97m in 2024 and £2.41m in 2023.")` gives `"Turnover was £2.97m in   and £2.41m in  ."`. The build note says this form is backed. It is not. Every one of these blocks on the branch and exported on main:
- "Turnover rose to £2.97m in 2024" against "Turnover was £2.41m in 2023 and £2.97m in 2024." / "...£2.97m in 2024 and £2.41m in 2023." / "Turnover: £2.41m in 2023, £2.97m in 2024."
- "Missed collections fell to 0.4% in 2024" against "Missed collections were 0.9% in 2023 and 0.4% in 2024."
- "Complaints halved to 12 in 2024" against "Complaints: 24 in 2023, 12 in 2024."
- "Recycling rates went up to 64% in 2024" against "Recycling rates: 2023 58%, 2024 64%." (the year comes before the figure, a form the code never handles)

**Fix:** look up the years in the raw unit text, not the stripped text. Map the X and Y offsets back to the original, or find the figures in the unstripped unit. Accept a year either right after the figure ("£2.41m in 2023") or right before it ("2023 58%", "2023: £2.41m"). Add the four rows above as honest tests. Keep "Missed bins were 1.2% in 2024 and complaints were 4.1% in 2023" blocking. It blocks today only because this path is dead, so once C1 is fixed, check that it still blocks. That probably needs a metric-label check (see S2).

**C2. Year-column tables are not paired** (`_t_pair_backs` takes the second figure only from an earlier year ROW in the same column).
- "Turnover rose to £2.97m in 2024" against `| Metric | 2023 | 2024 | |---|---|---| | Turnover | £2.41m | £2.97m | | Staff | 70 | 82 |` blocks. So do the same table with an empty first header cell, the "FY2023 | FY2024" header, and "Staff numbers rose to 82 in 2024". All exported on main.
- This is the standard layout of a financial summary in a tender, and the build note itself calls it the "column-oriented" layout that Item B takes care to keep exporting.

**Fix:** when the quote's header row holds year cells, pair two cells of the same data row whose column years are ordered (X column earlier than Y column). Add the three tables above as honest tests and add the wrong-direction twins as blocking tests.

**C3. The UK statutory-accounts comparative form "(2023: £2.41m)" is not paired.**
"Turnover rose to £2.97m in 2024" against "Turnover was £2.97m in 2024 (2023: £2.41m)." blocks, and so does the same quote without "in 2024". This is how UK accounts and annual reports state the prior year, and SME tender evidence is often taken from them.

**Fix:** in the same-unit branch, treat "(YYYY: X)" as X dated YYYY, and as the prior year when YYYY is earlier than Y's year or Y has no year. This fits naturally into the C1 fix. Add tests.

## Suggestions (not blocking)
- **S1. Extend the verb list. The cost is small, and these leaks are left unfixed (not regressions).** All of these still export on a single figure: ballooned, spiked, leapt/leaped, rocketed, expanded, improved, dipped, slumped, plunged, tumbled, shrank/shrunk, doubles/doubling/double, and the bare "rise to" / "increase to". An LLM drafter paraphrases freely, so a short list is easy to get round. Add the obvious inflections. "improved" and "expanded" need the noun-lead guard, which is already in place. The same goes for the "ro-se" hyphen split and "rose; to" (the stop sits before the figure). These are contrived and low priority.
- **S2. Two metrics in one sentence.** Once C1 is fixed, a dated X will back Y even when it belongs to another metric ("Complaints were 4.1% in 2023. Missed bins were 1.2% in 2024." already exports on main and the branch, as do "In 2023 profit was £2.10m. Turnover was £2.97m in 2024." and the table where X's column is a different metric). Consider requiring that no other metric noun sits between X and its year, or that X's label matches the claim's subject. Track this as a follow-up if it is out of scope.
- **S3. "up to X in 2024" caps.** "We operate up to 82 vehicles in 2024" and "Contracts worth up to £2.97m in 2024" now block, because a year after the figure turns "up to" into a trend. Capacity and contract-value caps with a year are realistic in tenders. Consider requiring the metric lead (`_T_UPTO_LEAD`) and dropping the year-after trigger, or skipping when a cap noun such as worth/value/capacity/cover/operate/up to N vehicles sits just before.
- **S4.** "Response times are down to 4 hours" against "Response times are 4 hours" now blocks. I accept that, for the same reason as the T-257 change, but list it in the build note as an intended contract change.
- **S5.** Leftovers that are unchanged on main and the branch: "Est. 2024" labelled rows (the label does not start with the year), "Turnover rose to £2.97m" against "Profit rose to £2.97m" (same figure, different subject, the quote's own wording), and "rose by 30%" against "costs rose by 30%". The last two are the same metric-label gap as S2.

## What must change to PASS
Fix C1, C2 and C3, with the honest rows above as tests and their wrong-direction or wrong-ratio twins as blocking tests. Rerun: there must still be 0 invented rows that block on main and export on the branch (my 118 INV rows and the 187 T-293e rows). Write down how many rows are newly blocked on the honest grid, and include year-column tables and prose pairs with years in that grid. The suite must be green.
