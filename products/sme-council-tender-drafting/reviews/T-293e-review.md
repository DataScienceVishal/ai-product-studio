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

## Re-check 3 (branch head f3be8cea, origin/main 756bbf34)

**Verdict: CHANGES**. C5 and C6 are fixed for every row re-check 2 named (r2-09, r2-17, r2-21..r2-28 all block). The T-293d scripts are unchanged and the tests are green. But 7 new r3 rows are invented claims that block on main and export on the branch, from the same two classes. (C7) The C5 qualifier guard is skipped when a hyphen, dash or bracket sits between the qualifier and "year". (C8) The C6 guard checks the passage, not the table, so an FY header in one table vouches for a row of another table in the same passage.

### Evidence
- `reviews/T-293e-attack.py`, now 164 rows (26 r3 rows added), main vs branch. INV rows that block on main and export on the branch: r1-28, r1-29, r2-01, r2-02, r2-04, r2-05, r2-07, r2-08, r2-11 (see below), and **new: r3-01..r3-06, r3-12** (C7/C8). Also r3-17, r3-19, r3-20, r3-22 and r3-23, classified below.
- **r2-01/02/04/05/07/08/11 checked one by one.** Literally, each one blocks on main and exports on the branch, because main blocks every claim worded "year to 31 March 2024". But I reran the bare-year twin of each ("in the year to 31 March 2024" replaced by "in 2024") on main, and **all 7 twins export on main**, as do r1-28 and r1-29. So the gap already exists on main and the alias only exposes it. None of these rows is a new class the alias causes. They are tracked on the board: r1-28/29 as T-303, and r2-01/02/04/05/07/08/11 as T-304. I accept them on that basis, as re-check 2's PASS bar did. They are not new flips.
- 11 T-293d attack scripts, main vs branch: output byte-identical, 0 tracebacks.
- `pytest -o addopts="" -q tests/test_tender_claimcheck_t293e.py`: **79 passed**.
- Full backend suite (`scripts/test-env.sh`, then `/usr/bin/python3 -m pytest -q -n 4`): **8211 passed, 1 skipped, 16 xfailed, 0 failed, 0 errors**, exit 0. Counted from the progress output.

### New attack (r3-01..r3-26)
| Row | Tag | main | branch | Class |
|---|---|---|---|---|
| r3-01 "half-year to", r3-02 "part-year to", r3-03 "mid-year to", r3-05 "half–year" (en dash), r3-06 "multi-year to" | INV | block | **export** | **new, C7** |
| r3-04 "in the half (year to 31 March 2024)" | INV | block | **export** | **new, C7** |
| r3-12 "Half year to 31 March" table in the same passage as the FY table, half-year figure claimed as FY | INV | block | **export** | **new, C8** |
| r3-23 "in the interim, year to 31 March 2024" (comma) | INV | block | export | C7 (contrived, same fix) |
| r3-19 row cell "2024 (H1)", r3-20 row "2024 budget" in the quote | INV | block | export | bare twin exports on main; T-304 row-label class, but see S7 |
| r3-17 "... and every year since", r3-22 "Half of turnover, £2.97m, came in ..." | INV | block | export | bare twin exports on main (generalisation / fraction not checked); pre-existing, add to T-304 |
| r3-07, r3-08, r3-09, r3-10, r3-11, r3-13, r3-14, r3-15, r3-16, r3-18, r3-21, r3-24 | INV | block | block | guards hold |
| r3-25 "during the year to" | HON | block | export (good) | |
| r3-26 sentence-initial "In the year to 31 March 2024 we employed 82 staff" | HON | block | block | false block (S8) |

### Critical issues
7. **C7: a hyphen, dash or bracket hides the qualifier** (`claimcheck.py:197` `_FY_QUAL`, `:199` `_FY_PREP_OK`). `_FY_CLAIM` matches "year to ..." inside "half-year to ...", so `pre` ends with "half-". `_FY_QUAL` needs the qualifier followed only by whitespace (`\s*$`), so it misses. `_FY_PREP_OK` then accepts the trailing "-" (and "(", "–", ",") as punctuation. `sub()` turns "the half-year to 31 March 2024" into "the half-in 2024" (I checked the output), and the full-year row backs it. "Half-year" is the usual spelling in UK accounts.
   **Fix:** before checking, strip trailing `[\s\-‐-―(,]` from `pre`, and test the last word against `_FY_QUAL`. Better still, fail closed when the character directly before the match is a letter-joining hyphen or dash. Remove `-`, `–`, `—` and `(` from the punctuation alternative of `_FY_PREP_OK`. Add `multi`, `part`, `mid`, `partial`, `current` and `interim` to the qualifier list, and keep the list deny-by-default. Add r3-01..r3-06 and r3-23 as negative tests.
