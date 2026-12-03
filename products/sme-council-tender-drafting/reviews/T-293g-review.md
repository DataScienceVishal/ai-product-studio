# T-293g review: row-trim (`_TRAIL_BLOCK`) and min/hr unit normalisation

**Verdict: CHANGES**

Branch `p/sme-council-tender-drafting/T-293g` at c2843875, compared with origin/main. There are no app changes on main since the merge base ff0e64e7. Reviewer worktrees are detached, in a private scratch dir.

## Summary
The change fixes the honest positives it set out to fix: the last E-2 row ("an average of 100 employees") and E-26 "22 min" now export. But it creates a new way for figures to export from the wrong column. `_TRAIL_BLOCK` runs on each piece that `_ROW_SPLIT` produces. `_ROW_SPLIT` consumes the `| |` between flattened rows, so **every non-final row has lost its closing pipe**. Any real last-column cell that starts with `- word`, `* word`, `+ word` or `## word` then gets cut off as a "trailing block". The row is left with fewer cells than the header, and the column binding stops catching swapped columns. Separately, the unit normalisation is case-insensitive and does not look at sense. "5 min staff" (minimum) and "3 HR staff" become minutes and hours, so a claim with the wrong unit newly exports.

## Evidence
- `pytest -o addopts="" -q tests/test_tender_claimcheck_t293g.py`: 30 passed.
- `pytest -o addopts="" -q tests/ -k claimcheck -n 4`: 6343 passed, 16 xfailed, 0 failed.
- Attack harness: `python3 -I atk{,2,3,4,5}.py <backend>` against the main and branch backends, 113 rows. Each claim was run through `apply_rules` and `blocking` with a 4x cited ISO filler, plus `figures_supported`. The scripts were in the reviewer scratch dir and are not committed.

### Critical 1: wrong-column export from a real cell that starts with a list marker (claimcheck.py:385-390)
Passage: `| Site | Staff | Vans | Note | | --- | --- | --- | --- | | Depot | 14 | 6 | - Closed in winter | | HQ | 30 | 9 | open all year |`

The branch `_units` gives `[' Depot | 14 | 6 |', '- Closed in winter ', ...]`, so the real Note cell is split off.

| claim (quote = Depot row) | truth | main | branch |
|---|---|---|---|
| The Depot has 14 staff | correct | EXPORT | EXPORT |
| The Depot has 6 staff | 6 is vans | BLOCK | **EXPORT** |
| The Depot has 14 vans | 14 is staff | BLOCK | **EXPORT** |
| same two with `* Leased site` as the Note cell | wrong column | BLOCK | **EXPORT** |
| Depot response of 64 minutes (`\| Depot \| 22 min \| 64 \| - Late in winter \|`, 64 is call-outs) | wrong column | BLOCK | **EXPORT** |
| Depot had 64 minutes response (final row with no closing pipe, `- Late 3` under the Note header) | wrong column | BLOCK | **EXPORT** |

The same passage with a Note cell that does not start with a marker (`late 3 |`) still blocks on the branch, which isolates the cause to the trim.

Why it matters: this is exactly the S293V-02 failure mode (shifted columns letting a figure from the wrong column through), reintroduced for a different table shape. Note cells like "- see below" or "* estimated" are common in tender evidence tables.

Fix: decide "trailing block" at passage level, not per row piece. Only split when there is no further `|` to the **end of the passage**. One way is to apply the trim to the passage before `_ROW_SPLIT`, anchored to the last `|` of the passage. Also require that the row, counted with the tail, has **more cells than the header**. That keeps E-2 (5 pieces against a 4-column header) and leaves a genuine last cell alone. Add every row of this table as a regression test, including a final row with no closing pipe.

### Critical 2: `min`/`hr` normalised regardless of sense or case (claimcheck.py:971-973)
| claim | source | main | branch |
|---|---|---|---|
| Each shift needs 5 minutes of cover | Each shift needs 5 min staff on site. | BLOCK | **EXPORT** |
| Shifts need 5 minutes | Shifts need 5 min. staff per site. | BLOCK | **EXPORT** |
| Depot crews work 5 minutes | `\| Depot \| 5 min \| 8 max \|` (Crew column) | BLOCK | **EXPORT** |
| Orders of 500 minutes | Orders of 500 min apply. | BLOCK | **EXPORT** |
| Our office has 3 hours cover | Our office has 3 HR staff. | BLOCK | **EXPORT** |
| The Depot office takes 3 hours | `\| Depot \| 3 HR \| 10 ops \|` | BLOCK | **EXPORT** |

