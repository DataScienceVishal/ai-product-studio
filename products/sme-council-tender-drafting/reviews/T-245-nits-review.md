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
