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

## Re-check 1 (code b67cb5d1, head 0e411320): CHANGES

**Scope.** The r1 diff adds `_t_dated_pair_ok` and `_t_table_pair_ok` as extra `or` backings in `_trend_unbacked` (claimcheck.py line 3368). C1, C2 and C3 are fixed: dated prose pairs, "(2023: X)" comparatives and year-column tables now export, and wrong-direction, swapped-year and wrong-ratio twins still block.

**Attack.** `reviews/T-304-r1-attack.py` has 39 rows (27 INV, 3 EDGE, 9 HON) and runs on main, the previous head c4a88acc, and the branch.
- Invented rows that block on main and export on the branch: **0**. Main has no trend rule, so it exports all 39 rows. The bar is met, but it is vacuous for this change.
- The useful question is whether any invented pairing now exports through the new backings. Invented rows that block on c4a88acc and export on the branch: **10 of 27**. The 17 other INV rows still block, apart from m04 and f03, which also export on main and prev.
- Honest recoveries: 6 of 9 HON rows went from block to export. The other 3 (p08) already exported, and no honest row blocks.
- `reviews/T-293e-attack.py`: not re-run. The builder reports 0 differences.

**Suite.** `pytest -q -n 8 -o addopts=""` on tree 0e411320 (code identical to b67cb5d1) gives **9954 passed, 0 failed, 2 skipped, 50 xfailed** (506 s).

### Critical (new export paths for invented trends; not regressions against main, but they undo T-304 blocks)
- **R1-C1. Forecast, projected and target figures pair as the "current" figure.** f04 "£2.41m (2023), £2.97m (2026 forecast)", f05 "... £2.97m in 2026 (projected)" and f06 "... £2.97m for 2026 as a target" all back "Turnover rose to £2.97m". The cause is that `_T_YR_AFTER_P` (line 3253) dates the figure 2026 and ignores the forecast word that follows. **Fix:** if forecast|projected|projection|target|budget(ed)|plan(ned)|estimate(d)|expected appears within the bracket or clause after the year, or right after the figure, treat that figure as undatable or skip it.
- **R1-C2. An undated Y is accepted after any trailing words.** The rule `if jy is not None and not iy < jy` (line 3290) lets an undated Y pair with any dated X. That opens three leaks:
  - f01 "£2.41m in 2023 and £2.97m is budgeted"
  - m02 "Costs were £2.41m in 2023 and £2.97m in grant income was received"
  - m06 "Profit was £2.41m in 2023 and £2.97m was turnover in 2024"

  **Fix:** accept an undated Y only in the comparative shape "Y (YYYY: X)", or when Y is followed by end of text, `.`, `,`, `;` or `)`. Never accept it when a word follows Y.
- **R1-C3. Table rows are not matched to the claim's metric, and stale headers carry over.**
  - t08: "Profit rose to £2.97m" is backed by the *Turnover* row.
  - t10 (flattened) and t11 (multi-line, blank line between tables): a second table whose header has no digits ("| Depot | North | South |", "| Ward | Jan | Feb |") inherits the first table's year header. "Vehicles fell to 32 in 2024" and "Missed bins fell to 80 in 2024" then pair a North/South or Jan/Feb split as 2023/2024.
  - t12: a data row with one extra trailing cell (`sh`, line 3328) shifts every column by one, so 2023 to 2024 reads as £2.97m to £3.41m.

  **Fix:**
  - Reset `hdr` on any row with no digits that follows a data row, and on a `|---|` separator that follows a data row.
  - Apply `sh` only when the header's first cell was empty.
  - Require the row's label cell to share a content word with the claim span. `_trend_unbacked` has `fs`, so pass it in.

### Follow-ups (not blockers)
- m04 "Complaints were 4.1% in 2023. Missed bins were 1.2% in 2024." vs "Missed bins fell to 1.2% in 2024" exports on main, prev and branch. This is the known S2 label gap.
- f03 "We plan to grow turnover from £2.41m in 2023 to £2.97m by 2026" vs "Turnover rose to £2.97m" exports on main, prev and branch, through the existing `_t_pair_backs` / quote-wording route. A plan is being read as a past trend.
- EDGE: p06 "doubled" at ratio 2.2 passes the 12% tolerance (inherited from `_t_pair_backs`); f07 "£2.41m (2026: £2.97m)" in a plan document reads 2026 as the prior year; t07 marks the forecast in a second header row.

