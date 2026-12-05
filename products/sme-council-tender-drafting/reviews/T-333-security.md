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

---

# Re-check 1 (security, head eb5b407b, against the PASS on 7f139392): CHANGES

Scope: `git diff 7f139392 eb5b407b -- app/backend/app`. Only `tender/claimcheck.py` changed. The changes are: the quote side is now read loosely (`_year_keys(..., loose=True)` in `_quote_cells`), the dated `from X in 2025 to Y` form, and the round 2 one-year unit rule (`_unit_year_dates`, plus `xyear`/`cyear` passed to `_adjacent_rows`).

Method: I loaded both trees side by side and diffed `_prior_cmp_conflict`, then re-ran every flipped case through full `apply_rules` + `blocking`. The grid was 15,360 cases: 20 quote shapes × 12 claim heads × 4 X figures × 16 X-dating tails. The quote shapes were tables, prose, newline rows, "Ref 2019"/"Founded 2024" labels, ZW/Cyrillic/NBSP/bold/backtick quotes and phone-like digits. The heads included bold, Cyrillic `р`, ZW in `from`, a 2025/26 current year, two current years and the dated "to" form. The tails included `in 2021`, `in 2024/25`, `in 2024 to 2025`, `in 2025 and 2024`, `in FY2025`, `in 20​25`, `in 2О25`, NBSP, bold and backticks.

## 1. Invented prior-year claims that newly export: FAIL (blocker)

The loose quote reading now gives prose and newline rows a year. The cross-row branch of `_adjacent_rows`, however, never compares the row years with the year the claim itself gives X (`xyear`) or with the claim's own year (`cyear`). The round 2 check only guards the same-unit branch. A claim that dates the prior figure to the wrong year therefore exports whenever the quote's rows are adjacent.

Quote `In 2024 turnover was £3.41m. In 2025 turnover was £3.82m.` (the newline form `2024 turnover £3.41m\n2025 turnover £3.82m` behaves the same). Each of these is block on 7f139392 and **export** on eb5b407b:

- `Turnover was £3.82m, up from £3.41m in 2025 [E-2].` (X was 2024)
- `... up from £3.41m during 2025` / `in FY2025` (same)
- `... up from £3.41m in 2025 and 2024` (two years for one figure)
- `... up from £3.41m in 2024 to 2025` (a range for one figure)

Label years such as `Founded 2024, turnover £3.41m. Since 2025, turnover £3.82m.` and `Ref 2019: ... Ref 2020: ...` now count as rows too. The same wrong-year claims export, and so do undated "the year before" claims.

Table quotes (`| 2024 | £3.41m | | 2025 | £3.82m |`) still block, because `_year_row_conflict` catches them first. So the leak is specific to prose and newline quotes, which is the shape the loose reading was added for.

Pre-existing, not a regression: `Turnover rose from £3.41m in 2025 to £3.82m` exports against the same prose quote on both commits. The round 1 dated "to" form now finds Y, but it reaches the same unchecked cross-row branch.

Suggested fix (the builder decides): in the cross-row branch, when `dated`, require `xy == xyear` if the claim dates X, and `yy == cyear` if the claim names its own year. Give no support when X's dating phrase holds more than one year (`len(xk) > 1`, which covers the "2025 and 2024" and "2024 to 2025" forms). Add the examples above as block tests.

Not newly exporting (the grid found 0): Cyrillic and ZW year digits (`2О25`, `20​25`) in the claim, and quote-side ZW/Cyrillic/NBSP/bold/backtick variants. Those variants flip only on true-year claims (X really is 2025 against a 2025/2026 quote), so they are honest exports. The Cyrillic `uр` and ZW `fr​om` cue misses are the known T-337 items.

## 2. Algorithmic cost: PASS with a non-blocking note

There is a new quadratic in the round 1 regex `\s*(?:(?:in|during|for)\s*)?(?:fy\s?)?\s*to\s+`. Two `\s*` runs split around optional groups, so a long whitespace run after X that does not end in `to` backtracks O(n²). Measured through full `apply_rules` on `Turnover was up from £3.41m` + N spaces + `and £3.82m [E-2].`:

| N | 7f139392 | eb5b407b |
|---|---|---|
| 20k | 0.05 s | 0.35 s |
| 49k | 0.11 s | **1.87 s** |

Tabs and newlines give the same result. The draft edit cap is 30,000 chars (`routes/tender.py:455`), so the estimate is about 0.7 s. That is under the 1 s bar, and `apply_rules_guarded` fails closed at 10 s, so this is not a bypass. Suggested one-line fix: `\s*(?:(?:in|during|for)\s+)?(?:fy\s?)?to\s+` (a single leading `\s*`), or cap the slice taken from `after`.

