# T-333 code review: `_prior_cmp_conflict` (prior-year comparison claims)

- Branch: `p/sme-council-tender-drafting/T-333`, head 7f139392; merge base and origin/main product code = cb32fd6d (origin/main head 72850ef8 is board-only for this product).
- Diff: `app/backend/app/tender/claimcheck.py` +167 (one call at l.1003, new block l.2884-3047), new test file (27 tests), build note.
- Reviewer: reviewer agent, 2026-12-04.

## Verdict: CHANGES

The safety property holds: in every probe, the new code never turned a block into an export. It is tightening only, and no honest claim that main blocks now exports. Two things in the new adjacency logic fall short of what the build note says it does. Invented wrong-direction and wrong-year comparisons in very common shapes still export on the branch (rows B01, B02, C02, C03, C04 below). Both fixes are small and stay inside the new block.

## Evidence

### Tests
- `cd app/backend && python -m pytest -q -o addopts="" tests/test_tender_claimcheck_t333.py`: **27 passed in 3.41 s**.
- `python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_tender_claimcheck*.py` (50 files, branch): **7238 passed, 48 xfailed, 0 failed (489 s)**.

### (1) Can the new code make main's block export? No.
- `_figures_supported` l.1003: `if _prior_cmp_conflict(...): return False`. The helper only adds a `return False` path and has no other side effect. It has no try/except that returns a passing value. The only `except` is inside `_val` (ValueError/KeyError, returns None). A None value skips the direction check but still reaches the adjacency check. Any other exception propagates. `apply_rules_guarded` (l.4181-4225) fails closed on exceptions.
- `_quote_cells` over `_CELL_CAP` returns None, and `_adjacent_rows(None)` returns False, so the claim blocks (fail closed).
- Differential: 46 rows of my own, run through `apply_rules` on a worktree of origin/main and on the branch (scripts in the scratchpad, `h/probe.py`, `h/probe2.py`, `h/probe3.py`). **0 rows went from block to export.**

### (2) Differential rows (INV = invented, HON = honest)
| id | kind | claim (quote) | main | branch |
|---|---|---|---|---|
| A06 | INV | 2026 £3.82m, up from £3m last year (band cell) | EXPORT | **BLOCK** |
| A14 | INV | Turnover fell from £3.41m to £3.82m | EXPORT | **BLOCK** |
| B07 | INV | Turnover dropped from £3.41m to £3.82m | EXPORT | **BLOCK** |
| A01-A05, A07-A12, A15, A17-A25, B03-B06, B08, C01 | INV | preceding/prior/earlier phrasing, "(2025: £2.97m)", FY2024, never/hardly, blank-cell shift, far years, NBSP, two-sentence split, "more than double" | BLOCK (C01: EXPORT) | BLOCK |
| **B01** | INV | Turnover **rose** from £3.82m in 2025 to £3.41m in 2026 (Q2 table) | EXPORT | **EXPORT** |
| **B02 / A13** | INV | Turnover **fell** from £3.41m in 2025 to £3.82m in 2026 (Q2 table) | EXPORT | **EXPORT** |
| A16 | INV | up from £3.41m the year before (quote: "£3.82m in 2026 compared with £3.41m in 2023") | EXPORT | EXPORT |
| **C02** | INV | £3.82m, up from £3.41m the previous year (quote: "... up from £3.41m in 2021.") | EXPORT | **EXPORT** |
| **C03** | INV | same claim (quote: "Over five years turnover grew to £3.82m from £3.41m.") | EXPORT | **EXPORT** |
| **C04** | INV | In 2026 £3.82m, up from £3.41m the year before (quote: "2021 turnover was £3.41m and 2026 turnover was £3.82m.") | EXPORT | **EXPORT** |
| H01, H03, H05, H06, H08, H11, H12, H13 | HON | standard honest shapes | EXPORT | EXPORT |
| H02, H04, H09, H10 | HON | "the year before" with header only in passage, "rose 12% from", "With 100 staff, ... rose from", "higher than" | BLOCK | BLOCK |
| **H07** | HON | In 2026 turnover was £3.82m, up from £3.41m in 2025 (quote: "In 2025 turnover was £3.41m. In 2026 turnover was £3.82m.") | EXPORT | **BLOCK** (honest over-block) |

Flips: 3 INV rows went from export to block, 1 HON row went from export to block, and 0 rows went from block to export.

### (3) Cost (30 KB inputs, `_prior_cmp_conflict` / full `apply_rules`)
- 1,000 repeated cues against a 2,100-cell quote: 0.028 s / 0.020 s. A 6,000-word run of direction words: 0.038 s. A 29 KB single "word" (tests the `_CMP` backtracking): 0.029 s. Worst holder loop (1,900 same-digit cells at the cap): 0.035 s. All well under 1 s. The `_CMP` regex is bounded (`{0,25}?`), so it cannot backtrack catastrophically.

