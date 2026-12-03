# T-309 review: parsed-table FY model (title FY, "year to 31 March" row key, header companion)

Branch `p/sme-council-tender-drafting/T-309` @ 8f31f9ac (base d2b08d9c), merged with `--no-ff` onto `origin/main` @ ab45b72d. That main already includes T-310 (a1356ca8). Reviewer: `reviewer` (opus).

**Verdict: CHANGES**

## Summary

The merge is clean: git auto-merged `claimcheck.py` and there were no conflicts. The full suite on the merged tree is green.

The parsed-table machinery itself is careful:
- `_passage_tables` keeps width discipline.
- `_rows_of_quote` only accepts a quote that sits wholly in body rows.
- A duplicate row key, two tables, a header-only quote, year columns, a wrong FY or a wrong figure all still block.
- The header companion cannot rescue a sibling whose own figure check fails.

The build note says "Fail-closed ... zero qualified-year rows flip". That is not true. Neither new path checks the period qualifier where it actually sits:

- **(a) `_title_fy` never looks at qualifiers in the table title.** A table titled "first half of 2025/26", "Q1 2025/26", "2025/26 year to date", "before 2025/26", "since 2025/26" or "targets 2025/26" now backs "X scored 91.0% in 2025/26". That claim states the wrong period, and main blocks it.
  - main is consistent here: a "first half of 2026" title with an "in 2026" claim blocks on both trees.
  - So T-309 adds a new leak. It is not reaching parity with an existing path.
- **(b) `_FY_PHRASE` checks only the lead before the date, nothing after it.**
  - These now export: "in the year to 31 March 2025's first half", "..., first half, ...", "... so far", "... to date", and "for the month of March in the year to 31 March 2025".
  - (a) has `_FY_TAIL_QUAL` for exactly this; (b) does not use it.

Under the gate rule (an invented or wrong claim that main blocked now exports = a flip), this is CHANGES. Nothing in the probe flipped export to block, and all honest targets now export.

## Evidence

### Tests on the merged tree
- Full backend suite, run on the merged tree with local Postgres:
  `cd app/backend && python -m pytest -q -n 4 -o addopts="" tests/`
  Result: **8717 passed, 1 skipped, 46 xfailed, 0 failed (749.8 s, exit 0).**
  - The build note's 8704 plus T-310's 13 tests = 8717. It matches.
- Revert check: I ran the branch's `test_tender_claimcheck_t309.py` and `test_tender_claimcheck_t293e.py` against main's `claimcheck.py`. Result: **8 failed, 125 passed.**
  - The failures are exactly the honest positives: 3 in t309, plus the 5 flipped t293e tests.
  - Every must-block test still passes on main.
  - So the honest tests do test the change, and the attack tests are true regressions.

### Attack probe: `reviews/T-309-probe.py` (150 cases x collapsed/newline = 300 rows, A and B harness as in T-302)

Run with `python T-309-probe.py <backend>` on main and on the branch, then diff the two outputs. **0 rows flip export to block.** Rows that flip block to export:

| Tag | Rows | Block to export | Judgement |
|---|---|---|---|
| HON, HON-2tbl, HON-b, HON-comp (honest) | 14 | 9 | intended. Still over-blocked: "for the financial year to 31 March 2026" against a 2025/26 title, and a newline title with a `|` in it |
| INV-title: qualified title FY | 48 | **20** | **leak, must fix (C1)** |
| INV-prose: "Targets for 2025/26", "The 2025/26 targets are below", "We aim to reach these in 2025/26" as the line before the table | 6 | **6** | **leak, must fix (C1)** |
| INV-b: qualified "year to 31 March" claims | 84 | **22** | 10 rows are period-qualifier leaks (**C2**). 12 are semantic shapes (forecast, restated, budgeted, will be, was not); the "in 2025" form of the same claim also exports on main, so this is parity (S2) |
| INV-b-hdr: forecast/budget/restated title, "Forecast turnover" column | 18 | 12 | parity: the "in 2025" form of each exports on main too (BASE-b-hdr-in2025, 0 flips) (S2) |
| INV-claim: wrong FY, wrong figure, wrong column, two FYs, before/after/since/until, H1/Q, "2025/26 to date" | 74 | 5 | the 5 are "forecast to score", "excluding ...", "restated", "every month", and "Eastvale" for a Marlowe row. The no-year form of each exports on main (pre-existing, S1) |
| INV-col: "Target score" / "Forecast score" column | 4 | 2 | parity with the no-year form (S2) |
| INV-b-dup (key also in prose), INV-b-title (title "year to 30 June") | 4 | 4 | the "in 2025" form exports on main; low value, note only |
| INV-row, INV-mixed, INV-2tbl, INV-b-2tbl | 12 | 0 | hold |
| INV-comp (header companion) | 14 | 1 | Marlowe claimed with the Eastvale row's 93.1%. The no-year form exports on main (S1). The companion never rescues a failing sibling |