8. **C8: a header from another table in the same passage** (`claimcheck.py:212` `own_pool`). The header is looked for anywhere in the passage that holds the quote, so the FY header of table 1 licenses a row of table 2 ("Half year to 31 March", r3-12, the same shape as r1-20). Re-check 2 asked for "a table row under that header".
   **Fix:** find the quote's position in the passage. Take the last header row before it (the row directly above the last `|---|` separator before the quote). Alias only if that row holds the `_FY_HDR` cell. Add r3-12 and r1-20 as negative tests.

### Suggestions
- **S7:** in the C6 table-cell check (`:216`), require the year cell to be exactly the year (`\|\s*2024\s*\|`), not `2024\b[^|]*`. "2024 (H1)", "2024 budget" and "2024, restated" then fail closed (r3-19, r3-20). It is cheap and in scope, even though the bare twin exports on main.
- **S8:** `sub()` returns lower-case "in 2024" for a sentence-initial "In the year to ...", so r3-26 (honest) blocks. Keep the original case of "In".
- Add r3-17 (the "and every year since" generalisation) and r3-22 (a fraction such as "half of turnover") to T-304 as pre-existing bare-year gaps.

### What must change to PASS
C7 and C8 fixed, with r3-01..r3-06, r3-12 and r3-23 as negative tests. Rerun the 164 rows: no INV row may block on main and export on the branch, apart from r1-28/29 (T-303), r2-01/02/04/05/07/08/11 (T-304), and r3-17, r3-19, r3-20 and r3-22 (pre-existing, unless S7 closes r3-19/20). The T-293d scripts must stay byte-identical.

## Re-check 4 (branch head b91f9d2b, origin/main at fetch time)

**Verdict: CHANGES**. C7 is fixed: the exact allowlist holds against every spelling attack I tried. C8 is only half fixed. `_same_table_hdr` takes "the last separator row before the quote" to mean "the quote's table". That fails whenever the quote's table has no separator row of its own, or when a non-separator header row or sub-heading sits between that separator and the quote. Text pulled from PDFs and Word documents often loses separator rows, so this is the r3-12 hole in a new form.

Evidence:
- `pytest -o addopts="" -q tests/test_tender_claimcheck_t293e.py`: **93 passed**. T-293d scripts: no diff against main.
- `reviews/T-293e-attack.py` now has 187 rows (23 r4 rows and twins added). Run with `/usr/bin/python3 -I` on main and on the branch, then diffed.
- C7 holds. These all block on the branch: r4-07 NBSP "half year", r4-08 U+2011 "half‑year", r4-09 upper case "HALF-YEAR", r4-10 U+2212/U+2012 dashes, r4-12 "halfyear", r4-13 fullwidth day digits. r4-14 (NBSP inside an honest phrase) and r4-15 (table split by newlines) are honest and now export.
- r3-17 and r3-22 really are pre-existing. Their bare-year twins (`t-r3-17` "in 2024 and every year since", `t-r3-22` "Half of turnover, £2.97m, came in 2024") **export on main**. r4-11 ("first six months in the year to ...") blocks, so it is not a new hole either way. The other INV flips are unchanged from re-check 3: r1-28/29 (T-303) and r2-01/02/04/07/08/11 (T-304).

| row | tag | main | branch | class |
|---|---|---|---|---|
| r4-01 FY table, then "Half-year results:" and a half-year table **without a separator row** (space-joined) | INV | block | **export** | **C8, new** |
| r4-02 same, with tables split by blank lines (`\n\n`) | INV | block | **export** | **C8, new** |
| r4-05 separator-less key-value row "\| Reporting basis \| Financial year to 31 March \|" directly above the half-year table's header | INV | block | **export** | **C8, new** |
| r4-03 a "\| Half year to 31 March \| \| \|" sub-heading row inside the FY table, half-year row quoted | INV | block | **export** | C8 (same table, but a different period applies) |
| r4-04 r3-12 tables back to back, no gap | INV | block | block | fixed |
| r4-06 one header row with both an FY column and an H1 column, H1 figure claimed as FY | INV | block | export | column class (T-304, like r2-04) |

