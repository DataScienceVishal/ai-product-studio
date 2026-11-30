# Review: T-245 nits (branch p/sme-council-tender-drafting/T-245-nits, head 819039c9, base main 7c437885)

Reviewer: reviewer agent, 2026-11-30. Scope: `app/backend/app/tender/claimcheck.py` (+61/-11) and the new `tests/test_tender_claimcheck_t245.py`. I did not open eval/probes/.

## Verdict: CHANGES

The three nits are implemented and the tests pass. But two of the changes go further than the T-244 review asked, and both reopen silent false passes. A false pass is the dangerous direction: an altered claim goes to the council with no flag. The worst one is that a year or full date is now looked up anywhere in the cited passages, so a value from one year's row can be claimed for another year. Main flags that.

## Evidence

- Full backend suite on exactly 819039c9 (fresh Postgres 16, role studio/studio, python3.13 venv, Azure env unset, `pytest -q -o addopts=""`): **2174 passed, 1 skipped, 1 xfailed, 0 failed** (exit 0). T-244 merged at 2151/1/1xf, so that is +23, all from the new file.
- Named guards from T-243 and T-244 still flag on the branch: coincidental 92% ("We resolved 92% of complaints" vs "We run 92 vans; 3 complaints"), swapped counts (13 vans / 12 depots), "closed 40 cases" vs "40 opened, 38 closed", and an altered 4.9% vs 3.9%. No "figure occurs once in row" exemption was added.
- I ran a differential probe (`figures_supported`) on main's claimcheck.py and on the branch's, using the same inputs. The table below lists every case whose result differs, plus the relevant unchanged ones.

| Case: claim / quote / evidence | main | branch |
|---|---|---|
| "In 2024/25 we recorded 3 incidents" / "3 incidents" / rows `\| 2024/25 \| 5 incidents \|`, `\| 2025/26 \| 3 incidents \|` | flag | **pass** |
| "In 2024 we recorded 3 incidents" / "we recorded 3 incidents" / "In 2024 we recorded 5 incidents. In 2025 we recorded 3 incidents." | flag | **pass** |
| "Sickness absence in 2024/25 was 3.9% of working days" / "Sickness absence" / passages ["Prior year 2024/25: 4.6%. Reporting year 2025/26.", "\| Sickness absence \| 3.9% of working days \|"] | flag | **pass** |
| "Approved on 12 January 2026" / "Approved" / passages ["Approved: 21 January 2026.", "Board minutes 12 January 2026: budget set."] | flag | **pass** |
| "Staff completed 2025 training hours" / "training hours" / "Staff completed 1,480 training hours. Report for 2025." | flag | **pass** |
| "Operatives logged 2040 hours of training" (evidence 1,960 hours, "2040 target") | flag | **pass** |
| "We have 2000 bins serviced weekly" / ... / "We have 1,200 bins serviced weekly. Founded in 2000." | flag | **pass** |
| "We supported 1999 households" / "households" / "\| Households supported \| 1,250 \|  Established 1999." | flag | **pass** |
| "We provide 1:1 supervision on site" / "supervision on site" / "Supervision on site at a 1:4 ratio." | flag | **pass** |
| "Each operative gets 1:1 supervision for 4 weeks" / "supervision for 4 weeks" / "New operatives: supervision for 4 weeks at 1:3." | flag | **pass** |
| "Staffing ratio 1:1.5 on site" / "Staffing ratio" / "Staffing ratio 1:2.5 on site; 5 sites." | flag | **pass** |
| "We had 12 vans" / "all staffed" / "We had 12 depots in the region: all staffed." | flag | **pass** |
| "We run 12 vans" / "Fleet" / "Fleet: vans: 12, depots: 3" | flag | pass (nit 2, good) |
| "We run 3 vans" / "Fleet" / "Fleet: vans: 12, depots: 3" | pass | flag (nit 2, good) |
| "In 2026, we ran 12 vans" / "Fleet" / "Fleet: 12 vans. Year 2026." | flag | pass (`_is_year` comma fix, good) |
| "In 2025/26 we had 12 vans" / "vans" / "In 2024/25 we had 12 vans; plan for 2025 and 26 depots." | pass | flag (good) |
| "We employ 32 people" / "Staff" / "Staff: 32" | pass | flag (cost the builder noted; safe direction) |
| "Approved on 12/03/2026" vs "12/01/2026"; "Approved in March 2026" vs "12 January 2026" | pass | pass (old gap, not from this branch) |

