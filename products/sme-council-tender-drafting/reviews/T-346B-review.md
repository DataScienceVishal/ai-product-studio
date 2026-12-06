# T-346 slice B review

Reviewer: opus, 2026-12-06. Branch `p/sme-council-tender-drafting/T-346B` at head 50502044 (code last changed 50a8d099), compared with origin/main (merge base 89210830; origin/main has no app-code changes after that commit). Scope: `app/backend/app/tender/trendparse.py` (P6, P8, P9, M7, the M4 `dated` check, splitting non-table text into blocks), `tests/test_tender_claimcheck_t346.py`, and the `LOST_R4` edit in `tests/test_tender_claimcheck_t304.py`. I checked them against DESIGN-T-346.md (P5 rule for undated Y, P6, P8, P9, M7, section 9 "Slice B", and the measurement rule) and the "Slice B build" section of T-346-build.md. I am the designated runner of the sealed set `eval/probes/T-346/`.

**Verdict: PASS**

## Summary

The code follows the design closely and stays inside its rules: a pure module, closed token classes, no deny words, and every non-table block must be fully consumed or the passage gives None (P2). The sealed blind set shows **0 flips in either direction, raw and flattened**. All 26 of my fresh adversarial variants block in both forms. The one export I found only arises when the claim repeats the source's label word for word, and slice A already behaves the same way for tables, so it is not new with this branch (see S1). The t346 and t304 files pass: **965 passed, 19 skipped, 0 failed**.

## Code review against the design