### What must change to PASS
Fix R1-C1 to R1-C3. Add the 10 flipped rows (m02, m06, f01, f04, f05, f06, t08, t10, t11, t12) as blocking tests. Keep the 6 recovered HON rows exporting. Re-run `reviews/T-304-r1-attack.py` on c4a88acc and the branch: 0 INV rows may go from block to export. Keep the suite green.

## Re-check 2 (code a66aa5d5, head 5c10d114): CHANGES

**What I ran.** I added 20 fresh rows (tagged r2-NN) to `reviews/T-304-r1-attack.py`, for 59 rows in total, and ran it on c4a88acc and on the branch.
- **The 10 row-level flips from re-check 1 are closed.** All 27 original INV rows block, except m04 and f03, which also export on prev. All 6 recovered HON rows still export.
- **The fresh variants break through: 11 of 16 new INV rows go from block (c4a88acc) to export (branch).** Each fix closes the literal example, not the shape behind it:
  - **R1-C1, forecast words.** `_T_FORECAST` (claimcheck.py, next to `_T_YR_COMPARE`) is a fixed word list. It misses "est." (r2-01, `\bestimat` does not match "est"), "anticipated" (r2-02) and "proposed" (r2-03). It also misses a forecast word in a *table row label*: in r2-15, "| Turnover (budget) | £2.41m | £3.41m |" backs "Turnover rose to £3.41m", and in r2-14 a "Turnover forecast" row under 2023 | 2027 does the same. **Fix:** widen the list (est., anticipated, proposed, provisional, indicative, intended, scheduled, prospective) and apply it to the table row label and header cells as well. Also consider skipping year columns later than the current year.
  - **R1-C2, undated Y.** A comma counts as "nothing but punctuation follows". r2-06 "£2.97m, which we hope to reach" and r2-07 "£2.97m, in grant income" export. **Fix:** accept an undated Y only when it is followed by end of text, `.`, `;` or `)`, or by a comma followed by a dated figure, or in the "Y (YYYY: X)" shape.
  - **R1-C3, tables.**
    - Label matching works on any shared 5-character prefix of a word with 3 or more letters. A generic word is enough: r2-10 "Total turnover" is backed by the "Total costs" row, and r2-11 "number of staff" by the "Number of vehicles" row. **Fix:** drop stopwords and generic words (total, number, of, the, council, annual, average) before comparing.
    - The header reset only fires on rows with no digits at all. A second table headed "| Ward | Q1 | Q2 |" (r2-12) or "| Depot | Unit 1 | Unit 2 |" (r2-13, multi-line) still inherits the first table's year header. **Fix:** reset `hdr` on any non-year header row whose non-label cells contain no figure that is a money, percentage or count value. Short tokens such as Q1 or Unit 1 should count as labels.
- **Honest misses (no regression):** r2-17 "We employed 70 staff in 2023 and 82 in 2024" blocks on both prev and the branch, because a noun between the figure and "in 2023" leaves the figure undated.
- **Known leftover (unchanged, follow-up):** r2-20 "Turnover 2023: £2.41m; 2024 budget: £2.97m." exports on both prev and the branch.

**Tests.** I ran the claimcheck tests on 5c10d114 (code is a66aa5d5): `pytest -q -n 4 -o addopts="" tests/ -k claimcheck` gives **7746 passed, 50 xfailed**. I did not re-run the full suite, because the code is identical to a66aa5d5 (the builder reports 9969 pass).

**To pass.** Close the four shapes above, add r2-01..03, r2-06, r2-07 and r2-10..15 as blocking tests, then re-run this script against c4a88acc. Required: 0 INV rows that go from block to export, and the HON rows (except r2-17) still export.

## Re-check 3 (code f59584a3, head 3fb96db1): CHANGES

**What the maker's numbers say, and whether they hold.** I re-ran everything myself.
- Attack script, 73 rows, against c4a88acc: **0 INV rows go from block to export.** HON results: 8 of 9 export; r2-17 still blocks, as already known.
- T-293e harness: output is byte-identical on main and the branch, so **0 diffs**.
- T-304 tests: **190 passed**.
- Full suite on f59584a3: **10005 passed, 0 failed, 2 skipped, 50 xfailed** (448 s, `-n 8`).