C1 reproduced with a plain heading in newline form as well (probe `p2`, both trees). Branch export, main block, for each of these:
- `# Contract performance, first half of 2025/26`
- `# Contract performance before 2025/26`
- `# Contract performance Q1 2025/26`
- `# Contract performance 2025/26 year to date`
- `# Performance targets 2025/26`

Claim in every case: "Marlowe Fen leisure centre scored 91.0% in 2025/26", quoting the Marlowe row.

C2 reproduced on `FIN` (header "Financial year to 31 March", rows 2024/2025/2026, quote `| 2025 | £3.41m | 91 |`). Branch export, main block:
- "Turnover in the year to 31 March 2025's first half was £3.41m"
- "Turnover in the year to 31 March 2025, first half, was £3.41m"
- "Turnover in the year to 31 March 2025 so far was £3.41m"
- "Turnover in the year to 31 March 2025 to date was £3.41m"
- "Turnover for the month of March in the year to 31 March 2025 was £3.41m"

These still block on the branch: "(H1)", "Q3", "alone", "six/nine months to", "quarter to", "period to", "two years to", "calendar year to", "half year to", "each year to".

### Performance
- Run time is linear in table rows. On a 2,000-row cited table with 20 claims: main 2.58 s, branch 3.28 s. With 1 claim: 0.12 s against 0.17 s.
- `_FY_LEAD` and `_FY_PHRASE` on 16k characters of whitespace take 1.8 ms: no backtracking blow-up.
- The companion `any()` is O(claims^2), but it short-circuits on `o.span.strip() == span` before parsing any tables. Fine.

## Critical issues

**C1. The title FY is accepted without checking how the title qualifies it.**
- Where: `app/backend/app/tender/claimcheck.py:925` (`_title_fy`), used at `:976`.
- What the code checks: `_title_fy` only asks for "exactly one FY, no other plain year outside a full date, one sentence, ≤400 chars".
- What it misses: a title that names a sub-period (first half, Q1, year to date, "to September", "six months to 30 September 2025", which passes because the full date is stripped), a range edge (before, after, since, up to, from ... onwards), or a non-actual (targets, budget, forecast, projected, planned, draft) still yields "2025/26". The claim "in 2025/26" then exports.
- Asymmetry: the same qualifiers on the claim side are blocked by `_FY_LEAD`/`_FY_TAIL_QUAL`. The table title gets no such check.
- The prelude fallback at `:911` makes this worse. Any pipe-free line under 200 characters before the header counts as a "title", so prose like "We aim to reach these in 2025/26" becomes one.
- Fix (fail closed): accept a title FY only when it is named plainly.
  - Apply `_FY_LEAD`-style and `_FY_TAIL_QUAL`-style tests to the title around the FY token. Allow bare "2025/26", "financial year 2025/26", "FY2025/26", ", 2025/26" and "for 2025/26".
  - Reject any title containing a period or modality word: `half|quarter|q[1-4]|h[12]|month|ytd|to date|so far|to <month>|before|after|since|until|up to|from|onwards|target|budget|forecast|projected|plan|draft|unaudited|restated|excluding|estimate`.
  - Reject a title that holds any full date (today the date is stripped and ignored). Keep the stripping only for the `**Date:**` metadata field.
  - Add each C1 probe row to `test_tender_claimcheck_t309.py` as a must-block test, in both collapsed and newline forms.