## Critical issues

1. **The quote is read with the claim-side strict year reader, so the "same unit" allowance accepts wrong-year pairs** (claimcheck.py l.3005 `keys = _year_keys(u)` and l.3041-3043 `if xu == yu: if xy != -1 ...: return True`).
   - `_year_keys` uses the strict `_years`. Its own docstring (l.274-277) warns that the strict reading is for the claim only: "a false 'one year' on the source would lend last year's figure to this year's claim". The new code does exactly that.
   - Measured: `_year_keys("In 2025 turnover was £3.41m.")` returns `set()`, and `_year_keys("Turnover was £3.82m in 2026 compared with £3.41m in 2021.")` returns `{'2021'}`.
   - Result: a sentence with two years reads as a single-year or year-less unit. The same-unit rule ("one sentence of at most one year holding both X and Y") then backs "the previous year" whatever the year in the quote (C02, C04, A16). A year-less unit (C03, "over five years") also counts as support, because `xy != -1` lets None through.
   - The same flaw causes the honest over-block H07: prose rows with the year first get yr None, so the k-1/k test never fires.
   - Fix:
     - Read the quote's years with `_years(..., loose=True)` (or `_year_keys` built on it) inside `_quote_cells`.
     - In the same-unit branch, require the unit to hold no year, or only X's year (k-1) next to Y's year (k). When the claim dates X with a prior-year phrase, reject `xy is None` units.
     - Add C02, C03, C04 as block tests and H07 as an export test.
2. **Wrong direction in the canonical "from X in YEAR to Y in YEAR" shape is never checked** (l.2976-2982).
   - When no figure comes before X, Y is looked up with `re.match(r"\s*to\s+(?=£?\d)", after)`. After `_strip_years`, the text after X is `" in  to £3.82m in "`, so the match fails, `cft` stays None and the cue is skipped (`continue`). That skips the direction check and the adjacency check.
   - B01 (rose, values fall) and B02 (fell, values rise) both export. The build note lists "wrong direction" as closed, and this is the most common way to write a year-on-year change.
   - `test_no_comparison_claim_unaffected` passes only because of this skip.
   - Fix: allow an optional dating phrase before "to", e.g. `r"\s*(?:(?:in|during|for)\s*)?(?:fy\s?)?\s*to\s+(?=£?\d)"` on the year-stripped tail. Then run the direction and adjacency checks. Add B01 and B02 as block tests and keep H03 ("rose from £3.41m in 2025 to £3.82m in 2026") as an export test.

## Suggestions (non-blocking)

- Y is picked as "the nearest figure before X". With a lead-in figure ("rose 12% from X to Y", "With 100 staff, turnover rose from X ..."), Y is the wrong number and the direction check blocks honest claims (H04, H09; main blocks them too, so no flip). Prefer the "to Y" figure when one follows X, and fall back to the figure before.
- `_quote_cells` type hints declare 5-tuples but build 6-tuples (with `# type: ignore`). Use a small NamedTuple (`year, col, width, qn, qc, unit`) for readability.
- `_adjacent_rows` compares column index but not row width. A 4-cell row and a 3-cell row can align by index by accident. Consider requiring `xw == yw`.
- `test_30kb_many_figures_is_fast` does not assert the result. Assert that it blocks, so the timing test also guards behaviour.
- `_holders` and `_year_row_conflict` duplicate the token-matching comprehension. Extract it into one helper when this block is next touched.
- The `[:200]` slices in `_adjacent_rows` can, in theory, cut off a supporting cell. That is fail closed, so it is fine, but say so in a comment.

## What is good
- It is strictly additive and well commented. The fail-closed cap is tested. Empty cells are kept so a blank cell cannot shift a column, and that is tested. Cost is linear.
- The leak shapes the build note claims to close (band cell, two years back, negation, swapped or equal values, the same figure twice, a shifted year label) are all blocked, and all 16 parametrised leak tests fail on main and pass here.

## Re-check 1 (branch at f009b772, code at 85ba6e99)

**Verdict: CHANGES** (one listed critical row still leaks; no regressions against main)

