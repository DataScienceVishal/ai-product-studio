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