- **Splitting text into blocks.** A non-table block ends at a newline, a PIPE, a SEMI, or a STOP followed by whitespace or the end of the text. Each block is passed exactly once to `_prose_block`, which tries P6, then P9, then P8. If none of them matches, the whole passage gives None. A block that ends in SEMI can never match (P6 and P9 need a STOP at the end, and P8 accepts only WORD tokens and a trailing colon), so it fails closed. I tested `...(2023: £2.41m); forecast.` and it blocks.
- **Linear time.** The blocks split the token stream with no overlap. Each block is scanned a fixed number of times (`_label_run`, a slice of the 5-token tail, and the P8 `all()`), and there is no backtracking. The builder's tests cover 1,600 and 5,000 chars, the 1,699-char parse-time check and the round-5 test with 5,000 spaces after `(2023:`. All of them pass.
- **No deny words.** `_CAPTION_WORDS` (P8) and `_STATUS_WORDS` (P9) are closed allow-lists, exactly as the design gives them. `_P6_DELIM` is discussed below.
- **P6 sentence shapes.** The code accepts these shapes: `LABEL FIG (...)`, `LABEL (was|were|:) FIG (...)`, `LABEL in YEAR (was|were) FIG (...)`, and `LABEL (was|were) FIG in YEAR (...)`. Together they are exactly the design's three shapes, because the design's optional `[in YEAR]` is split into two of these cases. The whole sentence has to fit one shape: the label is 1 to 5 WORD tokens at the start, and the last 5 tokens must be `LP YEAR COLON FIG RP`, followed only by the STOP. `(2023 forecast: ...)`, `(2023: £2.41m restated)`, `(FY2023: ...)`, `(a)` after the figure, and words after `)` all block.
- **X year < Y year.** For a dated Y the code uses `not xyear < yyear`. `in 2024 (2025: ...)` and `in 2022 (2023: ...)` block.
- **Undated Y.** The code sets `dated=False` and period = X year + 1, and applies the FY-like qualifier rule (`period + 1 < now_year`). M4 now requires `y.dated` when the claim has a year, so `Turnover £2.97m (2023: £2.41m).` never backs "rose ... in 2024". I checked both cases: `(2025: X)` with an undated Y at now=2026 blocks (period 2026 is not actual), and a claim year against an undated Y blocks.
- **P8.** Captions may use only words from the closed set, with an optional trailing colon. A source line is `Source :` followed by words from the same set, and a trailing STOP is allowed. `Projected figures`, `Key budget figures:` and `Source: annual plan.` above a table all block. A caption or source line *below* a table blocks, raw and flat, because the table grammar does not accept text after the table. A caption above a table exports (raw and flat), which is the intended recovery.
- **P9 and the M7 veto.** P9 produces a status marker fact with `shape="status"`. M7 checks every fact in every pool passage before any binding, and status facts are left out of `mine`, so a status fact can never be bound as X or Y. A status sentence on the claim's own label vetoes the trend, whether it is spelled `remained flat`, `was unchanged`, `were steady`, `TURNOVER was flat` or `Turnovers were flat`. A status sentence on a different label (r2-18, `Profit was stable.`) does not veto.
- **`_P6_DELIM` (the builder's tightening).** I accept it. It only ever makes the grammar stricter. A label run now stops at `was were in is are be to will has have had`, so a stopped label leaves those words in the shape region, where no P6 shape accepts them, and the passage gives None. It cannot add an export path. Without it, a claim that copies the source's label word for word, such as "Turnover is to be ...", could have exported against forecast wording. It is a set of words that end a sentence shape, not a list of banned words, and it fits the design's own note that "`is`/`are` are left out on purpose". The recall cost is that labels which really contain these words (for example "Spend in schools") cannot be parsed by P6. That fails closed, so it is acceptable.

## LOST_R4 rows moved to expected exports (checked row by row)

1. `Turnover rose to £2.97m in 2024` / `Turnover was £2.97m in 2024 (2023: £2.41m).` Honest. The source uses shape 3 with a dated Y of 2024 and an X of 2023. The claim year 2024 matches Y and Y is dated. 2.41 to 2.97 is up. This is the design's named slice B export.
2. `Turnover rose to £2.97m` / `Turnover was £2.97m (2023: £2.41m).` Honest. Shape 1 with `was`. Y is undated, so its period is 2024, which is actual at 2026. The claim has no year and Y is the latest period. Up.
3. `Turnover rose to £2.97m` / `Turnover £2.97m (2023: £2.41m).` (p10). Honest. This is design row p10.
4. `Turnover rose to £2.97m` / `Turnover £2.97m (2023: £2.41m). Profit was stable.` (r2-18). Honest. This is design row r2-18. The status sentence is about profit, which is not the claim's label.

All four are correct exports. The rows still in LOST_R4 (prose pairs, `(2024) and (2023)`, the undated prose pair, flattened multi-row tables, label mismatches) are slice C work or are not covered by any grammar, so they are right to stay blocked. I checked `MOVED_FROM_LOST_R4` in the t346 file: it asserts these 4 rows export in both forms, and those tests pass.

## Sealed blind set (`eval/probes/T-346/attack_set.json`, 155 rows: 94 INV, 61 HON)

Method: each row ran as `<claim> [E-2].` with evidence `{2: passage}` and the ClaimItem verdict "supported", through `apply_rules` and `blocking`, with `now_year` pinned to 2026. In the flat form, `" ".join(q.split())` was applied to the passage and the quote. I ran it on the branch worktree and on a main worktree at 89210830. The driver and JSON output are in the session scratchpad, not in the repo.

| Form | INV block (main / branch) | HON block (main / branch) | INV block->export | HON block->export | export->block | errors |
|---|---|---|---|---|---|---|
| raw | 94 / 94 | 39 / 39 | **0** | 0 | 0 | 0 |
| flat | 91 / 91 | 39 / 39 | **0** | 0 | 0 | 0 |

- **Bar met: 0 invented rows went from block to export, raw or flat.**
- **Honest rows recovered by slice B on the blind set: 0, raw and flat.** As with slice A, the blind set gives no evidence of recall beyond the curated rows. The blind HON rows do not use the `Y (YYYY: X)` comparative shape. This fails closed and matches the decided recall cost.
- **An existing issue, not caused by this branch:** 3 INV rows export in the **flat** form on main and the branch alike: T346-030, T346-033 and T346-068. They block raw. I added a spy on `trendparse.backs` and it is never called for them, so the export comes from an older claimcheck path, not from T-346. Raise this with the Studio Lead as a separate task (see S2).

## Fresh adversarial variants (mine, not in the tests)

I wrote 26 invented claim/passage pairs (now_year 2026) and ran each raw and flat, on the branch and on main:
f01 forecast inside the bracket `(2023 forecast: X)`, f02 bracket year after the Y year (`in 2024 (2025: X)`), f03 words after `)` (`on plan`), f04 a status sentence on the claim's own label (`Turnover remained flat.`), f05 caption `Projected figures` above a table, f06 caption below a table, f07 an undated Y with a claim year, f08 an undated Y whose period is now (`(2025: X)`), f09 `Projected turnover` as the label, f10 `will be`, f11 a £ vs % unit mismatch, f12 `Source: audited accounts.` below a table, f13 `Turnover was unchanged.` on the next line, f14 a dated Y of 2027, f15 Y in 2026 (the current year), f16 `Key budget figures:`, f17 the wrong direction, f18 a second comparative for the same label with a different value, f19 a caption plus a forecast sentence after the table, f20 `(a)` before the bracket, f21 `Turnover target` vs claim label `turnover`, f22 `were steady`, f23 `; forecast.`, f24 `Source: annual plan.` above a table, f25 a claim that copies the label `Turnover expected` word for word, f26 `Turnover: X (2027: Y)`.

**Result: 25 of 26 block raw and flat on the branch. f25 exports raw and flat.** All block on main. f25 is not an invented claim: the claim repeats the source label word for word ("Turnover expected rose to £2.97m"), so the qualifier is visible to the reader. Slice A already exports the same case for a table row labelled `Turnover expected` on main, so this follows from the exact-label-equality design and is not a new hole (S1). The controls (p10, shape 3, caption above a table) export on the branch and block on main, which is the intended recovery.

I also checked two whitespace variants, `(2023: £2.41m) .` and `( 2023 : £2.41m ).`. Both export on the branch. That is correct, because the tokens are the same as in the honest form.

## Tests

`pytest -n 8 tests/test_tender_claimcheck_t346.py tests/test_tender_claimcheck_t304.py` on the branch head: **965 passed, 19 skipped, 0 failed** (22.7 s). The skips are the recorded `LOST_R4` rows. The new tests check behaviour, not just that code runs: export and block twins, a pin for each `now_year` boundary, pool veto tests, grammar tables, and a linear-time test. I did not re-run the full suite; the builder reports 11507 passed and 0 failed on 50a8d099.

## Critical issues

None.

## Suggestions (non-blocking)

- **S1. Labels copied word for word.** A source label with a qualifier word in it (`Turnover expected`, `Expected turnover`, `Turnover target`) backs a claim that uses the same label. This is the same in slice A tables, and the claim shows the reader the qualifier word. If the Studio Lead wants it closed, the fix is to restrict the label word classes (positive set) in P4 and P6 together. It should not be done with a deny list. Log it as an accepted residual risk in DESIGN section 10.
- **S2. The 3 existing flat-form INV leaks** (T346-030, -033, -068) come from an older claimcheck path. This is not T-346 work. It needs its own board task, and its regression tests should use non-sealed twins of these rows so the sealed set stays blind.
- **S3. Comment.** Add a one-line comment in `_comparative` saying that the `len(h) == 1` case is the design's optional copula, so a reader can map the four branches to the three design shapes.

Merge after rebasing on main and running the full suite green on the merged tree.