**Fresh variants.** I added 26 invented rows (r3x-01..26) and 8 honest probes (r3h-01..08) to `T-304-r1-attack.py`, which now has 107 rows. None of them appeared in any earlier round. **18 of the 26 invented rows block on c4a88acc and export on the branch**, so the bar is not met. All 18 export on main too, because main has no trend rule, but they undo T-304's own blocks. Each line gives the claim, then the quote:
- **Non-actual lexicon misses.** `_T_NONACT` is still a closed word list, which makes it a deny-list. Words outside the list pass:
  - r3x-03 "Turnover was £2.41m in 2023 and £2.97m in 2026 (modelled)."
  - r3x-04 "Turnover £2.41m (2023), £2.97m (2026 envisaged)."
  - r3x-05 "... and £2.97m in 2026 is earmarked."
  - r3x-06 "(2026 aspiration)"
  - r3x-07 "(pending approval)"
  - r3x-26 "(potential)"

  All six back "Turnover rose to £2.97m".
- **Qualifier outside the 6-token window.**
  - r3x-01 "Turnover was £2.41m in 2023 and £2.97m in 2026, a figure that the board has set in its forecast."
- **Future year, no qualifier needed.** Today is 2026-12, so these figures cannot be actuals:
  - r3x-02 "Turnover was £2.41m in 2023 and £2.97m in 2028."
  - r3x-18 "| Metric | 2023 | 2028 | | Turnover | £2.41m | £3.41m |"
- **Undated Y followed by allowed punctuation, with the qualifier past the clause cut.** `_T_SENT` cuts the `_t_nonactual` window at `.` and `;`:
  - r3x-08 "Turnover was £2.41m in 2023 and £2.97m. The second figure is our forecast."
  - r3x-09 "Turnover was £2.41m in 2023 and £2.97m; the latter is a projection."
  - r3x-10 "Turnover (£2.41m in 2023 and £2.97m) is the figure in our growth case."
- **Prose pair with no metric check.** `_t_dated_pair_ok` checks only the connectors between X and Y, never that the claim's metric is the quote's metric:
  - r3x-11 "Costs were £2.41m in 2023 and £2.97m in 2024." backs "Turnover rose to £2.97m".
- **Table label stems collide.** `_t_content` keeps only the first 5 letters of each word:
  - r3x-14 row "Contracts" backs "Contractors rose to 82" (both stem to `contr`).
  - r3x-15 row "Complaints" backs "Compliance rose to 82%" (both stem to `compl`).
- **Stale year header.** `_T_ROWSPLIT` splits on `\n+`, so a blank line never resets `hdr`. The NEXT plan asked for that reset, but it is not implemented:
  - r3x-16 "...| Staff | 70 | 82 |\n\n| Vehicles | 40 | 32 |" backs "Vehicles fell to 32 in 2024".
- **Table footnote.**
  - r3x-17 "| Turnover* | £2.41m | £3.41m |\n* 2024 is a forecast." backs "Turnover rose to £3.41m".
- **Broader claim than the table label (arguable).** The label only has to be a subset of the claim, so extra claim words are ignored:
  - r3x-20 claim "Grant turnover rose to £2.97m", table row "Turnover".

The other 8 fresh rows still block. These include a wrong "tripled", a stale header replaced by a second header with swapped years, an extra Change column with swapped years, "intends", and a "(modelled)" row label. Claimed deltas such as "rose 40% to" and "from £2.00m to" also block, and they block on main too.

**Honest over-blocks.** None is a regression against c4a88acc, which blocks all eight, but they are worth noting.
- These block:
  - r3h-01 "..., which will fund new vehicles."
  - r3h-05 "..., we would note."
  - r3h-07 "... in 2024, as planned."

  The will/would/plan words sit in the 6-token window after an actual 2024 figure.
- Table rows block whenever the label contains a lexicon word. These are core council metrics:
  - r3h-02 "Planning applications"
  - r3h-03 "Projects delivered"
  - r3h-04 "Scheduled collections"

  Their honest trends will never recover through tables. This is acceptable for safety, but list it as a follow-up.
- These export correctly:
  - r3h-06 "(2023: X). Targets met."
  - r3h-08 "Budget holders" in the next sentence.

