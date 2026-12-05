# T-350 slice 1 build note: multiplier words, every-year / collective claims, swapped direction

Branch `p/sme-council-tender-drafting/T-350` (from origin/main). I did not open, read or run `eval/probes/T-346/`. Dev probes are my own, in `eval/probes/T-350-dev/probes.py`.

## What changed
- New pure module `app/backend/app/tender/trendclaims.py`; one call in `claimcheck._figures_supported` right after `_trend_unbacked` (`trendclaims.unbacked(span, quote, kept or pool)`). It only returns True (= block), so there is no new export path. Allow-list shape for classes 1 and 2, contradiction-only for class 3.
- Evidence = only the cited passages that contain the quote (cell bars, `---` cells and whitespace ignored). No such passage means nothing is read, so the claim blocks. Tables are read from the line-keeping passages (T-351); a flattened one-line table has no readable rows and so blocks (fail closed).
- Class 1 (doubled, halved, tripled, trebled, quadrupled, twofold..tenfold, "twice/half/N times as ..."): backed only if (a) one table row (which must itself be inside the quote) or one prose sentence holds two same-kind figures (£, %, count) with ratio within 2% of the claimed one (doubled = [1.96, 2.04]; also tighter than main's 12% for the old words, which stays in `_t_pair_backs` as an extra block), dated figures running the claimed way, and any figure in the claim being one of the pair; or (b) the passage sentence itself uses the same word with all the claim's figures.
- Class 2 series words (every/each year|quarter|month, year on year, steadily, consistently, successive...): needs a direction word in the claim and, in the cited rows, a series of 3+ consecutive-year points (clipped to the claim's years, which must be covered) that is strictly monotone the claimed way, for every row whose label shares a word with the claim. "improved/better" accepts one uniform direction (metric polarity is unknowable: residual risk).
- Class 2 collective (both, all N, every one of, each of): needs a table whose corner cell is not generic (Metric/Measure/...) so rows are members, with exactly N rows all moving the claimed way (or, if members are named, each named member a moving row; capitalised names not found as rows block). Requires a trend word near the quantifier; "all staff hold..." is ignored.
- Class 3 ("rose from X to Y", "fell to Y from X"): blocks when the claim contradicts its own figures, when the passage dates X and Y (year-column row, or "X in 2022 ... Y in 2024") and the dates run the other way, or when the passage's own from-to sentence has the opposite direction. Unreadable passages keep main's behaviour.

## Dev probes (53 own probes: 32 invented, 21 honest, production path), main vs branch
| set | main | branch |
|---|---|---|
| invented blocked | 8/32 | 32/32 |
| honest exported | 20/21 | 20/21 |
Honest over-blocks vs main: 0 in the probes (the one honest probe that blocks, dh02 "fell to 70 from 82", is blocked by main's figure rules too). Probe classes: 13 + 8 multiplier, 12 + 7 series/collective, 7 + 6 direction.

## Harness (`reviews/T-351-compare.py` scripts, kept form, main worktree vs branch)
2,475 apply_rules calls (final code): **block->export 0**, export->block 2 (T-293d r6: "Eastvale runs 30 hired vehicles, double the owned fleet", a noun comparison with no ratio shown; listed for the reviewer). An earlier build also blocked "each week" / "every year since" cases; fixed by making a series word apply only with a trend word, and by reading one-line and transposed tables.

## Tests
`app/backend/tests/test_tender_claimcheck_t350.py` (88 tests: all probes through the production path plus unit cases). Full suite (`python -m pytest -n 8 -rA`, Postgres 16 local) on the final code: **10769 passed, 0 failed, 0 error, 50 xfailed** (baseline 10681 + 88 new). One earlier run caught 9 failures (flat/transposed tables unreadable, "every month" with no trend word); fixed before the final run. Tables are read in line-keeping form, one-line form with exactly one body row (as trendparse), and the transposed `Year | Name` form.

## Risk for the reviewer
- "double the owned fleet" style noun comparisons now block (word list is broad on purpose).
- "improved" collective/series accepts any uniform direction.
- Series claims need a table row or dated prose with 3+ consecutive years; quarterly/monthly series in tables are not read (headers must be years) and block.
- Honest over-block: "double the owned fleet" (above).
- Postgres test DBs are per-run unique names, so the parallel T-354 builder cannot clash with this run; no clash seen.

## Round 2 (reviewer CHANGES, fixes 1-7 + S1)
Files: `app/backend/app/tender/trendclaims.py`, one call site in `claimcheck._figures_supported`, `tests/test_tender_claimcheck_t350.py`. I did not open `eval/probes/T-346/`.
- Fix 1 (class 3): `_FROMTO` allows one unit word after each figure (`_FIGU`); `_val` / `_figu_val` read million/thousand/billion; `_dated_order` reads the UK bracket `FIG (YEAR: FIG2)` (exactly one bracket in the sentence; FIG = YEAR+1). Also `_dated_prose` no longer dates `70` in `70 (2023: 64)` as 2023 (negative lookahead on `:`), which had hidden F21.
- Fix 2: base verbs added to `_UP`/`_DOWN`/`_NEUTRAL`. Fix 3: `_COLL` gains every/each + member noun, "across the board", "the N <plural>" (not time nouns); the "all staff" exclusion no longer matches bare `all our`.
- Fix 4: hyphenated "-fold", "by a factor of N" (words and digits), "twice/double + that/its/their/our/this/last/YEAR('s)", "in/by (a) half". Fix 6: annually, year by year, uninterrupted, unbroken.
- Fix 5: call site runs `trendclaims.unbacked` on the span and on `_fold_text(span)`; either True blocks. Block-only.
- Fix 7: F1-F22 (F7 as three Unicode forms) as blocking tests, raw and flat; honest twins H1-H10 must export (multi-row twins flat are skipped: a flattened multi-row table is unread and blocks, fail closed).
- S1: "year on year" as the only series word over exactly two consecutive named years, both points shown and moving the claimed way, now exports (tests added; wrong way, unnamed years, or an extra series word still block).
Results: t350 file 154 passed, 4 skipped; t350 + t346 + t304: 777 passed, 27 skipped, 0 failed. Harness (`reviews/T-351-compare.py`, 2,475 calls): block->export 0, export->block 2 (corrected per the reviewer's Re-check 2; I had reported 0). Full suite: NOT completed (see NEXT-T-350.md).
Known: S2 (polarity list) not done. Flat multi-row honest tables still block (as before).

## Round 3 (reviewer Re-check 2, must-fix 1-4 + half an hour)
Files: `app/backend/app/tender/trendclaims.py`, tests in `tests/test_tender_claimcheck_t350.py` (`R3_INV` / `R3_HON`, raw and flat). I did not open or tune on `eval/probes/T-346/`. Every change only adds blocks (the half-an-hour change removes a false "halved" trigger).
- Fix 1 (G1): `_pair_ok` takes the claim's years. Two years -> only the pair (lo, hi) counts; one year Y -> only (Y-1, Y). Undated prose pairs and claims with no year are unchanged. "more than / over / at least doubled" (and halved, tripled, twice, N-fold, N times) needs ratio >= k itself (`_ratio_ok(at_least=True)`), not k - 2%. "Crew numbers doubled between 2022 and 2024" (6,8,12,12) and "The budget doubled between 2023 and 2024" (400,800,810) now block; "between 2021 and 2023" and "between 2022 and 2023" still export.
- Fix 2 (G2): `_dated_prose` uses `_FIGU`/`_figu_val` (unit word), so "£4.8 million in 2024" is dated. `_BRACKET` takes an optional "in/for YEAR" after the current figure (that year dates it) and ignores a bracket whose current figure is a year token. "Revenue fell from £4.8m to £4.2m" over "£4.8 million in 2024 (2023: £4.2 million)" blocks (data rose); the "rose" twin exports.
- Fix 3 (G3): `_dated_order` reads every bracket of a sentence (each is its own current/prior pair); it gives up (no verdict, so main's behaviour) only when a value is dated twice with different years.
- Fix 4 (G5): `_UP` adds expand/widen/lengthen/leapt/rocketed forms; `_DOWN` adds shrinking/shrunk/shrinks, dip, slip, ease, shorten, narrow, sank/sunk, slump, plunge, tumble, slid forms. Only class 2/3 checks consume them. I did not add "contract" (a noun in this domain, and `_MEMBER`).
- Should-fix done: `in/by (a) half` no longer matches before hour, day, term, minute, week, year ("in half an hour"). The other should-fix items (G6 library nouns, G7 spellings, G8 combining marks, S1 follow-up) are untouched.
Known leftover: "The budget doubled ..." over a table where a DIFFERENT row (another label) holds the 2x pair still exports when the claim has no figures (rows are not matched to claim words, only years are bound now); the claim figure rule handles it when the claim states a figure.
Results: t350 + t346 + t304 test files: all passed 853 passed, 27 skipped, 0 failed (t350 file alone: 230 passed, 4 skipped). Harness `T-351-compare.py` 2,475 calls on the r3 tree: block->export 0, export->block 2 per form (the accepted 'double the owned fleet' rows, per the reviewer's re-check against main; the harness's own flat-vs-kept count printed 0 on my run, so the reviewer's main-extract figure of 2 is the one to trust). Adversarial 10,000-character inputs (bracket run, comma run, from-to run): well under 1.5 s per `unbacked` call (asserted in `test_r3_adversarial_timing`).


## Round 4

Fixes (all in `app/backend/app/tender/trendclaims.py`, block-only direction kept):
1. Single-year anchors for multiplier claims (`_anchor`, `_pair_ok`): a year after since / compared with|to / versus / vs / on / from means the pair (Y, latest year shown in the row); "in the N years to Y" means (Y-N, Y); "in Y" / "during Y" keep (Y-1, Y). Two or more years unchanged.
2. `_ratio_ok` with at_least ("more than doubled"): r >= k, no upper cap. 10 -> 21 exports, 10 -> 19 blocks.
3. Quadratic digit runs: `_FIG` now starts with `(?<![\d,.])` and is bounded (`\d{1,15}`, at most 5 comma groups, `\.\d{1,10}`); this also covers `_FIGU`, `_BRACKET`, `_FROMTO`. A 12,000-digit passage runs well under 0.5 s.

Tests added to `tests/test_tender_claimcheck_t350.py` (R4_HON 7, R4_INV 4, raw and flat each, plus `test_r4_digit_run_timing`).
Results: t350 + t346 + t304, `-n 1`: 876 passed, 27 skipped, 0 failed. Harness 2,475 calls: block->export 0; export->block 0 in the harness's own flat-vs-kept comparison (the reviewer's 2 per form is against the main extract: the accepted 'double the owned fleet' rows). Sealed T-346 probes not opened. Full suite not run.