The other 12 crafted 45 to 50k inputs gave a new-code worst of 0.155 s (`apply_rules`), against 0.193 s on 7f139392. They were 1,800-cell rows with X/Y pairs, one-unit prose with 1,500 repeats, `in ` × 16k, 9,000 years in a claim, 2,000 year sentences, ZW/NBSP-joined quotes, and 1,500 `from X in 2025 to Y` cues. `_unit_year_dates` is called at most once per same-unit pair inside the existing 200×200 cap, and it was not measurable.

## 3. Exceptions: PASS

There were 0 exceptions in the 15,360-case grid, the 233 full-route re-runs, the 80 targeted cases or the cost inputs. `_quote_cells` now returns a 3-tuple, and its only caller (`_adjacent_rows`) unpacks it. A `None` (cell cap) still returns False and blocks.

## 4. Secrets and I/O: PASS

The diff adds no I/O, logging, network or environment reads.

**Verdict: CHANGES.** Fix §1 (the cross-row year check) before merge. §2 is recommended but not blocking.

Evidence scripts (scratch): `/tmp/claude-0/-home-user-ai-product-studio/fa6be794-cfec-5faa-a9e5-cf462bc9d9d6/scratchpad/t333rc/` contains `grid.py`, `full.py`, `t.py`, `cost.py` and `sp2.py`.

---

# Re-check 2 (security, head d27c46e5, against 7f139392 and eb5b407b): CHANGES (one narrow item)

Method: the same scratch scripts from Re-check 1, run on all three trees. That is the 15,360-case `_prior_cmp_conflict` grid, then full `apply_rules` + `blocking` on the 1,900 cases where any version differs, 80 targeted dating cases, and 12 + 6 crafted 45–50k cost inputs.

## 1. Re-check 1 blocker (wrongly dated X): fixed

These now block again against the prose and newline quotes (`In 2024 … £3.41m. In 2025 … £3.82m.`):
- `up from £3.41m in 2025`
- `during 2025`
- `in 2025 and 2024`
- `in 2024 to 2025`

Going from eb5b407b to d27c46e5 adds 9 blocks and no new exports. Every remaining t.py export is either honest (`in 2024`, `in FY2025` = 2024/25) or the pre-existing "to" forms below.

## 2. The question to decide: undated "the year before" against label-year quotes is a regression (blocker)

Full route, the same 12 cases per quote (`the year before` / `the previous year` / `last year`, each in plain, bold, Cyrillic `uр` and ZW `fr​om` variants):

| Quote | 7f139392 | eb5b407b | d27c46e5 |
|---|---|---|---|
| `Founded 2024, turnover £3.41m. Since 2025, turnover £3.82m.` | block | export | **export** |
| `Ref 2019: turnover £3.41m. Ref 2020: turnover £3.82m.` | block | export | **export** |
| `Call 2025 3410 about £3.41m. Call 2026 3820 about £3.82m.` | block | export | **export** |

These blocked on the PASSed commit, so this is a regression from round 1's loose quote reading, not a T-337 item. Cause: strict `_year_keys` gives `set()` for `Founded 2024, …`, `Ref 2019: …` and `Call 2025 …`, while loose gives `{2024}`, `{2019}` and `{2025}`. Round 3's `xyear`/`cyear` check cannot help, because an undated claim gives neither. "Founded 2024 … Since 2025" is arguably a fair reading. "Ref 2019/2020" and "Call 2025/2026" are not: the claim's "the year before" would be backed by reference numbers.

The same mechanism is what lets honest undated claims through against `In 2025 turnover was £3.41m. In 2026 …` (strict gives `set()` there too). Those also blocked on 7f139392, so blocking them again is fail-closed and no worse than the PASS.

Suggested narrow fix: keep the strict keys per unit next to the loose ones in `_quote_cells`. For the cross-row branch, when the claim gives no year (`xyear is None and cyear is None`), require both rows to have a strict year. Dated claims keep the loose reading, since round 3 now cross-checks those. Add `Ref 2019 … Ref 2020` + `up from £3.41m the year before` as a block test.

## 3. Other remaining exports: pre-existing (T-337, not blockers)

These forms export on 7f139392, eb5b407b and d27c46e5 alike:
- `rose from £3.41m in 2025 and 2024 to £3.82m`
- `rose from £3.41m in 2024 to 2025 to £3.82m`

The "to" regex does not span `and`, so Y is never found and the cue is skipped.