An LLM drafter that expands "5 min" into "5 minutes" is a realistic failure, and the gate now passes it. Fix: make `hr`/`hrs` case-sensitive (lower case only, so `HR` is never hours). Do not normalise `min` when it is followed by `.`/`max`/a countable noun (staff, crew, order, fee, spend), when it comes after a currency figure (`£5 min`), or when the same cell or sentence pairs it with `max`. Add the rows above as negatives.

### Pre-existing, newly reachable (not blocking on its own)
Row-label words are not bound to the quoted row. "HQ response of 22 minutes" with the Depot row as the quote exports on the branch (HQ is 15). Main already exports "HQ response of 22 min" and "Audit takes 3 hrs" (Audit is 2 hrs). The unit fix only widens how often this shows up. Track it as a separate task.

### Verified OK (no flip, or a correct flip)
Bullets and headings with figures glued after the final row stay in their own scope: invented figures from the row combined with the bullet, and the reverse, block on both. E-2 wrong row, wrong count and wrong turnover block on both. "a turnover band of 100" goes from export to block (a fix). Correct positives that flip to export: E-2 x-ok crossing quote, "22mins", "1hr 30min", table "3 hrs", "22 min". A quote that crosses the new split falls back to the whole passage, but every wrong figure I tried there (91, 82, £2.97m, £3.41m, a band, 27 days, 71%, 65 call-outs) still blocks.

## Suggestions
- claimcheck.py:972-973: the `# T-246` per-cent comment moved onto the `hrs` line. Put it back on the per-cent rule.
- The tests use only clean header rows. Add tables whose Note or Remarks column has `- `/`* ` cells in middle rows.

## Process note
The shared scratch dir had another agent's worktree at `scratchpad/wt`. That tree was switched to T-293h mid-review. All results above come from private detached worktrees at c2843875 and origin/main.

---

# Re-check 1 (head 5525c7b4)

**Verdict: CHANGES**

I checked this in a private detached worktree at 5525c7b4 and compared it with origin/main 51ace557. Main is an ancestor of the branch. origin/main is 1 commit ahead, and that commit is board state only. `git merge-tree --write-tree origin/main HEAD` is clean.

## Evidence
- `pytest -o addopts="" -q tests/test_tender_claimcheck_t293g.py`: **44 passed**.
- `pytest -o addopts="" -q tests/ -k claimcheck -n 4`: **6424 passed, 16 xfailed, 0 failed** (219 s).
- Attack harness: `python3 -I atk.py <backend>` against the main and branch backends, 110 rows. Each claim goes through `apply_rules` and `blocking` with a 4x cited ISO filler, the same as the t293g test helper. The script stays in the reviewer scratch dir and is not committed.

## Critical 1 (row-trim): FIXED
`_trim_trailing_block` (claimcheck.py:394) now runs at passage level, after the last `|`, and only when the row has more cells than the header. I re-ran every attack row against 7 markers (`- `, `* `, `+ `, `## `, `1. `, `- see below`, `•`). The shapes were: middle row, final row with no closing pipe, two tables in one passage (bullet after table 1 or after table 2), and the minutes/call-outs table. **No row flips to EXPORT.** All wrong-column claims block, and "Depot has 14 staff" and "2025 we had 40 staff" still export.

Pre-existing, not a regression: when the table has an empty top-left header cell (`| | Staff | Vans | Note |`), `_ROW_SPLIT` treats the `| |` as a row break. Wrong-column claims ("Depot has 6 staff", "Depot has 14 vans", "Depot response of 64 minutes") then export on **both** main and the branch. That makes 22 rows that are BAD on both. Please track it as a separate task, because empty corner cells are common in tender tables.

## Critical 2 (min/hr sense): NOT FIXED. It is narrowed to a denylist, and the same class still flips
The builder fixed the exact rows I listed. But `_MIN_NOUN` (claimcheck.py:994) is a closed list of nouns, so any countable noun outside that list still turns "5 min X" (a minimum) into minutes. These all flip from BLOCK on main to **EXPORT** on the branch:

| claim | source | main | branch |
|---|---|---|---|
| Each shift needs 5 minutes | Each shift needs 5 min operatives / drivers / guards / cleaners / employees / people / officers / visits / vehicles / sites on site. (10 rows) | BLOCK | **EXPORT** |
| Each shift needs 5 minutes | Each shift needs 5 min. Operatives must be vetted. (`min.` then an uppercase word not on the list) | BLOCK | **EXPORT** |
| Crew size is 5 minutes | Crew size is 5 min. All crew are vetted. / ...5 min. Each is vetted. (the sentence-final exception) | BLOCK | **EXPORT** |
| Each shift needs 5 minutes | `Each shift needs 5 min\nstaff on site.` and `...5 min\noperatives...` (quote "Each shift needs 5 min") | BLOCK | **EXPORT** |
| Depot crews work 5 minutes | `\| Site \| Crew \| \| --- \| --- \| \| Depot \| 5 min \|` | BLOCK | **EXPORT** |
| Orders of GBP 500 minutes | Orders: GBP 500 min apply. | BLOCK | **EXPORT** |
| A budget of 500 minutes | A budget of 500 min applies. | BLOCK | **EXPORT** |
| Our office has 3 hours cover | Our office has 3 hr staff. (lower case) | BLOCK | **EXPORT** |

Two more points on these rows:
- In the newline rows, `_MIN_NOUN` does match "staff" across the newline in the source. The claim still exports, so the quote-scoped figure check normalises the cut quote "…5 min" on its own, without the noun after it. Any quote that ends at "min" is exposed this way.
- Uppercase and lowercase `Min`/`MIN`, `5 min. Staff` (listed noun), `5 min. 8 max.` and "max" in the next sentence all block correctly.

Why it matters: an LLM drafter that turns "5 min guards" into "5 minutes" is the same failure I raised in the first review. Security, cleaning and fleet tenders are full of "N min <role>" staffing lines, and no closed noun list will cover them all.

Fix: change the default. Treat `min` as minutes **only on positive time evidence**. Examples are a time word next to the figure (average, response, wait, travel, drive, journey, turnaround, arrival, each way), a time verb or preposition before it (in, within, takes, took, averaging, every), or a table column header that names time (Response, Time, Duration). Anywhere else, leave `min` unchanged, so the claim falls back to a false block, which is the safe side. Apply the same decision to the quote as to the passage, so a quote that ends at "min" reads the text that follows it in the passage. Add the rows above as negatives. If lower-case `hr` + role noun is accepted as a residual risk, say so in DECISIONS. Otherwise apply the same evidence rule to `hr`.

## Intended positives: still export
E-2 "an average of 100 employees" (the 91 variant blocks). E-26 "64 call-outs, averaging 22 minutes" (the 23 variant blocks). "arrived in 22 min." at the end of a sentence, with or without a following sentence. "22 mins". "3 hrs". "22 min … Crews are 8 max." (max in another sentence). `22 min\nacross all sites`. All of these go from BLOCK on main to EXPORT on the branch, as intended. Note that the "C1 resp emptyhdr" positive also flips to export, which is correct.

## Suggestions
- The T-246 comment is back on the per-cent rule (claimcheck.py:1024). Resolved.
- `_min_sub` has grown to 4 separate escape hatches. Once it moves to an evidence-based rule, a small table-driven test of (source, claim, expected) would document the intended sense boundary better than more regexes.

---

# Re-check 2 (head beda3fd9, vs origin/main 6177ac75)

**Verdict: CHANGES**

## Summary
The allowlist (`_min_sub`, claimcheck.py:1019-1044) is the right default, and all 19 re-check-1 rows still block. But the time evidence is too broad. A time word anywhere in the same sentence or cell turns any digit-bound `min` into minutes, even when the word describes something else (the team, the call-out count). There is also a name-shadowing bug that makes the header check read the wrong row. Between them, 21 new wrong claims go from BLOCK on main to EXPORT on the branch (19 from C2-a, 2 from C2-b). Critical 1 holds, but only by accident (see C2-b). Positives E-2 "an average of 100 employees" and E-26 "64 call-outs, averaging 22 minutes" still export.

Tests: `test_tender_claimcheck_t293g.py` 64 passed. `pytest -o addopts="" -q tests/ -k claimcheck -n 4`: 6444 passed, 16 xfailed, 0 failed.