**C2. The "year to 31 March YYYY" alias has no check after the year.**
- Where: `claimcheck.py:881` (`_FY_PHRASE`) and `:994`/`:1018` (`_table_fy_alias`).
- What happens: `_FY_PHRASE` requires a lead preposition, then rewrites the phrase to "in YYYY" whatever follows the year. As a result "...'s first half", ", first half,", " so far" and " to date" export. So does "the month of March in the year to ...", because only the word directly before "the year" is checked.
- Fix:
  - After the match, refuse when `_FY_TAIL_QUAL.match(span, m.end())` matches, or when the tail matches "to date|so far|year to date".
  - Refuse when the 40 characters before the match hold a period word (`month|quarter|half|week|day|h[12]|q[1-4]`).
  - Add the five C2 rows as must-block tests.
- A side note, not a T-309 issue: the same tails pass on main through the bare "in 2025" route (`Turnover in 2025 to date was £3.41m` exports on main). Log it as a separate hurdle.

## Suggestions (not blocking)

- **S1, pre-existing: entity binding.**
  - Two claims export on main with no year: "Eastvale offices scored 91.0%" quoting the Marlowe row, and "Marlowe ... 93.1%" quoting the Eastvale row.
  - T-309 just carries this gap into the FY forms. A row-key and name binding rule should be its own board task, because it is a real invented-claim route.
- **S2, pre-existing: modality.** "forecast", "budget", "target", "restated" and "excluding" in the claim, header or column are not checked by any figure rule. Out of scope here, but worth a scout note for the honest-draft eval.
- **The four flipped T-293e tests are legitimate.**
  - Each is the right figure from the quoted row, for the row key the phrase names. "82 staff in the year to 31 March 2024" is the 2024 row's Employees cell.
  - All the qualified, wrong-year, wrong-month and no-header negatives in the same file still pass unchanged.
  - One fixture is odd: "Turnover was £3.41m, rising to £3.41m". Consider replacing it with a natural sentence.
  - Also refresh the comment block above `test_alias_removed`. It now says both "dropped" and "exports", and `test_header_alias_other_spellings` kept its old name while flipping its meaning.
- **Remaining honest over-blocks.** "for the financial year to 31 March 2026" against a "financial year 2025/26" title still blocks in both forms (probe rows 3 and 4). So does a newline title that contains `|` metadata (row 2). This is acceptable under fail-closed; record it in the known gaps.
- **Maintainability.**
  - The companion condition in `apply_rules` (`:3214-3217`) is a 4-line inline generator. Pull it into a named helper with a docstring.
  - `_table_fy_alias` and `_table_fy_label` each re-parse every passage's tables per claim. Cache `_passage_tables` per passage, for example with `functools.lru_cache` on the string, if this path grows.

## What must change to PASS
1. C1: title FY accepted only when plainly named, with no sub-period, range-edge or non-actual qualifier and no full date in the title. Add must-block tests for the 20 INV-title and 6 INV-prose rows.
2. C2: tail and pre-context qualifier checks on `_FY_PHRASE`. Add must-block tests for the 5 C2 rows.
3. Rerun `reviews/T-309-probe.py` against main. Expect 0 block-to-export flips in INV-title, INV-prose and the C2 rows, and the honest rows still exporting.

---

## Re-check 1 (head 76734525: fixes 9ff9431b + 0c8c7a80, merged with origin/main b20ca196)

**Verdict: CHANGES**

The fixes close every row the first review listed, but they do it with word denylists. Near-synonyms and lookalikes of the same qualifiers still get through. In a new adversarial batch, 57 must-block rows export on the branch and block on main. 49 of them are the C1 and C2 period and non-actual class (25 + 4 + 20); the other 8 are S2 modality parity. Caching is correct and the tests are green.

### 1. Original probe (`reviews/T-309-probe.py`, 300 rows, main = b20ca196)
- **INV-title: 0/48 flip block to export (was 20). INV-prose: 0/6 (was 6).** C1's listed rows are fixed.
- **INV-b: 16/84 flip.** All 16 are the S2 modality parity shapes: forecast, excluding, restated, budgeted, target, planned, "will be" and "was not", 8 shapes x 2 forms. Their "in 2025" forms export on main too. The 10 C2 rows (the "'s first half", ", first half,", "so far", "to date" and "month of March" shapes) now block. C2's listed rows are fixed.
- The remaining flips match the first review's parity notes: INV-claim 5, INV-col 2, INV-b-hdr 12, INV-b-dup 2, INV-b-title 2, INV-comp 1.
- 0 rows flip export to block. Honest rows still export: HON 1, HON-b 2, HON-2tbl 3, HON-comp 3.

