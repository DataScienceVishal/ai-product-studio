# T-338 review: FY-style years and year lists in the prior-year comparison check

Branch `p/sme-council-tender-drafting/T-338`, code commit c64a00bd, note 9161bb82, compared with origin/main 9120fe9e.
Changed: `app/backend/app/tender/claimcheck.py` (+31/-7), `app/backend/tests/test_tender_claimcheck_t338.py` (new, 113 tests).

**Verdict: CHANGES.** Two small, specific fixes (C1, C2). The rest is sound and can stay as it is.

## Summary

- **Monotonic by construction (checked by reading the code).** `_prior_cmp_conflict` runs the main reading first, and the FY24 reading can only OR in another True. On the fy2=False path, every other change either finds a Y where main found none (main then hit `continue`, so it did not block) or adds a `return True`. The case-insensitive `to` regex and `_YEAR_LIST` both follow this pattern. I found no path that turns a main block into an export, and none of my probe rows did.
- **Tests.** `pytest tests/test_tender_claimcheck_t338.py tests/test_tender_claimcheck_t333.py`: 181 passed in 15.6 s. I did not rerun the full suite. The builder reports 9634 pass / 0 fail on c64a00bd.
- **The parity claim holds on main.** These honest one-sentence calendar and 2024/25 twins already block on main 9120fe9e:
  - `rose from £3.41m in 2024 to £3.82m in 2025` against the verbatim quote
  - the same claim against "was £3.82m in 2025, up from £3.41m in 2024"
  - `in 2024/25 ... 2025/26`
  - `in 2025 was £3.82m, up from £3.41m in 2024` against the verbatim quote

  On main the FY2024 twins export only because the cue was skipped. On the branch they block (H-fy, H-fy2, H-fy3). Against FY tables, the honest FY rows still export: FY2024, FY24 and 2024-25 table rows all export on both trees. **Judgement: the 32 FY over-blocks are acceptable.** They fail safe and behave exactly like the existing calendar-year behaviour, so they are not a new class. The underlying problem is a real usability issue: an honest claim blocks even against a quote that states the same thing verbatim. It predates this branch and needs its own ticket (S1).
- **ReDoS.** In the lazy `(?:(?:in|during|for|fy|and|&|to)\s*)*?to\s+` regex, none of the alternatives is a prefix or concatenation of another. Every string therefore splits into tokens only one way, and the regex runs in linear time. Measured times:
  - 50k-100k character adversarial inputs ("tototo…", "to "×50k, "&"×100k, "fy "×30k): 5-24 ms each
  - the whole `_prior_cmp_conflict` on 20k "to" / 3k "FY24 and" / 5k "FY24" claims, with a 200-row quote: 60-82 ms
  - a quote of 1,500 cells: 75 ms

  `_YEAR_LIST` is anchored and bounded, and `_FY_SHORT` is a single pass. **No backtracking problem.**

## Critical issues

### C1. A wrong-direction claim with `FY24/25` (the common UK form) still exports. This is in scope for the task.
`claimcheck.py:2916`. `_FY_SHORT`'s negative lookahead `(?![\d/…-]…)` deliberately skips `FY24/25`, and `_year_keys` does not read it as a year either. As a result:
- `_strip_years` leaves "FY24/25" in place.
- The new `to` lookup at line 3009 cannot get past "in FY24/25".
- `cft` stays None, the loop hits `continue`, and even the direction check is skipped. That check does not need years at all.

Rows that export on both trees:
- `Turnover rose from £3.82m in FY24/25 to £3.41m in FY25/26` vs `| FY24/25 | £3.41m | | FY25/26 | £3.82m |` → EXPORT (A6)
- the same claim vs the prose quote `Turnover was £3.41m in FY24/25 and £3.82m in FY25/26.` → EXPORT (W4)

Other rows outside the stated FY list also skip the direction check the same way: `FY-2024` (A3), `fiscal 2024` (A7), `in the 2024/25 financial year to` (A8), `(FY2024) to` (A9), `in FY2024, to` (A10), `to reach £3.41m` / `to around £3.41m` (A32-A34). The calendar twins of A9, A10 and A34 also export on main, so they are pre-existing. FY24/25, however, is exactly the "FY-style year" class that T-338 item 1 names, and it is how UK SMEs and councils write financial years.