**Root cause.** This is the third round in which fresh variants of the same shapes break through: 11/16, then 18/26. The qualifier lexicon and token windows are still deny-lists. Each fix closes the examples it was written for, but not the shape behind them.

**To pass: take the scope cut from NEXT-T-304.md.**
1. **Drop the C1 prose-pair recovery** (`_t_dated_pair_ok` for "X in 2023 and Y in 2024"). It caused r3x-01..11 and r3x-26.
2. **Keep C3 "Y (YYYY: X)"**, but only when the whole quote sentence contains no non-actual word and the year is not later than the current year.
3. **Keep C2 year-column tables** only under these conditions:
   - every header year is no later than the current year;
   - blank lines reset `hdr` (split on `\n\s*\n` before splitting rows);
   - the label must match the claim on whole words, or the plural/singular form only, not on 5-character stems;
   - the claim's metric words must equal the label's content words, not merely contain them (this covers r3x-20);
   - any line in the table block that contains a lexicon word or a footnote marker (`*`, `†`) disqualifies the table.
4. Add r3x-01..18, r3x-20 and r3x-26 as blocking tests.
5. Re-run this script against c4a88acc. The bar is 0 INV rows going from block to export. HON rows may block after the scope cut, and that is expected.

**Verdict: CHANGES.**

## Re-check 4 (code 6672766a/7fec2121, head b5f9b5e2): CHANGES

**What I re-ran, and what I got.**
- Full suite on the exact branch tree: `bash scripts/test-env.sh`, then `/usr/bin/python3 -m pytest -q -n 4 -o addopts=""`. Result: **10038 passed, 0 failed, 14 skipped, 50 xfailed** (474 s). Matches the builder's numbers.
- T-293e harness (`reviews/T-293e-attack.py`, 187 rows): the output on main and on the branch is byte-identical, so **0 diffs**.
- Attack script before my additions (107 rows): **0 INV rows go from block to export** against c4a88acc. On HON rows, p10, t01, t13, t14 and r2-18 export.
- Dead code: none. C1 is really gone. `_t_pair_backs` is the older c4a88acc path, not C1.

**Fresh variants.** I added 38 new rows to `T-304-r1-attack.py` (r4-01..38; 37 INV, 1 EDGE), so it now has 145 rows. All of them target the two recoveries that remain.
- Against **main**: 0 INV rows go from block to export. That result is trivial, because main has no trend rule and exports all 37.
- Against **c4a88acc** (the trend rule without recoveries, which is the bar every earlier re-check used): **26 of the 37 INV rows block on c4a88acc and export on the branch.** The bar is not met.

**C3 "Y (YYYY: X)" flips (16).**
- **The sentence allow-list lets future wording and dates through.**
  - `_T_FUNC` contains "to", "be", "has" and "for", and the check strips every year, not only the pair year. Every one of these exports for "Turnover rose to £2.97m":
    - r4-01 "Turnover is to be £2.97m (2023: £2.41m)."
    - r4-02 "has to be"
    - r4-03 "Turnover for 2030 is £2.97m (2023: ...)"
    - r4-05 "... by 2030."
    - r4-15 "Turnover from 2028 is ..."
    - r4-14 the same with a fullwidth "２０３０"
  - r4-04 "Turnover in 2022 was £2.97m (2023: £2.41m)." exports as a rise, but Y is dated *before* X, so turnover fell.
- **Text before and after the sentence is checked only against the closed deny-lists `_T_NONACT` and `_T_MARK`.** The allow-list covers only the sentence itself.
  - Text after the sentence:
    - r4-06 "The £2.97m is a modelled figure."
    - r4-07 "These figures are aspirational."
    - r4-08 "(a) ... (a) Pro forma, if the merger completes."
  - A heading line before the sentence is never read:
    - r4-09 "2027 plan\n"
    - r4-10 "Sales budget for next year:\n"
    - r4-17 "> **Forecast**\n"
- **The claim side is too loose.**
  - The claim only has to *contain* the quote's words:
    - r4-12 "Turnover per site rose to £2.97m" is backed by "Turnover £2.97m (2023: ...)".
  - `_T_GENERIC` drops "average", so:
    - r4-11 "Average turnover rose to £2.97m" is backed by a total.
  - The claim year is not compared with the pair:
    - r4-13 "Turnover rose to £2.97m in 2023" is backed by "£2.97m (2023: £2.41m)". In that quote, 2023 is X's year.

