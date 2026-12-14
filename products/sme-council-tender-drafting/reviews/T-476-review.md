# T-476 review: T-305 leftovers S1-S5 (claimcheck.py)

Branch `p/sme-council-tender-drafting/T-476`, head c40591be, merge base = origin/main ce4941aa. Reviewer: reviewer agent, 2026-12-14.

**Verdict: CHANGES.** S1, S2 and S3 are clean refactors. S4 is not "block more only": it moves 4352 of 147840 fuzz placements from block to export (main blocks, the branch exports).

## Summary

| Item | Result |
|---|---|
| S1 hoist `_claim_sign_class` (l.1497) | OK, same behaviour |
| S2 `sign`/`tsign` under `if cls:` | OK |
| S3 `t302_block` / `t305_block` (l.819-824) | OK, same truth table. One `_signed_cell_class` call per figure now, where main could make two |
| S4 narrow minus set in `_bare_cell` (l.2094) | **Regression**: block -> export, see C1 |
| S5 / grid tests | Meaningful, and they match main (the t476 file passes on the main tree: 290 passed, 2 xfailed). They miss the C1 shape |

## Evidence

- `reviews/T-305-probe.py`, main vs branch: byte-identical. 375 rows, 750 placements, block->export 0, new blocks 0, still export 278. This matches the build note.
- `reviews/T-302-probe.py`: byte-identical. 116 rows, 232 placements, 0 / 0, still export 14.
- My own fuzz, `reviews/T-476-probe/fz1.py`: 60 claims (4 minus signs + "minus", with and without a reference code, at the end of the sentence or before a noun) x 37 cells (8 minus-likes and "+", leading, trailing, spaced, % and "6" forms) x 8 table shapes x 2 quotes, in placements A and B. 73920 rows, 147840 placements. **main-block -> branch-export = 4352**, new blocks 0. Every one of them has a U+2012, U+2010, U+FE63 or U+FF0D cell and a claim that names `REF-0042`.
- Minimal repro, `reviews/T-476-probe/min.py`, placement B, claim `REF-0042 changed by -30 [E-2].`:

  | cell (Change or Staff column) | main | branch |
  |---|---|---|
  | `-30`, `−30` (U+2212), `30` | blocks | blocks |
  | `‒30` (U+2012), `－30` (U+FF0D) | blocks | **exports** |

  The branch now exports with an exotic dash where it still blocks the same claim against a plain hyphen. That holds even under a Staff column for a "changed by" claim.

## Critical issues

### C1. S4 turns blocks into exports in `_counts_ok_in` (claimcheck.py l.2094, with l.1554-1586)

**Why.** The build note and the T-305 S4 note both treat `_bare_cell` as a pure pass path. It is one in `_missing_in_context` (l.1490). In `_counts_ok_in` it is not:

```python
if _bare_cell(m, src):
    weak = weak or not _ref_row_fit(...)   # signed figure: _ref_row_fit is always False -> weak = True
    continue
...
_, cr, _ = _near_words(s, m)
if not cr:
    continue                                # no weak flag set
...
return not (skipped_ref and weak)
```

On main, the wide `_MINUS_CH` set makes `_bare_cell` True for a `‒30` cell. `_ref_row_fit` only accepts unsigned figures, so `weak` is set, and with a skipped reference code the count test fails closed. On the branch, `_bare_cell` is False. A claim figure with no word after it ("changed by -30.") then `continue`s without setting `weak`, and the claim exports. This breaks the task's hard constraint: S4 may only block more, never export more.

**Fix.** Drop S4 and keep `_MINUS_CH` in `_bare_cell`, which is main's behaviour. Keep S2's `if cls:` structure, and replace the S4 comment with one that says why the wide set is the fail-closed choice here: it feeds the `weak` flag in `_counts_ok_in`. Any later narrowing has to mark such a figure weak in `_counts_ok_in` first.

### C2. The grid did not catch C1 (tests/test_tender_claimcheck_t476.py)

**Why.** Every grid claim lacks a reference code, so it never reaches the `skipped_ref and weak` path. The grid gave the builder false confidence ("identical on the final tree with the narrow set").

**Fix.** Add a reference-code claim row to the grid, e.g. `REF-0042 changed by {s}30 [E-2].` against the same cells, pinned to main (all block). With C1 unfixed, that test must fail on the branch.

## Suggestions (non-blocking)

