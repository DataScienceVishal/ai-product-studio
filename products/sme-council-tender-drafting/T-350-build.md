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
Results: t350 file 154 passed, 4 skipped; t350 + t346 + t304: 777 passed, 27 skipped, 0 failed. Harness (`reviews/T-351-compare.py`, 2,475 calls): block->export 0, export->block 0. Full suite: NOT completed (see NEXT-T-350.md).
Known: S2 (polarity list) not done. Flat multi-row honest tables still block (as before).