## Critical issues

### C1. A year or full date anywhere in the cited passages now backs the claim (misattributed period passes)
`claimcheck.py:202-219` (`figures_supported` strips every `_YEAR` match from the span before the row/sentence check, and `_years_in` searches `" ".join(passages) + evidence`).
- **Why it matters:** in a tender answer, the year is what ties a figure to a period. Multi-year KPI tables and "this year vs last year" sentences are common in the evidence. A draft that gives last year's 3.9% as 2024/25, or gives a board-minutes date as the policy approval date, now passes silently. Main flags all four cases in the table above. The T-244 review (F3) only accepted skipping the neighbour word for a year in the **same row**. It did not ask for a passage-wide lookup. The test `test_year_anywhere_in_passage_backs` locks in that unsafe behaviour, because its passage holds two years (2025/26 and 2026).
- **Fix:** keep the year and date in the row/sentence scope check, as on main (the `_is_year` neighbour skip is fine). Fall back to the whole cited passages only when the passages hold exactly one distinct year or financial year (for example a single "Year to 31 March 2026" header). The same applies to the day and month of a full date. Add the four rows above as negative tests.

### C2. Any 19xx/20xx number is treated as a year, so an altered 4-digit quantity passes
`claimcheck.py:88-89` (`_YEAR`) together with C1's passage-wide lookup and `_is_year`.
- **Why it matters:** counts such as staff hours, bins, households and visits in the range 1900 to 2099 are realistic. "Staff completed 2025 training hours" passes whenever 2025 appears anywhere in the cited passages, for example as a reporting year, even though the evidence says 1,480. This is the altered-figure guard. Main flags it.
- **Fix:** most of this goes away with C1's scope fix. In addition, treat a 19xx/20xx as a year only when it is not directly followed by a unit noun (`hours`, `staff`, `bins`, ...). Simpler: only when it is preceded by a year cue (`in`, `since`, `from`, `to`, `during`, `FY`, `year`, a month, or start of cell) or appears in a financial-year or date form. Otherwise it goes through the normal figure and neighbour rules. Add "2025 training hours" as a negative test.

### C3. The "1:1" phrase hides an altered ratio when the quote omits it
`claimcheck.py:79-83` (`_ONE_TO_ONE`, applied in `fact_tokens` and `_missing_in_context`).
- **Why it matters:** "1:1 supervision" against evidence "1:4 ratio", or "1:1 for 4 weeks" against "at 1:3", is a material change: a staffing ratio is a costed commitment. Main flags it; the branch passes it, because the claim now has no figure to check. There is also a regex edge: `1\s*:\s*1(?![\d:])` matches the "1:1" inside "1:1.5", leaving ".5" as the figure "5". "1:1.5" against "1:2.5 ... 5 sites" then passes.
- **Fix:**
  - Treat the phrase as a token that must itself be backed. If the claim has the phrase, flag when the scope or passages hold a different ratio (`\d+\s*(?::|to)\s*\d+` other than 1:1). Only when no other ratio is cited does the phrase need no figure. That keeps the two replay false flags ("1-to-1 meetings" vs "individual meetings") fixed.
  - Tighten the lookahead to `(?![\d:.,]*\d)` so "1:1.5" stays numeric.
  - Add negative tests for "1:1 supervision" vs "1:4" and "1:1.5" vs "1:2.5".