## Critical issues

### C2-a (open). A co-occurring time word is not evidence that `min` means minutes (claimcheck.py:994, 1037-1044)
`_TIME_CTX` is searched across the whole sentence or cell, so it never checks that the time word actually goes with the figure. Every row below is BLOCK on main and **EXPORT** on the branch. In each source, "5 min" means a minimum of 5 staff:

| claim | source |
|---|---|
| Response team is 5 minutes | 64 call-outs, 5 min staff on call. |
| Response team: 5 minutes / Response team needs 5 minutes | Response team: 5 min staff. |
| Response is 5 minutes | `\| Site \| Response \| \| --- \| --- \| \| Depot \| 5 min staff \|` (header says Response; the cell names staff) |
| Depot response 5 minutes | same, header "Response team" |
| Attendance is 5 minutes | Attendance: 5 min staff per shift. |
| Wait staff of 5 minutes | Wait staff: 5 min per shift. |
| Full-time staff of 5 minutes | Full-time staff 5 min per site. (`time\w*` matches "Full-time") |
| Timesheet staff 5 minutes | Timesheets: 5 min staff. (`time\w*`) |
| Response staff 5 minutes | Responsible: 5 min staff. (`respon\w*`) |
| Arrival crew of 5 minutes | Arrival crew of 5 min operatives. |
| Turnaround needs 5 minutes | Turnaround needs 5 min staff. |
| Call-out teams of 5 minutes | call-out teams of 5 min operatives. |
| Response averages 22 minutes / Staff on call is 5 minutes | 64 call-outs, 22 min average; 5 min staff. / 22 min average, 5 min staff on call. (multi-figure: one real time figure licenses the staff figure) |
| Crew of 5 minutes | Response time is good; crew of 5 min / ...good - crew of 5 min / ...good.Crew of 5 min (`;`, dash and no-space full stop are not boundaries) |

"average 5 min crew" exports on main too, so it is not new.

Why it matters: this is the same failure as the first review. An LLM drafter turns "5 min staff" into "5 minutes", and the gate lets it through whenever "response", "average", "attendance" or "call-outs" appears nearby, which is exactly the vocabulary of security and cleaning tenders.

Fix: bind the evidence to the figure, not the segment.
(1) Fail closed when a staff or role noun follows the unit: any alphabetic word right after `min`/`min.` other than a time word or a stop/preposition ("average", "response", "on average", "each way", "per visit") vetoes normalisation, even when a time word is present elsewhere.
(2) Accept a time word only next to the figure: "averaging 22 min", "22 min average", "arrived in 22 min", "response of 22 min". Not anywhere in the cell or sentence.
(3) Use whole-word tokens (`response`, `responses`, `time`, `times`) instead of `respon\w*` and `time\w*`, so "Responsible", "Timesheets", "Full-time" and "Part-time" do not count.
(4) In a cell with several figures, judge each figure against its own neighbours.
Add the rows above as must-block tests.

### C2-b (new). `_SEP_ROW` is defined three times, and the last definition wins at runtime (claimcheck.py:387, 997, 1852)
Module-level rebinding means `_trim_trailing_block` (:403) and `_header_says_time` (:1011) both use main's `_SEP_ROW = re.compile(r"[\s|:\-]+")` from :1852, not the patterns written above them. With `.match()`, that regex matches **any** row that starts with a space or pipe. So `_header_says_time` treats the previous data row as the separator, and the row two above as the header. I confirmed this by monkeypatching the intended pattern: the result flips from True to False.
- Wrong claim, BLOCK on main, **EXPORT** on the branch: "Depot response 5 minutes" (and "Depot staff response 5 minutes") from `| Site | Staff | | --- | --- | | North | 4 min response | | South | 9 | | Depot | 5 min |`. The header is "Staff", but row 1's cell "4 min response" is read as Depot's header.
- Fail-closed side effect: the real header is ignored for every data row after the first. `| Site | Response | ... | North | 4 | | Depot | 5 min |` blocks on the branch, a false block.
- C1 (`_trim_trailing_block`) compares the last row's cell count with the previous data row instead of the header. The C1 tests pass because those rows have the same width as the header. It is not tested on tables with ragged or empty-cell rows.