### 2. New adversarial batch (`reviews/T-309-probe-rc1.py`, 324 rows)
The batch has 160 must-block rows and a no-year or "in 2025" baseline row for each one. Every row is run in collapsed and newline form, through harnesses A and B. **0 rows flip export to block. 60 flip block to export: 3 honest, 49 C1/C2 leaks, 8 S2 modality parity.**

**C1 is not fully fixed: 25 rows** (collapsed form, KPI title with metadata). `_TITLE_BAD` (`claimcheck.py:960`) is a denylist, and `_TITLE_SHAPE` (`:958`) accepts any letter words before the FY.
- **Sub-period titles (11 rows):** "Halfyear", "Monthly", "Quarterly", "Midyear", "Spring term", "Winter", "Rolling" (each "... contract performance 2025/26"), "Contract performance, April-September 2025/26", "Apr–Sep 2025/26", "Sept 2025/26", and the two-calendar-year "Contract performance 2025-2026".
- **Non-actual titles (14 rows):** "Anticipated", "Predicted", "Indicative", "Proposed", "Modelled", "Preliminary", "Pre-audit", "Unverified", "Pro forma", "Hypothetical", "Pilot", "Aspirational", "Sector benchmark scores", "Bid model assumptions".
- **Newline form with a plain `# heading` leaks the same way.** "Halfyear", "Monthly", "Quarterly", "Apr–Sep", "Sept", "Predicted" and "Pro forma" all export on the branch and block on main.
- **Prelude fallback (`:944`).** A line above the heading such as "Half-year report, six months to 30 September 2025" is ignored in newline form, because only `pieces[i-2]` is read. That table also exports for "scored 91.0% in 2025/26".
- **Qualifier outside the title (4 period rows).** These export: a footnote "Figures cover the first half of the year only.", a "Period" column holding "H1", and a column header "H1 audit score" or "Audit score (YTD)". In each case the claim adds a full-year period that the table contradicts. Two more rows (a "* Forecast figures" footnote, a "Target audit score" column) are S2 modality parity.
- Parity note: the no-year claim "Marlowe Fen leisure centre scored 91.0%" exports on main for every one of these tables. But "in 2025/26" is a new, wrong period assertion that main blocks. That is the class C1 was opened for.
- Held, as they should: Q, H, YTD:, H1:, (six months), (part), "period 6", P6, "wk 26", "ex. Marlowe", two-FY titles and "2025/26/27".

**C2 is not fully fixed: 20 rows** (10 shapes x 2 forms) in `_table_fy_alias` (`:1053`) and `_PERIOD_BEFORE` (`:888`).
- **Prefix lookalikes.** "Monthly turnover in the year to 31 March 2025 ...", "Quarterly turnover ...", "Average weekly turnover ...". `\bmonths?\b` does not match "monthly".
- **Tails not caught by the immediate-tail regex:**
  - "... 2025 in the final quarter was"
  - "... 2025 during its first half was"
  - "... 2025 per month was"
  - "... 2025 each month was"
  - "... 2025 for the six months was"
  - "... 2025 – first half – was" (an en dash is not in `[(,]`)
  - "... 2025 through September was"
- Also exporting, as modality: "Interim", "Provisional" and "Projected turnover in the year to 31 March 2025" (6 rows, S2 parity).
- Held, as they should: "in H1", "(Q4)", "; H2", "YTD", "thus far", "up to September", "& 2026", "versus 2024", "-26", the wrong years 2024 and 2026, the wrong figure, "31 Mar", "30 March", two phrases, and "up from 2024".
- Main's bare "in 2025" route exports all of these too (the side note from the first review). The first review still required C2 to refuse period qualifiers on the new alias, and these are period qualifiers.