### C4. A colon after a figure's words now wipes that figure's right neighbour in prose (coincidental-figure guard regression)
`claimcheck.py:277-279` (`_near_words`, `label=True`).
- **Why it matters:** `after = ""` fires whenever the next separator after the figure is a colon. In prose ("We had 12 depots in the region: all staffed") the scope figure 12 then has no words at all. Under `not (sl or sr)` it backs any 12, so "We had 12 vans" passes. Main flags it. This is the T-244 coincidental-figure class, and prose that ends in a colon-introduced list is common.
- **Fix:** blank `after` only when a figure directly follows the colon (`label and nxt and re.match(r":\s*£?\d", text[m.end() + len(after):])`), which is the "vans: 12, depots: 3" shape the nit is about. Add the prose case as a negative test.

## Suggestions (non-blocking)

- S1. The docstring fix for nit 2 is accurate now. The `_missing_in_context` docstring should also say that years are looked up in the row (after C1), and name the 4-digit-quantity rule (after C2).
- S2. "Approved in March 2026" against "12 January 2026" passes on both main and branch, because a month without a day is not checked. Consider requiring the month when the claim gives month + year. It would be a cheap addition to `_years_in`.
- S3. The `_YEAR` month alternation matches word prefixes ("4 decisions 2026", "5 marshals 2025" read as dates). This is only ever stricter, never a bypass, but anchor it with `(?:uary|ruary|ch|il|e|y|ust|tember|ober|ember)?\b` or a full month list.
- S4. The "Staff: 32" vs "32 people" cost (now flags) is the safe direction. Record it in the replay report next to the T-244 cost line, with a count from `eval/replay_fallback.py` on this branch. The builder did not report a replay number for this branch.
- S5. The test helper `ok()` defaults `passages` to `[ev]`, so most new tests never exercise the passage-vs-scope split that C1 is about. Add multi-passage negatives.

## What is good

- Nit 2's label handling for the "key: value, key: value" shape is correct, and the docstring (S1 from T-244) is now true.
- The `_is_year` "2026," fix is correct.
- Full dates require day and month, and the altered-day test flags.
- The suite is green and no earlier test was loosened.

---

## Re-review (head 73c82667, fixes at ed56b880 + test fix at 73c82667)

Reviewer: reviewer agent, 2026-11-30. I did not open eval/probes/. Differential probe: `figures_supported` on main, 819039c9 and 73c82667 with identical inputs.

### Verdict: CHANGES

C1, C2 and C3 are fixed, and all twelve of my exact failing inputs are pinned as negative tests (`NEG` in `test_tender_claimcheck_t245.py`). The vacuous `or True` test is gone; its replacements assert real behaviour in both directions. But C4 is only half fixed, and dropping the full-date check (part of the C1 fix) combined with nit 2's label rule opens a new escape for altered dates that main flags. Both are silent false passes in classes main already guards.

### Evidence

- Full backend suite on exactly 73c82667: see the "Suite" line at the end of this section.
- C1 (wrong period): all four original cases flag. New single-year-passage probes also flag: "In 2024/25 ... 3 incidents" vs "Reporting year 2025/26" + row; "in 2025 was 3.9%" vs "Reporting year 2025/26"; "in 2025/26" vs "Year to 31 March 2026"; "In 2025 and 2026 ..." vs a 2026-only passage; "Since 2019 ..." vs "Report for 2026"; "FY2025" vs "FY2026"; and the 2025-vs-2026 table rows. "In 2026 ... 3 incidents" against the 2026 row correctly passes.
- C2 (year cue + noun): "training in 2025 hours", "for 2000 households", "for 2000 of our households", "serve 2000 registered households", "Bins: 2000", "We run 2025 vans" all flag.
- C3 (ratios): "1:1" vs "1:10", "1:10" vs "1:1", "one-to-one" vs "1 to 4", "1 : 1" vs "1:4", "2:1" vs "1:1", and "1:1,5" vs "1:2,5" all flag. "1:1.5" vs "1:1.5" passes, as it should.
- T-243 and T-244 guards are unchanged on head: 92% vs 92 vans flags, 13 vans vs 13 depots flags, "closed 40" vs "40 opened, 38 closed" flags, 4.9% vs 3.9% flags. "Fleet: vans: 12, depots: 3" still backs 12 vans and not 3 vans; "Fleet - depots: 12; vans: 3" flags 12 vans.

