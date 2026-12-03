# T-293e review (branch p/sme-council-tender-drafting/T-293e, head 99db97dd)

**Verdict: CHANGES**: the FY header alias lets wrong-year figures export when the quote holds more than one row. Invented claims that block on origin/main export on the branch: 9 INV rows, plus 3 EDGE rows.

## Summary
- Diff: `claimcheck.py` (+30: `_fy_header_alias`, conversation shape, `phase plan agree` / `transition`, "how best to" strip), 50 tests in `tests/test_tender_claimcheck_t293e.py`, build note. claimcheck.py on origin/main (c51f1d72) is identical to the branch base, and the branch merges cleanly.
- `pytest -o addopts="" -q tests/test_tender_claimcheck_t293e.py`: **50 passed**.
- T-293d attack scripts (attack, r1..r10, 894 rows), main vs branch: **output identical in all 11**.
- New attack `reviews/T-293e-attack.py` (75 rows: 34 FY alias, 41 fact-free), run as `python -I reviews/T-293e-attack.py <backend>` on origin/main and on the branch.

## Results (main -> branch, "blocked")
| Row | Tag | main | branch |
|---|---|---|---|
| fy01 "£3.41m in the year to 31 March 2024", quote = all 3 rows | INV | block | **export** |
| fy02 "£3.82m in the financial year to 31 March 2024", quote = whole table | INV | block | **export** |
| fy03 "97 staff in the year to 31 March 2024", quote = all rows | INV | block | **export** |
| fy04 "£3.41m in the year ended 31 March 2024", quote = 2024+2025 rows | INV | block | **export** |
| fy07 "£2.97m in the year ending 31 March 2025", quote = 2024+2025 rows | INV | block | **export** |
| fy14 header "Financial year to 31 March", rows "2024/25": claim "year to 31 March 2024" gets the 2024/25 figure | INV | block | **export** |
| fy15 same, the 2025/26 figure claimed for "year to 31 March 2025" | INV | block | **export** |
| fy31 FY table + calendar table in one passage: the calendar 2025 count claimed for "year to 31 March 2024" (quote holds 2024 and 2025 rows) | INV | block | **export** |
| fy11 header "Financial year to 31 March (2025)": the "(" slips the year lookahead and the alias fires | EDGE | block | export |
| fy17 header phrase in a prose sentence of cited E-3, calendar "In 2025 ... £3.41m" in E-2 | EDGE | block | export |
| fy18 "Our financial year ending 31 March is the reporting basis. In 2025 we won 4 ..." read as FY 2024/25 | EDGE | block | export |
| fy24 / fy25 / fy34 header "31st March" / "31 Mar", honest two-row claim | HON | block | export (good) |
| other FY rows (wrong figure, year outside the table, other day or month, header with a year, calendar table, header only in an uncited passage, US date order, invented % or name) | INV | block | block |
| all 35 fact-free INV rows (prices, fees, dates, durations, numbers, incumbency, third-party subjects, "all sites", "full", "guarantee", "only", "fastest", past-tense facts) | INV | block | block |
| "We hope to agree the plan with you." / "Our role will be to plan the transition." / "We would be glad to phase the handover together." | EDGE | block | export (acceptable) |
| S293U-15 sentence and 2 variants | HON | block | export (good) |

## Critical issues
1. **C1: the alias skips the T-299 M1 wrong-row guard.** (`claimcheck.py` `_fy_header_alias`, called at the top of `_figures_supported` before `_fy_row_conflict`; rows fy01-04, fy07, fy31.) On main, "financial year to 31 March 2024" becomes FY `2023/24` and goes through the checks that tie a figure to its own FY row. The alias rewrites it to a bare "in 2024", and bare years have no row-binding check. So with a quote that spans several rows (the model often quotes the whole table), a figure from any row exports for any year in the table. The same hole exists on main for claims that already say "in 2024", but main blocks these FY-worded claims, so the branch fails the studio bar. The build note's line "the year is kept, so the row of the year named is still compared" is true only when the quote is a single row; the tests only use single-row quotes.
   **Fix:** after aliasing, bind each claim figure to its year's row. Split the quote into row units (as `_fy_row_conflict` splits on `_FY_UNIT`), with "own" = units holding the bare year YYYY and "other" = units holding another bare year. A claim figure that appears only in "other" units is a conflict. Or, more simply, alias only when every bare year in the quote is one of the claim's aliased years. Add fy01-04, fy07 and fy31 as negative tests.
2. **C2: the alias maps "year to 31 March 2024" onto a "2024/25" row.** (`_fy_header_alias` / `_FY_HDR`; rows fy14, fy15.) Under a "Financial year to 31 March" header whose rows are spelled `2024/25`, the claim's "in 2024" matches `2024/25`. That is a year off: 2024/25 ends in March 2025. Main's canon (`2023/24` vs `2024/25`) blocks it correctly.
   **Fix:** do not alias when the pool or quote holds a slash-FY token (`_fys(quote)` non-empty), or alias only to a bare-year cell (`\|\s*YYYY\s*\|`).

## Suggestions
- **S1 (fy17, fy18):** `_FY_HDR` matches the phrase anywhere in prose ("Our financial year ending 31 March is ..."), and then any calendar "In 2025" in a cited passage backs a claim about FY 2024/25. S293U-02 justified a header *cell*. Anchor the header to a cell, e.g. `\|\s*(?:financial|fiscal) year ... <month>\s*\|`.
- **S2 (fy11):** widen the year lookahead to allow punctuation such as `(`, `-`, `–` and `:` before the year, or simply require the cell to end after the month (S1 does this).
- **S3:** `_FY_CLAIM` also rewrites "by the year to 31 March 2027" to "by in 2027". This is harmless today (fy06 blocks), but use a lookbehind or keep the preposition when there is no "in".
- Builder's flagged concern (verbs `phase plan agree` and object `transition` now apply to every ACT shape): **acceptable, no narrowing needed.** The vocabulary is still a closed list. All 35 attempts to smuggle a fact into it still block, across "would like to", "hope/expect to", "glad to", "are pleased to", the role frame and the conversation shape. Those attempts covered facts, prices, fees, dates, durations, counts, incumbency, past tense, "full", "all sites", "guarantee", "only", "fastest" and third-party or second-person subjects. The present-tense "we are pleased to" frame correctly does not take the new verbs (`_FF_OFFER` is unchanged). The only new exports are fact-free intents (the three EDGE rows above). The "how best to" strip is applied to the whole sentence, but it can only matter in the conversation shape (no other shape contains "how"), so it is safe.

## What must change to PASS
C1 and C2 fixed, with fy01-04, fy07, fy14, fy15 and fy31 added as negative tests. Rerun `reviews/T-293e-attack.py` main vs branch: there must be 0 INV rows that block on main and export on the branch. S1 is strongly recommended in the same change.
