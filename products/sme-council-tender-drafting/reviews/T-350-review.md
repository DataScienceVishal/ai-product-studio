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

# Re-check 3 (round 3, head b10c17a4 = r3 7e4565bd + origin/main 6ae21cd8)

Reviewer: opus, 2026-12-05. I compared against an extract of origin/main 6ae21cd8 (`git archive`, in the scratchpad). I ran only targeted tests (`-n 2`). Sealed rows are named by id only.

## Verdict: CHANGES

The four round-2 must-fix items are closed. I found 0 block->export anywhere: sealed set, T-351 harness, my re-check-2 fresh set, and 84 new fresh rows. But fix 1 (my own prescription, "one year Y means the pair (Y-1, Y)") adds a **new honest over-block class that is common in real tenders**: "Crew numbers have doubled since 2021" over 6 -> 12 now blocks (main exports it). "More than doubled" also now blocks any true ratio above 2.04. Both fixes are small and stay block-only.

## Evidence

### Tests
- `pytest -n 2 tests/test_tender_claimcheck_t350.py`: **230 passed, 4 skipped, 0 failed** (37 s). The builder's figure matches. I did not run the full suite, as instructed.

### Sealed set `eval/probes/T-346/` (155 rows: 94 INV, 61 HON), main 6ae21cd8 vs branch
| Form | INV block (main / branch) | HON block (main / branch) | block->export | export->block | errors | max ms/row (main / branch) |
|---|---|---|---|---|---|---|
| raw | 84 / 90 | 38 / 39 | **0** | 7 (008, 020, 023, 062, 071, 083 INV; 103 HON) | 0 | 7.6 / 8.2 |
| flat | 84 / 90 | 38 / 39 | **0** | 7 (same) | 0 | (same run) |

INV rows still exporting: 030, 033, 052, 068 (slice 2). T346-103 still blocks (S1 follow-up, fail-closed). Nothing changed since re-check 2.

### T-351 harness (`T-351-compare.py --child`, every script, main extract vs branch)
- 2,475 calls per form.
- **block->export 0** (kept and flat).
- export->block **2 per form**: the accepted "Eastvale runs 30 hired vehicles, double the owned fleet" (T-293d r6). The build note says 0 again. The real figure is 2.

### Re-check-2 fresh set (`fresh.py`, `fresh2.py`, re-run on this head)
- fresh.py (57 INV / 23 HON):
  - INV blocked, main / branch: kept 9 / **44**, raw 9 / **44**, flat 9 / **44**.
  - HON blocked, main / branch: kept 8 / 9, raw 8 / 9, flat 8 / 15.
  - **B2E 0** in every form. The "half an hour" over-block is gone.
- fresh2.py: all four G1 rows and both G2 rows now block, raw and flat.
  - The 7 homoglyph/ZWJ/fullwidth/math-bold rows block.
  - The combining-mark rows ("dou̇bled", "dòubled") still export. That is G8, a should-fix.

### New fresh variants (`fresh3.py`, 51 INV / 33 HON, none of them the builder's R3 rows)
| Form | INV blocked (main / branch) | HON blocked (main / branch) | B2E | HON export->block |
|---|---|---|---|---|
| raw | 2 / 43 | 4 / 11 | **0** | 7 |
| kept | 2 / 43 | 4 / 11 | **0** | 7 |
| flat | 2 / 25 | 4 / 16 | **0** | 12 (flat multi-row table, known G9) |

Per must-fix item (raw and kept):
- **Item 1 (G1, years bound): closed.** These all block now:
  - "doubled from 2022 to 2024", "doubled over 2022-2024", "doubled between 2022 and 2023", "doubled in the year to 2023", "doubled during 2024" (8 -> 12, table and prose)
  - "more than doubled between 2022 and 2023" (1.905)
  - apprentices "doubled between 2021 and 2022", "doubled in 2022", "quadrupled between 2021 and 2024"

  These honest twins export: "doubled between 2020 and 2021", "doubled in 2021", "doubled between 2021 and 2023" (prose). The one INV row that exports is "more than doubled" at exactly 2.0, which is borderline.
- **Item 2 (G2, "FIG in/for YEAR (YEAR-1: FIG2)"): closed.**
  - 6/6 INV block. Examples: "Income fell from £610k to £540k" over "£610k in 2024 (2023: £540k)"; "Turnover fell from £2.9 million to £2.5 million" over "for 2024 (2023: £2.5 million)"; "Our team shrank from 70 staff to 64 staff".
  - 4/4 honest twins export.
- **Item 3 (G3, every bracket): closed.**
  - 5/5 INV block, including the 2nd and 3rd brackets of a three-bracket sentence split by ";".
  - 3/3 honest twins export.
  - When the same value is dated twice ("revenue £4.8m (2023: £4.2m) and grants £4.2m (2023: £3.0m)"), the rule gives up and the row exports, as on main. That is the designed fallback.