### Evidence
- `tests/test_tender_claimcheck_t333.py`: **34 passed in 18.64 s**.
- 46-claim differential (scratchpad `h/probe.py`, `probe2.py`, `probe3.py`) against origin/main `bfdea404` and the branch: **0 block-to-export flips**. Branch now blocks A06, A13, A14, A16, B01, B02, B07, C01, C03, C04 (all exported on main). H03 and H07 export; H01, H05, H06, H08, H11-H13 still export.
- Critical 2 ("from X in 2025 to Y"): **closed**. B01 and B02 block, H03 exports.
- Critical 1 (strict quote-year reading): **mostly closed**. C03, C04 and A16 block, and H07 exports. **C02 still EXPORTS**:
  - claim `Turnover was £3.82m, up from £3.41m the previous year [E-2].`
  - quote `Turnover was £3.82m, up from £3.41m in 2021.`
  - The C02 test the builder added (t333 test l.107) uses my C01 quote ("£3.82m in 2026, up from £3.41m in 2021"), which is a two-year unit. It does not use the C02 quote, which has one year only.
  - Cause: claimcheck.py l.3043 in `_adjacent_rows`. The same-unit branch accepts a one-year unit whenever `xy` is a real year. In C02 that one year (2021) dates X ("from £3.41m in 2021"), not the unit. So "the previous year" is backed by a figure from 2021.
  - Fix: when `dated` is set and the unit's only year comes straight after X (it dates X), the unit does not support the pair unless it also holds year xy+1 for Y. Add the real C02 quote as a block test. Main also exports this row, so it is not a regression, but it is a named leak from the round-0 critical.
- Loose year reading, new export check (scratchpad `h/probe4.py`, 16 rows):
  - **0 block-to-export flips.**
  - 7 invented rows went from export to block: L01, L02, L06, L07, L11, L12, L14.
  - L03, L04, L08 and L10 ("Since 2025", "Before 2025", "FY2025/26", "By 2025") export on both main and the branch. These are pre-existing and low risk.

### Suggestion (non-blocking)
- New honest over-block L16: the claim `Turnover was £3.82m, up from £3.41m the previous year` against the quote `Turnover was £3.82m in 2026, up from £3.41m in 2025.` exports on main and blocks on the branch. A two-year unit holding years k-1 and k, with X next to k-1 and Y next to k, could count as support.

## Re-check 2 (branch at eb5b407b; diff aee93009..eb5b407b)

**Verdict: PASS**

### Evidence
- `tests/test_tender_claimcheck_t333.py`: **40 passed in 3.46 s**.
- Own 46-row probe (scratchpad `rc2/probe.py`, full `apply_rules` route), run on origin/main (`f66fb45e`), the previous head (`aee93009`) and this head (`eb5b407b`): **0 block-to-export flips** against either baseline.
- **C02 now BLOCKS** (export on main and on aee93009). C03, C04, B01, B02 still block. H03, H07 still export.
- Adversarial C02 variants that went from export to block: other X years (2019), FY2021, 2020/21, NBSP before the year, NBSP inside the figure, `**bold**` figures, bold around "£3.41m in 2021", "(2021)", "during 2021", "for 2021", ", in 2021", "[E-2]" in the quote, em dash, colon with no full stop, bracketed clause, "the year before" and "last year" cues (R01-R10, R13, R16, R22, R23, R28-R30).
- Claims with two years, a wrong direction, or an explicit wrong X year (R17-R21, R24, R25, R31): block on all three trees.
- Honest neighbours: H20 ("up from £3.41m in 2025" against the same quote) and H22 (quote with no year on X) export on every tree.

### The new rule
- `_unit_year_dates` only looks at a `_YEAR_AFTER` match within 24 characters after the X figure. The unit support then has to match the year the claim gives X, or the claim's single current year minus one.
- It holds no product strings. It is additive: it only adds a `continue` before a `return True`, so it can only tighten. A claim with no year of its own fails closed.

### Low follow-ups (not merge blockers; all pre-existing, same result on main)
1. These rows still export on main, aee93009 and eb5b407b. The year is not straight after X, so `_unit_year_dates` misses it.
   - R11: "up from £3.41m in the year to March 2021"
   - R12: "up from £3.41m back in 2021"
   - R27: "In 2021 turnover was £3.41m and it later reached £3.82m" (the year comes before X)
   - Consider treating any one-year unit as dating X when it holds no figure other than X and Y.
2. R32: the claim gives £3.82m/£3.41m and the quote gives "£3,820,000, up from £3,410,000 in 2021". It exports on all trees, which looks like the figure-format equivalence path skipping the prior-comparison check. Worth a look.
3. Honest over-blocks, which block on main too:
   - H24, which the brief named: "£3.82m in 2022, up from £3.41m the previous year" against "£3.82m in 2022, up from £3.41m in 2021". It exports on main and blocks on both branch heads, so this is a branch over-block carried from round 1, not from round 2.
   - H21/H26: a claim dated 2026 with "previous year" against "up from £3.41m in 2025".
   - H23: an explicit "in 2025" claim with a 2026 current year.
   - These fail closed, so they are safe, but they will annoy honest users. Track them as one follow-up.

## Re-check 3 (branch at d27c46e5; diff 1ad31dfd..d27c46e5)

