# T-376 slice 2: diagnosis only (no product code changed)

Measured on main 8832cd0e-ish (branch p/sme-council-tender-drafting/T-376-s2), `claimcheck.py` 5275 lines, 0.9 s per run.

## Probe (rerun)
    cd products/sme-council-tender-drafting
    /home/user/venv-t379/bin/python eval/harness_t293c/probe_t301b.py app/backend v    # per-row EXPORT/block, then summary table
    /home/user/venv-t379/bin/python eval/harness_t293c/probe_t301b.py app/backend      # summary only
Rows: `eval/harness_t293c/t301review/gen_t301.py` (R list, placements own/whole), `slice2_cases.py`. Debug print of a row's draft/quote/passage:
a 10-line script over `gen_t301.R` + `gen_t301.case(*r, "own"|"whole")` (see probe).

## Current counts (invented rows still exporting / total invented; honest blocked)
| item | now | was (a639 diagnosis) | honest blocked |
|---|---|---|---|
| a | 0/4 | 2/4 | 0 |
| b (whole-span placement) | 18/38 | 18/38 | 0/6 |
| c | 3/4 | 3/4 | 0 |
| d | 3/3 | 3/3 | 0 |
| e | 0/14 | 8/14 | 0/3 |
| f (15 VOCAB_ONLY rows x p3,p5) | 30/30 | 30/30 | n/a |
a and e are already closed on main; b, c, d, f unchanged. The b/c/d "own" rows are the same rows as b "whole" (c 3 + d 3 are also in b's 18).

## Causes
All three table items share one route: the FY of a sentence is declared "covered" by `_fy_attached` (claimcheck.py:3884), whose
two-cell-row branch (3897-3903) reads cells from the QUOTE only and calls `_two_col_table` (3870) which checks only cell COUNTS.
- **c** (`a_target_two_col`, `a_target_hdr_word`, `d_prose_says_target`): `_two_col_table` never looks at the header cell meaning. Passages
  `| Year | Target | ...`, `| Year | Completion (target) |`, and a prose sentence "Our 2025/26 targets are below" next to a plain table all count as a result column.
- **d** (`a_transposed_years` +_nl, `d_wrong_year_prose_row`):
  - transposed: passage `| 2024/25 | 2025/26 | | 88% | 95% |`, quote `2025/26 | 88%`. `match_tokens` drops pipes, so the quote is a token run across the
    header row and the value row. `_units` (489) / `_ROW_SPLIT` (434) give units `['| 2024/25 | 2025/26 ', ' 88% | 95% |']`, none holds the fragment, so
    `quote_scope` (494-506) falls back to the whole passage (line ~503 `elif f in ...(p)`), and `_two_col_table` sees only 2-cell rows. Honest-looking, wrong.
  - prose row: `Completion for 2025/26 | 88% was the 2024/25 outturn` is one unit that holds the quote; the quote's own cells look like a 2-cell row, but the
    passage unit is prose with extra words after the pipe.
- **b** (18 rows, `whole` placement only): when the span itself holds the FY, `_figures_supported` (1198) checks only `_fy_unscoped` (1032, called at 1222):
  "the FY is somewhere in the quote or its row/sentence". It never asks that the FY is ATTACHED to the claimed figure/column. In the `own` placement the
  FY sits in the draft outside the span and goes through `_label_covers` (3908) -> `_fy_attached` (strict), which blocks 3-cell rows, spacer/split headers,
  truncated rows. The `whole` placement skips that strict test, so every shape the own path already blocks (three_cells, trunc_*, spacer_col,
  split_header_chunk, prefix_target_qual, forecast_note, note_two_cell, prose_pipe_actual, plus the c and d rows) exports. Also `c_prefix_visit`
  (span "visit" vs passage "visits", prefix/truncation) is b-only.
- **f**: not a table rule. `_rule_opinion_sentence` (4521) / `_opinion_words_ok` (4501) pass any uncited sentence whose words are all in the
  `OPINION_VOCAB` bag (4474), widened in T-293b with money, your, them, team, make, good, job, do, right, well. "We make money.", "We are your team.",
  "Your team values our work." are bag-of-words passes with no shape check (the `_FF_SHAPES` frames are applied only on the fact_free path, ~4540-4620).

## Proposed fixes, in order (smallest invented-leak win first). All block-only; measure honest flips with the harness before commit.
1. **f, 30 rows, tiny, vocab only.** Remove third-party/second-person/money words from the `_rule_opinion_sentence` path: refuse the sentence when it holds
   `your|them|their|money|team` (or any of "make/do ... for"), keeping the `OPINION_VOCAB` itself for model-listed opinions. Risk: honest T-293b opinion rows
   ("We want the money to do some good", "We do the work well") become gaps (a recall loss, not an invented leak). Rerun the T-293b opinion tests; expect
   some honest rows to need a `_FF_SHAPES` frame instead. Smallest per-row win (30 of 54 leaking rows).
2. **d (transposed), 2 rows, small.** In `_fy_attached` row branch require the quote's pipe run to be held by ONE `_units(p)` unit of a pool passage
   (same test `quote_scope` uses, without the whole-passage fallback). A quote that straddles a row break is refused. Risk: an honest quote that spans
   header+row ("Year | Actual | 2025/26 | 90.9%"): blocked, fail closed; none in the 6 honest rows.
3. **c + d prose row, 3 rows, small.** In `_two_col_table` (3870) read the header row (first row of the holding table): block when cell 2 matches
   `target|forecast|budget|plan(ned)?|projected|estimate|goal|aim|expected|benchmark`, and when the unit holding the quote has words besides the two cells (cell equality).
   Also block when a passage sentence holding the same FY says target/forecast/plan. Risk: an honest table headed "Target vs actual" quoting the actual
   column, or "Plan" used in a sentence about a different metric: blocked, fail closed.
4. **b, whole placement, 18 rows (covers most of c, d).** In `_figures_supported` after the `_fy_unscoped` call (line 1222) add `_fy_span_unattached`: for each FY in
   the span with a pipe quote, require the same `_fy_attached` attach test (prose "in FY ..." directly before the claim text, or a strict 2-cell row from fixes 2/3) to
   hold in some quote. Largest win, largest honest risk: 3+-column honest tables ("Year | Target | Actual" quoting the actual cell) block unless the
   attach test also accepts a quote whose row is a full row of an N-col table with a non-target header over that cell. Do it last, run the 6 honest b rows
   and the full T-301b honest set (`tests/test_tender_claimcheck_t301b*.py`) first.

## Not done
No code changed, no tests run beyond the probe. Honest-row risk above is reasoned from the 6 honest b rows the probe holds; it needs fresh honest paraphrase probes.

## Item f round 2 (run 1a4d hand-off)
Item f built (0c6d383a): f probe 30/30 -> 0/30 invented exporting, a-e unchanged. Reviewer CHANGES (reviews/T-376-s2-f-review.md, e06394cc):
1. claimcheck.py ~4525: `do the (work|job) (right|well)` in _OPINION_SHAPE_REFUSE blocks honest "We do the work well." / "We do the job right." on the model-labelled path (bar is 0). Recommended: option (a), move that clause to the rule-path regex only; if harness rows then export on the model path, close them with a narrower shape (a second clause after right/well).
2. Widen money pattern to `make (the |good |some )?money` ("We make the money." still exports on model path).
3. Add both as tests; rerun f probe + reviewer's 23 honest / 18 invented probes (both paths, branch vs main); reviewer re-check 1; full suite -n 3 on exact head (none completed on this branch yet; the 0c6d383a run was stopped at hand-off); merge.
Accepted cost: 3/23 rule-only honest them/money sentences block (fail closed).
Then items d-transposed, c + d-prose, b (see above).

## Status (run 2f52, 2026-12-11T06:50Z)
- Item f: DONE, merged b8d2ba01 (round 2 option (a), reviewer re-check 1 PASS).
- Fix 2 (d transposed): DONE, merged 55ee2f62 (`_row_in_one_unit`; d 3/3 -> 1/3).
- Next: fix 3 (c + d_wrong_year_prose_row), then fix 4 (b). Run full suites in a whole-repo `git worktree`, not a product-only `git archive` (eval ledger reads state/QUESTIONS.md).

## Status (run cbee, 2026-12-11T08:12Z)
- Fix 3 (c + d_wrong_year_prose_row): DONE, merged 21765cc4 (`_row_actual_only` in `_fy_attached` two-cell-row branch; 3 rounds, reviewer re-check 2 PASS, full suite exit 0 on c97847e5). Probe: c 0/4, d 0/3, others unchanged, honest 0.
- Rules: target-family header blocks only without an outcome word (completed/achieved/met/compliance/within/...; "actual" is not one); prose units with extra words only when piped; target-sentence rule only when it points at the table/figures or holds the row value, and skipped under an Actual/Outturn/Completed header.
- Gaps (export on main too): "Target met" header; Completed header + "figures shown are forecasts"; budget/projected sentences; target sentence with no FY; Actual header + "plan was <row value>".
- Next: fix 4 (b, whole placement, 18 rows). Reviewer probe scripts were in a scratchpad (lost); the probe cases are summarised in reviews/T-376-s2c-review.md.

## Fix 4 build (run 6d57)
Branch p/sme-council-tender-drafting/T-376-s2b. Not merged.
- Change (claimcheck.py): `_fy_span_unattached` called in `_figures_supported` right after `_fy_unscoped`; helpers `_whole_row_ok`, `_data_cells`, `_t376b_cells`. For each FY of the span that the quote holds as the FIRST cell of a quoted row, some quote row must be: FY alone in cell 1, the cells holding the span's figures are "claimed"; the row is one `_units` unit and equals a whole passage row (no prose/cell after it); a header row (nearest non-data row above, same cell count) exists and no header over a claimed cell is a target/forecast/plan word without an outcome word; a stray non-table line above the header is tolerated (any count); no piped line or sentence calls the figures target/forecast/plan (same rules as `_row_actual_only`, now also for N>=3 columns: "Year | Target | Actual" quoting the actual cell passes, the target cell blocks). Pipe quotes only; a FY in a column header (transposed tables) is left to the existing column checks.
- Probe before -> after (invented exporting / honest blocked): b 18/38 -> 3/38, honest 0/6 -> 0/6; a 0/4, c 0/4, d 0/3, e 0/14, f 0/30 unchanged, honest 0 everywhere.
- Rows remaining: `a_split_header_chunk` (headerless `| 2025/26 | 95% | | 2024/25 | 93% |`, identical to the honest headerless rows of T-338/T-350b, which must export, so cannot be told apart); `c_prefix_visit`, `c_prefix_target_qual` (prose quotes, no pipe; need a prose rule: span cut mid-word, quote tail "was our target").
- Honest probes: eval/harness_t293c/t301review/slice2b_honest.py (12 fresh whole-placement paraphrases: 2-col, md table, 3-col actual/target/status, 4-col, prose, FY prefix, trailing Source row). 0/12 blocked on branch and on main 1528f6c8. Plus the 10 s2c honest rows replayed in whole placement: 0 blocked.
- Tests: app/backend/tests/test_tender_claimcheck_t376b.py (45). Targeted run (t301/t376/claimcheck/t293*/t304/t350*/t352/t365/t338/t321/t291): no failures.
- Accepted costs (fail closed): headerless 3+ column quotes block; a 3-col row whose claimed figure equals the Target cell's figure blocks; a first-cell-FY row with target sentence naming the same FY and the figures blocks unless an Actual-type header is present. Mistake caught on the way: a first draft required a header for 2-cell rows and broke 18 T-338/T-350b honest rows; fixed by allowing headerless 2-cell tables.