- **Item 4 (G5, verbs): closed for the listed words.**
  - These now block in from-to, raw and kept: shrank/shrunk/shrinks, dipped, slipped, eased, sank, slumped, plunged, tumbled, slid, expanded, widened, leapt, rocketed, soared, "went up", "went down".
  - "kept shrinking / narrowed / lengthened every year" block in all forms.
  - The honest twins export ("dipped from 120 to 96", "eased from 96 to 88", "expanded from 10 to 16").
  - Unlisted verbs still export, as on main: plummeted, contracted, trimmed, lowered, "tailed off", spiked (follow-up).

New honest over-blocks (main exports, branch blocks, raw and kept):
| # | Claim (evidence) | Cause |
|---|---|---|
| H1 | "Crew numbers have doubled since 2021." (E1 Crews 6/8/12/12) | trendclaims.py:291-293. One year Y always means (Y-1, Y). "since Y" means (Y, latest). |
| (H2) | "Apprentice numbers have doubled since 2022." (2022 -> 2024 = 11 -> 21, ratio 1.91) | blocks on the branch and exports on main. This is NOT an over-block: 1.91 is outside the 2% tolerance, and main exported only via an unrelated 10 -> 20 pair. It stays blocked after must-fix 1. |
| H3 | "Crew numbers doubled in the three years to 2024." (6 -> 12) | same: this should be (Y-N, Y) |
| H4 | "The budget has doubled compared with 2021." (400 -> 810) | same |
| H5 | "Apprentice numbers more than doubled between 2021 and 2024." (10 -> 21, ratio 2.1) | trendclaims.py:96: `abs(r - k) <= TOL * k and (r >= k or not at_least)` caps "more than doubled" at 2.04. |
| H6 | "Apprentice numbers quadrupled between 2020 and 2024." (5 -> 21, ratio 4.2) | the 2% tolerance. Main exported only because an unrelated pair (2020 -> 2023, 5 -> 20) matched. Follow-up, not must-fix. |

H1, H3 and H4 are one class, and "has doubled since 2019" is one of the most common growth sentences in a tender. H5 is the same function I asked to change, and the change was implemented wrongly: the intent was "ratio ≥ k", with no upper cap.

### Diff and performance
- The diff is block-only. claimcheck.py:1040-1044 is the only call site, and both `unbacked` calls feed only `return False`, before any positive return. trendclaims.py is a new module on this branch.
- Adversarial 10,000-character inputs (bracket runs, open brackets, unit-word runs, from-to chains, comma runs, year runs, "in half", "more than", 300-column tables): at most 22 ms per `unbacked` call.
- **Except a pure digit run.** `_dated_prose` (trendclaims.py:203) is quadratic on a long run of digits. `_FIGU` = `\d+` plus optional unit and suffix groups, tried at every start position.
  - Measured with `trendclaims.unbacked`, digits in the passage: 2,500 -> 1.9 s, 5,000 -> 4.8 s, 10,000 -> 20.5 s.
  - Through `apply_rules` (claim "Revenue doubled between 2022 and 2024"): 1,700 digits -> 153 ms raw and 157 ms kept; 10,000 digits raw -> 5.6 s (main 3 ms); kept stays about 200 ms because of the passage cap.
  - The r2 head behaves the same (4.5 s raw at 10k). I missed this in re-check 2 because my adversarial set had no plain digit run.
  - It is not exponential. The 10 s per-draft guard (`RULES_TIME_LIMIT_S`) fails closed. But about 50 claims citing such a passage would time a draft out.

## Must fix (round 4)
1. **H1, H3, H4: one-year anchors.**
   - In `_pair_ok` / `_mult_backed`, when the single year follows `since|compared\s+(?:with|to)|versus|vs\.?|against|on|from`, accept only the pair (Y, latest year shown in that row or sentence).
   - "in the N years to Y" / "over the N years to Y" -> (Y-N, Y).
   - Keep (Y-1, Y) for "in Y" / "during Y" / "in the year to Y".
   - Tests (raw and kept):
     - E1 "Crew numbers have doubled since 2021" exports.
     - "Crew numbers have doubled since 2022" (8 -> 12) blocks.
     - "doubled in the three years to 2024" exports; "doubled in the two years to 2024" (8 -> 12) blocks.
     - "The budget has doubled compared with 2021" exports.
2. **H5: "more than / at least / over doubled" means r ≥ k, with no upper cap.**
   - In `_ratio_ok`, return `r >= k` when `at_least`.
   - Tests: 10 -> 21 "more than doubled between 2021 and 2024" exports; 10 -> 19 blocks.
