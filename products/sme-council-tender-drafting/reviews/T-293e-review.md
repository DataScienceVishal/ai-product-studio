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

## Re-check 1 (branch head b3cc7995, origin/main 200c99a8)

**Verdict: CHANGES**: C2, S1, S2 and S3 are fixed, and every original row now blocks. But the C1 guard ("every bare year in the quote is one of the claim's aliased years") still lends one row's figure to another year in two cases: a claim that names two FY years, and a quote year the bare-year scan cannot see. The fresh r1 attack has 3 invented rows that block on main and export on the branch, plus 2 rows from a separate class (column label) that the alias exposes.

### Evidence
- `claimcheck.py` diff vs origin/main: `_FY_HDR` is now anchored to a header cell (`\|... <month>\s*(?=\|)`). `_fy_header_alias(span, pool, quote)` returns early when it finds a slash-FY token in the quote or pool, or a quote bare year outside `own`. It also checks the S3 preposition before rewriting. It is called in `figures_supported` and `_figures_supported`. The fact-free vocabulary is unchanged since the first review.
- `pytest -o addopts="" -q tests/test_tender_claimcheck_t293e.py`: **62 passed**.
- `reviews/T-293e-attack.py`, original 75 rows, main vs branch: **0 INV rows block on main and export on the branch** (was 9 INV + 3 EDGE). fy01-04, fy07, fy11, fy14, fy15, fy17, fy18 and fy31 all block now. The only flips are fy24, fy25, fy34 (HON), the three EDGE intents and the three HON intents.
- T-293d attack scripts (attack, r1..r10), main vs branch: **output byte-identical in all 11, 0 tracebacks**.
- Full backend suite on the exact branch tree (`bash scripts/test-env.sh`; `cd app/backend && /usr/bin/python3 -m pytest -q -n 4`): **8211 tests: 8194 passed, 0 failed, 0 errors, 1 skipped, 16 xfailed** (counted from the progress output; this addopts prints no summary line).

### New attack (r1 section, 35 rows r1-01..r1-35, added to `reviews/T-293e-attack.py`; 110 rows in total)
| Row | Tag | main | branch |
|---|---|---|---|
| r1-05 "£3.41m in the year to 31 March 2024 and £2.97m in the year to 31 March 2025", quote = both rows (figures swapped) | INV | block | **export** |
| r1-06 same with staff counts swapped (91 / 82) | INV | block | **export** |
| r1-11 quote = 2024 row + "\| 2025, restated \| £3.41m \|", claim "£3.41m in the year to 31 March 2024" | INV | block | **export** |
| r1-28 "82 contracts in the year to 31 March 2024" (82 is the staff column) | INV | block | export (pre-existing class, see S5) |
| r1-29 "Profit was £2.97m in the year to 31 March 2024" (the figure is turnover) | INV | block | export (pre-existing class, see S5) |
| r1-09 duplicate 2024 rows, restated figure | EDGE | block | export |
| r1-22 upper-case header, r1-23 "Financial year ended 31 March", r1-25 header in the second column, r1-35 plain single row | HON | block | export (good) |
| r1-01/02 quote with no year at all (cells or a bare figure from another row): quote years are vacuously in `own` | INV | block | block (a later check catches it) |
| r1-03/04 figure only in another row of the cited passage; r1-07, r1-10, r1-31 mixed or repeated years; r1-12/13 prose "In 2025," / "in 2025." in the quote | INV | block | block |
| r1-15/16/18 dash `2024-25`, long `2024/2025`, `FY25` rows; r1-19/21 calendar table with an FY header in another passage, cited or uncited; r1-26/27 header variants with the wrong row; r1-30, r1-32/33 (S3 "since" / "for") | INV | block | block |
| r1-14 honest claim with "Founded in 2010" in the quote, r1-34 "for the year to 31 March 2024" (S3 keeps the preposition) | HON | block | block (accepted fail-closed over-block) |

