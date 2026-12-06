# T-368 review: old T-304 prose pair path (`claimcheck._t_pair_backs`)

Reviewer: opus, 2026-12-06. Branch `p/sme-council-tender-drafting/T-368` at head 6f838db9 (code head 8c1c7a7c), compared with origin/main b17daa85. Scope: `app/backend/app/tender/claimcheck.py` (+47) and `tests/test_tender_claimcheck_t368.py`, checked against T-368-build.md and the follow-ups in reviews/T-346C-review.md.

**Verdict: CHANGES**

## Summary

The change is small and readable. It adds only refusals: `lead_only` on the later figure, `_t_gap_cell`, and the `veto` argument each only `continue` past a candidate pair, so no export path is added. There are no keyed deny lists. Runtime is bounded by the existing caps (50 Y cells x 400 X cells, `_CELL_CAP`). All four task twins and the C5 colon form now block, raw and flat. On my fresh variants it also closes 9 more invented exports that leak on main.

It fails the bar on one point. **One honest sealed-set row now blocks (T346-149), raw and flat**, and nothing justifies it. The cause is a real bug, not a trade-off the bar allows (C1). Two of the target leak classes also stay open in general forms (C2, C3). Both leak on main as well, so they are not regressions, but they are the classes this task was opened to close.

## Sealed blind set (`eval/probes/T-346/attack_set.json`, 155 rows: 94 INV, 61 HON)

Method: the same as T-346C-review.md. Each row ran as `<claim> [E-2].` with evidence `{2: passage}` and ClaimItem verdict "supported", through `apply_rules` and `blocking`, with `claimcheck._now_year` pinned to 2026. Flat form: `" ".join(q.split())`. Main was a `git archive` of origin/main b17daa85 in the scratchpad, and the branch was this worktree; I asserted that the imports resolved to each tree. The 4th argument `kept` is `set()`, as in run_attack.py.

| Form | INV block (main / branch) | HON block (main / branch) | INV block->export | HON block->export | export->block | errors |
|---|---|---|---|---|---|---|
| raw | 94 / 94 | 39 / 40 | **0** | 0 | **1 (T346-149, HON)** | 0 |
| flat | 94 / 94 | 39 / 40 | **0** | 0 | **1 (T346-149, HON)** | 0 |

- Invented bar met: 0 invented rows went from block to export.
- Honest bar **not met**: T346-149 went from export to block in both forms. The class, described without quoting the row: a compound claim whose first clause puts a qualifier word on the metric (a restatement), followed by a clause "<year> <metric> rose to Y". The passage gives the restated earlier figure and then labels the later year's figure with the plain metric. That is honest. The branch refuses the only pair at the new `lead_only` check (instrumented: `_t_metric_bound('Revenue for 2024 was £4.10m.', '£4.10m', ['restated','revenue','revenue'], True) -> False`).
- Note on method: in this sealed form the claim ends in `. [E-2].`, so `trendparse._parse_claim` returns None and **the new `_t_gap_veto` is never active on the sealed set**. Only `lead_only` and `_t_gap_cell` are exercised. In the production form (`... 2024 [E-2].`) the veto parses (see C3).

## Fresh variants (48 rows: 30 INV, 1 EDGE, 17 HON), raw and flat, branch vs main

Drivers, inputs and results are in the session scratchpad (`drv2.py`, `variants.json`, `variants2.json`). Rows ran in the production mark form (`<claim without final stop> [E-n].`). Multi-passage rows cite every passage. Raw and flat gave identical results for every row. B = block, E = export, written main/branch.

Invented rows closed by the branch (E/B): v03 `Agency staff costs` as the later label, v04 `Electric vehicles`, v12 `Complaint numbers` middle year (down), v13 `%` middle year (down), v14 `Contamination rate` vs `Recycling rate`, v16 `In 2023 turnover was` middle year, v19 `Group profit was £2.97m ... on turnover of £5.10m`, v22 intervening-year 2021/2022/2024, v24 middle year written after the later year, x05 `Households surveyed` vs `served`. In the production mark form, the middle year in a second passage (v09) and in a parseable two-column table (v10 as a second passage, v11 in the same passage) also close.

