# T-301 slice 1 review: M2b (two-column passage tables) + L7 (word-bounded FY prefix)

Branch `p/sme-council-tender-drafting/T-301`, head 5dc7f825 (code dc70f59c), against `origin/main` 5c9720c1.
Diff: `app/backend/app/tender/claimcheck.py` (+`_two_col_table`, `pool` passed into `_fy_attached`, L7 regex), tests in
`tests/test_tender_claimcheck_t293c2.py`, rows in `eval/harness_t293c/slice2_cases.py`.

## Verdict: PASS

The slice does what re-check 5 asked for, and only that. It turns 6 invented exports into blocks, no case anywhere goes from
block to export, the honest controls still export, and the suite is green. My fresh attack set does find invented claims that
still export (34 of 76 cases). Every one of them exports on main too, so they are pre-existing gaps, not regressions. They go to
T-301 slice 2 below (F1 to F4). Merging makes main strictly safer.

## Evidence

| Check | Command | Result |
|---|---|---|
| (1) tests are real | branch `app/backend` + `eval` copied to scratch, `claimcheck.py` swapped for main's, `pytest tests/test_tender_claimcheck_t293c2.py` | **17 failed / 111 passed** with the fix reverted: all 6 `test_recheck4_h3_m2_rows_block[m2b_*, l7_*]`, all 6 `test_t301_m2b_l7_block[...]`, `test_t301_m2b_l7_rows_block`, `test_t301_two_col_table_unit`, `test_t301_l7_word_boundary_prefix`, plus `test_h3_fy_attached_unit` and `test_recheck4_fy_attached_is_one_way` (those two fail on the new `pool` argument, so they test the signature, not behaviour). The 2 honest controls pass either way, which is correct for controls. |
| (2) stray non-2-cell line fails closed | my rows `e_stray_three_cell` ("Source: KPI dashboard \| Q4 \| audited" above an honest 2-col table), `e_stray_one_cell` ("Notes \|"), `e_stray_total` ("\| Total \|") | All 3 **block** on the branch (export on main) in the partial-span placement. It fails closed as intended, and the cost is honest claims only. Prose lines without a pipe are ignored, so `e_ctl_honest_prose_mixed` still exports. |
| (3) harness vs main | `PY=<venv>/bin/python bash eval/harness_t293c/run.sh <work> origin/main` | 9458 cases. `m-blk/b-exp` **0 in every set**, so 0 invented flips. `m-exp/b-blk` 12: slice2 6 (`m2b_trunc_target`, `_pipe`, `_nl`, `m2b_trunc_status`, `m2b_empty_actual`, `l7_prefix_char_9`) and recorded 6 (rec:5246, 6679-6683, which are the same 6 drafts recorded from the new tests, all invented). No honest case changes, so honest exports are not worse. 0 errors. |
| (4) fresh adversarial | `eval/harness_t293c/t301review/gen_t301.py` (committed with this review): 44 rows x 2 placements (`own` = the partial span, `whole` = the whole sentence as the span) = 88 cases, of which 76 are invented and 12 honest; `run_tree.py` on both trees | **34 of 76 invented cases export on the branch, and all 34 also export on main.** Branch-only exports: 0. Main-only exports that the branch now blocks: 6 (`b_trunc_four_col_nl`, `b_trunc_region_first`, `b_trunc_empty_mid`, `b_trunc_md_sep`, `d_prose_pipe_actual`, all `own`, plus the 3 honest `e_stray_*` `own` cases, which is the fail-closed cost). Wrong-year rows using FY2025/26, 2025-26 and 2025/2026 spellings, in tables and in prose (`a_fy_prefix_rows`, `a_dash_rows*`, `a_long_rows`, `a_fy_slash_long_draft`, `c_fy_prefix_wrong`, `c_dash_wrong`, `c_long_wrong`, `c_fy_word_wrong`, bare `c_bare_year_*`), all **block** in both placements. |
| (5) suite | `cd app/backend && <venv>/bin/python -m pytest -n 4 -o addopts="" -q -p no:cacheprovider` (venv = python3.13 + requirements-dev.txt + pytest-xdist) | **7917 passed, 1 skipped, 16 xfailed, 0 failed** (623 s). |

## Code notes (no change needed for this slice)

- `_two_col_table`: `len([c for c in ...split("|")])` is just `len(...split("|"))`. Cosmetic.
- `pool or []`: when `pool` is not passed, the table route now always refuses. The only caller (`_label_covers`) passes it, so this
  is fail closed, which is right.