### Critical issues
1. **C3: a two-year claim gets past the C1 guard** (`claimcheck.py` `_fy_header_alias`, the `own` / `any(y not in own ...)` check; rows r1-05, r1-06). When the claim itself names both years, both rows are "own". After the alias the claim reads "in 2024 ... in 2025", and bare years have no binding from figure to row, so swapped figures export. This was my own suggested "simpler" fix in C1 and it is incomplete. The same two-year claim with bare years also exports on main, but main blocks the FY-worded version.
   **Fix:** alias only when the claim's aliased years and the quote's bare years are both exactly one and the same year (`len(own) == 1 and set(quote years) == own`). fy34 (honest two-row) then goes back to main's block, which is an accepted over-block. The alternative is a real per-row binding: each claim figure must appear in a `_FY_UNIT` unit of the quote holding its own claimed year, where "its" year is the nearest aliased year in the claim clause. The first fix is smaller and fails closed. Add r1-05 and r1-06 as negative tests.
2. **C4: the quote-year scan misses years followed by a comma** (`_FY_BARE` negative lookahead `(?![\d/%,]|\.\d)`, used on the quote at the `any(y not in own ...)` line; row r1-11). A row cell "2025, restated" (or "2025, audited", "2025,") is not counted as a quote year, so a quote with another year's row is treated as single-year. `_FY_BARE` was written for matching claim years. For a fail-closed guard over the quote, count every `(?<!\d)(?:19|20)\d\d(?!\d)`.
   **Fix:** use a permissive year scan for the quote guard and keep `_FY_BARE` only where it is used for claims. Add r1-11 as a negative test.

### Suggestions
- **S4:** r1-01 / r1-02 (quote with no year) block only because of a later check. The guard passes vacuously when the quote holds no year. With the C3 fix (`set(quote years) == own`), an empty quote-year set fails closed automatically. Prefer that over relying on the later check.
- **S5 (r1-28, r1-29, pre-existing):** the checker does not bind a figure to its column or metric label. "82 contracts" is backed by the staff cell, and "profit £2.97m" by the turnover cell. Main exports both with "in 2024" and with no year at all, so the alias does not cause this. It only lets FY-worded claims reach it. It does not need to be fixed on this branch, but it should be a board task (metric-label binding for table cells).
- r1-09 (restated duplicate row) exporting is acceptable: the quoted row does say 2024 and £3.10m.

### What must change to PASS
C3 and C4 fixed, with r1-05, r1-06 and r1-11 added as negative tests. Rerun `reviews/T-293e-attack.py` main vs branch (110 rows): 0 INV rows block on main and export on the branch, apart from r1-28 and r1-29 (pre-existing class S5, logged as a separate task). The T-293d scripts must stay identical.

## Re-check 2 (branch head c82b5c48, origin/main a644304d)

**Verdict: CHANGES**. C1 to C4 are fixed, and the T-293d scripts are unchanged. But the fresh r2 attack finds two new classes where an invented FY claim blocks on main and exports on the branch: (C5) the FY claim pattern has no left boundary, so "each / half / quarter / prior year to 31 March 2024" gets aliased to "in 2024", and (C6) calendar-year evidence is lent to an FY claim.

### Evidence
- `reviews/T-293e-attack.py` main vs branch, the 110 earlier rows: **0 INV flips apart from r1-28 and r1-29** (pre-existing, T-303). fy32, r1-05, r1-06 (C3) and r1-11 (C4) block, and so do fy01-04, fy07, fy14 and fy15 (C1/C2). The remaining flips are all HON or EDGE: fy24, fy25, r1-09, r1-22, r1-23, r1-25, r1-35, and the 6 intent rows.
- The 11 T-293d attack scripts (attack, r1..r10), main vs branch: **output byte-identical, 0 tracebacks**.
- `pytest -o addopts="" -q tests/test_tender_claimcheck_t293e.py`: **65 passed**.
- Full backend suite on the branch tree (`scripts/test-env.sh`, `/usr/bin/python3 -m pytest -q -n 4`): **8214 tests: 8197 passed, 0 failed, 0 errors, 1 skipped, 16 xfailed**, exit 0. Counted from the progress output, because this addopts prints no summary line.

### New attack (r2-01..r2-28, added to `reviews/T-293e-attack.py`; 138 rows in total)
I checked each flipped row against its bare-year twin ("in 2024" in place of "in the year to 31 March 2024") on main. If main already exports the twin, the class is pre-existing and the alias only exposes it, as with r1-28 and r1-29.

