# Review: p/sme-council-tender-drafting/T-376-s2d (head 64fa5cfb)

Reviewer gate, T-376 slice 2 item d-transposed. Diff: `git diff origin/main...64fa5cfb` (base 55695b54).
Two files: `app/backend/app/tender/claimcheck.py` (+7/-1) and `app/backend/tests/test_tender_claimcheck_t376_d.py` (new, 37 lines).

## Verdict: PASS

## Summary
`_row_in_one_unit(row, pool)` (claimcheck.py:3884) requires the quoted two-cell row's token run to sit inside ONE `_units()` unit
(table row or sentence) of some pool passage, with no whole-passage fallback. `_fy_attached`'s two-cell-row branch (claimcheck.py:3909) now
ANDs it after `_two_col_table`. A quote such as `2025/26 | 88%` that joins a header cell to the value row beneath it is no longer
treated as an attached FY. This matches fix 2 in NEXT-T-376-s2.md. It only adds a condition to one branch that returns True, so it can only
make the check stricter (fail closed).

## Evidence

### 1. Probe (`eval/harness_t293c/probe_t301b.py app/backend`)
| item | main 55695b54 invented exporting | branch 64fa5cfb invented exporting | honest blocked (both) |
|---|---|---|---|
| a | 0/4 | 0/4 | 0/0 |
| b | 18/38 | 18/38 | 0/6 |
| c | 3/4 | 3/4 | 0/0 |
| **d** | **3/3** | **1/3** | 0/0 |
| e | 0/14 | 0/14 | 0/3 |
| f | 0/30 | 0/30 | 0/0 |

The only diff line is d. The remaining d row is `d_wrong_year_prose_row`, which belongs to fix 3 (c + d-prose) and is out of scope here.
No other count rises, and honest blocked stays 0.

### 2. Fresh probes (`G.case(..., "own")` through `apply_rules`/`blocking`, branch vs main)
Honest (14): header on its own line; header + `|---|---|` separator; blank lines between rows; trailing spaces; CRLF; no leading
pipes; leading pipe only; flat collapsed `| |` table; quote copying a full row with pipes (newline table and flat table); a prose
passage containing a pipe; a pipe in prose above a table; an `FY 2025/26` cell; a middle row of a 4-row table.
**Main 14/14 export, branch 14/14 export. None newly blocked.**

Invented straddles (8): a 3-column transposed table (newline); a 3-row transposed flat table; header/value straddle with a different year
(`| Year | 2025/26 |` / `| 88% | 2024/25 |`); straddle with 90%; CRLF straddle; blank-line straddle without pipes; trailing-space straddle;
transposed with a `|---|---|` separator.
**Main: 1/8 blocked (only the 3-column one, by `_two_col_table`). Branch: 8/8 blocked.**

### 3. Tests
`pytest -n 8 tests/test_tender_claimcheck_t376*.py tests/test_tender_claimcheck_t301b*.py tests/test_tender_claimcheck_t293c*.py`
on the branch with TEST_DATABASE_URL=.../rv_d: **2448 passed, 6 skipped, exit 0** (53.8s). The full suite was not run, as instructed.
An attempt to run all 72 `test_tender_claimcheck*` files serially hit the 10-minute tool timeout. That is not a failure, but the
full-suite run in /tmp/bld-d still has to be green before merge.

### 4. Code: edge cases
- Empty quote / empty row: `bool(r)` guard returns False. Pipe-only quotes (`"|"`, `" | "`) return False. An empty pool or an empty
  passage string returns False. No exceptions.
- CRLF: `_ROW_SPLIT` splits on `\n+` and leaves `\r`, which `match_tokens` drops as whitespace. CRLF honest rows are held and CRLF
  straddles are refused (both checked directly and end to end).
- Multiple pool passages: `any(...)` over all passages. An honest row in passage 2 is held even when passage 1 has a transposed
  table with the same tokens across a row break (checked: True). This is the right behaviour, because `_two_col_table` already requires
  every passage that holds the row to be a clean two-column table.
- Row split consistency: `_fy_attached` splits the quote on `\n+|\|\s*\|`, which is the same pattern as `_ROW_SPLIT`, so a
  well-formed quoted row cannot be cut differently from the passage units.
- `_units` also applies `_SENT_SPLIT` and `_trim_trailing_block`. A numeric second cell has no `. [A-Z]` boundary, and trimming only
  removes text after the last pipe, so no honest two-cell row is lost (confirmed by 14/14 honest probes plus the existing tests).

## Critical issues
None.

## Suggestions (non-blocking)
1. Substring match without token boundaries (claimcheck.py:3886, the same pattern as `_two_col_table` at 3874): `"2025 26 9"` is a
   substring of `"2025 26 90.9 %"`, so `_row_in_one_unit("2025/26 | 9", ["| 2025/26 | 90.9% |"])` is True. This is not exploitable end to end
   here (the prefix-figure probe still blocks on main and branch, through other checks), and the weakness existed before this branch.
   Consider matching on token lists with padded spaces (`f" {r} " in f" {u} "`) in a later slice.
2. `_row_in_one_unit` re-tokenises every unit of every pool passage for each candidate row. It is cheap in practice because it runs
   last in the `and` chain, but a small cache of unit texts per passage would help if pools grow.
3. The new unit test covers only the flat straddle. Add the CRLF, blank-line and 3-row-flat straddle variants above as regression rows.
4. A known fail-closed cost, already noted in NEXT: an honest quote that copies header plus row (`Year | Actual | 2025/26 | 90.9%`) is now
   refused. That is acceptable.