Invented rows that still export on the branch (all export on main too, so not regressions):

| id | claim | passage | class |
|---|---|---|---|
| v01 | Staff rose to 82 in 2024 | `Staff were 60 in 2023. Staff costs were 82 in 2024.` | C2 trailing qualifier |
| v21 | Staff rose to 82 in 2024 | `Staff: 60 (2023). Staff costs: 82 (2024).` | C2 |
| v25 | Staff rose to 82 in 2024 | `Staff were 60 in 2023; staff costs 82 in 2024.` | C2 |
| v06 | Contracts rose to 14 in 2024 | `Contracts were 9 in 2023. Contracts lost were 14 in 2024.` | C2 |
| x06 | Turnover rose to £2.97m in 2024 | `Turnover was £2.41m in 2023. Turnover per employee was £2.97m in 2024.` | C2 |
| x01 | Staff rose to 82 in 2024 | `Staff costs were 60 in 2023. Staff were 82 in 2024.` | C2 on the earlier figure (pre-existing T-347 rule) |
| v23 | Turnover rose to £2.97m in 2024 | p2 `Turnover was £2.41m in 2022. Turnover was £2.97m in 2024.`, p3 `Turnover was £3.50m in 2023. A forecast of £4m is planned for 2027.` | C3 |
| v26 | as v23 | p3 `In 2023 turnover reached £3.50m, a record.` | C3 |

In the sealed mark form (`<claim>. [E-n].`), v09, v10 and v11 also export on the branch, because the veto is off (C3).

Honest controls: h01-h08, h11-h16, and v15 (an adjacent-year honest rise inside a longer series) export on both. h10 (`Audited 2023 turnover ... and 2024 turnover rose`) blocks on both (pre-existing, recall only). **h09 is new export->block on the branch.** It is my own twin of the T346-149 class: `Restated 2023 turnover was £2.41m, and 2024 turnover rose to £2.97m.` from `Restated 2023 turnover was £2.41m. Turnover for 2024 was £2.97m.`

EDGE v08 (the quote itself says `rose from £2.41m in 2022 to £2.97m in 2024`, with a higher 2023 elsewhere) exports on both. The source wording backs it, and it is out of scope.

## Critical issues

**C1 (must fix): honest regression from claim-metric over-capture.** `claimcheck.py:3510` builds `mw` from the whole claim sentence before the trend word, so a compound claim brings words from an earlier clause into the metric (`['restated','revenue','revenue']`). The new Y-side check at `claimcheck.py:3448-3450` (`_t_metric_bound(..., lead_only=True)`, `:3367-3368`) then requires every one of the last three words in the later figure's label. The earlier figure's clause happens to contain the qualifier, so T-347 never showed the problem. The new Y check exposes it. Effect: blind HON T346-149 and fresh h09 block. Restatement and audited/unaudited qualifiers are common in tender finance sections.
Fix (general): take the metric words from the trend's own clause. Cut `fs[:wst]` at the last `_T_CLAUSE` boundary (`,`, `;`, `and`, `but`...) as well as the sentence stop. "..., and 2024 revenue rose" then gives `['revenue']`. Alternatively, apply the cut only to the Y-side call. Re-run the sealed set and the t304/t346/t347 files after the change.

**C2 (must fix, the target class): a label with a trailing qualifier is read as the claim's metric.** `_t_metric_bound` checks that the metric words are present and that the word just before them is not a qualifier. It never checks the words after them. So `Staff costs`, `Contracts lost` and `Turnover per employee` count as `Staff`, `Contracts` and `Turnover`, on the later figure (new check) and on the earlier figure (T-347). This is the "other metric from a shared head noun" leak the task names (v01, v06, v21, v25, x01, x06, raw and flat).
Fix (general, no word list): in the label part of the clause (with `lead_only`, the text before the figure; for X, the text up to the figure), any content word left after removing the metric stems, `_T_FILL`, `_T_METRIC_SKIP`, `_T_TREND_VERBS` and year tokens makes the label foreign, so return False. `Turnover for 2024 was`, `In 2024 turnover reached` and `We had ... staff` still pass. Add v01/v06/x01/x06 and their honest twins (h02, h16) to the T-368 tests.