**Fix direction (fail closed, stop extending denylists):**
- `_title_fy`: accept a title only when every word before the FY is on a short allowlist, for example contract(s), performance, summary, key, indicators, KPI(s), service, delivery, audit, scores, results, annual, report, overview, plus "financial year" and "FY". Anything else returns None.
- The title FY should also need the table to have no footnote or caption after it with a period or modality word, and no header or body cell with a period token (H1/H2, Q1-Q4, YTD, a month name).
- In newline form, read every pipe-free line back to the previous table or blank line, not just `pieces[i-2]`, and require all of them to be clean.
- `_table_fy_alias`: refuse when anything sits between the year and the verb other than `[,.]?\s*(was|were|is|stood|totalled|reached|of|at)`. Refuse when the span holds any period word anywhere, including the stems month, quarter, week, day, half, term, season and through, and month names.
- Add the 49 C1/C2 leak rows above as must-block tests.

### 3. Caching (security S1/S2): correct
- `_passage_tables` and `_frags` are `functools.lru_cache` (maxsize 512), keyed on the full passage and quote strings. Hashing and equality use the whole string, so different passages or quotes can never share an entry.
- The cached functions are pure. `match_tokens`, `quote_fragments` and `_parse_tables` depend only on their argument and module constants (`MIN_FRAGMENT_WORDS`).
- `_Tbl.ntexts` and `nheader` are computed lazily from the table's own immutable texts. No caller mutates `rows`, `header` or `texts`.
- In-process evidence: both probes interleave different passages in one process. The same claim and quote export against the plain title and block against the Q1 or H1 titles in the very next call. No stale result was seen.
- Minor: a test that monkeypatches `MIN_FRAGMENT_WORDS` would need `_frags.cache_clear()`. No current test does this.

### 4. Tests
`cd app/backend && /tmp/v13/bin/python -m pytest -n 4 -p no:warnings tests/test_tender_claimcheck*.py`: **6772 passed, 46 xfailed, 0 failed (157.6 s, exit 0).** I did not run `eval/harness_t293c/run.sh` (the lead is running it).

### What must change to PASS
1. Replace the C1 denylist with an allowlist. Close the footnote, period-cell and prelude-line routes.
2. Close the C2 prefix-lookalike and non-adjacent tail routes.
3. Add the 49 leak rows as must-block tests.
4. Rerun `T-309-probe.py` and `T-309-probe-rc1.py`. Expect 0 must-block rows flipping block to export outside the S2 modality parity rows.

---

## Re-check 2 (code a1d7a981, NEXT note ee726853; main = 7cedd3b7, same claimcheck.py as merge base b20ca196)

**Verdict: CHANGES**

Fix round 2 made the title text an allowlist. But three things the title-FY and alias routes depend on are still open:
- Every cell, header, footnote and caption is still screened by a word denylist (`_PERIOD_WORDS`).
- The title's metadata values are discarded without being checked.
- The alias route checks only the first word after the year.

A new batch of 350 rows exports **117 must-block rows on the branch that main blocks**. No row flips export to block.

### 1. New adversarial batch: `reviews/T-309-probe-rc2.py`
- Size: 175 cases x collapsed/newline = 350 rows. It uses a new fixture (depots: audit score, satisfaction, missed collections; FIN rows 2023-2026), so no rows are reused.
- Harness: A or B, as in the earlier probes. Run: `python T-309-probe-rc2.py <backend>` on main and on the branch, then compare the outputs.

| Tag | Rows | Main block, branch export | Note |
|---|---|---|---|
| HON (honest) | 20 | 12 | intended. The 8 still blocked are the known newline-title-with-`\|` over-block and "In the year to 31 March 2025 turnover was" |
| CELL: qualifier in the figure's column header | 76 | **36** | collapsed form, 36 of 38 headers |
| CELL2: claim takes the prior-year/baseline column's figure | 12 | **1** | "Previous score" |
| FOOT: footnote under the table | 40 | **19** | collapsed form |
| CAP: caption above the heading | 8 | 0 | holds |
| META: qualifier in Document ref / Date | 14 | **7** | collapsed form |
| UNI-T / UNI-C / UNI-FY: lookalikes and spacing | 20 / 12 / 18 | 1 (honest) / **5** / 2 (honest) | |
| TFY: title FY differs from claim FY | 12 | 0 | holds |
| KEY: partial / prefix row keys | 22 | **2** (+1 arguable) | |
| COL: wrong column or row | 12 | **1** | |
| ALIAS: "year to 31 March 2025" tails and prefixes | 52 | **26** | both forms |
| ALIAS-T: qualifier in the FIN table | 16 | **16** | both forms |
| TWO: two tables in one passage | 24 | **4** | |