Fix: give the two new regexes unique names (for example `_TRIM_SEP` and `_HDR_SEP`), and anchor them with `fullmatch`. Add a test that covers the third row or later of a table, for both the header check and the trim check.

## Confirmed holding
- Critical 1 (trailing block glued onto the last row): the E-2 wrong rows and columns block, and the middle-row marker cells stay intact (tests pass). See the caveat in C2-b.
- `HR`/`Min`/`MIN`, currency-bound figures (`£5 min`, `GBP 500 min`), and `max` in the same segment all stay unnormalised. "Response 5 min max 8 staff" blocks.
- All 19 re-check-1 rows block.
- Positives export: E-2 "an average of 100 employees", E-26 "64 call-outs, averaging 22 minutes", "Crews arrived in 22 min."

## Suggestions
- "Part-time cover 3 hr staff" → "3 hours cover" exports on main as well. This is a pre-existing gap and not part of this branch, but the `hr` rule should not widen it.
- The test docstring at the top of `test_tender_claimcheck_t293g.py` still says min/hr "read as minutes/hours on both sides". Update it to describe the allowlist.

---

# Re-check 3 (head 4989171f, vs origin/main 2312d3a7)

**Verdict: CHANGES**

## Summary
The unit normalisation has been removed cleanly, and the min/hr behaviour now matches main exactly. E-2 "an average of 100 employees" exports. But the new separator-width rule causes a fresh Critical 1 regression. The trim compares the last row with the width of the *last separator in the passage that `_TRIM_SEP` recognises*. That separator is not necessarily the separator of the table the row belongs to, and it may not be as wide as that table's header. When it is narrower, a real last cell that starts with `- `/`* `/`+ `/`## ` gets cut off again, the columns shift, and wrong-column claims export. **31 wrong claims go from BLOCK on main to EXPORT on the branch.**

## Evidence
- I worked in private detached worktrees: the branch at 4989171f and origin/main at 2312d3a7. Main has moved on by 2 commits since the merge base 51ace557, and both are state files only. `git merge-tree --write-tree origin/main HEAD` is **clean**.
- `claimcheck.py` diff against main: only `_TRAIL_BLOCK`, `_TRIM_SEP`, `_cells`, `_trim_trailing_block` and the one `_units` line. Nothing in the diff touches min/hr.
- `pytest -o addopts="" -q tests/test_tender_claimcheck_t293g.py`: **83 passed, 6 xfailed**.
- Full backend suite `pytest -o addopts="" -q tests/ -n 4` on the exact tree: **8455 passed, 1 skipped, 22 xfailed, 0 failed** (444 s).
- Unit rows: the Re-check 1 harness (110 rows) and the Re-check 2 harness (33 rows) give identical results on the branch and on main. The only difference in each is the E-2 positive, which goes from BLOCK to EXPORT as intended. So check (1) holds.
- New harness (1016 rows plus 24 probe rows) run through `apply_rules`/`blocking` with the 4x cited ISO filler. Markers tried: `- `, `* `, `+ `, `## `, `- see below`. Table shapes: middle row, final row with no closing pipe, final row with a pipe, ragged short/long/earlier rows, a header with prose before it, two tables (the second narrower, the second wider, the second with no separator), and an empty corner cell. Separators tried: `---`, alignment colons (`:---:`, `|:---|:---:|`), no outer pipes, `--`, `-`, a 3-cell separator under a 4-cell header, a 5-cell separator, and no separator at all. The scripts stay in the reviewer scratch dir and are not committed.

## Critical 1-r (new regression): trim width taken from the wrong or a narrow separator (claimcheck.py:387, :403, :406)

**(a) A valid GFM separator with 1 or 2 dashes is not recognised, so the previous table's separator is used.** `_TRIM_SEP` requires `-{3,}`. GFM accepts `-` and `--` as separator cells.
Passage: `| Year | Staff | | --- | --- | | 2025 | 40 | Sites below. | Site | Staff | Vans | Note | | -- | -- | -- | -- | | HQ | 30 | 9 | open | | Depot | 14 | 6 | - Closed in winter`
`_units` → `[..., ' Depot | 14 | 6 |', '- Closed in winter']`. The real Note cell is cut off because the 4-cell row is compared with table 1's 2-cell separator.