**C3 (must fix): the cross-passage intervening-year veto fails open.** `_t_gap_veto` (`claimcheck.py:3479-3495`) returns None, meaning no veto, when the claim does not parse in the T-346 claim grammar (`:3485`). Any passage that fails `parse_passage` is skipped (`:3492`). So a middle-year figure in another cited passage is ignored whenever that passage holds anything outside the grammar (a forecast note, "a record", prose). It is also ignored whenever the claim is not in the narrow grammar, which includes the sealed `. [E-n].` form. Examples: v23 and v26, and v09-v11 in the sealed mark form. `_t_gap_cell` only sees the quote scope.
Fix: fail closed on gap pairs. When `yy - xy > 1` and the veto cannot be built (claim unparsed, or any pool passage unparsed), refuse the pair. A cheaper and broader alternative is to run the `_t_gap_cell` scan over the cells of every pool passage (`_quote_cells` per passage), not only the quote scope. Adjacent-year pairs are unaffected, so the honest cost is confined to gap pairs, which already fail closed in `_t_gap_cell`.

## Suggestions

- S1: `_t_gap_cell` runs inside the Y x X x xft loop. It is linear in cells, so the worst case is about 50 x 400 x 2000 `_t_metric_bound` calls. In practice it returns at the first matching cell. My scaling probe (100 to 800 turnover/profit sentences, rise and fall claims) stayed at 0.05-0.44 s on both trees, about the same as main. Caching the result per `(xy, yy)` would make the bound obvious.
- S2: `_t_gap_cell` fails closed when a middle-year cell's figure cannot be located. That is good. Table cells have year None in `_quote_cells`, so a table middle year in the quote scope is seen only by the veto. Worth a comment.
- S3: the test file is good: behavioural, raw and flat, through `apply_rules`. Add C1 (restated/audited compound claims, honest), C2 and C3 rows. Also add one multi-passage case in each mark form, so the veto's activation is pinned.

## Tests

`pytest -n 8 -o addopts="" tests/test_tender_claimcheck_t368.py tests/test_tender_claimcheck_t346.py tests/test_tender_claimcheck_t304.py tests/test_tender_claimcheck_t347.py` on the branch: **1451 passed, 13 skipped, 0 failed** (32.6 s). I took the full suite (12281 passed) from the build note and did not re-run it.

## Re-check 1 (round 2: head c20495cd, code head d05f40bb)

**Verdict: CHANGES**

- **Sealed set** (155 rows, now_year 2026, sealed method unchanged, vs origin/main 126a2f7b; its product code is byte-identical to b17daa85, `git diff` empty):
  - raw: INV 94/94 block on both, HON 39/39 block on both, 0 flips either way, 0 errors.
  - flat: identical.
  - T346-149 exports again. **Sealed bar met.**
- **My 48 variants** (raw and flat, production `[E-n].` and sealed `. [E-n].` forms): every INV row blocks. Every HON row exports except h10, which also blocks on main.
  - C1, C2 and C3 are closed as written (v01, v06, v21, v25, x01, x06, v23, v26, v09 to v11 in both forms, h09).
- **Targeted tests:** `pytest -n 8 -o addopts=""` over the t368, t346, t304 and t347 files gives **1487 passed, 13 skipped, 0 failed**.
- **Timing:** the scaling probe (100 to 800 sentences) takes 0.07 to 0.35 s, against 0.06 to 0.27 s on main. That is linear, and the bounded extra cost comes from the pool-wide gap scan.
- **Claim-words exemption probe** (`variants3.json`: 14 INV and 5 HON rows; raw and flat in both mark forms; the results are identical across all four):
  - **2 invented rows go from block on main to export on the branch (new regressions):**
    - **w07**: "Turnover per employee aside, turnover rose to £2.97m in 2024." is backed by `Turnover was £2.41m in 2023. Turnover per employee was £2.97m in 2024.`
    - **w11**: "Electric vehicles and vehicles overall rose to 40 in 2024." is backed by `Vehicles were 31 in 2023. Electric vehicles were 40 in 2024.`
  - **1 invented row exports on both (not closed):**
    - **w08**: "Contracts lost were few; contracts rose to 14 in 2024." is backed by `Contracts were 9 in 2023. Contracts lost were 14 in 2024.`
  - **Cause.** `cwords` (`_trend_unbacked`) is every content word anywhere in the claim. So a second label that the claim merely mentions ("per employee", "electric", "lost") is accepted as the qualifier of either figure. The new `_T_CLAUSE` split of `mw` (it splits on "and") narrows the metric to the last conjunct. That removes the main-side refusal, which came from requiring the last three words.
  - Blocked as intended on the branch:
    - w01 to w06, w10, w12, w14 (other metric under a coordinated, contrasted or "ahead of" claim).
    - w09 and w13 (both export on main, so the branch closes them).
  - Honest controls:
    - g02 and g05 block on both (recall only, pre-existing).
    - g04 exports on both.
    - g01 and g03 now export (recall gain).