### Critical issues

#### R1. C4 is only fixed when a word follows the colon; a figure after the colon still wipes the left figure's own noun
`claimcheck.py:308-309` (`_near_words`, `label=True`: `re.match(r":\s*£?\d", ...)`).
- **Why it matters:** the fix blanks `after` whenever the colon is followed by a digit. In prose, the words before that colon belong to the figure on the left, not to a following label. So "We had 12 vans" is backed by all of these, while main flags every one:
  - "We had 12 depots in the region: 4 north, 8 south."
  - "We had 12 depots: 3 staffed."
  - "We had 12 depots: £3m budget."

  This is the same T-244 coincidental-figure class as C4, and a colon-introduced breakdown is common in capability statements. 819039c9 had the same hole.
- **Fix:** blank `after` only when the figure is itself a label's value, meaning the text right before it ends in `label:` (`re.search(r":\s*$", text[:m.start()])`), as in "vans: 12, depots: 3". Add the three cases above as negative tests, and keep the positive "Fleet: vans: 12, depots: 3" test.

#### R2. The day and month of a full date are no longer checked, so an altered month passes against a "Label: D Month YYYY" source
`claimcheck.py:89` (`_YEAR` lost the day and month groups), `:239-244` (`_single_year` compares years only), `:258` (the date-aware substitution was removed), combined with nit 2's label left word.
- **Why it matters:** approval, review and certification dates are checked facts in tender answers. Main flags all of the following and head passes them. The day matches through the label word ("Approved" / "reviewed"), the year is a year, and nothing checks the month:
  - "Approved on 12 March 2026" vs "Approved: 12 January 2026."
  - "Last reviewed on 3 March 2026" vs "Last reviewed: 3 January 2026. Next review: 3 January 2027."
  - "Certified since 1 March 2024" vs "Certified since 1 June 2024."

  The NEG test only pins an altered day (12 vs 21), not an altered month.
- **Fix:** when the span has a full date (D Month YYYY), require the same day and month (first three letters, ordinal allowed) next to that year in the row or sentence scope, or in the one-year fallback. This is the check 819039c9's `_years_in` did, which flagged all three, but applied in scope rather than passage-wide. Add the three cases as negative tests. The prose form ("approved on 12 March" vs "approved on 12 January") passes on main too. It is fixed by the same check, so pin it as well.

### Suggestions (non-blocking)

- S6. `_RATIO` caps each side at two digits, so "1:1" vs "1:100" passes (main flags it). Use `\d+`. "1 in 4" and "one to four" are not treated as ratios either ("1 in 4" is flagged on main).
- S7. A 19xx/20xx count after a sentence, cell or `;` start, followed by a stop word or an `-ed` word, is read as a year. It then passes when it equals the passages' single year: "We service bins; 2000 are wheeled" and "Since 2000 trained staff joined" against "... 1,200 ... Founded in 2000." (main flags both). This needs a coincidence, so it is low risk. Dropping the `endswith("ed")` rule, or requiring a cue word rather than a bare boundary, would close most of it.
- S8. `_is_year` runs on `_norm_words` text, where function words after the year are already removed. So "In 2026 we ran 12 vans" sees "ran" as the next word and flags against "Fleet: 12 vans. Year 2026." (819039c9 passed it). "In 2025 we held 4 audits" vs "Report for 2025. We held 4 audits." also flags. This is the safe direction, but it is a false-flag cost on a common phrasing. Evaluate year context on the un-normalised span.
- S9. The 10:30 time-as-ratio cost is pinned by a test. Record it in the replay report together with S4's count.

### Suite

Full backend suite on exactly 73c82667 (Postgres 16 studio/studio, python3.13 venv, `pytest -q -o addopts=""`): **2187 passed, 1 skipped, 1 xfailed, 0 failed** (exit 0, 345 s). This is +13 on 819039c9's 2174, all in the T-245 test file.

