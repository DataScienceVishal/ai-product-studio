# Review: p/sme-council-tender-drafting/T-317c (wrong-year figure rule)

Reviewer run, 2026-12-04. Branch head 8af944e3 (code head 991ef2c8) against origin/main 18954293 (merge base f36ca5ce; main has no app changes since it).
Diff: `app/backend/app/tender/claimcheck.py` +43 (`_YTOY`, `_YR_UNIT`, `_ytoy`, `_year_keys`, `_year_row_conflict`, one call in `_figures_supported`), new test file (121 lines), build note.

**Verdict: CHANGES** (one blocking finding, a one-line fix plus tests. The branch itself is safe to merge because it only adds blocks; the problem is that it misses the most common bare-year row format it claims to close.)

## Summary

`_year_row_conflict` runs inside `_figures_supported` and can only return `False` there. Both callers (`apply_rules` l.3720 makes the claim unsupported; the cover-clause matcher l.3198 means "not covered") treat `False` as fail-closed, and nothing outside claimcheck.py calls either function. Structurally the change cannot turn a block into an export, and the grid confirms 0 block-to-export flips. An exception inside it would be caught by `apply_rules_guarded`, which fails closed. No exceptions came up in the grid or the timing probes.

The rule works for `| |` table rows, newline rows, sentence prose, `2024 to 2025`, scaled figures (`£3,820,000`, `3.82 million`) and percentages. It misses rows separated by `"; "`, which is the separator the builder's own FY fixture (`T2`) uses.

## Evidence

### Tests (branch, `pytest -q -n 4 -o addopts=""` in app/backend, py3.13 venv in scratchpad, local Postgres)
See the "Test run" section at the end.

### Attack grid: `reviews/T-317c-attack.py` (47 cases plus 6 timing probes)
`python reviews/T-317c-attack.py <tree>/products/sme-council-tender-drafting/app/backend` was run on both trees.

| | main | branch |
|---|---|---|
| Wrong-year claims (W01-W27) blocked | 6 / 27 | 18 / 27 |
| Honest claims (H01-H20) exported | 15 / 20 | 15 / 20 |
| export -> block flips | | 12 (W01 W02 W03 W08 W09 W10 W15 W16 W19 W20 W22 W27), all invented claims |
| block -> export flips | | **0** |
| honest export -> block flips | | **0** |

On both trees, honest over-blocks H05, H06 (`up from £3.41m the year before` with the 2025 figure in its own year row or sentence), H10, H11 (`FY 2025/26` claim against bare `2026` rows) and H14 (`year ended 31 March 2026`) already block, so they are not new. H04 (`up from X the year before` in a single sentence), H07 (total row), H08 (percent), H09 (years in the header row), H12 and H13 (ranges and pairs) and H20 export on both trees.

Wrong-year claims that still export on the branch:

| id | quote shape | cause |
|---|---|---|
| **W23** | `2025 £3.41m; 2026 £3.82m` | **B1** below |
| **W24** | `2025: £3.41m; 2026: £3.82m` | **B1** |
| **W26** | `2026 £3.82m; 2025 £3.41m` (claim 2026 = £3.41m) | **B1** |
| W04 | `Turnover: 2025 £3.41m, 2026 £3.82m.` (comma, one unit) | one unit holding two years counts for both (documented limit) |
| W21 | `2025 £3.41m / 2026 £3.82m` | the same, with `/` |
| W05, W25 | `2025 turnover: £3.41m. 2026 turnover: £3.82m.` / `Staff: 2025 91; 2026 100` | the quote side uses the strict `_years` reading, so those years don't count (S1) |
| W06 | `\| Year \| 2025 \| 2026 \| \| Turnover \| £3.41m \| £3.82m \|` (transposed table) | the years are only in the header (documented limit) |
| W17 | `Turnover was £3.41m in 2026, up from £3.82m in 2025` (swapped pair, claim names both years) | claim keys {2025, 2026} match every unit, because figures are not tied to years inside the claim (S2) |

W12 and W13 (the model quotes only the single `| 2026 | £3.82m |` row, or just `£3.82m`, for a 2025 claim) block on both trees through older rules. The narrow-quote route is not a leak today.

### Timing (linear, and fails closed)
- Grid probes at 30 KB (1,500 table rows, 1,500 nested `2025 2026` runs, 1,000 chained `2024 to 2025 to`, `2025/26/27/28` runs, 30,000 pipes, separator floods): the helper takes at most 0.19 s and apply_rules at most 0.04 s.
- Worst case found: 20 claim figures against a 30 KB quote of about 3,750 short `"YYYY £x.xm; "` units. The helper took 0.62 s (7.5 KB 0.22 s, 15 KB 0.30 s, 60 KB 1.51 s, so roughly linear). Full apply_rules on that claim took 0.15 s on main and 0.77 s on the branch. With `RULES_TIME_LIMIT_S = 10`, more than about 13 such claims in one draft would time out, and a timeout returns everything as unchecked. That is fail closed and not a leak (S3).
- A 30 KB claim span: 0.01 s.

