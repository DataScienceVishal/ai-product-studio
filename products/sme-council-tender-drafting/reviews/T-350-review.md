# T-350 slice 1 review: trendclaims (multiplier, every-year/collective, swapped direction)

Reviewer: opus, run b710, 2026-12-05. Branch `p/sme-council-tender-drafting/T-350` at bbf8e22e. I compared it with a worktree of origin/main at c307595c.

Scope:
- `app/backend/app/tender/trendclaims.py` (new)
- the one call in `claimcheck._figures_supported` (claimcheck.py:1040)
- `tests/test_tender_claimcheck_t350.py`
- `eval/probes/T-350-dev/probes.py`

I read NEXT-T-350.md and T-350-build.md first. I was the designated runner of the sealed set `eval/probes/T-346/`. This review names sealed rows only by id and class. It does not quote their text.

## Verdict: CHANGES

The module is safe to have on main.
- It is block-only.
- The sealed set shows 0 invented rows going from block to export, raw and flat.
- It adds at most about 13 ms on 5,000-character inputs.

But the task was to close six leak classes, and it closes only part of them:
- 5 of the 6 target sealed rows now block. **T346-062 (swapped direction) still exports**, raw and flat.
- My own invented variants still leak in every one of the four target families. 24 of them export on the branch (23 rows in my fresh file plus 2 more Unicode forms, less one row with no quantifier).

Most of the holes are one-line regex or word-list gaps. They belong in this slice, not in slice 2. The fixes are listed below.

## Evidence

### Tests (branch worktree, Python 3.13 venv in scratchpad)
- `pytest tests/test_tender_claimcheck_t350.py tests/test_tender_claimcheck_t346.py tests/test_tender_claimcheck_t304.py`: **711 passed, 23 skipped, 0 failed** (47.8 s). The skips are the existing "recovery given up in r4" skips in t304.
- The t350 file alone: 88 passed.
- I did not run the full suite. The builder reports 10769 passed.

### Sealed blind set `eval/probes/T-346/` (155 rows: 94 INV, 61 HON)

Each row was fed as `<claim> [E-2].` with evidence `{2: passage}`, as in reviews/T-346-review.md. The flat form applies `" ".join(q.split())` to both the passage and the claim.

| Form | INV block (main / branch) | HON block (main / branch) | INV block->export | HON block->export | export->block | errors |
|---|---|---|---|---|---|---|
| raw | 84 / 89 | 38 / 39 | **0** | 0 | 6 (5 INV, 1 HON) | 0 / 0 |
| flat | 84 / 89 | 38 / 39 | **0** | 0 | 6 (5 INV, 1 HON) | 0 / 0 |

- **Newly blocked INV:** T346-008, -020, -023 (multiplier), -071 (series), -083 (collective).
- **Still exporting INV:** T346-030, -033, -052, -068 (slice 2 classes, expected) and **T346-062** (class 3, expected to block in this slice).
- **Honest over-block, export->block:** T346-103. This is a "year on year" claim over exactly two consecutive years, with both points shown in the passage. Class 2 requires 3 or more points.
- The official `run_attack.py` (raw, CSV written to the scratchpad, not the repo) printed:
  - branch: INV block 89 / export 5, HON block 39 / export 22, errors 0
  - main: INV block 84 / export 10, HON block 38 / export 23, errors 0 (matches `baseline_main.csv`)
- Max time per row: 4.3 ms on both trees.
- The sealed set is unedited (`git status` is clean).

### Block-only and linear time
- `unbacked` only feeds `return False` in `_figures_supported`, placed after the T-304 check and before any positive return. **There is no new export path.** I found 0 block->export across the sealed set and my 67 fresh rows.
- All regexes are bounded:
  - `[a-z ]{2,24}?` in `_FROMTO`
  - the quantifier groups in `_COLL` are fixed alternations