| claim (quote `\| Depot \| 14 \| 6 \|`) | truth | main | branch |
|---|---|---|---|
| The Depot has 14 vans (`--` separator, 5 markers) | 14 is staff | BLOCK | **EXPORT** |
| The Depot has 14 vans (`-` separator) | 14 is staff | BLOCK | **EXPORT** |

**(b) A separator narrower than the header (3 cells under a 4-cell header).** Converters and LLM-written markdown produce these. The header-piece rule from Re-check 1 compared 4 against 4 and left the row alone. The separator rule compares 4 against 3 and trims.

| claim | shape | main | branch |
|---|---|---|---|
| The Depot has 6 staff / The Depot has 14 vans | final row with no closing pipe, `\| Site \| Staff \| Vans \| Note \| \| --- \| --- \| --- \| \| HQ \| 30 \| 9 \| open \| \| Depot \| 14 \| 6 \| - Closed in winter` (5 markers) | BLOCK | **EXPORT** (10 rows) |
| same two claims | ragged earlier row (`\| HQ \| 30 \| 9 \|`) | BLOCK | **EXPORT** (10 rows) |
| The Depot has 14 vans | two tables, second wider | BLOCK | **EXPORT** (5 rows) |

Total: 31 wrong claims flip from BLOCK to EXPORT. This is the same S293V-02 wrong-column failure that Critical 1 was raised for.

Why it matters: the passage-level fix only holds when the separator that `_TRIM_SEP` finds belongs to the same table as the last row and is exactly as wide. Neither of those is checked, and evidence libraries chunked from Word or PDF converters often contain several tables per passage or loosely formatted separators.

Fix (fail closed):
1. Recognise any GFM separator: every cell matches `:?-+:?`. One dash is enough.
2. Trim only when the table is well formed. The separator width must equal the header width. Every data row between the separator and the last row must have exactly that width. The last row without the tail must also have exactly that width, and with the tail exactly width + 1. If any of these fails, or if the header width cannot be read because prose shares the header piece, leave the passage alone.
3. Bind the separator to the last row's table. If a piece between `seps[-1]` and the last row is wider than the separator or contains prose, do not trim.
4. Add every row above as a must-block test: the `--` and `-` separators in a two-table passage, and the 3-cell separator under a 4-cell header in the final-row, ragged and two-table shapes. Also keep E-2 as the must-export test.

## Confirmed holding
- Check (1): unit handling is identical to main (see the evidence above). The T-306 over-block of E-26 "22 min" is as decided at 07:00Z.
- The original C1 rows (middle row, final row with no closing pipe, final row with a pipe, every marker) still block. So do alignment-colon separators (`:---:`, `|:---|:---:|---:|`), separators with no outer pipes, 5-cell separators, a missing separator (the trim does nothing), two tables where the second is narrower or has no separator, and a header with prose before it.
- Improvement: in the "ragged-long" shape (`| Depot | 14 | 6 | x | - note`), 40 wrong-column rows go from EXPORT on main to BLOCK on the branch. "a turnover band of 100" also goes from EXPORT to BLOCK.
- Check (3): E-2 "an average of 100 employees" goes from BLOCK on main to EXPORT on the branch. The 91, wrong-row and turnover-band variants block.
- Pre-existing, the same on both: empty corner header cells and passages with no separator still let wrong-column claims export on main and on the branch (tracked since Re-check 1).

---

# Re-check 4 (head 65be21f6, vs origin/main 9456604f)

**Verdict: CHANGES**

## Summary
The fail-closed rewrite of `_trim_trailing_block` holds for every re-check-3 shape. The E-2 exception (claimcheck.py:425) is the problem. It accepts a header piece wider than the separator when prose comes before it, and that brings back the narrow-separator failure from re-check 3 (b). Take a 4-column header with a short prelude containing a digit or `#` (`Rev 2.`, `## Sites`, the same kind of prelude E-2 has), a 3-cell separator, and middle rows that are 3 cells wide. A middle row becomes 3 cells wide when it is ragged, or when its last cell is **empty**, because `| |` is eaten by `_ROW_SPLIT`. In that table the real Note cell of the last row is trimmed. `_header_cells` then left-trims the header to `Staff | Vans | Note` (the dropped cells hold a digit or `#`) and lines it up with `Depot | 14 | 6`. The Staff figure reads as Vans. **360 wrong-column claims go from BLOCK on main to EXPORT on the branch.** This is the residual the builder flagged. It is reachable, and it does flip a wrong-column claim to EXPORT.

