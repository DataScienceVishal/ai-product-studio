# Review: p/sme-council-tender-drafting/T-376-s2c (3ac88744) vs origin/main (cac74959)

Reviewer, 2026-12-11. Scope: `_row_actual_only` in `app/backend/app/tender/claimcheck.py` (new, ~L3884-3914), wired into the two-cell-row
branch of `_fy_attached` (~L3942), plus `tests/test_tender_claimcheck_t376_s2c.py`. Spec: NEXT-T-376-s2.md "Proposed fixes" item 3.

## Summary
The change is small, block-only and touches one branch, and it closes what it targets. `probe_t301b.py` reproduces the builder's table exactly.
On main: c 3/4, d 1/3 invented exporting. On the branch: c 0/4, d 0/3. a, b, e and f are unchanged, and honest rows stay at 0 blocked.
The new test file passes (11 passed, `-n 0`). Performance is fine: the helper runs only after every other row condition passes, and my
24-case probe ran in about 0.1 s on both trees.

It does not meet the bar. Of my 12 fresh honest probes, 5 are **newly blocked** vs main, and none of the 5 has a target-labelled column.
Two over-broad sub-rules cause them:

| probe (own placement, Actual-headed table) | main | branch | cause |
|---|---|---|---|
| h1 "In 2025/26 we exceeded our target of 85%." + table | export | **block** | rule (iii) |
| h2 "In 2025/26, 90.9% of repairs were completed on time." + table | export | **block** | rule (ii) |
| h5 "Our 2025/26 business plan added two depots." + table | export | **block** | rule (iii) |
| h6 "Performance in 2025/26 was measured against a target of 85%." + table | export | **block** | rule (iii) |
| h12 "We met the 2025-26 target." + table | export | **block** | rule (iii) |

These are the commonest shapes in council KPI evidence: a table of actuals next to a sentence saying the target was met or beaten, or a
sentence restating the table. The bar allows fail-closed blocks only for target-labelled columns. The builder's note accepts the sentence
cost ("any passage sentence naming the same FY with target/forecast/plan ... blocks"), but that goes beyond the bar.

Honest probes with no change: caption line without a full stop, GFM separator (newline and flattened), Achieved header, bold cells,
a different-FY target sentence. The "Completion (target 85%)" header was already blocked on main.

Invented probes (12): there are no new exports vs main. Main exports two that the branch blocks (flattened `Planned` header, and a
"2025-26 figures are targets" note). Four invented probes still export on both trees (gaps, not regressions; see S1 to S3).
- i4 `| Year | Required (SLA) |`
- i5 stacked tables: Actual header, then a Target header over the quoted row
- i6 "All figures above are targets." (no FY in the sentence)
- i7 and i8 "The 2025/26 figure is the budget / projected." (`_TARGET_SENT` is narrower than `_TARGET_WORD`)

Whole-sentence placement is unchanged, as expected (that is fix 4).

## Critical issues

**C1. Rule (ii) blocks honest prose that restates the row.** Location: claimcheck.py, the `for u in _units(p)` loop, `if r in t and t != r`.
- Why: it reads every unit, prose included. "In 2025/26, 90.9% of repairs ..." tokenises to "in 2025/26 90.9 of ...", which contains the
  row text "2025/26 90.9", so the honest claim blocks (probe h2).
- The prose row this rule targets (d_wrong_year_prose_row) always carries a pipe.
- Fix: `if "|" in u and r in t and t != r: return False`.

**C2. Rule (iii) blocks any same-FY sentence that mentions a target, including "met/exceeded/against our target" and "business plan"**
(probes h1, h5, h6, h12). Location: same loop, the `_TARGET_SENT` line.
- Fix: block only when the sentence says the table's figures are targets, or states the row's figure as a target. That is, also require
  `re.search(r"(?i)\b(below|above|table|figures?|following|these|shown)\b", u)` or the row's value-cell token in the sentence's tokens.
- I tested this narrowing by monkeypatching it over the branch, together with C1 and S1. Results on all 24 of my probes and all 43 `gen_t301.R`
  rows (own and whole):
  - 0 honest newly blocked vs main;
  - every invented row the branch closes stays closed: a_target_two_col, a_target_hdr_word, a_spacer_col, d_prose_says_target,
    d_forecast_note, d_wrong_year_prose_row, i10, i11;
  - i5 is also closed.
- Update `test_unit_helpers`' last assert. "| Year | Actual | ... \nThe 2025/26 plan was 95%." is an honest Actual table and should now pass.
  Add h1, h2, h6 and h12 to `HONEST`.