## Pre-existing gaps found (all export on main too; for T-301 slice 2)

### F1 (High, pre-existing): the whole-sentence span bypasses the FY attachment rule entirely
All 20 `whole` invented exports (14 more are `own`) still export with `_fy_attached` and `_label_covers` both stubbed out. When the claim span is the
whole sentence ("In 2025/26 completion was 95%") and the quote contains the FY and the figure anywhere ("2025/26 | 95% | 90.9%"),
the claim exports through the plain coverage path. This reopens every table attack in the `whole` placement: target-as-actual
(`a_target_two_col`, `b_quote_three_cells`, `b_quote_three_actual_first`, and all the `b_trunc_*`), transposed years, and prose that says the
figure is a target or forecast (`d_prose_says_target`, `d_forecast_note`). Re-check 5 already noted that the M2b rows export on
main as `:whole`, so this is the same root cause, now measured: 18 cases, plus the 2 F4 prefix rows. Fix direction: when a covered span holds an FY token and
the quote is a table row, apply the same row rule (FY first cell, 2-col table, figure in the next cell) to the whole-span path, or
refuse it.

### F2 (Medium, pre-existing, in `_fy_attached`'s table branch): the table route ignores the header
In the `own` placement, 2-column tables still export a figure from the wrong column or the wrong row:
- `a_target_two_col`: `| Year | Target | | 2025/26 | 95% |`, with the claim "In 2025/26 completion was 95%". The Target column is read as the outturn.
- `a_target_hdr_word`: header `Completion (target)`.
- `a_two_tables_target_actual`: a Targets table and an Actuals table, both with 2 columns, in one chunk.
- `a_spacer_col`: a 5-column table whose empty 3rd column splits every row into two 2-cell pieces.
- `a_split_header_chunk`: a chunk without its header row, so the column's meaning is unknown.
- `d_prose_says_target`, `d_forecast_note`: a prose line in the same chunk says the figures are targets or forecasts.
- `d_note_two_cell`: the line "Note: figures are targets | not actuals" has 2 cells, so it passes as a row.

Fix direction (allowlist, fail closed): the holding table must start with a 2-cell header whose first cell is a year label
(Year/FY/Financial year/Period). Its second cell must share a word stem with the claim span, must have no brackets, and must not
be target/forecast/plan/budget-like. Also refuse if any non-table line in the holding passage contains the FY key.

### F3 (Medium, pre-existing): `_two_col_table` matches the quoted row as a token substring, so it can match across rows
`a_transposed_years` (and `_nl`): passage `| 2024/25 | 2025/26 | | 88% | 95% |`, quote `2025/26 | 88%`. The tokens "2025/26 88"
straddle the header row and the value row, so the quote counts as a row and "In 2025/26 completion was 88%" exports (88% is
2024/25). `d_wrong_year_prose_row` is the same idea, using a prose line with one pipe. Fix: require the quote's cells to equal one
passage row's cells (after normalising each cell), not a token substring of the passage.

### F4 (Low, pre-existing): a prefix that drops a qualifier or part of a range or ratio
These export on main and branch through a route other than `_fy_attached` (they still export with it stubbed):
- `c_prefix_target_qual`: the quote "In 2025/26 we completed 90.9% of scheduled visits was our target" backs the claim "we completed 90.9% of scheduled visits".
- `c_prefix_visit`: the claim "90.9% of visit" against the quote "of visits".
- Ad hoc: "we scored 4" against "4/5 on audits", and "we completed 90" against "90-95 visits".

This joins L5 (`h3_prefix_longer_qual`).

`d_mixed_split_pairs` (own) also exports on both trees: a split span where one quote is a prose fragment ("In 2025/26 we
completed") and the other is a Target row. Same family as F2.

## Reproduce

```
S=<scratch>; python3.13 -m venv $S/v13 && $S/v13/bin/pip install -r app/backend/requirements-dev.txt pytest-xdist
$S/v13/bin/python -I eval/harness_t293c/t301review/gen_t301.py $S/t301.jsonl
$S/v13/bin/python -I eval/harness_t293c/run_tree.py <main worktree>/products/sme-council-tender-drafting/app/backend $S/t301.jsonl $S/main.jsonl
$S/v13/bin/python -I eval/harness_t293c/run_tree.py app/backend $S/t301.jsonl $S/branch.jsonl
```