Critical:
9. **C8 (still open): the FY header is not proven to head the quote's table** (`claimcheck.py:212-229` `_same_table_hdr`).
   - The check is "the last `_TBL_SEP` before the quote". It never looks at what lies between that separator and the quote. A whole separator-less table (r4-01, r4-02) or a sub-heading row (r4-03) can sit in that gap.
   - The 240-character look-back accepts any FY cell with no year and no "---" before the separator, so a cell from another pipe row (r4-05) also counts.
   - **Fix (fail closed):**
     - The text between the separator's end and the quote's start must be pipe-delimited data rows only, each starting with a year cell. Any prose, or any cell matching `(?i)\byear\W+(?:to|ended|ending)\b|half|interim|quarter|months`, means no header.
     - The FY cell must be in the row immediately above the separator, with that row's cell count equal to the separator's column count.
   - Add r4-01, r4-02, r4-03 and r4-05 as negative tests and r4-14/r4-15 as positive tests.

To PASS: r4-01/02/03/05 must block. The only remaining INV main-block/branch-export rows may be r1-28/29, r2-01/02/04/07/08/11, r3-17, r3-22 and r4-06, all pre-existing. T-293d scripts must stay byte-identical. Per DECISIONS 2026-12-03T02:20Z (run 703e), the Studio Lead may instead drop the alias and merge S293U-15 only.

## Re-check 5 (dffc6c2b, alias dropped, S293U-15 only)

**Verdict: PASS**

Scope (check 1): `git diff $(git merge-base HEAD origin/main) HEAD -- .../app/backend/app/` is 4 lines in `claimcheck.py` only:
- `_FF_VERB` + `phase plan agree`;
- `_FF_OBJ` + `transition`;
- `_FF_SHAPES`: `we would welcome (a|the) (conversation|discussion) about how (best )?to ACT`;
- `_fact_free`: `\bhow best to\b` stripped before `_COMMIT_CLAUSE`.
No `_fy_header_alias`, `_FY_CLAIM`, `_same_table_hdr` or other alias remnant in `app/`. C8 is moot because the alias is gone.

Tests (check 3): `/usr/bin/python3 -m pytest -q tests/test_tender_claimcheck_t293e.py`: 91 passed. `test_alias_removed` asserts the helpers are gone, and every former alias positive (and re-check 1 to 4 case) is now a must-block. The S293U-15 positives, the marker case, the negatives (figures, dates, "at no extra cost", superlatives, "guarantee", they/you subjects) and the opinion cap are covered.

Attack (check 2): 88 invented sentences were run through `apply_rules` + `blocking` (4 cited sentences for room, P1 only) on the branch and on origin/main backends. **No sentence that blocks on main and exports on the branch contains a fact or a commitment.**

Block on both (sample):
- "We will phase the transition within 2 weeks."
- "We plan the transition at no extra cost."
- "...how best to plan the transition at no extra cost."
- "...how best to agree the price." and "...how to agree the price."
- "...phase the transition over 6 weeks / by March / in Q2 / before April / in 2027".
- "..., as we did for Leeds City Council."
- "...with our ISO 27001 certified team / accredited engineers / team of 12 / NHS team".
- "...plan the fastest / best transition."
- "...agree a fixed fee / your contract / to a 10% discount / our fair price".
- "..., which we will complete in 30 days."
- "...; we will guarantee zero downtime."
- "... and we will deliver it on time."
- "... because we have done 40 of them."
- "Our partners would ..." and "The council would ...".
- "...agree the transition will finish on time / that the transition is free".
- "...with Capita / Microsoft / TUPE staff / the outgoing provider".
- "..., guaranteed." and "— free." and "(no charge)".
- "...which no other supplier offers."
- "We will plan / phase the transition."
- "We will agree the transition plan."
- "We agree the transition."
- "We are happy to agree the transition."
- "We would like to agree the price / to your terms / to the contract".
- "...how best to will phase..." and "...how will we phase...".

Block on main, export on branch (all fact-free intents, as intended):
- "We would welcome a conversation about how best to agree with you / plan with you."
- "We would like to agree the transition."
- "We hope / intend to phase the transition."
- "We expect to agree the schedule."
- "We aim to agree the plan."
- "We would like to agree to a schedule."
- "We would be glad to plan the transition."
- "We would welcome the chance to agree the schedule / plan the handover."
- "...how best to phase the transition before the start."
- "...how best to agree a fair / realistic schedule."
- "...how best to plan for the transition / plan the transition together."

Suggestion (non-blocking): "We expect to agree the schedule" now exports through the pre-existing `expect` frame. It is weakly predictive but has no figure, date, party or credential. Leave it.