## Re-review 2 (head 170dfc2c)

Reviewer: reviewer agent, 2026-11-30. I did not open eval/probes/. Diff reviewed: `git diff 51319b68 170dfc2c` (claimcheck.py +25/-3, test_tender_claimcheck_t245.py +45). The suite ran on c008290d, whose code tree is identical to 170dfc2c: the only difference is one line in NEXT.md. I ran a differential probe of `figures_supported` on main, 51319b68 and 170dfc2c with 66 identical inputs, using a `git archive` copy of each revision's `app/` package.

### Verdict: PASS

R1, R2 and S6 are fixed. Every exact failing input from the last round now flags, and the positives still pass. All three changes only tighten the check: `_dates_ok` can only return False before the existing logic runs, the R1 change adds a condition to the rule that blanks `after`, and the wider `_RATIO` only feeds the 1:1 guard. So they cannot open a new silent pass. What they add is false-flag cost, listed below as suggestions. None of it is a silent false pass.

### Evidence (main / 51319b68 / 170dfc2c)

- **R1:** all three inputs now flag (flag / PASS / flag): "We had 12 vans" against "We had 12 depots in the region: 4 north, 8 south.", "We had 12 depots: 3 staffed." and "We had 12 depots: £3m budget.". Positives are kept. "Fleet: vans: 12, depots: 3" backs 12 vans and does not back 12 depots. "Fleet - depots: 12; vans: 3" flags 12 vans. The table form "| Fleet | vans: 12 | depots: 3 |" backs both of its own label pairs.
- **R2:** "Approved on 12 March 2026" against "Approved: 12 January 2026.", and "Last reviewed on 3 March 2026" against "...3 January 2026...", flag (flag / PASS / flag). Two inputs flag on head that main also passed, so head is now stricter than main: "Certified since 1 March 2024" against "1 June 2024", and the prose "approved on 12 March" against "12 January" (PASS / PASS / flag). "Approved 12 January 2026; reviewed 12 March 2025." also flags now. Positives pass: the same date, "12th March" against "12th March, 2026", "12 Mar" against "12 March", "Held 1-3 March 2026", the "1 April 2025 to 31 March 2026" range, and a yearless "12 March" in scope with "Year to 31 March 2026" as the passages' only year. The altered range end ("31 May 2026") flags.
- **S6:** "1:1" against "1:100" flags (flag / PASS / flag). "1:1" against "1:1" passes.
- **T-243/T-244 guards are unchanged on head:** 92% vs 92 vans flags, 13 depots vs 13 vans flags, 4.9% vs 3.9% flags, "In 2024/25" vs "Reporting year 2025/26" flags, "closed 40" vs "40 opened, 38 closed" flags (the pinned form), and "In 2026 ... 3 incidents" against the 2026 row passes. "We serve 2000 households" against "Founded in 2000. 1,200 households." flags on head, while main passes it.
- **Tests:** the new tests pin all three R1 inputs, R1's label positives, the three R2 inputs plus the prose form, the wrong-year form and the single-year form, R2 positives, and S6 in both directions. All assert real behaviour.

### Suggestions (non-blocking; S10 is cheap and worth doing before merge)

- **S10. `_DATE` matches month prefixes (`m + "[a-z]*"`), so ordinary words after a count are parsed as dates.** This applies at claimcheck.py:241. A claim then flags whenever the source puts the words in a different order. Each of these passes on main and 51319b68 and flags on head:
  - "4 junior staff" against "Junior staff: 4"
  - "3 separate depots" against "Depots: 3 (separate sites)"
  - "12 market towns" against "Market towns served: 12"
  - "5 marketing staff" against "Marketing staff: 5"
  - "3 decision makers" against "Decision makers: 3"
  - "Up to 12 may attend" against "Attendees: up to 12"

  The "Label: N" form is common in capability statements. Fix: match real month names only, with `\b` after them: `jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?`. "12 may attend" stays ambiguous, which is acceptable. `_YEAR_CUE` (line 90) uses the same prefix pattern. There it is less harmful, but the same fix applies. Add the six inputs above as positive tests.
