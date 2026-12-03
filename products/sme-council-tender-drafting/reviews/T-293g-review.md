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