**Verdict: PASS**

### Evidence
- `tests/test_tender_claimcheck_t333.py`: **59 passed in 5.27 s**.
- The re-check 2 probe plus 13 new cross-row rows (scratchpad `rc2/probe3.py`, 59 rows in total) were run on origin/main, on eb5b407b and on d27c46e5.
  - **0 block-to-export flips** against either baseline.
  - d27c46e5 matches eb5b407b on every row.
  - C02, C03, C04, B01 and B02 block. H03 and H07 export.
- Honest cross-row rows still export:
  - X01: "£3.82m in 2025, up from £3.41m in 2024" against "In 2024 turnover was £3.41m. In 2025 turnover was £3.82m."
  - X02: the same quote with "In 2025 ... the previous year".
  - X04: "rose from £3.41m in 2024 to £3.82m in 2025" against a year table.
  - X05: the claim gives no year.
  - X13: a non-breaking space before the year.
- Invented cross-row rows block:
  - X06: the claim's year 2026 against rows for 2024 and 2025.
  - X07: X dated 2023 against a 2024 row.
  - X08: "in 2023 and 2024".
  - X09: "in 2022-2024".
  - X10: years 2026 and 2027 against a table of 2023-2025.
  - X11: FY2023.
  - X12: a gap of two years.
  - All of these also block on main and eb5b407b, so the new `xyear`/`cyear`/`xmulti` guard is defence in depth that my rows do not isolate. The builder's new tests cover it directly.
- The guard only adds a `continue` before `return True` in the cross-row branch, so it can only tighten. It holds no product strings.
- The "to" regex now has `\s+` after the preposition and no `\s*` both before and after the optional `fy`. That removes the overlapping-whitespace backtracking. Behaviour on B01, B02 and H03 is unchanged.

### Follow-up (medium, pre-existing: exports on main, eb5b407b and d27c46e5; not a regression)
- The FY form of the wrong-direction shape still exports:
  - "Turnover rose from £3.82m in FY2024 to £3.41m in FY2025" against `| FY2024 | £3.41m | | FY2025 | £3.82m |`
  - "fell from £3.41m in FY 2024 to £3.82m in FY 2025"
- The plain-year form ("during 2024 ... to") blocks, so FY forms seem to skip the "to Y" lookup or the direction check. This is the B01 class of leak, so open a task for it.
- The low follow-ups from re-check 2 still stand (R11, R12, R27, R32, and the honest over-blocks H24/H21).

## Re-check 4 (branch at 6f5f6221; diff ce8ac903..6f5f6221)

**Verdict: PASS**

### Evidence
- `tests/test_tender_claimcheck_t333.py`: **68 passed in 4.73 s**.
- Probe set: the probe.py and probe3.py rows plus 6 new strict-label rows (scratchpad `rc2/probe4.py`, 65 rows in total). It was run on origin/main, on d27c46e5 and on 6f5f6221.
  - **0 block-to-export flips.**
  - C02, C03, C04, B01 and B02 block. H03 and H07 export.
- Only these rows change against d27c46e5, and all of them go from export to block:
  - X05: "£3.82m, up from £3.41m the year before" against prose "In 2024 ... In 2025 ...". This is the accepted fail-closed over-block.
  - S01: "Ref 2019 / Ref 2020" labels.
  - S02: "Since 2024 / Since 2025".
  - S03: "| Founded 2024 | ... | Founded 2025 |".
  - These three are invented label rows. All of them export on main and on d27c46e5.
- Honest undated claims against year tables still export:
  - S04: a bare `| 2024 | £3.41m | | 2025 | £3.82m |`
  - S05: the same table with a header row
- Correctness: the change adds one more `continue` before `return True` in the cross-row branch, so it can only tighten. The `strict` set is built from the same unit text as the loose keys, and only when the two readings agree (`_year_keys(u) == keys`). That is a sound "every year is a real year" test. It applies only when the claim gives no year at all, which is the case the security note raised.
- Maintainability: the comments are clear.

### Follow-ups (low, not merge blockers)
- S06: a claim with its own year ("£3.82m in 2025, up from £3.41m the year before") against "Since 2024 ... Since 2025" labels still exports, on main and on every branch head. Once the claim names a year, the strict-row requirement is skipped. Consider requiring strict units in the dated case too, and measure the honest over-block cost first.
- `_quote_cells` now returns a 4-tuple that holds 6-tuple cells, behind `# type: ignore`. A small NamedTuple or dataclass (`QuoteCells(cells, index, units, strict)`) would stop the next change from breaking the unpacking without anyone noticing.
- The earlier follow-ups still stand: the FY wrong-direction leak (medium), R11, R12, R27, R32, and the honest over-blocks H21, H24 and now X05.