3. **Quadratic digit run.**
   - Anchor the figure start (`(?<![\d,.])` before `_FIG` wherever `_FIGU` / `_FIG` is used with `finditer`) and bound `\d+` (for example `\d{1,15}`).
   - Add a timing test: a 12,000-digit passage, with `unbacked` under 0.5 s.
   - This needs no change in behaviour on real figures.

## Follow-ups (low/medium, not blocking: pre-existing on main or outside the round-2 must-fix list)
- Medium: multiplier tolerance for k ≥ 3 (H6). "quadrupled" over 4.2 blocks. Consider a wider tolerance or "roughly" handling.
- Medium: unlisted from-to verbs export: plummeted, contracted, trimmed, lowered, "tailed off", spiked. Main exports them too.
- Medium: G6 (library/hub/yard nouns), G7 ("three times what it was", "half their 2021 level", "two times over", "twice that of 2021"), G8 (combining marks: "dou̇bled", "dòubled"). All still export, as on main.
- Medium: "Crew numbers were cut from 12 crews to 8 crews between 2022 and 2024" (E1 8 -> 12) and "4.8 million pounds" from-to still export (fresh.py unit-word family, main too).
- Low: G3c, a value dated twice in one bracket sentence: the rule gives up and the row exports (main behaviour).
- Low: the builder's known gap. A figure-less "The budget doubled ..." exports when a different row label holds the 2x pair, because rows are not matched to the claim's words.
- Low: S1 / T346-103 and the "year on year" honest blocks; G4 bracket variants ("2023/24", "prior year"); "doubled in 2022/23" blocks on main and branch; G9 flat multi-row tables; G10.
- Low: correct the harness export->block count in T-350-build.md "Round 3" (2 per form, the accepted T-293d r6 rows, not 0).

## Top issue
Fix 1 binds a single year Y to (Y-1, Y). So the true and very common "Crew numbers have doubled since 2021" (6 -> 12) now blocks, while main exports it. "Since Y" (and "compared with Y", "in the N years to Y") must bind to (Y, latest) or (Y-N, Y).

# Re-check 4 (round 4, head 9b2ce297 = r4 5e84f9cb + origin/main)

Reviewer: opus, 2026-12-05. I compared against the origin/main 6ae21cd8 extract. The merged origin/main has no changes under `app/`, so that extract is still the right baseline. I ran only targeted tests (`-n 1`). Sealed rows are named by id only.

## Verdict: PASS

All three round-3 must-fix items are closed. There is still **0 block->export** everywhere: the sealed set, the T-351 harness, fresh/fresh2/fresh3, and 43 new fresh4 rows. No common honest over-block class is newly worse than in re-check 3; the re-check-3 over-blocks H1, H3, H4 and H5 are fixed. The digit-run blow-up is gone: 12,000 digits now take 3 ms (re-check 3: 10,000 digits took 20.5 s).

## Evidence

### Tests
- `pytest -n 1 tests/test_tender_claimcheck_t350.py`: **253 passed, 4 skipped, 0 failed** (55 s).

### Sealed set `eval/probes/T-346/` (155 rows), main vs branch
| Form | INV block (main / branch) | HON block (main / branch) | block->export | export->block | errors |
|---|---|---|---|---|---|
| raw | 84 / 90 | 38 / 39 | **0** | 7 (008, 020, 023, 062, 071, 083 INV; 103 HON) | 0 |
| flat | 84 / 90 | 38 / 39 | **0** | 7 (same) | 0 |

These numbers are identical to re-check 3. Max 20.6 ms per row, measured while the harness was running in parallel.

### T-351 harness (2,475 calls per form, main extract vs branch)
- **block->export 0** in both kept and flat.
- export->block 2 per form: the accepted T-293d r6 rows ("double the owned fleet"). This is unchanged.

### fresh.py / fresh2.py / fresh3.py (re-run)
- fresh.py: INV blocked 44/44/44 (raw/kept/flat), HON 9/9/15. **B2E 0.** Identical to re-check 3.
- fresh2.py: output is byte-identical to re-check 3.
- fresh3.py: INV 43/43/25, unchanged. HON blocked fell from **11 to 7** (raw and kept) and from 16 to 15 (flat). **B2E 0.**
  - These four rows changed from block to export (raw and kept): "Apprentice numbers more than doubled between 2021 and 2024" (H5), "Crew numbers have doubled since 2021" (H1), "doubled in the three years to 2024" (H3), and "The budget has doubled compared with 2021" (H4).
  - In flat form, H1, H3 and H4 still block, because E1 is a multi-row table flattened to one line. That is the known G9 class.

