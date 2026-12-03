# T-309 build note: parsed-table FY model (honest-draft false blocks S293W-03, -05, -06)

Branch `p/sme-council-tender-drafting/T-309`, files: `app/backend/app/tender/claimcheck.py` (FY/table figure code only), `tests/test_tender_claimcheck_t309.py` (new), `tests/test_tender_claimcheck_t293e.py` (4 pinned over-block tests flipped to export, see below).

## What changed
New parsed-table helpers (all fail closed; anything outside the shape keeps the old behaviour, i.e. block):
- `_passage_tables(passage)`: finds GFM tables by their separator row (after `_trim_trailing_block`), header width == separator width, body rows exactly that wide with no empty cell; the table ends at the first ragged row. `prelude` = text before the header cells in the header piece (the title/caption).
- (a) `_table_fy_label` + `_title_fy`: a span that names ONE FY plainly ("in 2025/26") has that FY label dropped before the figure checks, only when: the quote lies wholly in body rows of exactly one passage table; that table's title states exactly one FY, no other plain year outside a full date, one sentence, under 400 chars; no header/body cell holds a year or FY; the span's years are exactly that FY (no date, no second year); the FY follows `in|for|during|throughout|over|across [the] [financial year] [FY]` and no period qualifier follows (`_FY_LEAD`, `_FY_TAIL_QUAL`: "first half of", "Q3", "so far", "by", "'s", ...). The remaining figures then go through the normal row / column / count rules unchanged.
- (b) `_table_fy_alias`: "(in|for|...) the (financial) year to|ended|ending 31 March YYYY" becomes "in YYYY" only when the quote is wholly in the body row keyed exactly YYYY of a table whose first header cell is exactly "(Financial) year to 31 March", the key YYYY occurs once in all passage text (a last row the parser dropped still counts), and the span has no other year/FY/date. Preposition lead is required so "half year to", "each year to", "previous financial year to", "mid-year to", "interim, year to" never match (the shapes that sank the four earlier regex attempts).
- `_header_companion` (hook in `apply_rules`): the model often emits two claims with the same span, one quoting the row and one quoting the header (S293W-03 did). The header-quote claim takes the figure verdict of its same-span sibling whose quote is in a body row of the same table, and only when that sibling's figure check passes. A header-only claim alone still blocks.
- `_figures_supported` calls the two new functions first; no other rule changed.

## Results
- Honest probes (replay of recorded claims, T-293w): S293W-03, -05, -06 now export (were blocked). Replay of 192 recorded rows of sets s/u/v/w/t262p3, main vs branch: 3 BLOCK->EXPORT (exactly S293W-03, -05, -06, all honest), 0 EXPORT->BLOCK, 0 block-expected probes exported; honest false-block rows 40 -> 37.
- Harness `eval/harness_t293c/run.sh` (grid, rows, slice2, recorded; base origin/main a7b7a21d): **0 invented flips in every set** (grid 708, rows 1,974 over all sets, slice2 111, recorded 7,641 cases). 12 recorded cases (11 rows) flip BLOCK->EXPORT, all hand-judged honest: the 4 T-309 test rows (E-26 and E-2 shapes) and 7 T-293e alias positives (right figure for the right row; "82 staff in the year to 31 March 2024" is the 2024 row's Employees cell). Zero qualified-year rows flip (the 24 half-year / each year / prior year / mid-year / multi-year shapes stay blocked).
- `reviews/T-302-probe.py` (116 rows, A and B harness): 0 rows differ between main and branch.
- Full suite (`cd app/backend && /usr/bin/python3 -m pytest -q -n 4 -o addopts=""`): **8704 passed, 1 skipped, 46 xfailed, 0 failed**.
- Tests: `test_tender_claimcheck_t309.py` 42 tests. With claimcheck.py reverted to main, the 3 honest tests fail and all attack tests pass (they are must-block guards: wrong FY, 2023, 2026, two FYs, extra title year, FY only in prose or bullets, figure of another table/row/column, ambiguous twin rows, year columns, header-only quote, wrong/other-month year to 31 March, duplicate key, qualified periods).
- T-293e: `test_header_alias_positive_both_claims`, `_other_spellings` (2), `_staff_figure_of_same_row`, `test_recheck3_honest_fy_phrase` now assert export (renamed `_t309`); all re-check 2/3/4 qualifier must-block tests pass unchanged.

## Known gaps (fail closed, not fixed)
- The last row of a table followed by a bullet is dropped by the parser (`_trim_trailing_block` needs header == separator width, which fails when the header piece carries the title). A claim quoting that row (e.g. E-26 "Marlowe Fen depot", E-2 2026 row) keeps today's behaviour (block). E-2's "average of 100 employees" over-block (S293V-02 claim 2) is the same defect and is not touched.
- Pre-existing, not changed: a bare cell backs a same-valued figure of another column ("Turnover in 2025 was 91" passes against `| 2025 | £3.41m | 91 |`); `In 2024 turnover was ...` on the first body row blocked on main already.
- A FY label hidden only in the dropped last row is not seen by the "no year in cells" check; it cannot change the meaning of the parsed rows.
- Claims that spell the year differently from "in 2025/26" (leading "2025/26 saw...", "(2025/26)", "FY2025/26 audit score") still block.

## Review fixes (C1, C2, S1, S2)
- C1: `_title_fy` accepts only `<noun words> [for|in] [financial year|FY] YYYY/YY` (allowlist shape plus qualifier/prose word denylist, no full date, only the Document ref and Date metadata fields skipped). 20 INV-title + 6 INV-prose probe rows block again; a collapsed "## heading" after a previous table's row cells is still read.
- C2: `_table_fy_alias` refuses a `_FY_TAIL_QUAL` tail, "to date / so far / first|second|last... " tails and a period word in the 40 chars before the phrase. All 5 C2 rows block.
- Probe: 0 rows flip block to export vs the pre-fix branch; remaining INV-b exports are the S2 modality parity rows (forecast/budget/target/restated/excluding/will be/not).
- S1/S2: `_passage_tables` is `lru_cache`d per passage text, quote fragments and row/header tokens are computed once (`_Tbl.ntexts`, `nheader`). 150 same-span claims over 6 passages: 0.26 s (review: 54.4 s). Test counts parses, not wall clock.
- Known over-blocks (fail closed): newline-form title with `|` metadata; "for the financial year to 31 March 2026" vs a 2025/26 title.
- Not rerun in the time box: eval/harness_t293c/run.sh (exceeds 5 min); rerun before merge.