**C2 year-column table flips (10).**
- **A heading or caption above the table is never read.**
  - r4-20 "Budget 2024\n| ... |"
  - r4-38 "**Projected figures**\n\n| ... |"
- **The corner header cell is only deny-listed.**
  - r4-21 "| Modelled | 2023 | 2024 |"
  - r4-22 "| Draft | 2023 | 2024 |"
- **The trailer is only the next non-blank line among the two after the table.**
  - r4-23: a qualifier on the 2nd line after the table ("Source: board pack.\nThe 2024 column is a forecast.").
  - r4-24: three newlines and then "Note: 2024 is a forecast." `lines[j:j+2]` are both empty, so the trailer is "".
- **A trailer with no year, qualifier or marker word passes.**
  - r4-25 "Second column is first half only." is read as "Missed bins fell to 80".
  - r4-35 "Pro forma figures for the enlarged group."
- **The generic-word drop lets the label match.**
  - r4-26 "Average turnover" equals the label "Turnover".
- **The claim year is not compared with the column.**
  - r4-28 "Staff rose to 82 in 2023", where 82 is the 2024 column.

**These still block correctly:**
- r4-16 swapped figures
- r4-18 "in our model"
- r4-19, r4-29 later claim year
- r4-27 C2 "per site"
- r4-31 homoglyph "2O24" header
- r4-32 "Actual | Modelled" second header
- r4-33 fullwidth "Forecast" corner
- r4-34 descending years with the wrong direction
- r4-36 wrong "tripled"
- r4-37 duplicated label

r4-30 (EDGE, a current-year column that may be a part year) exports on the branch.

**Critical: catastrophic backtracking in `_T_PAIR`.**
- **Location:** `claimcheck.py`, the `_T_PAIR` definition (in the T-304 block, next to `_T_FUNC`).
- **The pattern:** `\s*:\s*([^()]*?)\s*\)`. Three adjacent quantifiers can all match whitespace, so on a whitespace run with no closing `)` the regex runs in roughly cubic time.
- **Measured through the public `apply_rules` path,** with the quote "Turnover £2.97m (2023:" followed by N spaces (or NBSP, or " \n") and no ")":

  | Spaces (N) | Branch | main and c4a88acc |
  |---|---|---|
  | 500 | 0.4 s | – |
  | 1000 | 2.7 s | – |
  | 2000 | **19 s** | **0.01 s** |

  The regex alone takes 1.4 s at N=1000.
- **Why it matters:** PDF and Word text extraction often produces long whitespace runs, and evidence passages come from uploaded documents. One draft check can therefore hang a worker.
- **Existing test:** `test_long_input_is_linear` does not cover this shape.
- **Fix:** bound the group and anchor it on non-space characters, for example `\(\s*((?:19|20)\d\d)\s*:\s*([^()\s][^()]{0,40}?)\s*\)` (or strip the group after a bounded `[^()]{0,60}`). Add a linear-time test with 5000 spaces.