## Critical issues

### B1: `"; "`-separated bare-year rows are not split into year units (W23, W24, W26)
`claimcheck.py` l.2748: `_YR_UNIT = re.compile(r"(\|\s*\||\n+|;|(?<=[.!?])\s+)")`. The `;` alternative leaves the following space on the next unit (`" 2026 £3.82m"`). The strict year reading (`_year_bound_cue`) does not accept a leading-whitespace unit start as a boundary, so `2026` is not read as a year. That unit then counts as yearless, and a yearless unit holding the figure clears it. Reproduction: `_year_row_conflict("Turnover in 2025 was £3.82m [E-1].", "2025 £3.41m; 2026 £3.82m")` returns False, and apply_rules exports. FY rows are unaffected because an FY form is always a year. Bare years written `2025 £3.41m; 2026 £3.82m` are exactly the format the build note says is closed.

**Why it matters:** a wrong-year figure, the T-299 M1 leak, still exports for a very common evidence layout (semicolon-separated year list).

**Fix:** let the separator consume the whitespace, `;\s*` (or `.strip()` each unit before `_year_keys`). Then add W23, W24 and W26 as tests. I checked this by monkeypatching in scratch, not by editing the branch: with `;\s*`, W23, W24 and W26 block, and every other grid row keeps its branch result (0 new honest blocks).

## Suggestions (not blocking)
- **S1:** for the quote side, `_years` documents that passages should use the `loose` reading ("a false 'one year' on the source would lend last year's figure to this year's claim"), but `_year_keys(quote)` and the per-unit keys use the strict reading. Using `loose=True` for quote and unit keys would also close W05 and W25 (`2025 turnover: ...`, `Staff: 2025 91`). It needs its own honest-row differential, because counts like `2000 bins` would become years (fail closed).
- **S2:** a claim naming two years (W17 swapped pair) skips the rule entirely. Tying each claim figure to its nearest year inside the claim clause (the same unit split, applied to the span) would catch it. This can be a later T-317 step, but list it under Known limits.
- **S3:** the rule costs about 5x apply_rules on adversarial 30 KB `;` lists. Either cap the units checked (e.g. the first N units containing any claim figure) or share one `fact_tokens` per unit across figures: compute the unit tokens once and test all figures against them, instead of calling `figures_in` per figure per unit.
- **S4:** the test file covers no `"; "` bare-year quote. Add W23, W24 and W26 with the fix, and pin W04, W21 and W06 as xfail (known limits) so a future fix is visible.
- **S5:** the docstring says "Units are `_FY_UNIT` rows", but `_YR_UNIT` is a separate capturing copy. Note why it differs (the separator is captured to restore a leading pipe).

## Test run
- `tests/test_tender_claimcheck*.py` (47 files, including `test_tender_claimcheck_t317c.py`) on branch tree 8af944e3: **7099 passed, 46 xfailed, 0 failed** (219.6 s). The 46 xfails match the builder's full-suite count.
- I did not rerun the full suite (time box). The builder reports 9321 passed, 2 skipped, 46 xfailed, 0 failed on 991ef2c8.
- Attack grid outputs: main and branch, compared row by row (table above).

## Re-check 1 (branch head 2e4bea9d): PASS

- **B1 fixed.** Each unit is now `lstrip`ped before the year check. W23, W24 and W26 (`"; "`-separated bare-year rows) go from EXPORT on main to BLOCK on the branch.
- **Flip table, main vs 2e4bea9d (same 47-case grid):** 15 wrong-year claims go from export to block (W01 W02 W03 W08 W09 W10 W15 W16 W19 W20 W22 W23 W24 W26 W27). No claim goes from block to export, and no honest claim (H01-H20) changes. The pre-existing over-blocks H05, H06, H10, H11 and H14 are unchanged. Compared with the first review run, only W23, W24 and W26 changed (EXPORT to BLOCK).
- **Rewrite equivalence:** the inlined match uses the same test as `figures_in`: same digits, symbol and percent agree when the claim has them, codes are a subset. The digit index lists every unit that holds a figure with the chosen digits, and any unit that matches must hold them, so the candidate list is complete. Units with no digits are skipped. A figure cannot sit in such a unit, so skipping them can at most add a block.
- **Timing:** the worst case from the first review (20 figures, 30 KB of `;` units) went from 0.77 s to 0.053 s for the whole rules pass. The six 30 KB probes now take at most 0.041 s in the helper. S3 is resolved.
- **Tests:** `tests/test_tender_claimcheck*.py` on 2e4bea9d: **7104 passed, 46 xfailed, 0 failed** (197 s).
- The known limits stay open as follow-ups (not blocking): W04, W05, W06, W17, W21, W25 (S1, S2 above).