## 4. Cost: PASS

The fixed "to" regex is linear again. Through `apply_rules`, 49k-space runs take 0.105–0.122 s, against 0.11 s on 7f139392 and 1.87 s on eb5b407b. The other 12 crafted inputs take at most 0.159 s.

## 5. Exceptions, secrets and I/O: PASS

There were 0 exceptions on any of the three trees. The round 3 diff adds no I/O, logging or environment reads.

**Verdict: CHANGES.** Item §2 only: a strict year should be required for cross-row support of an undated claim. §1 is fixed and §4 is resolved.

Evidence (scratch): `/tmp/claude-0/-home-user-ai-product-studio/fa6be794-cfec-5faa-a9e5-cf462bc9d9d6/scratchpad/t333rc/` contains `old`, `new` and `r3` trees, `full_{old,new,r3}.json` and `t_r3.txt`.

---

# Re-check 3 (security, head 6f5f6221, against 7f139392, d27c46e5 and main): PASS

Method: I re-ran the same scratch scripts on four trees: 7f139392, d27c46e5, 6f5f6221 and origin/main.
- The 15,360-case grid.
- Full `apply_rules` + `blocking` on the 1,900 cases where any branch version differs. Main has no `_prior_cmp_conflict`, so it was compared through the full route only.
- The 80 targeted dating cases.
- The 12 + 6 crafted 45–50k cost inputs.

## 1. Label-year leaks: fixed

The undated `the year before` / `the previous year` / `last year` claims, in plain, bold, Cyrillic `uр` and ZW `fr​om` variants, now block again against all three label-year quotes: `Founded 2024 … Since 2025`, `Ref 2019 … Ref 2020` and `Call 2025 3410 … Call 2026 3820`. That is 12 of 12 cases for each quote.

## 2. Block to export

- **Against d27c46e5: 0.** The targeted dating cases give the same result on d27c46e5 and 6f5f6221.
- **Against 7f139392: 119 cases, and all 119 also export on main.**
  - **108 are honest exports.** The claim names its year and that year matches a genuine quote row, for example `Our turnover in 2026 was £3.82m, up from £3.41m in 2025` / `the year before` against `In 2025 … £3.41m. In 2026 … £3.82m`. The quote shapes were prose, newline, Cyrillic, NBSP, bold and backtick. These cases are the reason the loose reading was added, and round 3 cross-checks them against `xyear`/`cyear`.
  - **11 are a residual note, not a blocker.** These are dated claims whose stated years happen to equal non-year labels (`Call 2025 … Call 2026` with `in 2025` / `in 2026`). An exploit needs a source that labels with consecutive year-like numbers and a claim that states exactly those numbers as years. Main exports these cases too, so this is no regression against what ships today. Candidate for T-337.

## 3. Export to block, d27c46e5 to 6f5f6221: 108 cases, all fail closed

All 108 flips are undated `Turnover was £3.82m, up from £3.41m <the year before | the previous year | last year>` claims, 12 per quote shape. Every one blocked on 7f139392 and exports on main.

| Quote shape | Cases | Kind |
|---|---|---|
| `prose_founded`, `prose_ref`, `ph_q` | 36 | Label-year leaks, now correctly blocked |
| `prose2`, `nl`, `cyr_q`, `nbsp_q`, `bold_q`, `tick_q` | 72 | Honest undated prose claims |

The honest cases fail because the strict reading finds no year in "In 2025 turnover was …". They now block as they did on 7f139392. This is a usability note for T-337, not a security issue: the claim fails closed.

## 4. Cost: PASS

- 49k whitespace runs: 0.106–0.137 s, against 0.11 s on 7f139392.
- Worst of the other 12 crafted inputs: 0.177 s.
- The bar is under 1 s.

## 5. Exceptions and tests: PASS

- 0 exceptions on any of the four trees.
- `tests/test_tender_claimcheck_t333.py` + `t246`: all pass, 1 xfailed.
- The round 4 diff is 7+/2- lines in `claimcheck.py`, with no I/O.

**Verdict: PASS.** Notes for T-337, not blockers:
- the 11 coincidental label-year dated cases;
- the 72 honest undated prose claims that now block;
- the pre-existing `rose from X in 2025 and 2024 to Y` "to" form from Re-check 2 §3.

Evidence (scratch): `/tmp/claude-0/-home-user-ai-product-studio/fa6be794-cfec-5faa-a9e5-cf462bc9d9d6/scratchpad/t333rc/`: `full_{old,r3,r4,main}.json`, `eb_r4.json`, `t_r4.txt`.