- S3: the walrus `c :=` inside the dict comprehension leaks `c` into `_signed_cells_only`'s scope, and keying by `id(x)` is only safe because `allx` keeps the matches alive. A list in parallel with `allx` (`is_other = [...]`, then `zip`) or a small helper is clearer.
- `test_sign_grid_rules`: in the "minus claim vs plus cell" clause, `csign != "minus"` is redundant (`"minus"` is never in `READ_AS_SIGN`). Pairs with an unreadable claim minus (`‒30` claim vs `30` cell) export on main and the branch alike. That is a known gap worth one strict xfail, so that it is written down.
- The 2 new strict xfails are the right convention for S5 known limits.

## Tests (exact head c40591be, local Postgres 16, `-n 4 -o addopts=""`, 4 cores)

- Branch full suite: **1 failed, 14451 passed, 73 skipped, 39 xfailed** (697 s). The failure is `test_tender_claimcheck_t346.py::test_slice_b_adversarial_inputs_scale_linearly[words-then-open]`, a ratio-of-microseconds timing assertion (0.00149 s vs 9 x 0.000154 s). It is unrelated to this diff. The builder's `t321 ...30kb...[up 5 ]` failure did **not** recur here (2.24 s).
- Main full suite, same command and load: 14162 passed, 0 failed (679 s). `[up 5 ]` took **2.70 s** against the 3.0 s limit, so the flake exists on main too.
- Isolated A/B, `reviews/T-476-probe/bench.py`: 5 runs per unit, main/branch interleaved twice. Medians for `up 5`: main 2.042 / 2.005 s, branch 1.982 / 1.995 s. `minus 30` and `staff 3` are also equal within noise. **The branch is not slower on that path.** The 3.0 s limit has only about 1.5x headroom over a quiet run, so both t321 and t346 are pre-existing load flakes. They deserve a separate task (relative or CPU-time budgets), not a fix here.

## To pass

1. Revert the S4 set to `_MINUS_CH` (C1). Re-run `T-476-probe/fz1.py` on main and the branch: block->export must be 0.
2. Add the reference-code grid row (C2).

## Re-check 1 (branch head 4798812a, main 73fb7163)

**Verdict: PASS**

| Item | Result |
|---|---|
| C1 (S4 narrowed minus set) | **Resolved.** `_bare_cell` is now code-identical to main; the only diff in the function body is the new 4-line comment |
| C2 (grid missed ref-code claims) | **Resolved.** 264-row ref-code grid added; it catches the C1 mutant (96 failures) |
| Comment accuracy | Accurate: `_counts_ok_in` (l.1554-1556) uses `_bare_cell` to set `weak` for ref-code claims; the 4,352/147,840 figure matches my original fuzz |
| S1-S3 | Still behaviour-neutral (probes byte-identical below). S2 is now written as `if cls else ""` inline, same values as main |
| New issues | None |

### Evidence

- Function diff: `diff <(main _bare_cell) <(branch _bare_cell)` shows only the added comment lines (`sg = ("[" + _MINUS_CH + "]") if cls == "-" else r"\+"`, `sign`/`tsign` empty when `cls` is empty, as on main).
- `reviews/T-476-probe/fz1.py`, run from `app/backend` on both trees: 73,920 rows each, **byte-identical** (sha256 `75a519a7...821ed` on both). So block->export = 0 and new blocks = 0 across 147,840 placements (was 4,352 block->export).
- `reviews/T-305-probe.py`: 375 rows, byte-identical main vs branch. `reviews/T-302-probe.py`: 116 rows, byte-identical.
- `tests/test_tender_claimcheck_t476.py` on the branch (`TEST_DATABASE_URL=.../tender_test_rev`): **555 passed, 2 xfailed** (55 s).
- All claimcheck tests on the branch (`pytest -n 8 -o addopts="" tests/ -k claimcheck`): **11,174 passed, 59 skipped, 32 xfailed, 0 failed** (364 s). Full suite not re-run here; the lead has one in progress.
- Mutation check: copied the product dir to a scratch dir, re-applied the narrowed set `r"[-−–—]"` in `_bare_cell`, ran the same file: **96 failures, all in `test_ref_code_claims_block_against_minus_cells`, 0 elsewhere**. That matches the lead's figure and shows the new rows pin C1 (U+2012/U+2010/U+FE63/U+FF0D cells x 4 claim signs x 3 claims x 2 headers = 96).

### Notes (non-blocking, carried over)

- The previous suggestions still stand (S3 walrus/`id(x)` keying; one strict xfail for an unreadable claim minus such as `‒30` vs a `30` cell). Neither blocks merge.
- The t321 / t346 timing flakes remain a separate task, as noted above.