**Fix (tightening only):**
1. In the fy2 pass, also canonicalise `FY\s?(\d\d)\s?/\s?(\d\d)` to `FY20\1/\2`, so that `_year_keys` reads it the way it already reads FY2024/25. FY2024/25 → FY2025/26 rows already block correctly (C6e).
2. Add `("FY24/25", "FY25/26")` and `("FY-2024", "FY-2025")` to `STYLES` in the test.

**Better, as a separate follow-up:** when Y is not found right after "to", fall back to the first figure after a "to" within the same clause, used only for the direction check. That check does not need years, so the whole "unrecognised dating phrase skips the direction check" class would block.

### C2. A new honest over-block that main does not have: four-digit hyphen financial years (`2024-2025`, `2024–2025`).
`claimcheck.py:2918` (`_YEAR_LIST`). The optional `(?:\s?[/…-]\s?\d\d(?:\d\d)?)?` group backtracks to empty. The `-` separator alternative then reads "2024-2025" as the two-year list "2024 to 2025", so this row is now blocked:
- `Turnover rose from £3.41m in 2024-2025 to £3.82m in 2025-2026` vs `| 2024-2025 | £3.41m | | 2025-2026 | £3.82m |`: main EXPORT, branch **BLOCK** (R1). The en-dash version W5 behaves the same way.

The same honest claim with `2024/2025` still exports (R2). Main also already treats `2024-2025` as one financial year: the wrong-direction twin W2 blocks on main through the row logic. So this is neither a parity case nor fail-closed-for-ambiguity. It is a new honest-row block for a common label. These rows are not among the 52 that the build note accounts for, because the builder's grid had no four-digit hyphen style.

**Fix:** in `_YEAR_LIST`, do not treat a tight `YYYY[-–]YYYY` whose second year is the first plus one as a list. Either require whitespace around a dash separator, or allow only `and|&|to` and spaced dashes. Add R1 and W5 as honest-export tests, and the "2024 - 2025" (spaced) and "2025 and 2024" lists as block tests. Then rerun the builder's 1,720-row grid and the existing grids to confirm that no row which blocks on main newly exports.

## Suggestions

- **S1.** Open a ticket for the pre-existing over-block: an honest `rose from X in A to Y in C` blocks against a one-sentence quote that states both years (calendar on main, now FY too). `_adjacent_rows` rejects any one-sentence unit with two years. Low priority because it fails safe, but it will hit real UK accounts prose.
- **S2.** `_prior_cmp_conflict1` adds one more positional bool to an already long function. The `_quote_cells` 4-tuple-to-NamedTuple cleanup listed in T-338 is still not done. It is fine to defer, but it should stay on the board.
- **S3.** Test quality is good:
  - attacks are parametrised across 7 label styles and test real behaviour through `apply_rules`
  - there are honest controls
  - there is a main-parity test for FY25 "the year before"
  - the timing test covers both new regexes

  Add honest-export tests for the one-sentence FY rows, marked with `xfail(strict=True)` and the reason "parity over-block, S1", so the known over-block is recorded in code rather than only in the note. Also add the C1/C2 rows.
- **S4.** `_FY_SHORT` only converts FY00-FY49. FY50-FY99 are left alone, which is reasonable, but say so in the comment.
- **S5.** The build note's claim of "0 honest newly blocked except 52" is accurate for its own grid only. Add a four-digit hyphen label style and FY24/25 to the grid.

## Evidence

The probe script and rows are in the session scratchpad (`probe/p.py`, `probe/rows1-5.txt`). They run `apply_rules` + `blocking` on both trees.