- **S11. Numeric date forms in the source now flag a correct written-out date.** "Approved on 12 March 2026" flags against "Approved: 12/03/2026" and against "2026-03-12", while main and 51319b68 pass both. This is the safe direction, but certificates and policy tables often use numeric dates. Either parse `D/M/YYYY` and ISO dates into the same (day, month, year) form, or skip `_dates_ok` when the scope has a numeric date with the same year. Record the cost in the replay report if you defer this.
- **S12. The wider `_RATIO` reads a year range as a ratio.** "We hold 1:1 meetings" now flags against "Meetings: 2025 to 2026 programme, 1:1." (PASS / PASS / flag). The guard scans every cited passage, so any "2025 to 2026" anywhere trips it. Exclude pairs where both sides are 19xx/20xx years, or cap each side at three digits.
- **S13 (pre-existing, from nit 2 at 819039c9; I missed it in the earlier rounds).** "We closed 40 complaints" is backed by "Complaints: 40 received, 38 closed." because the label word "complaints" matches the claim's noun and the verb is ignored. Main flags this only by accident: its value had no word on the left. The same shared-noun pass happens on main in prose ("40 complaints received, 38 closed"), so this is the documented "shared neighbour" known limit, not a new class. Add the label form to the known-limit note in `_missing_in_context` and to the T-244 replay report.
- **S14. Performance nit.** `quote_scope(quote, pool)` is now evaluated for every claim as the argument to `_dates_ok`, even when the span has no date, and again three lines later. Compute it once, after the `figures_in(span, quote)` early return or inside `_dates_ok` only when `mine` is non-empty. The cost is small, but it applies on every claim.

### Suite

Full backend suite on c008290d (code identical to 170dfc2c), Postgres 16 studio/studio, python3.13 venv, AZURE_OPENAI_* unset, `cd app/backend && pytest -q -o addopts=""`: **2203 passed, 1 skipped, 1 xfailed, 0 failed** (exit 0, 335 s). This matches the builder's report and is +16 on 73c82667's 2187, all in test_tender_claimcheck_t245.py.

## Re-review 3 (29767ce8)

Reviewer: reviewer agent, 2026-11-30. Scope: `git diff 1a7d1eb8 29767ce8` only. In claimcheck.py, `_DATE` now matches only real month names and short forms, followed by `\b`. Seven tests were added. The coordinator is running the full suite on 29767ce8, so I did not run it. I did not open eval/probes/.

### Verdict: PASS

S10 is fixed, and nothing that was correct before has changed. I re-ran my 72 probe inputs (the 53 from Re-review 2, the 9 S13 label-verb cases and 10 new month cases) on main, 170dfc2c and 29767ce8. Exactly six results changed between 170dfc2c and 29767ce8. All six went from flag to PASS, and all are S10 false flags: "4 junior staff", "3 separate depots", "12 market towns", "5 marketing staff", "3 decision makers" and "2 janitors". Each now matches main. All other results are identical:

- **R2 negatives still flag.** These cover an altered month (12 March vs 12 January, 3 March vs 3 January, 1 March vs 1 June), the prose form without a year, and a wrong year in the same sentence.
- **New short-form and case checks:** "12 Sept. 2026" vs "12 January 2026" flags, "3 June" vs "3 July" flags, and "1 May" vs "1 March" flags. "12 SEPTEMBER 2026" vs "12 Sep 2026" passes, and "3 Jun" vs "3 June" passes.
- **R2 positives still pass:** the same date, "12th March", "12 Mar", "Held 1-3 March 2026", the April-to-March range, and a date with no year in a passage that has one year.
- **R1, S6 and the T-243/T-244 guards are unchanged.**
- The claimcheck test files T-243, T-244 and T-245 on 29767ce8 give 114 passed and 1 xfailed.

S11 to S14 from Re-review 2 are still open as non-blocking suggestions. "Up to 12 may attend" against "Attendees: up to 12" still flags. That is an accepted cost, because "May" is a real month.
