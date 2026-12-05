# T-344 build note (T-338 medium leftovers: folded cue scan, direction fallback; tightening only)

Branch `p/sme-council-tender-drafting/T-344`, from main bfcbbd97 (T-338 merged at dfe6ebb3). Code: `app/backend/app/tender/claimcheck.py`.

## Changes
1. **Folded reading** (`_fold_text`, `_HOMOGLYPH`, `_EMPHASIS`): NFKC, drop Unicode category Cf (zero-width, word joiner, BOM...), fold Cyrillic/Greek look-alikes to Latin, drop `* _ ~` and backticks. `_prior_cmp_conflict` now runs the main reading first (as before, with the T-338 FY24 second pass), and, only when folding changes the claim or the quote, the same two readings again on the folded text. Every extra reading is an OR, so it can only add blocks. Folding is for detection only; no offsets are carried back (nothing downstream uses them).
2. **Direction fallback** (`_TO_FIG`): when no figure follows "to" right after the dating phrase ("(FY2024) to", "fiscal 2024 to", "in FY2024, to", "to reach/around £X"), the first figure after a "to" of the same clause is used for the DIRECTION check only, and only when it has the same unit class as X (both £, or both %, or both bare). The year-row check still needs a clean Y and is skipped as before. Only returns True.

## Tests
`app/backend/tests/test_tender_claimcheck_t344.py`: 54 tests. Folded attacks (bold, backticks, underscores, ZW space, word joiner, Cyrillic o/e, Greek omicron, ZW inside the year/"year before") x table and prose quote; direction-fallback attacks (fiscal, parenthesised FY, "to reach", "to around", 2024/25, FY24/25); honest controls (bold/backtick/ZW honest claims, honest fiscal/FY/"to reach" forms) must export; unit-guard test; timing test (50k ZW, 20k "to", 3k "(FY2024) to"); two tests record pre-existing over-blocks ("in FY2024, to £X", "FY2024 to reach £X" block on main too). On main: 20 of the 54 fail (the leaks); all pass here.

## Harness (own grid, `grid.py` run on a main worktree and on the branch, outputs diffed)
2,720 rows = 10 label styles (FY2024, FY 2024, FY24, 2024/25, 2024-25, 2024, FY24/25, fiscal 2024, (FY2024), 2024-2025) x 2 quote shapes (table, one-sentence prose) x (10 invented + 7 honest claim templates) x 8 obfuscations (plain, bold, underscore, backtick, ZW, homoglyph, ZW year, identity).
- Invented rows that block on main and export on branch (flips): **0** (901 block on both).
- Invented rows newly blocked: **615**. Invented rows still exporting: 84, all one template ("rose from X fiscal 2025 to Y fiscal 2024", no direction conflict and no "in", swapped years only; year binding for a Y without a clean "to" is out of scope here).
- Honest rows: export on both 616, block on both 396, **newly blocked 108**, all obfuscated (bold, backticks, ZW, homoglyph) FY/2024/25-style "rose from X in A to Y in C" rows whose plain twin already blocks on main (the S1 one-sentence class and FY-plain parity). Honest plain rows newly blocked: **0**. Obfuscated honest rows now behave exactly like their plain twin.

## Not done / remaining
- Item B (quote years not straight after X: "in the year to March 2021", "back in 2021"; full-figure quotes "£3,820,000, up from £3,410,000 in 2021") skipped to protect the bar. In the probe against a 2024/2025 table these rows already block on main and here; the leak is for quotes where the table has the year. Remains open.
- Swapped years with no direction conflict and no clean Y ("from £3.41m fiscal 2025 to £3.82m fiscal 2024") still export (the fallback is direction-only by design).
- Low S1 and S2 untouched, as instructed. Pre-existing over-blocks of honest "in FY2024, to £X" and "to reach £X" remain.
- No ReDoS: `_TO_FIG` is applied to a 160-char slice with one lazy prefix and a single anchored `to`; `_fold_text` is linear.

## Suite
Command: `cd products/sme-council-tender-drafting/app/backend && python -m pytest -q -n 4 -o addopts=""` (py3.13 venv, local Postgres 16). Result: see below.
Result on code commit 7c49e0342795f3602e050313b67c47453f3eb637 (this note is the only later change): **9806 passed, 2 skipped, 50 xfailed, 0 failed** (428 s). Includes the 54 new tests.

## Round 1 (reviews/T-344-review.md C1, reviews/T-344-security.md optional guard)
- C1(a): the direction fallback finds the figure with `_NUM.match` + `_fig_text` (as the main path does), so "38 key staff", "38 members", "38 managers" are not 38k/38m.
- C1(b): `_TO_FIG` now allows only dating leftovers between X and "to" (whitespace, brackets, commas, a year token such as 2024 or 2024/25, and the words in/during/for/the/fiscal/financial/year/FY/restated), anchored at the start, so a later "cut to £1.2m" or "fell to £0.6m" of another metric is never read as Y. Alternatives cannot split the same text two ways, so it stays linear.
- Security guard: when folding makes the claim more than twice as long (plus 16 characters), `_prior_cmp_conflict` returns True (fail closed).
- Tests: 63 in `test_tender_claimcheck_t344.py` (9 new: the reviewer's honest rows H1-H6 plus two variants and the control must export; fold-expansion guard). All earlier attack rows still block.
- Grid vs main (same 2,720 rows): identical to before. Invented block-to-export flips 0; invented newly blocked 615; honest newly blocked 108 (obfuscated forms of rows whose plain twin already blocks on main; honest plain rows newly blocked 0). The reviewer's six rows are not in this grid; they are covered by the new tests and export.
- Full suite on code commit e47038f4b4ab5ebcc5eb8e29f5aad3b19482f99c (this note is the only later change): 9815 passed, 2 skipped, 50 xfailed, 0 failed (437 s).
- Still open: security S1 fold gaps (Armenian/small-cap letters, Mn marks, Hangul filler, HTML emphasis, links), item B, S3 swapped-years leak.
