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