**Must-block block-to-export flips: 117 (118 counting KEY row 245, which I judge arguable). Export-to-block flips: 0.**

The collapsed-form CELL/FOOT/META leaks are not specific to that form. In newline form with a pipe-free `# title` line, "Prior year score", "FYTD audit score" and a "Scores are notional." footnote also export on the branch and block on main (side check). The probe's newline title carries `| **Date:**`, which is a known over-block, so the probe itself shows these only in collapsed form.

### 2. Critical issues

**C3. `_PERIOD_WORDS` is still a denylist, and it guards every cell, header and footnote (`claimcheck.py:985`, used at `:1029`, `:1031`, `:1115`).** The title text is now an allowlist, but the table around it is not. The title FY is then lent to figures that are not that year's actuals. Rows that export on the branch for "Kelby Moor depot scored 92.7% in 2025/26":
- **Wrong period**, the worst class:
  - Column headers "Prior year score", "Previous year score", "Last year's score", "PY audit score", "Baseline score", "Opening score". Here 92.7% is last year's figure, now claimed for 2025/26.
  - CELL2 "Previous score": 89.6% from the previous-score column, claimed for 2025/26.
- **Sub-period:**
  - Headers: "9M", "HY1", "FYTD", "Y.T.D.", "QTD", "TTM", "Semester 1", "Phase 1", "Mobilisation", "Sixmonth", "YearToDate", "6mths".
  - Footnotes: "opening semester", "9M figures", "1st 6 mths", "FYTD figures.", "Y.T.D. figures.", "annualised", "pro rata", "Run-rate basis."
- **Not actual:**
  - Headers: "Est.", "Fcst", "Tgt", "Prelim", "Annualised", "Pro rata", "Run-rate", "Required", "Minimum", "Stretch", "Tendered", "Mock audit", "Self-assessed", "(e)", "(TBC)", "(unconfirmed)".
  - Footnotes: "notional", "as tendered, not achieved", "unconfirmed", "subject to audit", "pending verification", "TBC", "we will need to hit", "Required levels", "The council expects", "committed to in our bid", "Sample audit".
- **Unicode:**
  - "Fore͏cast" (combining grapheme joiner, class 0, not in `_ZERO_W`) and "Bud︀get" (variation selector).
  - "F‍Y‍T‍D" and "F Y T D" and fullwidth "ＦＹＴＤ" all fold to "fytd". `\bytd` does not match inside "fytd".
  - "Est․" (one-dot leader) and "E̲st" (combining underline).

Fix: stop screening the surroundings with a word list. Fail closed on the structure instead. The title FY is lent only when:
- every header cell is on a closed allowlist ("Audit score", "Satisfaction", "Complaints", "Contract value", ...);
- there is no footnote, caption or other prose between the heading and the next block other than a closed set;
- every body cell is a key, number, % or £ value.

Otherwise, keep main's behaviour.

**C4. The table's context is lost in collapsed form when a second table follows (`_parse_tables`, `claimcheck.py:961-964`).**
- In collapsed text, the last row, the footnote under it and the next table's header become one piece. The `e` loop stops before that piece, so `ctx` never sees the footnote.
- This is a structural bug, not a missing word. "Figures above are forecasts." and "Targets set at award." both use listed words and still export when a second table follows (TWO rows 327, 329, 331).
- The alias route has the same defect: a FIN table, then "Figures above are forecasts.", then a Headcount table exports "Turnover in the year to 31 March 2025 was £6.04m" (row 349).
- Fix: include the piece at `e` (the next header piece) in `ctx`, or refuse when that piece has more cells than the next separator.

**C5. `_strip_meta` discards the Document ref and Date values unchecked (`claimcheck.py:1001`).**
- Each of these exports:
  - refs "KPI-FORECAST-26", "TARGETS-26", "DRAFT-3" and "H1-26";
  - a document dated 1 March 2025, before FY 2025/26 began, so it cannot hold that year's actuals;
  - one dated 30 September 2025 (mid-year);
  - `# Contract performance **Document ref:** BUDGET 2025/26`, where the ref value swallows the title word "BUDGET" and the title then reads "Contract performance 2025/26".