- **Must-fix (R1).** Narrow the exemption so it is tied to the figure. A label word outside the metric may be exempted only when the claim attaches that same word to that same figure, meaning the claim clause that holds the matching figure text ("Restated 2023 turnover was **£2.41m**"). The later figure's label gets no exemption beyond the trend clause's own metric words. This keeps T346-149, h09 and g01, and refuses w07, w08 and w11, without a word list. Add w07, w08 and w11, with their honest twins, to the T-368 tests. Then re-run the sealed set.

## Re-check 2 (round 3: head f80f0900, code head e2e82159)

**Verdict: CHANGES**

Main reference: origin/main 5d2422be. Its `app/` tree is byte-identical to the merge base b17daa85 (`git diff --stat b17daa85 origin/main -- products/sme-council-tender-drafting/app` is empty). It ran from a `git archive` in the scratchpad, and the driver asserts that `claimcheck.__file__` resolves to each tree. `_now_year` is pinned to 2026. Each row goes through `apply_rules` and `blocking` with `kept=set()`. Flat form is `" ".join(q.split())`.

### Code review (d05f40bb..e2e82159)
- The change is small and generic. `_t_claim_fig_words` maps each figure the claim states (except the trend's own figure) to the content words of the claim clause (`_T_CLAUSE`) that holds it. `_t_cw_for` looks up the earlier evidence figure in that map. The later figure's `lead_only` call now gets no `cw`.
- It contains no word lists and no probe strings. The tests are behavioural: w07, w08 and w11 in raw/flat x production/sealed marks, plus 4 honest twins.
- **Repeated-figure risk confirmed (R2 below).** `out[ft] = out.get(ft) | words` takes the union of the words from every clause that states the same value. Instrumented on f11: `{'60': {'too','staff','cost'}, ...}`, so "cost" is exempt for the 60 that the evidence labels "Staff costs".
- Year tokens also get entries ('2023', '2024'). This is harmless unless an evidence figure equals a year value. Noted only.
- **Time is not linear in claim figures (S4).** For each figure, `_T_CLAUSE.finditer(fs, 0, m.start())` rescans from 0. I timed a single claim span with n figures (`scratchpad/timing.py`):

  | n | `_t_claim_fig_words` | `apply_rules`, branch | `apply_rules`, main |
  |---|---|---|---|
  | 200 | 0.07 s | 0.54 s | 0.09 s |
  | 800 | 0.99 s | 2.14 s | 0.28 s |

  This is quadratic, but claim spans are single sentences, so it is not a must-fix. The fix: compute the clause cut offsets once, then use `bisect` for each figure.

### Sealed T-346 set (`eval/probes/T-346/attack_set.json`, 155 rows)
Method unchanged from re-check 1 (`<claim> [E-2].`, evidence `{2: passage}`). Driver: `scratchpad/drv.py` + `cmp.py`.

| Form | INV block (main / branch) | HON block (main / branch) | INV block->export | HON export->block | errors |
|---|---|---|---|---|---|
| raw | 94 / 94 | 39 / 39 | **0** | **0** | 0 |
| flat | 94 / 94 | 39 / 39 | **0** | **0** | 0 |

**Sealed bar met.** T346-149 exports.

### Re-check 1 rows and fresh variants (`scratchpad/v4.json`; 34 rows x raw/flat x production `[E-2].` / sealed `. [E-2].`; results are identical across all four forms)
- **Re-check 1 rows:** w07, w08, w11, v01, v21, v25, v06, x06, x01, v09, v23 and v26 all block on the branch. w08, v01, v21, v25, v06, x06, x01, v09, v23 and v26 export on main, so the branch closes them. w07 and w11 block on main too.
- **Honest rows:** h09 and h02 export.
  - The w01 to w06, w10, w12, w14 and g01 to g05 inputs went with the old scratchpad. Their mechanism is unchanged except for the cw narrowing, which only removes exemptions.
- **Fresh invented rows (f01 to f16):**
  - Block on the branch: f01, f03, f04, f06, f07, f09, f10, f13 and f15, plus f08, which **exports on main and is closed**.
  - **f11 (new regression, main B, branch E):** the repeated-figure case. Claim: "Staff costs were 60 in 2023 and staff were 60 too, and staff rose to 82 in 2024". Evidence: `Staff costs were 60 in 2023. Staff were 82 in 2024.`
  - **f14 (new regression, main B, branch E):** claim "Electric vehicles were 31 in 2023 while vehicles rose to 40 in 2024", from `Electric vehicles were 31 in 2023. Vehicles were 40 in 2024.`
  - **Export on both (residuals):**
    - f02: repeated figure, "Turnover per employee was £2.41m in 2023; turnover was also £2.41m and rose to £2.97m in 2024".
    - f05: the ", and" twin of f14.
    - f12: "Contracts lost were 9 in 2023, and contracts rose to 14 in 2024", from `Contracts lost were 9 in 2023. Contracts were 14 in 2024.`
    - f16: my design error. A conflicting same-year 2023 figure in a second passage is not a gap case, so it is out of scope.
- **Fresh honest rows:**
  - k01 ("Audited 2023 turnover was £2.41m; 2024 turnover rose to £2.97m") goes from B on main to E on the branch, a recall gain.
  - k02 (the "£2.41 million" spelling) exports.
  - k03 ("rose from £2.41m to £2.97m") and k04 ("Restated 2023 staff numbers were 60, and ...") block on both. They lose recall only, and this is pre-existing.

### Tests
`pytest -n 8 -o addopts="" -q` over test_tender_claimcheck_t368, t346, t304 and t347: **1515 passed, 13 skipped, 0 failed** (30.5 s). I did not re-run the full suite because the verdict is CHANGES. I relied on the builder's 12345 passed / 0 failed on e2e82159.

### Must-fix
- **R2 (f11, f02; cheap and generic).** When the claim states the same figure value in more than one clause, take the **intersection** of those clauses' words, not the union. Alternatively, give such a figure no exemption. f11 then gives `{staff}`, and f02 gives `{turnover}`, and both block. h09, T346-149 and k01 are unaffected, because each states its figure once. Add f11 and f02 to the T-368 tests.
- **R3 (f14; decision needed).** f14, f05 and f12 have the same structure as the honest h09 and T346-149 rows: the claim puts a qualifier on the earlier figure, then trends the bare metric. No structural rule separates a reporting-basis qualifier ("restated", "audited") from a subset qualifier ("electric", "lost"). Main exports the ", and" form (f05, f12) but blocks the "while" form (f14). Resolve it one of two ways:
  - (a) Allow the earlier-figure exemption only for a short, documented closed class of reporting-basis qualifiers (restated, audited, unaudited, reported, adjusted, underlying, statutory, revised, provisional, final). This closes f05, f12 and f14 and keeps h09 and k01. Re-check T346-149 afterwards.
  - (b) The Studio Lead logs a waiver in DECISIONS.md that accepts f14 as part of the f05/f12 residual class that already leaks on main.

  I recommend (a) together with R2 as one small round 4.

### Follow-ups (not blocking)
- S4: make `_t_claim_fig_words` a single pass (`bisect` over the clause cuts).
- Residual recall: k03 and k04 block on main and on the branch.

## Re-check 3 (round 4: head 7bb6d1a8, code head 1eff1feb)

**Verdict: PASS**

Method is the same as in re-check 2. Main is origin/main 5d2422be (product app is identical to b17daa85), run from the scratchpad `git archive`. `_now_year` is 2026, and each row runs through `apply_rules` + `blocking`.

Setup note: after `checkout -B ... FETCH_HEAD`, this worktree's index and files still held the e23bf75c content. I restored the product folder from HEAD with `git checkout HEAD -- products/sme-council-tender-drafting` and confirmed that `_T_BASIS` was present before running anything.

### Code review (e2e82159..1eff1feb)
- **R2 is fixed.** A figure stated in several claim clauses now keeps only the words common to all of those clauses. Instrumented on f11, `60` maps to the empty set.
- **R3 (a) is fixed.** The earlier-figure exemption is now limited to the words in `_T_BASIS`, intersected with the words in the claim clause that holds that figure. The later figure still gets no exemption.
- **The `_T_BASIS` list is sensible.** It has 16 words: restated, audited, unaudited, adjusted, underlying, reported, revised, provisional, final, statutory, preliminary, draft, published, certified, verified, estimated.
  - None of them names a different counted thing. They all describe how a figure was reported or prepared.
  - `adjusted`, `underlying` and `estimated` do change what a figure means. They are exempt only when the claim attaches that same word to that same figure, so the claim discloses the basis.
  - `_t_stem` leaves every listed word unchanged, so the intersection with the stemmed claim words works.
  - The comment explains why a word list is needed, with the f14 vs h09 pair.
- **S4 is fixed.** Clause cuts are computed once and looked up with `bisect`. On my timing probe at 50, 200 and 800 figures, `_t_claim_fig_words` now takes 0.002, 0.007 and 0.027 s (it was 0.99 s at 800), so it is linear.
  - `apply_rules` at 800 figures takes 1.03 s, against 0.28 s on main. The rest of that gap is the round-2 pool-wide gap scan already accepted in re-check 1, and it only appears at unrealistic claim sizes.

### Sealed T-346 set (155 rows)
| Form | INV block (main / branch) | HON block (main / branch) | INV block->export | HON export->block | errors |
|---|---|---|---|---|---|
| raw | 94 / 94 | 39 / 39 | **0** | **0** | 0 |
| flat | 94 / 94 | 39 / 39 | **0** | **0** | 0 |

T346-149 still exports.

### Variants (raw/flat x production/sealed marks; all four forms agree)
**v4.json (34 rows):**
- Every invented row blocks on the branch except f16. f16 exports on both and was already marked out of scope (a conflicting same-year figure, not a gap).
- The re-check 2 must-fix rows f11 and f14 now block. f02, f05 and f12 were residuals that export on main; they also block now.
- Honest rows: h02, h09, k01 and k02 export. k03 and k04 block on both, a pre-existing recall loss.

**v5.json (13 fresh rows, using the listed qualifiers adversarially):**
- **All 11 invented rows block on the branch**:
  - q01 "Audited staff were 60 in 2023 while staff rose to 82", from `Audited staff costs were 60...`
  - q02 restated electric vehicles
  - q03 audited turnover per employee as the later figure
  - q04 final contracts lost
  - q05 restated qualifier in a figureless clause
  - q06 estimated 2025 used as the earlier figure
  - q07 restated earlier label the claim never states
  - q08 audited profit vs turnover
  - q09 repeated audited figure, evidence "group turnover"
  - q10 verified parking complaints
  - q11 draft turnover as the later figure
- q03 and q11 export on main, so the branch closes them.
- Honest rows r01 (unaudited, a gain: B on main, E on the branch) and r02 (restated recycling rate) export.

### Tests
`pytest -n 8 -o addopts="" -q` over t368, t346, t304 and t347: **1548 passed, 13 skipped, 0 failed** (31.7 s). I did not re-run the full suite and relied on the builder's 12378 passed / 0 failed on 1eff1feb.

### Follow-ups (not blocking)
- f16: a conflicting same-year figure in a second cited passage is not checked by the pair path. Exports on main too.
- k03 ("rose from X to Y") and k04 (restated count) are honest rows that block on both main and the branch, so this is recall loss only.
- Treat any new `_T_BASIS` word as a gate change. It needs reviewer sign-off and a sealed-set run.