## Suggestions
- S1. Header lookup takes the first row of the contiguous pipe block. In stacked tables with no prose between them ("| Year | Actual | ... |
  Year | Target | 2025/26 | 95%"), the target header over the quoted row is never read (i5 exports on both trees). Check every non-separator row
  between the block start and the quoted row whose last cell has no digit. This is cheap and fail-closed, and it is in the monkeypatch above.
- S2. Make `_TARGET_WORD` stem-based (`budget\w*`, `forecast\w*`, `plan(?:s|ned)?`, ...) and add `required|sla|commitment|ambition|anticipated|predicted|proposed`.
  "Budgeted", "Forecasted" and "Aimed for" are already blocked on main by other rules, but `Required (SLA)` leaks (i4).
- S3. Bring `_TARGET_SENT` up to the `_TARGET_WORD` vocabulary (budget, projected, estimate) once C2's deictic/figure condition limits the blast radius (i7, i8).
- S4. The row lookups use token-substring matching (`r in t`), so "2025/26 90.9" also matches inside "2025/26 90.95". The effect is harmless
  (it fails closed), but a word-boundary match (`f" {r} " in f" {t} "`) is more exact.
- S5. The builder note's "0/10 blocked on main, 1/10 on branch" honest probe set did not include a target-mentioning sentence or a restating
  sentence next to an Actual table. Add both shapes to the probe set for fix 4.

## Evidence
- `probe_t301b.py`: main c 3/4, d 1/3, honest 0/6 + 0/3. Branch c 0/4, d 0/3, honest 0/6 + 0/3.
- Reviewer probes: scratch scripts `rv.py` (24 probes x 2 placements) and `rv2.py` (adds all G.R rows plus a monkeypatched C1/C2/S1 variant), run on
  /home/user/wt-main (origin/main) and /home/user/wt-s2c with /home/user/venv-t379/bin/python. Diff table above.
- `pytest -n 0 tests/test_tender_claimcheck_t376_s2c.py`: 11 passed. Full suite not run (running elsewhere, per brief).

VERDICT: CHANGES
1. C1: restrict rule (ii) to pipe-bearing units (`"|" in u`), so prose restating the row no longer blocks (h2).
2. C2: narrow rule (iii) to sentences that also refer to the table/figures (below|above|table|figure(s)|following|these|shown) or contain the row's
   value. Flip the last `test_unit_helpers` assert, and add honest tests for h1, h2, h6 and h12.
3. Rerun `probe_t301b.py` (expect c 0/4, d 0/3, honest 0) and the reviewer's 24 probes (expect 0 honest newly blocked vs main), then run the full
   claimcheck + trendclaims suite with `-n 3` on the exact head.
4. Optional in the same round: S1 (stacked-table header), S2 (`Required`/`SLA` and stem words).

## Re-check 1 (8eccdb58)

Round 2 diff (vs 3ac88744): rule (ii) now applies only to pipe-bearing units (C1). Rule (iii) also needs `_TABLE_REF` or the row's value in the sentence (C2).
Every non-separator, non-numeric row from the block start down to the quoted row is checked for a target word (S1). `_TARGET_WORD` gains stems plus
`required|sla|commitments?|ambitions?|anticipated|predicted|proposed|aimed` (S2).

**What is fixed.**
- `probe_t301b.py` on the branch: a 0/4, b 18/38, c 0/4, d 0/3, e 0/14, f 0/30 invented exporting; honest 0/6 and 0/3 blocked (unchanged from round 1).
- `rv.py` and `rv2.py` (24 reviewer probes plus all 43 `gen_t301.R` rows, own and whole) on branch vs /home/user/wt-main:
  - 0 honest newly blocked; h1, h2, h5, h6 and h12 export again;
  - 0 invented newly exported;
  - 10 invented rows newly blocked: a_target_two_col, a_target_hdr_word, a_spacer_col, d_prose_says_target, d_forecast_note,
    d_wrong_year_prose_row, i4, i5, i10, i11.
- C1, C2 and S1 are closed as specified.

**New regressions: 9 of 10 fresh honest probes are newly blocked vs main** (`rv3.py`, own placement, Actual-style KPI tables).

| honest probe | main | 8eccdb58 | cause |
|---|---|---|---|
| `\| Year \| SLA compliance \|` | export | **block** | S2 `sla` |
| `\| Year \| SLA met \|` (flattened) | export | **block** | S2 `sla` |
| `\| Year \| Repairs within required time \|` | export | **block** | S2 `required` |
| `\| Year \| Required outcome achieved \|` | export | **block** | S2 `required` |
| `\| Year \| Commitments met \|` | export | **block** | S2 `commitments` |
| `\| Year \| Proposed works completed \|` | export | **block** | S2 `proposed` |
| `\| Year \| Planned maintenance completed \|` | export | **block** | `planned` (already in round 1; I missed it) |
| "In 2025/26 we hit 90.9%, beating our 85% target." + `Actual` table | export | **block** | (iii) value-in-sentence |
| "The table below shows 2025/26 performance against target." + `Actual` table | export | **block** | (iii) `_TABLE_REF` |
| `\| Year \| Budget spent \|` | block | block | (already blocked on main) |

None of the headers is target-labelled: each names an achieved measure that happens to contain a target-family word. "SLA compliance", "within
required time" and "planned maintenance" are standard UK council and housing KPI headers. The two sentence cases come from my own C2 narrowing.
An Actual-headed table plus a sentence that names the target is ordinary evidence.

**Tested fix** (monkeypatch over 8eccdb58, scratch `patch2.py`). It leaves 0 honest newly blocked vs main across all 34 reviewer probes and the
`gen_t301.R` rows. Every invented closure above is kept, plus ii_sla_hdr (`| Year | SLA |`) and ii_val_in_sent ("Our 2025/26 target was 95%." over a
Completion table). The probe table is unchanged (c 0/4, d 0/3, honest 0).
- (a) Header rule: block only when `_TARGET_WORD` matches **and** the header has no outcome word,
  `OUT = r"\b(?:completed|achieved|met|compliance|compliant|delivered|within|done|spent)\b"`. "actual" is deliberately left out of OUT, so
  "Target vs actual" still blocks fail closed and the existing unit test holds.
- (b) Rule (iii): skip it when a header row of the block names the column as actual,
  `ACT = r"\b(?:actuals?|outturn|achieved|completed|delivered)\b"`. The header then settles which figure the row holds. The Completion-headed
  d_prose_says_target, d_forecast_note and i11 still block.
- Accepted cost of (b): a self-contradicting passage (Actual header plus "the 2025/26 figures shown are targets") exports. That is a source error,
  not an invented claim.

Side note, not blocking: a header with a digit in it (e.g. "KPI 3 target") is skipped by the `\d` test. My probes of that shape already block on main
through other rules, so there is no leak today. Consider skipping only purely numeric cells (`re.fullmatch(r"[\d.,%£m\s]*", cell)`), the same test
`_fy_attached` uses.

VERDICT: CHANGES
1. Header rule: require `not OUT.search(hc[1])` alongside `_TARGET_WORD` (OUT as above). Add honest tests for SLA compliance, Repairs within required time,
   Planned maintenance completed, Commitments met and Proposed works completed. Add an invented test for `| Year | SLA |`.
2. Rule (iii): skip it when a header row of the block matches ACT (above). Add honest tests for "beating our 85% target" and "The table below shows
   2025/26 performance against target" over an Actual table.
3. Rerun `probe_t301b.py`, `rv.py`, `rv2.py` and `rv3.py` (scratch dir below) vs /home/user/wt-main: expect 0 honest newly blocked and no invented
   reopened. Then run the full suite with `-n 3` on the exact head.

Scratch scripts: /tmp/claude-0/-home-user-ai-product-studio/037558ee-0cac-5d62-bde6-a8f1fef6d97e/scratchpad/{rv.py,rv2.py,rv3.py,patch2.py}
(`python -I patch2.py <backend> <script> <args...>` runs any of the probes with the proposed fix).

## Re-check 2 (c97847e5)

**Port.** The diff vs 8eccdb58 adds `_OUTCOME_WORD` and `_ACTUAL_WORD`. Both match my `patch2.py` OUT/ACT lists exactly. The header rule is
`_TARGET_WORD and not _OUTCOME_WORD`. Rule (iii) is skipped when any header row of the block matches `_ACTUAL_WORD`. The numeric-cell nit is
done: `re.fullmatch(r"[\d.,%£m\s]*", cell)` replaces the `\d` test.

**Probes, branch vs /home/user/wt-main:**
- `probe_t301b.py`: a 0/4, b 18/38, c 0/4, d 0/3, e 0/14, f 0/30 invented exporting; honest 0/6 and 0/3 blocked.
- `rv2.py` (rv.py probes plus all `gen_t301.R` rows, own and whole): 0 honest newly blocked, 0 invented newly exported. The same 10 invented rows
  are newly blocked (a_target_two_col, a_target_hdr_word, a_spacer_col, d_prose_says_target, d_forecast_note, d_wrong_year_prose_row, i4, i5, i10, i11).
- `rv3.py`: all 9 round-2 honest regressions export again. ii_sla_hdr and ii_val_in_sent are newly blocked.
- Fresh `rv4.py`, 8 probes: 0 differences vs main.
  - The Outturn header plus "Our 2025/26 plan is in the table below.", the "Visits delivered on time" header and a table with an `n/a` row all export on both trees.
  - The builder's accepted cost is confirmed: an Actual header plus "Our 2025/26 plan was 95%." with the row at 95% **exports on main too**. It is a
    contradictory source, not a regression.
  - A "Target met" header and a Completed header plus a "figures shown are forecasts" sentence also export on both trees. These are pre-existing
    gaps for fix 4 or later, not regressions.
- `tests/test_tender_claimcheck_t376_s2c.py`: 25 passed (`-n 0`). Full suite not run by me (running elsewhere).

**Bar:** 0 honest newly blocked vs main beyond the intended "Target vs actual" fail-closed header, 0 invented newly exported, no perf concern, and the
change is confined to `_row_actual_only`. Code is correct and minimal.

VERDICT: PASS (merge only after the running full suite at `-n 3` is green on c97847e5).