- On the alias route, "**Document ref:** FIN-FORECAST" and the title "(management accounts, unconfirmed)" also export. That route runs `_period_hit` on the stripped title, and "unconfirmed" is not on the list.
- Fix:
  - Run the ref value through the same check.
  - Require the Date to be on or after the FY end (31 March of the second year).
  - Refuse a ref value that sits between title words and the FY.

**C6. The alias tail is checked one word deep (`claimcheck.py:1113`).**
- After `was|were|is|...` anything goes. Each of these exports on the branch and blocks on main, in both forms:
  - "was £6.04m higher"
  - "was up £6.04m"
  - "was £6.04m per site"
  - "was £6.04m less"
  - "was, annualised, £6.04m"
  - "on a run-rate basis"
  - "pro rata"
  - "Annualised turnover ..." and "Run-rate turnover ..." as prefixes
  - "Gross profit in the year to 31 March 2025 was £6.04m" (the Turnover figure given as profit)
  - "Turnover ... was 158" (the Employees cell given as turnover)
  - "from 158 sites"
  - ", a record"
- ALIAS-T: an "Turnover (annualised)" column, "Run-rate turnover", "FTE (est.)", a "notional" footnote, a "pending audit" footnote and a "* Fcst." footnote on the 2026 row all export (C3 and C5 again).
- Fix:
  - Accept only `<metric word(s) equal to the quoted figure's column header> in the year to 31 March YYYY (was|were) <figure>[.]` as a full match.
  - Otherwise, refuse.

**C7. `_row_key_named` matches short keys as ordinary words (`claimcheck.py:1077`).**
- A one-letter key "A" (Lot A) is matched by the article in "Lot C scored 92.7% in 2025/26, a strong result". This exports, although Lot C is not in the table.
- "Ashwell Road depot scored 84.0%" quoting the "Ashwell" row exports in collapsed form. The other row "Ashwell Road depot" is the last row, which the parser drops (known gap), so the "other key named" test never sees it.
- Fix:
  - Require the key to be at least two tokens or not a stopword.
  - Run the other-key test over every first cell in the passage text, not only over parsed rows.

Also exporting (COL row 255): "Kelby Moor depot had 92.7 missed collections in 2025/26". The score is given as a count.

Parity note:
- The no-year forms ("Kelby Moor depot scored 92.7%", "Turnover in 2025 was £6.04m higher", "Gross profit in 2025 was £6.04m", "Turnover in 2025 was 158") export on main too.
- Under the last-attempt rule, though, each is an invented claim that main blocks and the branch exports. The prior-year, sub-period and C4/C5 rows also add a new wrong period.

### 3. Code review: correctness and linear time
- Linear: confirmed.
  - One claim against an 8,000-row table (261k characters): 0.57 s collapsed, 0.51 s newline; 2,000 rows: 0.11 s and 0.17 s.
  - `_period_hit`, `_TITLE_FY` and `_FY_PHRASE` on 100k-character whitespace, spaced "h " and glued "months" strings: at most 0.07 s.
  - `_TITLE_FY` has overlapping lazy and greedy classes (quadratic in the worst case), but it is bounded by the 400-character title cap.
  - The ctx walk above a table is capped at 40 pieces, and the walk below stops at the next table. That is linear overall.
- Caches are unchanged from re-check 1 and still correct.
- Correctness problems are C3 to C7 above. Also:
  - `_CLAIM_MODAL` refuses "no" and "not", so "had no complaints in 2025/26" over-blocks. That fails closed, so it is acceptable.
  - The newline title with a `|` still over-blocks.

### 4. Tests
- `cd app/backend && /tmp/v13/bin/python -m pytest -n 6 -p no:warnings tests/test_tender_claimcheck_t309.py tests/test_tender_claimcheck_t293e.py`: **347 passed, 0 failed (75.4 s).**
- All claimcheck tests (`... pytest -n 6 -p no:warnings tests/ -k claimcheck`): **6939 passed, 46 xfailed, 0 failed (596 s).** The tests are green; they do not cover the C3-C7 shapes.

### What must change
T-309 was the last attempt (DECISIONS 2026-12-03 run b701). With 117 must-block flips, recommend dropping it as decided. If the work is ever reopened, it must start from a structural allowlist (C3), not more words:
- closed header set;
- no free prose around the table;
- metadata checked (C5);
- the collapsed two-table ctx bug fixed (C4);
- a full-match alias grammar (C6).