## Evidence
- Private detached worktrees: the branch at 65be21f6 and origin/main at 9456604f. `git merge-tree --write-tree origin/main 65be21f6` is clean. The branch's `claimcheck.py` diff touches only `_TRAIL_BLOCK`, `_SEP_CELL`, `_cells`, `_is_sep`, `_trim_trailing_block` and the `_units` line.
- Full backend suite on the exact tree, `pytest -o addopts="" -q tests/ -n 4`: **8546 passed, 1 skipped, 42 xfailed, 0 failed** (266 s).
- Attack harness: 118,815 rows, each run through `apply_rules`/`blocking` with the 4x cited ISO filler, the same as the t293g `blocks` helper. The grid is 10 preludes (none, prose, prose with a digit, prose with `#`, E-2-like metadata, a first table with or without a separator, an empty corner cell, ...) x 11 separators (`---` at 2/3/4/5 cells, `--`, `-` at 3/4 cells, colons at 3/4 cells, no outer pipes, none) x 9 middle-row sets (full, ragged 3-wide, empty Note, empty middle cell, two rows of each, none, 5-wide) x final row with or without a closing pipe x 5 markers x 4 claims x 3 quotes. On top of that: the E-2 rows and the minutes/call-outs rows. 0 errors. The scripts stay in the reviewer scratch dir and are not committed.
- **Re-check-3 rows:** all 35 of them (a superset of the 31: `--`/`-` separators in two-table passages, 3-cell separator under a 4-cell header in the final-row, ragged and two-table shapes) block on both main and the branch. **0 flips.**
- **Across the grid, wrong claims that BLOCK on main and EXPORT on the branch: 360.** Every one is `The Depot has 14 vans` (14 is Staff), and every one comes from the exception. Every one has the same ingredients: a prelude of `Rev 2. ` or `## Sites ` before the header, a 3-cell separator (`| --- | --- | --- |`, `| - | - | - |` or `|:---|:---:|---:|`), and 3-wide middle rows (ragged, empty Note, two of either). Each of the 24 prelude/separator/middle-row combinations gives 15 rows (5 markers x 3 quotes) once the closing-pipe shapes are counted. Going the other way, 226 wrong claims go from EXPORT on main to BLOCK on the branch (fixes). Correct claims: 1170 go from EXPORT to BLOCK (false blocks on the safe side) and 1 goes from BLOCK to EXPORT.
- E-2: "an average of 100 employees" goes from BLOCK to EXPORT (as intended). The 91, 82, wrong-row 2025 and £3.41m variants block. "a turnover band of 100" goes from EXPORT to BLOCK (a fix). The minutes/call-outs wrong-column rows block on both.

## Critical 4-a: the E-2 exception trims a real last cell under a narrow separator (claimcheck.py:422-426)
Minimal repro, quote `| Depot | 14 | 6 |`:

| passage | claim | main | branch |
|---|---|---|---|
| `Rev 2. \| Site \| Staff \| Vans \| Note \| \| --- \| --- \| --- \| \| HQ \| 30 \| 9 \| \| Depot \| 14 \| 6 \| - Closed in winter` | The Depot has 14 vans | BLOCK | **EXPORT** |
| same with `\| HQ \| 30 \| 9 \| \|` (empty Note cell, which is common) | The Depot has 14 vans | BLOCK | **EXPORT** |
| first passage | The Depot has 14 staff (true) | EXPORT | BLOCK |

`_units` on the branch gives `['Rev 2. | Site | Staff | Vans | Note ', ' --- | --- | --- ', ' HQ | 30 | 9 ', ' Depot | 14 | 6 |', '- Closed in winter']`.

Why it matters: this is the S293V-02 wrong-column failure again. It uses the narrow-separator shape that re-check 3 (b) said converters and LLM-written markdown produce, plus a title or revision prelude, which is what E-2 itself carries. Empty last cells in middle rows are routine in evidence tables. Counting cells cannot tell this table apart from E-2. "`Rev 2.` + 4 header cells over a 3-cell separator" parses just as consistently as "2 prose cells + 3 header cells". So no width-only tweak to the exception is safe.

