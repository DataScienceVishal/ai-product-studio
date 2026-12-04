# T-333 security gate: `_prior_cmp_conflict` (prior-year comparison claims)

**Verdict: PASS** (no blocking items). Branch `p/sme-council-tender-drafting/T-333` head 7f139392 compared with origin/main 72850ef8 (app code differs only in `app/backend/app/tender/claimcheck.py`, +167 lines; the other changes are the T-333 test file and build note).

## 1. Fail-open risk: PASS

**Structural argument.** The only call site is `_figures_supported` l.1003: `if _prior_cmp_conflict(span, quote): return False`. It is placed after `_year_row_conflict`, and existing code is unchanged. Every caller of `figures_supported` treats False as "not supported":
- `apply_rules` l.3985 gives verdict `unsupported`, which blocks.
- `_clause_backed` l.3461 returns False, so the clause stays `unchecked`, which blocks.

So the new code can only add a block. It cannot turn a main BLOCK into an export.

**Differential tests (apply_rules on both trees; origin/main worktree in scratch).**
- T-317d security probe from the T-317d branch: 0 invented rows flip to export. 7 INV rows flip from export to BLOCK: prior_current_from_prev, prior_previous_year_2_97, rc_same_x_twice, rc_band_col_x, rc2_not_up_from, rc2_down_wrong_dir, rc2_blank_cell_shift.
- My own grid of 1,728 cases. It crosses 16 comparison claims (invented and honest), 18 input mutations and 6 quote shapes. The claims cover: band cell, wrong direction, negated, "two years before" / "year before last", reversed "rose from Y to X", counts, and "higher than". The mutations are: NBSP, U+202F, zero-width space/joiner, Cyrillic `р`/`о`/`а`, fullwidth digits, `**bold**`, backticks, CRLF, " m" scale gap, "million", pipes, upper case, tabs and soft hyphen. The quote shapes are: 2-row table, 3-row table, prose, CRLF rows, NBSP rows and `||` pipes.
- Result: **block to export 0**, export to block 340, exceptions 0.

## 2. Algorithmic cost / ReDoS: PASS (worst 0.43 s, bar < 1 s)

- The new regexes have no nested quantifiers. `_CMP` has a word-start `\b` and a bounded `{0,25}?` gap. The `_PRIOR_CUE`/`_FAR_CUE`/`_YEAR_AFTER` regexes are anchored. `_SCALE_GAP` is linear.
- The loops are bounded: cues are capped at `_COVER_FIG_CAP` (20), quote cells at `_CELL_CAP` (2000, and above that the rule fails closed), and the holder pairs at 200x200.
- Direct `_prior_cmp_conflict` timing on 15 crafted 30 KB spans x 5 quotes took at most **0.093 s** (`not ` x7500 against a 1999-cell quote). The spans included: alpha runs, `a-` runs, Latin/Cyrillic mix, 15k numbers, `up from £1` x3000, digit plus 1000-space runs, NBSP/U+202F runs, `years before` x2500, comma-digit runs and `to` x10000. The 1999-cell quote is just under the cap.
- Full `apply_rules`, branch vs main:
  - worst 0.425 s vs 0.414 s (digit_space / sameQ);
  - many_from 0.087 s vs 0.124 s;
  - neg_lead 0.321 s vs 0.259 s.
- No meaningful regression. The T-317d probe cost table gives a branch worst of 0.236 s, against 0.257 s on main.
- Minor: the prior-cue loop slices `sp[k:]` for every number in the span, and calls `_scale_at` twice. That is O(n^2) bytes copied on a 30 KB span but measured under 0.1 s. It is not blocking.

## 3. Exceptions: PASS

- The only local `except` is in `_val`, for `(ValueError, KeyError)`. It returns None, which skips just the direction check. The adjacency check still runs, so this is no weaker than main.
- Any other exception, for example from `int(k[:4])` or `min()`, propagates out of `apply_rules`. `apply_rules_guarded` (l.4181) then marks every sentence `unchecked`, which blocks.
- No exception is turned into a pass. Fullwidth digits do not raise, because `float`/`int` accept them. The grid raised 0 exceptions.
- Tests: `tests/test_tender_claimcheck_t333.py` plus `t246` give 135 passed, 1 xfailed.

## 4. Secrets, I/O, network: PASS

The diff adds no file, network or subprocess I/O, no logging and no environment reads. A `git diff origin/main HEAD` scan for key and token patterns found 0 hits.

## Non-blocking residual gaps (main exports these too, so they are not regressions; recommend a follow-up board task)

The new rule can be sidestepped where main also exports. The model's normal markdown output can hit the first one, so it is worth closing:

1. **Markdown around the prior figure.** For example `down from **£3.41m** in 2025` or `` down from `£3.41m` ``. The `_CMP` lookahead `(?=£?\d)` does not see past `**` or a backtick, and `strip_marks` keeps them. In the after-figure form, `up from **£3m** the year before` is still caught.
2. **Zero-width or Cf characters and Cyrillic homoglyphs in the cue words.** For example `fr​om`, `dоwn` or `frоm` (Cyrillic о), or `yeаr before` / soft hyphen in `be­fore`. The cue is then missed: the wrong direction (b04), the reversed `rose from` (b09), and the band cell with `the yeаr before` (b01) all export. Suggested fix: run the claim through the existing NFKC / Cf-strip / confusable fold before the cue scan, and fail closed on a span that holds Cf or mixed-script letters next to a figure.
3. **Phrasings outside the vocabulary.** For example `during the previous financial year`, `; the year before it was £3m`, and `£3.82m in 2026 versus £5m in 2025` (`versus` is direction-free). These are known limits listed in the build note.

## Evidence (scratch, not committed)

- Grid script: `/tmp/claude-0/-home-user-ai-product-studio/e7a56e83-af1b-536b-80c2-4d93e4c8ca49/scratchpad/t333/diff.py`. Its outputs are `m.json` and `b.json` in the same folder.
- Cost script: `/tmp/claude-0/-home-user-ai-product-studio/e7a56e83-af1b-536b-80c2-4d93e4c8ca49/scratchpad/t333/cost.py`.
- T-317d probe, pointed at a copy of the T-317d tests: `/tmp/claude-0/-home-user-ai-product-studio/e7a56e83-af1b-536b-80c2-4d93e4c8ca49/scratchpad/probe317d_run.py`.
