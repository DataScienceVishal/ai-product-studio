# T-357 review: claim subject vs table row, k>=3 tolerance, unlisted from-to verbs

Branch `p/sme-council-tender-drafting/T-357` at `d33f92d2`, compared with `origin/main`. Reviewer: reviewer agent, 2026-12-06.
Changed: `app/backend/app/tender/trendclaims.py` (+57/-2), new `tests/test_tender_claimcheck_t357.py` (65 tests), build note, DECISIONS line.

## Verdict: PASS

Item 1 (subject-row match) and item 3 (new from-to verbs) can only add blocks, and they do: by reading the code and in the probes.
Item 2 (6% tolerance for k >= 3) is the only change that can widen exports. Through the production path (`apply_rules`), it only adds exports inside
the documented window for word multipliers (tripled 2.82-3.18x, quadrupled 3.76-4.24x, and so on). The sealed T-346 set shows 0 flips in any form.
One latent widening for decimal factors is reachable at the `trendclaims.unbacked` level but not through `apply_rules` today. It is listed as the first later follow-up, not must-fix.

## Evidence

**Targeted tests** (`-n 1`, branch worktree): t346, t350, t350b, t352, t357 together: **1263 tests, 0 failures, 0 errors, 7 skipped** (104 s, junit counts).
The full suite was not re-run here, because another job is running it. The build note says the builder's run was not finished (57%, 0 failed). The merge must wait for that run to finish green.

**Sealed set `eval/probes/T-346/`**, main vs branch (155 rows, ids only):
| form | block->export | export->block | INV exporting (main / branch) | HON blocking (main / branch) |
|---|---|---|---|---|
| raw | **0** | 0 | 0 / 0 | 39 / 39 |
| kept | **0** | 0 | 0 / 0 | 39 / 39 |
| flat | **0** | 0 | 3 / 3 (same ids as main, known G9) | 39 / 39 |

`run_attack.py` gives the same result on both trees: INV 94/94 block, HON 39 block / 22 export, 0 errors. The per-row CSVs are identical. Max per-row time is 16 ms (main 11 ms).

**Fresh variants** in `reviews/T-357-fresh.py`, all written by the reviewer. Each case runs through `apply_rules`, raw and flat, on main and on the branch:
- block->export vs main: only `POL-W0..W9` (word multipliers at 2.83x, 2.85x, 2.9x and 3.18x for tripled or three-fold, 3.80x and 4.24x for quadrupled, 4.72x and 5.30x for quintupled, 9.45x and 10.6x for ten-fold) and `HON-S4` (quadrupled over 4.2x, the H6 target). These are all inside the designed 6% window. No other flips.
- export->block vs main (new blocks): `INV-S2, S4, S5, S6, S8` (subject evasions, including a Cyrillic-homoglyph subject, which leaves no content token and so fails closed on the multi-row table), `INV-V0..V5` (wrong-direction plummeted, spiked, tailed off, slashed, trimmed, in both "from X to Y" and "to Y from X" order), and `HON-S3` (honest over-block, see below).
- Controls still block: tripled over 3.5x, doubled over 2.05x, quadrupled over 3.7x (`INV-K0..K2`).
- Honest verb cases (`HON-V0`, `HON-V1`) still export.

**Linear time** (5,000+ character adversarial spans, branch vs main, ms): 900 commas before the verb 29/29; 800 alternating plummeted/spiked 38/33; 250 repeated "trimmed from 1 to 2" 34/77; 700 alternating tripled/quadrupled 16/16; a 300-row table whose labels all share the stem 4/4. Nothing grows faster than linear. `_subject` caps its input at CAP and slices the clause to 120/160 characters.

## Correctness notes

- `_mult_backed`: the new `continue` only skips table rows, so it cannot create a backing. The prose path is unchanged.
- `_fromto`: `_UP2`/`_DOWN2` are read only when `_UP`/`_DOWN` give no direction. `_direction_swapped` returns True only on a contradiction, so the new verbs can only add blocks. Mixed `_UP2`+`_DOWN2` is dropped (no direction), which matches the existing mixed rule.
- `_ratio_ok` (trendclaims.py:102): `TOL_K3` applies to every k >= 3, including **numeric** factors from `_NUMTIMES` and `_NUMFACTOR` (for example "by a factor of 3.4", "4.5 times higher", "by a factor of 12"). Called directly, `trendclaims.unbacked` now exports "by a factor of 3.4" over 3.58x, "4.5 times higher" over 4.76x and "by a factor of 12" over 12.7x. All three block on main. Through `apply_rules` they still block, because another claimcheck rule blocks numeric-factor claims: even the honest 3.4x over 3.40 blocks (`HON-N0`, a pre-existing over-block). So the gap is not reachable today. It would open the day the numeric-factor over-block is fixed.

## Honest over-blocks (accepted, fail closed)

- `HON-S3` "Staffing doubled" over a row labelled "Staff": the stemmer does not reduce -ing. This matches the builder's note that the match is lexical.
- Subjects made only of generic words ("Rates doubled", "Numbers doubled") block on multi-row tables. This is documented.
- Flat multi-row honest claims (`HON-S0..S2`) block in the flat form, as on main (known G9).

## Follow-ups

**Must-fix before merge:** none in code. Gate condition: the full backend suite must finish green, because the builder's run stopped at 57%.

**Later:**
1. (High, cheap) Limit `TOL_K3` to integral word-sized k (3 <= k <= 10 and k integral, or only k that come from `_MUL` and the word `N times` forms). A decimal factor states its own precision and should keep the 2% band. Add tests for "by a factor of 3.4" over 3.58x and "by a factor of 12" over 12.7x at the `trendclaims.unbacked` level.
2. (Medium) Item 1 residual evasions. All of these export on main and on the branch, raw form:
   - `INV-S0`: no comma, and another row's word sits in the subject clause ("With budget growth staff numbers doubled").
   - `INV-S1`: a bracketed word ("Staff (budget-funded) doubled").
   - `INV-S3`: a non-verb "twice as many", where the whole sentence becomes the subject.
   - `INV-S7`: a row label that contains the subject word ("Budget £k for staff").
   Ideas: take the subject from the noun phrase right before the verb (the last 1-3 content words), drop parenthesised text, and prefer an exact-label row when several rows match.
3. (Low) `INV-S9`: "Totals doubled" over a single-row Budget table exports, through the empty-subject single-row fallback. The same happens on main. Consider requiring at least one content token even for single-row tables.
4. (Low) Stemming of -ing and -ed so that "Staffing" matches "Staff" (`HON-S3`).
5. (Policy, for the record) The 6% band treats tripled over 3.18x and quadrupled over 3.8x as honest. That is the agreed H6 trade-off. If drafts should be stricter, use an asymmetric band (for example -6%/+4%) or require "nearly"/"roughly" below k.