| Row | Tag | main | branch | bare twin on main | Class |
|---|---|---|---|---|---|
| r2-17, r2-21 "82 staff in each year to 31 March 2024" (one row quoted) | INV | block | **export** | block ("each year to 2024") | **new, C5** |
| r2-22 "each financial year to 31 March 2024" | INV | block | **export** | n/a | **new, C5** |
| r2-23 "£2.97m in the half year to 31 March 2024" (full-year row) | INV | block | **export** | n/a | **new, C5** |
| r2-24 "quarter year to", r2-25 "prior year to" (prior year = 2023) | INV | block | **export** | n/a | **new, C5** |
| r2-26 quote "In the calendar year 2024 we employed 82 staff" (E-3), FY header in cited E-2 | INV | block | **export** | n/a | **new, C6** |
| r2-27 "Between January and December 2024 ..." prose, r2-09 "In 2024 ..." prose in E-3, r2-28 the same prose in the header's own passage | INV | block | **export** | export (honest as calendar) | **new, C6** (calendar period lent to an FY claim; the prose version of r1-19, which blocks) |
| r2-01 yearless "Forecast" row, r2-02 "Prior year" row, r2-05 second yearless table, r2-11 two-digit "25" row, all in the quote | INV | block | export | export | pre-existing (no row binding for yearless rows) |
| r2-04 budget column claimed as turnover | INV | block | export | export | pre-existing (T-303, metric/column binding) |
| r2-07 "rose to £2.97m", r2-08 "doubled to £2.97m" on a single row | INV | block | export | export | pre-existing (direction word not enforced with a bare year) |
| r2-03, r2-06, r2-10 (quote None), r2-12..r2-16, r2-18 | INV | block | block | | |
| r2-19, r2-20 honest single row | HON | block | export (good) | | |

### Critical issues
5. **C5: `_FY_CLAIM` matches "year to 31 March 2024" inside any longer period phrase** (`claimcheck.py`, `_FY_CLAIM` and `sub()` in `_fy_header_alias`). Nothing anchors the left edge. "each / every / half / quarter / prior year to 31 March 2024" becomes "... each in 2024" or "... half in 2024", and the claim then passes on one row of the table. A half-year or generalised claim exports on full-year evidence (r2-21..r2-25).
   **Fix:** alias only when the phrase is exactly `(in|during) (the) (financial|fiscal)? year (to|ended|ending) ...`, with nothing but start-of-span, punctuation or a verb before it. Fail closed if any word in `each|every|half|quarter|prior|previous|last|first|second|any|all|those|six-month|nine-month` (or any number) comes directly before "year" or the optional "financial". Add r2-21..r2-25 as negative tests.
6. **C6: calendar evidence is lent to an FY claim** (`_fy_header_alias`, the `hdr` set built from every passage in `pool`). A header cell anywhere in the cited pool licenses the alias for a quote from any passage, including prose that says "calendar year 2024" or "January to December 2024" (r2-26, r2-27, r2-09, r2-28). The alias is only sound for a table row under that header.
   **Fix:** require (a) the header cell to sit in the same passage as the quote (`quote_scope(quote, pool)`), and (b) the quote's year to appear as a table cell (`\|\s*2024\b[^|]*\|`), not prose. Fail closed when the quote holds `calendar`, a month name, or `January`..`December`. Add r2-09 and r2-26..r2-28 as negative tests.

### Suggestions
- **S6 (pre-existing, extend T-303 or open a sibling task):** with a bare year, main already exports r2-01, r2-02, r2-05 and r2-11 (yearless or 2-digit rows in the quote), r2-04 (column) and r2-07 / r2-08 (an invented "rose" or "doubled" on a single row). The alias does not cause these, but it lets FY-worded claims reach them. The direction-word gap (r2-07 / r2-08) is the most serious of them and deserves its own task.
- r2-17 duplicates r2-21. Keep it or drop it, either is fine.

### What must change to PASS
C5 and C6 fixed, with r2-21..r2-28 and r2-09 as negative tests. Rerun the 138 rows: 0 INV rows block on main and export on the branch, apart from r1-28, r1-29, r2-01, r2-02, r2-04, r2-05, r2-07, r2-08 and r2-11 (the pre-existing classes in S5 and S6). The T-293d scripts must stay identical.