| Row | Claim | Quote | main | branch |
|---|---|---|---|---|
| A1 | rose from £3.82m in FY2024 to £3.41m in FY2025 | FY table | EXPORT | BLOCK |
| A2 | same, FY 24 / FY 25 | FY 24 table | EXPORT | BLOCK |
| A6 | rose from £3.82m in FY24/25 to £3.41m in FY25/26 | FY24/25 table | EXPORT | **EXPORT** |
| W4 | same as A6 | prose quote | EXPORT | **EXPORT** |
| A15/A16 | from £3.41m in FY2025 and FY2024 / FY25 and FY24 to £3.82m | FY table | EXPORT | BLOCK |
| A21/A23/A25 | FY25 swapped / X in own year / years swapped | FY24 table | EXPORT | BLOCK |
| A26/A27 | FY23 → FY25 skipping a row | 3-row FY table | EXPORT | BLOCK |
| H-fy | honest FY2024 → FY2025 | verbatim one sentence | EXPORT | BLOCK (parity with H-cal, which blocks on main) |
| H-fyT/H-fy24T/H-hy | honest | FY tables | EXPORT | EXPORT |
| R1 | honest 2024-2025 → 2025-2026 | same-label table | EXPORT | **BLOCK** (C2) |
| R2 | honest 2024/2025 → 2025/2026 | same-label table | EXPORT | EXPORT |

## Re-check 1 (round 1: code 41103167, head eabb71b6)

**Verdict: PASS.**

- **Tests.** `pytest tests/test_tender_claimcheck_t338.py tests/test_tender_claimcheck_t333.py`: 295 passed, 2 xfailed (the strict S1 xfails), 21.7 s. I did not rerun the full suite. The builder reports 9748 pass / 0 fail on 41103167.
- **Probe rows.** I reran all my round-0 probe rows (rows1-5, about 75 rows) on main and on the branch. **0 rows go from BLOCK on main to EXPORT on the branch.**
- **C1 fixed.** These wrong-direction rows now block:
  - `rose from £3.82m in FY24/25 to £3.41m in FY25/26`, against a table (A6) and against prose (W4)
  - `FY-2024` (A3, C3)
  - the years-swapped `FY25/26 … down from … FY24/25` (C6d)

  The honest FY24/25, FY 24 and FY24 rows against tables still export (H6, W3, H2, H3).

  Rows that still export, all pre-existing and outside T-338: `fiscal 2024` (A7), `the 2024/25 financial year` (A8), `(FY2024) to` (A9), `in FY2024, to` (A10), `to reach` / `to around £X` (A32-A34). The calendar twins of A9, A10 and A34 also export on main. Suggested follow-up: when Y is not found right after "to", fall back to the first figure after a "to" in the same clause, used only for the direction check.
- **C2 fixed.** Honest `2024-2025` and `2024–2025` against same-label tables export again, as on main (R1, W5). The wrong-direction `2024-2025` row (W2) still blocks.
- **The 136 honest rows that newly block.** I reproduced them by running the builder's `grid.py` on both trees myself: 3,440 rows, 0 errors, 0 rows going from BLOCK to EXPORT, 0 invented rows exporting. I checked every one of the 136 against the same claim template and quote in the canonical styles on main (`2024`, `2024/25`, `FY2024/25`).
  - **90 rows (FY styles).** Each has a canonical equivalent that already blocks on main. There are two groups:
    - one-sentence pairs (the S1 class: the `2024` and `2024/25` twins block on main)
    - "from X in FY24/25 to Y" with no current year (all three canonical forms block on main)
  - **46 rows (the "2024 - 2025" and "2024 to 2025" label styles).** These are the only groups whose main equivalents export. In both styles the claim's own label reads as a two-year span, so blocking it is intended fail-closed behaviour, not the C2 class. The tight hyphen forms, the real financial-year spelling, export as on main.

  **None of the 136 is a new over-block of a form that main reads correctly.**
- **Can the two-digit FY rewrite turn a non-year into a year and unblock something?**
  - **Unblocking: no, by construction.** The fy2 reading runs only after the main reading has returned False, and its result is ORed in, so it can only add blocks.
  - **Spot checks of the rewrite:**
    - `£24-25k`, `FY24%`, `FY24.5%`, `FY50`, and `FY24/26` (not consecutive years) are left unchanged
    - `FY24 staff` → `FY2024 staff` (can only add a block)
    - `FY 24 - 25` and `FY2024-2025` → `FY2024/25`
  - **Probe rows N10-N18.** `FY24 staff`, `£24-25k` bands, `FY24/7 support`, `FY24 plan` and FY98/99 rows all give the same result on main and on the branch.
  - **Residual, low priority.** FY98/99 and non-consecutive `FY24/26` labels are not read as years, so wrong-direction rows using them export on both trees.
- **Still open:** S1 (now recorded as strict xfails), S2, and the "to Y" fallback above. None of them blocks this merge.