**Root cause.** This is the fourth round in which fresh variants of the remaining shapes break through: 11/16, then 18/26, now 26/37. The allow-list covers the sentence or the table rows. Everything around them (headings, captions, corner cells, trailers, the claim's own extra words and its year) is still deny-listed or not read at all.

**To pass (recommended): finish the scope cut.**
1. Remove the C3 and C2 recoveries as well, and ship c4a88acc's trend rule plus `_year_cell_conflict`. That is strictly tighter than main, has 0 INV flips by construction, and removes the `_T_PAIR` backtracking.
2. Keep the LOST_R4 tests and add the honest recoveries (p10, t01, t13, t14, r2-18) as expected blocks, with a follow-up task to design trend backing properly. That design would be a structured parse of the passage, not regexes. The fail-closed cost is that honest trend claims show as "needs a source", which a writer can fix by citing the figures without a trend verb.

**If you keep C2/C3 instead,** all of the following are needed.
- For C3:
  - the passage must have no year other than the pair year;
  - Y must be undated or dated after X but not later than the current year;
  - every word in the whole passage, not only the sentence, must pass the allow-list, and that includes any heading line before it;
  - drop "to", "be", "for", "by" and "from" from `_T_FUNC`;
  - the claim's content words must *equal* the sentence's content words, and "average", "per" and "rate" must not be treated as generic;
  - a claim year, if present, must equal Y's year (Y has no year, so block);
  - fix the regex.
- For C2:
  - every non-table line of the passage must pass an allow-list, or the table must be the whole passage;
  - the corner cell must be empty or one of Metric, Measure, Item, Year or £m;
  - the claim year, if present, must equal the Y column's year;
  - "average" must not be generic.
- Then fresh variants again.

**Low follow-ups (not blockers):**
- `_t_dated_pair_ok` now handles only "(YYYY: X)", so rename it `_t_comparative_ok`.
- The `claim: str = ""` defaults on both helpers are unused; with them, a missing claim silently means no recovery.

**Verdict: CHANGES.**
- Top issue: 26 fresh invented variants block on c4a88acc and export on the branch.
- Second issue: `_T_PAIR` catastrophic backtracking, 19 s on a 2000-space quote.

## Re-check 5

**Verdict: PASS.** Branch head dc269cd0, against origin/main 5079ecef. Reviewer: opus re-check, 2026-12-05.

Round 5 does what re-check 4 asked for: it removes the C2/C3 trend recoveries and ships c4a88acc's trend rule plus `_year_cell_conflict`. The checker is now only stricter than main. Honest trend recoveries are given up on purpose, and T-346 tracks bringing them back. I did not reopen that decision.

Evidence:
1. **Same code as c4a88acc.** `git diff --quiet c4a88acc HEAD -- .../claimcheck.py` is empty, and the blob hash is 2139c805 on both. Diff vs main in `app/` has 185 added lines and nothing removed. It adds `_year_cell_conflict`, which runs before the scope cache, and `_trend_unbacked`, which runs after `_dates_ok` and before `figures_in`. Each one sits behind `if ...: return False` inside `_figures_supported`, so neither can turn a block into an export. No existing line changes. The only edit to old tests is in `test_tender_claimcheck_t257.py`, 6 lines. **Regex timing:** I timed adversarial inputs at 5k, 20k and 50k repetitions: padded `went ... up to`, `up ` repeated in the quote, `by ` repeated, a long `year to ...` year cell, `made up up up`, and `annual annual ... increased`. Time grows in step with input size, about 0.07 s per 1k characters at worst (50k gave 3.3 s, 1.4 s and 0.09 s). Nothing grows faster than linear, so there is no catastrophic backtracking.
2. **Attack script, 145 rows, branch vs main:** **0 INV or EDGE rows go from block to export.** INV: 116 rows that exported on main now block, 4 still block, and 3 still export on both (m04, f03, r3x-24; these are known leftovers, not regressions). EDGE: 4 rows newly block and 1 still exports. **HON: 16 of 17 newly block vs main** (p01, p10, t01, t13, t14, r2-17/18/19, r3h-01..08). This is the expected cost of giving up recoveries. Only p08 still exports.
3. **T-293e harness:** 187 rows, output byte-identical on main and the branch (`cmp` clean), **0 diffs**.
4. **Full suite on the exact branch tree, `-n 4`:** **10075 passed, 30 skipped, 50 xfailed, 0 failed**, exit 0. `git merge-tree --write-tree origin/main HEAD` merges cleanly, and main has not touched `products/sme-council-tender-drafting/` since the merge base ed7d7c68.
5. **12 new invented trend claims of my own, all block on the branch** (main exported 8 of them): climbed and surged with a single figure, `jumped to 82` against `82 staff (2024)`, `declined to 1.2%` with one year, tripled at a ratio of 1.23, `went down` with both figures in the same year, `grew by 23%` with no stated change, `dropped to 14` against a table where 9 -> 14 is a rise, `increased to 40 vehicles` with an undated fleet, `up 4% on 2023`, halved at a ratio of 1.6, and `soared to 96%` with the colon form for one year only.

Follow-ups (not blocking):
- T-346: a structured trend parser to win back the 16 honest rows safely.
- m04, f03 and r3x-24 still export wrongly on main and on the branch. They are already logged as leftovers and should stay on the board.
- pyproject `addopts = "-q"` plus `-q` on the command line hides pytest's summary line. I counted results from the progress characters. Use `-q` once (or `-rA`) so evidence shows totals.