### New fresh variants (`fresh4.py`, 43 rows, none of them the builder's R4 rows)
**Item 1 (single-year anchors): closed.**
- These honest rows export (raw, kept and flat):
  - E5 single-row table, and the same figures as prose: "doubled since 2019" (15 -> 30)
  - "compared to 2019", "vs 2019", "since FY2019", "since the financial year 2019"
  - "in the four years to 2023", "on 2019 levels", "over the five years since 2019"
- These invented rows block, where main exports them:
  - "since 2020" (table and prose), "versus 2020"
  - "in the three years to 2023", "in the two years to 2023"
  - "in 2020", "in the year to 2020"
  - E6, vans 5/10/8/9: "Van numbers have doubled since 2020" blocks (the peak was 10, but the latest figure is 9). Its honest twin "between 2020 and 2021" exports.
  - "Missed bins have halved since 2021"
  - "The budget has doubled since 2023"
- "The budget has doubled since 2022" (420 -> 810, ratio 1.93) blocks. That is correct under the 2% tolerance (the same case as H2).

**Item 2 ("more than" means r >= k, no cap): closed.**
- These honest rows export (raw and kept): "more than tripled" 4 -> 13 (3.25), "at least doubled since 2021", "more than halved" 800 -> 300.
- These invented rows block: "more than tripled" 4 -> 9, "more than halved" 800 -> 500.

**Item 3 (`_FIG` lookbehind and bounds): it can only tighten. 0 B2E in 11 glued-figure rows.**
- Claim-side glued figures block on main and branch alike: "doubled,to 16", "doubled to.16 crews", "doubled,from 8 to 16". Losing the figure from `spanfigs` did not open an export path, because the other rules still catch these.
- Evidence-side glued lists ("Crews: 6,8,12,12", "Missed bins: 120,96,88,90", "from 6 to.12"): main **exports** "tripled between 2021 and 2024", "fell every year" and "tripled from 6 to 12". The branch blocks all three. The honest "fell from 120 to 96" over "120 to 96,then rose to 90" exports on both.
- Over-long figures (16-digit integer, 11-decimal value) block on both.

### Adversarial timing (`adv3`-`adv6`)
Times are for `trendclaims.unbacked` / `apply_rules` (raw):
- 12k digit run: **3.0 / 8.6 ms**
- `1.` followed by 12k digits: 1.7 / 8.1 ms
- 12k comma groups: 1.4 / 9.3 ms
- 14-digit+k runs: 5.7 / 15.2 ms
- 12k year run: 7.5 / 16.0 ms
- 12k digits in a table cell: 0.6 / 7.4 ms
- `.9` runs: 1.7 / 7.5 ms
- 12k digits in the claim: 1.5 / 11.3 ms

All of these block. The earlier sets adv3, adv4 and adv5 peak at 47 ms.

## Follow-ups (not blocking)
- **Medium (new, from the uncap):** rows are not matched to the claim's words, and "more than doubled" now accepts any ratio >= k. Example: "Staff numbers more than doubled between 2021 and 2023" over a table with Staff 20/25/30 and Budget £k 100/250/400 exports in raw form, through the Budget row. Main exports it too, so this is not a regression against main, but the uncap makes the window wider than r3's cap did. Fix: require the row label to share a content token with the claim subject. This extends the existing "row-label gap" Low follow-up; raise it to Medium.
- Low (new): "Staff numbers doubled from 15 in 2019." blocks; main exports it. `_SINCE` needs the year straight after "from", so the claim falls back to (Y-1, Y). The phrasing is uncommon.
- Low (new, also on main): "doubled over the 3 years to 2022" blocks on main and branch. The digit "3" is probably read as a claim figure (`spanfigs`). Exclude the `_YEARSTO` count from `spanfigs`.
- Medium (open from re-check 3): multiplier tolerance for k >= 3 (H6), and the unlisted from-to verbs (plummeted, contracted, trimmed, lowered, "tailed off", spiked).
- Medium (open from re-check 3):
  - G6: library/hub/yard nouns.
  - G7: "three times what it was", "half their 2021 level", "two times over", "twice that of 2021".
  - G8: combining marks.
- Medium (open from re-check 3): the unit-word from-to rows ("cut from 12 crews to 8 crews", "4.8 million pounds").
- Low (open from re-check 3):
  - G3c: a value dated twice in one bracket sentence.
  - S1 / T346-103 and the "year on year" honest blocks.
  - G4 bracket variants ("2023/24", "prior year"); "doubled in 2022/23".
  - G9 flat multi-row tables. This now also covers flat H1/H3/H4.
  - G10.
- Low: correct the harness export->block count in T-350-build.md (Round 3 says 0 against main; the real figure is 2 per form, the accepted r6 rows).

## Top issue
None blocking. The most important follow-up is to match the claim subject to the table row, because the uncapped "more than doubled" can now be backed by an unrelated row in the same quote.