Fix (fail closed), in order of preference:
1. Remove the `hdr > width` exception. Make E-2 "an average of 100 employees" a strict xfail tracked under its own task. That is an honest false block, on the safe side, like T-306.
2. If E-2 must export in this slice, the exception needs evidence that does not depend on width. One option: the header piece's cells must split into a prefix that holds a markdown metadata marker (`**...:**` or a leading `#`) and exactly `width` cells after it, with every one of those cells free of digits. Even then, no middle row may come from an empty-cell merge (a `| | |` run in the passage, or a piece starting with `|` after the split). Be aware that E-2's "Financial year to 31 March" header cell holds a digit, so even this rule does not cover E-2 cleanly. That is why option 1 is recommended.
3. Either way, add the four repro rows above (3-cell separator under a `Rev 2. `/`## Sites ` prelude, ragged and empty-Note middle rows, `-`/colon separators) as must-block tests.

## Confirmed holding
- Every re-check-3 row blocks (35/35). So do all original C1 rows (middle-row marker cells, final row with or without a closing pipe, every marker) and the minutes/call-outs rows.
- With no prelude, or with a prelude that has no digit or `#` (`Sites below. `), the narrow separator never flips on the branch.
- t293g tests and the full suite are green (above).

## Suggestion
- The `prose_header_sep3` and `two_tables_second_nosep` strict xfails are correctly labelled "pre-existing on main" (they export on main too). The `Rev 2. ` variant of `prose_header_sep3` with full 4-wide middle rows blocks on both main and the branch (60/60 rows). Pin it as a must-block test next to the 4-a repro rows, which are its ragged and empty-Note siblings.

---

# Re-check 5 (head 2055dc43, vs origin/main 8802c6c7)

**Verdict: PASS**

## Summary
The wide-header exception in `_trim_trailing_block` is gone (claimcheck.py:422-425 now return the passage unchanged whenever header width differs from separator width). That closes Critical 4-a: the 360 `Rev 2. `/`## Sites ` narrow-separator rows now block. E-2 "an average of 100 employees" is now an over-block, accepted on the safe side and tracked as T-307 with strict xfails. No wrong claim goes from BLOCK on main to EXPORT on the branch anywhere in the grid.

## Evidence
- Private detached worktrees: the branch at 2055dc43 and origin/main at 8802c6c7. `git merge-tree --write-tree origin/main 2055dc43` is clean. The diff since 35d6be7b touches only the `hdr != width` block in `_trim_trailing_block`, the t293g test file (3 strict xfails plus the re-check-4 must-block parametrisation) and the build note.
- Full backend suite on the exact tree, `pytest -o addopts="" -q tests/ -n 4`: **8662 passed, 1 skipped, 46 xfailed, 0 failed** (201 s). That is 116 more passed and 4 more xfailed than re-check 4: the 120 new cases minus the 4 moved to xfail.
- Re-check-3/4 harness, unchanged, the same 118,815 rows: 0 errors. **Wrong claims that BLOCK on main and EXPORT on the branch: 0** (was 360). Wrong claims that go EXPORT on main to BLOCK on the branch: 225 (fixes). Correct claims: 450 go EXPORT to BLOCK (safe-side over-blocks) and **0** go BLOCK to EXPORT (was 1).
- Re-check-3 rows: 35/35 block on both. The `Rev 2. ` + full-middle `prose_header_sep3` rows block on both (60/60). The minutes/call-outs rows block on both.
- E-2 rows: "100 employees", "91", "82", wrong-row 2025 and "£3.41m in 2026" all block on main and on the branch. "a turnover band of 100" **exports on both main and the branch**, so the builder's claim is right. Running the branch's `test_wrong_column_blocks` and `test_last_row_employees_exports` against origin/main's code with `--runxfail` gives 3 failed. The strict xfails therefore record behaviour that already exists on main. They are not regressions.

## Remaining (not blocking, tracked)
- T-307: E-2 "100 employees" over-blocks (false block, safe side). "a turnover band of 100" is a wrong-column export that already exists on main and is unchanged here. It needs metadata-aware header parsing, not a width rule (see re-check 4, fix option 2).
- Carried from earlier re-checks, the same on both: empty corner header cells, passages with no separator, and preludes without a digit or `#` (`Sites below. `) still export wrong-column claims on main and on the branch.