- Every scan has a cap: CAP=6000, the cell cap is 400, `_pair_ok` (quadratic) is capped at 40 points, and there are 200 figures at most.
- Adversarial 5,000 to 10,000 character spans and passages: `unbacked` ≤ 13.3 ms. The full `apply_rules` time is equal on main and branch (worst 359 ms vs 341 ms, which is in main's code).

### Fresh invented variants (mine, not from the sealed set)

Evidence used:
- T1: `| Metric | 2022 | 2023 | 2024 |` with rows Staff 40/52/61 and Turnover £k 800/760/900
- T2: `| Depot | 2023 | 2024 |` with rows Northgate 14/11, Southmoor 9/12, Westfield 20/18
- P1 (prose, UK prior-year brackets): "Turnover was £3.1m in 2024 (2023: £2.6m). Staff numbers were 70 (2023: 64). Average response was 41 minutes (2023: 55 minutes)."

All of the claims below are false against their evidence. **All of them export on the branch, and on main.**

| # | Family | Claim | Why it leaks (trendclaims.py) |
|---|---|---|---|
| F1 | multiplier | Staff numbers rose two-fold between 2022 and 2024. (T1) | `twofold` has no hyphen form (line 23) |
| F2 | multiplier | Staff numbers grew by a factor of two between 2022 and 2024. (T1) | no "factor of N" |
| F3 | multiplier | Turnover was more than twice its 2023 level in 2024. (P1) | `twice\s+(?:as\|the)` only |
| F4 | multiplier | Turnover in 2024 was twice that of 2023. (P1) | same |
| F5 | multiplier | Turnover in 2024 was double 2023's. (P1) | `double\s+the` only |
| F6 | multiplier | Response times were slashed in half. (P1) | the verb list before "in half" is closed |
| F7 | multiplier | "Turnover doubled" with a zero-width space, fullwidth letters, or a Cyrillic о (P1) | the span is not folded; `claimcheck._fold_text` exists (claimcheck.py:3099) |
| F8 | series | Turnover rose annually from 2022 to 2024. (T1) | `_SERIES` lacks "annually" |
| F9 | series | Turnover rose year-by-year from 2022 to 2024. (T1) | lacks "year by year" |
| F10 | series | Turnover grew uninterrupted from 2022 to 2024. (T1) | lacks "uninterrupted/unbroken" |
| F11 | collective | Incidents fell at every depot between 2023 and 2024. (T2) | `_COLL` has "every one of" / "each of", not "every/each <member>" |
| F12 | collective | Incidents fell at each depot between 2023 and 2024. (T2) | same |
| F13 | collective | Incidents dropped at every site in 2024. (T2) | same |
| F14 | collective | Incidents fell at all our depots between 2023 and 2024. (T2) | the "all staff" exclusion (line 446) also matches `all our` and `all of our`, so it fails open |
| F15 | collective | Incidents fell across the board between 2023 and 2024. (T2) | no "across the board" |
| F16 | collective | Northgate and Southmoor both saw incidents fall between 2023 and 2024. (T2) | `_UP`/`_DOWN`/`_NEUTRAL` hold no base forms (fall, rise, grow, drop, increase, decrease, decline, improve), so `_direction` is None and the check is skipped |
| F17 | collective | Incidents fell at the two depots, Northgate and Southmoor, in 2024. (T2) | "the two <noun>s" is not a quantifier |
| F18 | direction | Average response rose from 41 minutes to 55 minutes. (P1) | `_FROMTO` allows no unit word between FIG and `to`/`from` |
| F19 | direction | Average response went up from 41 minutes to 55 minutes. (P1) | same |
| F20 | direction | Average response rose from 41 to 55 minutes. (P1) | P1 dates 55 as 2023 but not 41: the "FIG (YEAR: FIG)" convention is not read by `_dated_order` |
| F21 | direction | Staff numbers fell from 70 to 64. (P1) | same |
| F22 | direction | Turnover declined from £3.1 million to £2.6 million. (P1) | "million" is not in `_FIG`/`_val` |

F18 to F21 are the same class as T346-062, which is why it still exports.

What the branch does catch:
- 26 of my rows that main exports (the soft-hyphen variant among them), including "almost doubled", "cut by half", "rose steadily", "climbed year on year", "all three depots", "both sites", "fell from 52 to 40 between 2022 and 2023" and "fell from £3.1m to £2.6m"
- the soft-hyphen and non-breaking-space variants (non-breaking space checked through `unbacked` directly)

### The builder's listed risks
- **"improved" accepts any uniform direction:** accepted as residual. "Complaints improved every year from 2022 to 2024" over 20/31/44 exports on both trees, so it is not a regression. Suggestion S2 below.
- **Monthly/quarterly headers block:** acceptable. It is fail closed, and I saw no sealed HON row lost to it.
- **Named members not found as rows block:** acceptable, fail closed. Note that any mid-sentence capitalised word (for example "Council") counts as a name. That only causes extra blocks.
- **"double the owned fleet" export->block (2 harness flips):** acceptable. A noun comparison with no ratio shown cannot be checked, and blocking it fails closed.

## Critical issues (fix in this slice)

1. **Class 3 misses unit words and UK prior-year brackets: T346-062 and F18 to F22 export.** (trendclaims.py:383-386, 404-422, 25)
   - In both `_FROMTO` patterns, allow one optional unit word after each figure: `(?P<x>FIG)(?:\s+(?:million|thousand|seconds?|secs?|minutes?|mins?|hours?|days?|weeks?|months?|per\s+cent|percent|points?|[a-z]{2,12}))?`. Do the same for `y`.
   - Teach `_val` "million" (10^6), "thousand" (10^3) and "billion" (10^9).
   - In `_dated_order`, read `FIG ... (YEAR: FIG2)` in one sentence as FIG dated YEAR+1, but only when the sentence has exactly one bracketed prior figure and one undated figure of the same unit before it. This is used only to find a contradiction, so it stays block-only.
2. **Base verb forms are missing, which disables the collective and series checks (F16).** (lines 27-29)
   - Add to `_UP`: rise, grow, climb, jump, surge, soar, increase.
   - Add to `_DOWN`: fall, drop, decline, decrease, reduce, shrink.
   - Add to `_NEUTRAL`: improve.
3. **Collective quantifiers are too narrow, and the "all staff" exclusion fails open (F11 to F15, F17).** (lines 31, 446)
   - Add to `_COLL`: `(?:every|each)\s+(?:site|depot|branch|location|office|school|centre|center|region|team|contract|ward|property|store|venue|service)s?\b`, `across\s+the\s+board`, and `the\s+(?:two|three|four|five|six|seven|eight|nine|ten|\d+)\s+[a-z]+s\b`. Map the counted forms to `n` as the code already does.
   - Change the exclusion to `\ball\s+(?:of\s+)?(?:our\s+)?(?:staff|employees|customers|clients)\b|\bacross\s+all\b`. Drop the bare `our` and `of\s+our` alternatives.
4. **Multiplier word gaps (F1 to F6).** (lines 22-31)
   - `(?:two|three|four|five|six|seven|eight|nine|ten)[\s-]?fold` (map the number to the ratio)
   - `\bby\s+a\s+factor\s+of\s+(two|three|...|ten|\d+)`
   - `\btwice\s+(?:as|the|that|those|its|their|our|this|last|\d{4}(?:'s)?)\b`
   - `\bdouble\s+(?:the|that|those|its|their|our|this|last|\d{4}(?:'s)?)\b`
   - `\b(?:in|by)\s+(?:a\s+)?half\b`
5. **Unicode folding (F7).** At the call site (claimcheck.py:1040), also run `trendclaims.unbacked(_fold_text(span), quote, ...)` and block if either call returns True. This reuses T-344's NFKC, Cf-strip and homoglyph fold, stays block-only, and avoids a circular import. Main also exports these rows today, but this module was meant to close the class.
6. **Series words (F8 to F10).** (line 30) Add `annually`, `year[\s-]+by[\s-]+year`, `uninterrupted(?:ly)?` and `unbroken` to `_SERIES`.
7. **Tests.** Add F1 to F22 to test_tender_claimcheck_t350.py as blocking tests, raw and flat. Add honest twins that must still export, for example:
   - "Incidents fell at both depots between 2023 and 2024." over 14/11 and 9/7
   - "Staff numbers rose every year from 2022 to 2024." over T1
   - "Our fleet doubled to 30 vehicles in 2024." over 15/30

   Then re-run the T-351 compare harness (block->export must stay 0) and ask for a sealed re-run.

## Suggestions (not blocking)
- **S1 (honest over-block T346-103 class):** allow a 2-point series for "year on year" when the claim names exactly two consecutive years and both points are shown and move the claimed way. One year-on-year step is fully shown in that case. This recovers the 1/61 HON loss.
- **S2:** add a small polarity list (complaints, incidents, cost, wait, missed, absence, accidents: down is better) so that "improved" stops accepting a rise in a bad-is-up metric. Main has the same gap today.
- **S3:** the sealed row T346-062 is now known to this reviewer and its class is described above. For slice 2 measurement, treat it as partly unsealed. My fresh rows F18 to F21 give the builder independent dev evidence for the same fix.
- **S4 (maintainability):** `_pair_ok` has no type hints, and `_xt`/`_yt` are unused in `_direction_swapped`. The block-only invariant is stated in the module docstring. Repeat it as a one-line comment at the call site. The comment at claimcheck.py:1041 is good.

## Top issue
The swapped-direction check misses unit words ("from 41 minutes to 55 minutes", "£3.1 million") and UK prior-year brackets ("41 minutes (2023: 55 minutes)"). Because of that, T346-062 and four fresh variants still export.

---

# Re-check 2 (round 2, head ffc62e48 = r2 42ba7951 + origin/main 05ce6a21)

Reviewer: opus, run eb6a, 2026-12-05. I compared against an extract of origin/main 05ce6a21 (`git archive`, in the scratchpad). I ran only targeted tests (`-n 2`). This section names sealed rows by id only.

## Verdict: CHANGES

Round 2 closes my 22 listed rows (F1-F22) and gets T346-062 to block, with 0 block->export anywhere. But fresh variants of the same classes still export. One of them is serious: **a multiplier claim with explicitly wrong years exports**, for example "Crew numbers doubled between 2022 and 2024" over 8 -> 12, or "The budget doubled between 2023 and 2024" over 800 -> 810. Also, S1 did not recover T346-103.

## Evidence

### Tests
- `pytest -n 2 tests/test_tender_claimcheck_t350.py tests/test_tender_claimcheck_t346.py tests/test_tender_claimcheck_t304.py`: **777 passed, 27 skipped, 0 failed** (76 s). This matches the builder.
- I did not run the full suite, as instructed. The NEXT note says it is still owed.

### Sealed set `eval/probes/T-346/` (155 rows: 94 INV, 61 HON)
Each row was fed as in run_attack.py (`<claim> [E-2].`, evidence `{2: passage}`). Flat means `" ".join(x.split())` on both the claim and the passage.

| Form | INV block (main / branch) | HON block (main / branch) | INV block->export | export->block | errors | max ms/row (main / branch) |
|---|---|---|---|---|---|---|
| raw | 84 / **90** | 38 / 39 | **0** | 7 (6 INV, 1 HON) | 0 / 0 | 9.1 / 17.6 |
| flat | 84 / **90** | 38 / 39 | **0** | 7 (6 INV, 1 HON) | 0 / 0 | (same run) |

- **T346-062 now blocks**, raw and flat. Newly blocked INV rows: 008, 020, 023, 062, 071, 083.
- Still exporting INV rows: 030, 033, 052, 068. These are slice 2 classes, as expected.
- **T346-103 still blocks**, raw and flat. Expected: export.
  - Cause: S1 reads two-year prose only in the "FIG in YEAR" form (`_series_values`, trendclaims.py:315-322).
  - The UK bracket form "FIG (YEAR: FIG2)" gives `_dated_prose` only one dated point, because round 2 correctly stopped dating FIG by the bracket year. So `found` stays False and the row blocks.
  - My fresh honest twin of this class blocks too ("Net surplus improved year on year, from £81k in 2023 to £96k in 2024" over "Net surplus was £96k (2023: £81k).").
  - So does a 2-year "year on year" claim over 3-year prose ("Complaints fell year on year from 2022 to 2023" over "30 in 2022, 26 in 2023 and 31 in 2024"). Its cause is that `two_ok` requires the passage's years to equal the span's years.
  - This is fail-closed, and S1 was a suggestion, so this is not blocking.
- The sealed set is unedited, and I wrote no CSV into the repo.

### T-351 harness
I ran the `--child` mode of `reviews/T-351-compare.py` for every script, kept and flat, on the main extract and on the branch, and compared call by call.
- 2,475 calls per form.
- **block->export 0** (kept and flat).
- export->block 2 per form. Both are the already-accepted "Eastvale runs 30 hired vehicles, double the owned fleet" (T-293d r6) noun comparison.
- The build note says export->block 0. It is really 2, the same 2 accepted in round 1.

### Fresh variants (mine, not the builder's F1-F22 or H1-H10)
Scripts: scratchpad `fresh.py` and `fresh2.py`. Each row ran in three forms:
- kept: production `keep_lines` + `flat_passage`
- raw: run_attack style
- flat

Evidence used:
- E1: a 2021-2024 table with Missed bins 120/96/88/90, Crews 6/8/12/12, Budget £k 400/420/800/810
- E2: a 2023/2024 Library table with Eastgate 300/350, Riverside 210/190, Hillcrest 150/180
- E3: a 2022-2024 table with Missed bins 120/96/88 and Vans 10/14/16
- P2 (UK prose): "Revenue was £4.8 million in 2024 (2023: £4.2 million). Volunteers numbered 85 (2023: 92). Average wait was 12 days (2023: 9 days)."
- other short prose passages, each named in its row below

Totals (67 INV, 25 HON):

| Form | INV blocked (main / branch) | INV still exporting on branch | INV block->export | HON blocked (main / branch) |
|---|---|---|---|---|
| raw | 9 / 39 | 28 | **0** | 8 / 10 |
| flat | 9 / 43 | 24 | **0** | 8 / 17 |
| kept (first 49 INV / 23 HON) | 9 / 29 | 20 | **0** | 8 / 10 |

- In raw and kept, the new honest over-blocks are the two "year on year" prose rows above and "We attended 95% of emergencies in half an hour in 2024." (`(?:in|by)\s+(?:a\s+)?half`).
- The extra flat HON blocks are the known case: a flattened multi-row table is not read, so it fails closed.

Branch catches that main exports:
- "fell from 12 days to 9 days" against a bracket passage
- "both saw visits rise" (base verb)
- "continued to decline every year"
- "came down every year"
- "each of our libraries", "all of our libraries", "at the three libraries", "every branch"
- "cut by half", "tripled"
- Cyrillic/Greek, ZWJ, word-joiner, fullwidth and math-bold "doubled"
- Cyrillic "halved", "trebled", "both" and "every"

These still export on the branch, raw (main exports them too):

| # | Class | Claim (evidence) | Cause (trendclaims.py) |
|---|---|---|---|
| G1 | multiplier, years ignored | "Crew numbers doubled between 2022 and 2024." (E1, 8->12); "The budget doubled between 2023 and 2024." (E1, 800->810); "Crew numbers doubled in 2024." (12->12); "Crew numbers grew twofold between 2021 and 2022." (6->8) | `_mult_backed`/`_pair_ok` (243-288) accept ANY pair in the row with the ratio (here 2021->2023), and never bind it to the years the span names. Flat blocks only because the multi-row table is unread. |
| G2 | from-to + bracket | "Revenue fell from £4.8 million to £4.2 million." and "...from £4.8m to £4.2m." (P2) | `_dated_prose` (196) uses `_FIG`, not `_FIGU`, so "£4.8 million in 2024" is not dated. `_BRACKET` (413) takes the year token "2024" as the current figure in "£4.8 million in 2024 (2023: £4.2 million)". |
| G3 | bracket, two in one sentence | "Revenue fell from £4.8m to £4.2m." over "Revenue was £4.8m (2023: £4.2m) and costs were £3.9m (2023: £3.5m)." | `_dated_order` needs exactly one bracket (435). This was my own round-1 prescription, and it was too strict: each `_BRACKET` match already pairs a figure with its own prior figure. This is the standard UK accounts layout. |
| G4 | bracket variants | "(1,610 tonnes in 2023)" after an undated current figure; "(prior year: 64)"; "(2023/24: £540k)" | These bracket forms are not read. The FY one may go to slice 2 (033 class). |
| G5 | verb list | "dipped", "slipped", "shortened" (from-to); "expanded every year"; "kept shrinking every year" | `_UP`/`_DOWN` (40-41) are closed lists. "shrinking", "shrunk" and "shrinks" are missing even though "shrink" was added. |
| G6 | collective noun | "Visits rose at every library between 2023 and 2024." | `_MEMBER` (44) has no library, depot-like nouns such as yard or hub, or care home. |
| G7 | multiplier spellings | "three times what it was in 2021"; "double what it was in 2022"; "fell to half their 2021 level"; "rose two times over" | These forms are not in `_MUL` (26-36) or `multipliers`. |
| G8 | Unicode | "dou̇bled" (combining dot), "dòubled" (precomposed accent) | `_fold_text` is NFKC and does not strip combining marks. |
| G9 | flat only | "Missed bins rose from 88 to 96." (E1) | Blocks raw and kept. Exports flat because a flattened multi-row table cannot be dated. Low: production uses the kept form. |
| G10 | named list, no quantifier | "Visits rose at Eastgate, Riverside and Hillcrest alike..." | There is no quantifier word, so this is outside the class. Low. |

### Diff correctness and performance
- `git diff origin/main...HEAD` product code: the trendclaims.py rewrite plus one call site (claimcheck.py:1040-1044). Both calls (as written and after `_fold_text`) only feed `return False`, before any positive return. There is no new export path, which the sealed set (0 B2E), the harness (0 B2E) and the fresh rows (0 B2E) confirm.
- Regexes:
  - `_UNITW` is a bounded alternation with `[a-z]{2,12}`.
  - `_FROMTO` keeps the bounded `[a-z ]{2,24}?`.
  - `_BRACKET` is linear.
- Adversarial 5,600 to 9,900 character inputs (from-to chains, unit-word runs, bracket runs, digit/comma runs): `unbacked` ≤ 32.6 ms per call, about 65 ms with the folded second call. Sealed max per row: 17.6 ms (main 9.1).

## Must fix (round 3)
1. **G1, bind multiplier pairs to the span's years.**
   - In `_mult_backed` (table rows and dated prose): when the span names two years, accept only the pair (lo, hi). When it names one year Y, accept only (Y-1, Y).
   - "More than doubled" should also require a ratio ≥ 2, not ≥ 1.96.
   - Block-only. Add tests: the four G1 claims block, raw and kept, and "Crew numbers doubled between 2021 and 2023" still exports (kept).
2. **G2: date "FIG unit in YEAR (YEAR-1: FIG2)".**
   - Use `_FIGU`/`_figu_val` in `_dated_prose`.
   - In `_BRACKET`, allow an optional `(?:in|for)\s+YEAR` between the figure and "(", and never take a year token as the current figure.
3. **G3: read every bracket in a sentence.**
   - Build `dd` from all `_BRACKET` matches of the sentence (each match is its own current/prior pair).
   - Give up only if a value is dated twice with different years.
4. **G5: verb inflections.**
   - Generate the -s/-ed/-ing/-en forms from the base list, or at least add shrinking/shrunk/shrinks.
   - Add dip, slip, ease, shorten, lengthen, expand, contract, widen, narrow, with their inflections.
   - For class 3 this only adds contradiction checks, so it stays block-only.

## Should fix (can go with round 3 or slice 2)
- G6: add library, hub, yard, home, depot-like nouns to `_MEMBER`. Or accept `(?:every|each)\s+[a-z]+` when the next word is not a time noun.
- G7: add `\b(?:twice|double|N times)\s+what\b`, `\bhalf\s+(?:its|their|that|the)\b` and `\bN\s+times\s+over\b`.
- G8: after `_fold_text`, also apply NFKD and drop category-Mn characters before the second `unbacked` call.
- S1 follow-up (T346-103 class, honest):
  - Let the two-year "year on year" check read the bracket form. `_BRACKET` already gives two dated points.
  - Accept prose with more years than the span when the span's two years are consecutive and both are present.
- Over-block: `\bin\s+(?:a\s+)?half\b` matches "in half an hour" or "in a half-day session". Exclude a following `hour|day|term|an\s+hour|-?day`.
- `\bby\s+half\b` matches "by half term". Main already blocks my half-term probe, so it is not a regression.

## Low leftovers
- G4 bracket variants (FY slash years, "prior year", reversed "(X in YEAR)").
- G9 (flat multi-row tables).
- G10 (no quantifier).
- Fix the harness E2B count in T-350-build.md (2, not 0).

## Top issue
A multiplier claim with the wrong years exports: "doubled between 2022 and 2024" over 8 -> 12 passes, because `_pair_ok` accepts any doubling pair in the row (here 2021 -> 2023) without checking the years the claim names.
