# T-344 review: folded cue scan and "to"-figure direction fallback (prior-year comparison check)

Branch `p/sme-council-tender-drafting/T-344` (head 55810b24, code 7c49e034) against main e9adc798. Reviewer: reviewer agent, 2026-12-05.

**Verdict: CHANGES** (one medium issue: the direction fallback newly blocks honest plain-text claims. The folded reading is fine).

## Summary

- `_fold_text` plus the extra folded reading in `_prior_cmp_conflict` is correct and safe. It only adds an OR, it is linear, and it closes the bold, backtick, underscore, ZW, soft-hyphen, fullwidth, math-bold and Cyrillic/Greek leaks. I found no honest row that it newly blocks.
- The "tighten only" property holds by construction. The only new returns are `return True`, and the raw reading still runs first. I found no row that blocks on main and exports on the branch.
- The `_TO_FIG` direction fallback breaks the "no honest plain-text over-block" part of the bar. It takes **any** "to <number>" in the next 160 chars as Y, and it parses the scale loosely. Six honest plain-text rows export on main and block on the branch (rows below). The builder's grid did not catch them because it only uses money templates in which the first "to" is always Y.

## Evidence

Tests (py3.13 venv `/tmp/claude-0/venv`, local Postgres 16, in a separate worktree of the branch):
- `pytest -q -o addopts="" tests/test_tender_claimcheck_t344.py`: **54 passed** on the branch. With the same file copied into a main worktree: **20 failed, 34 passed**, which confirms these are leaks on main.
- `pytest -q -o addopts="" -n 4 tests/ -k claimcheck` on the branch: **7583 passed, 50 xfailed, 0 failed** (235 s).
- I did not rerun the full suite. The builder reports 9806 passed / 0 failed on 7c49e034.

My probe goes through the full `apply_rules` + `blocking` route and also reports `_prior_cmp_conflict` (pcc) directly. I ran it on a main worktree and on a branch worktree.

### Honest plain-text rows newly blocked (export on main, BLOCK on branch, pcc False -> True)

| # | claim | quote |
|---|---|---|
| H1 | `Headcount fell from 45 in fiscal 2024 to 38 key staff [E-2].` | `\| 2024 \| 45 \| \| 2025 \| 38 \|` |
| H2 | `Headcount fell from 45 (FY2024) to 38 key workers (FY2025) [E-2].` | `\| FY2024 \| 45 \| \| FY2025 \| 38 \|` |
| H3 | `Headcount fell from 45 in fiscal 2024 to 38 members of staff [E-2].` | same as H1 |
| H4 | `Headcount fell from 45 in fiscal 2024 to 38 managers and staff [E-2].` | same as H1 |
| H5 | `Turnover rose from £3.41m in fiscal 2024, while costs were cut to £1.2m [E-2].` | `\| 2024 \| £3.41m \| £1.5m \| \| 2025 \| £3.82m \| £1.2m \|` |
| H6 | `Turnover rose from £3.41m in fiscal 2024, and we cut overheads to £0.6m [E-2].` (also `... and staff costs fell to £0.6m`) | `\| 2024 \| £3.41m \| £0.9m \| \| 2025 \| £3.82m \| £0.6m \|` |

The control `Headcount fell from 45 in fiscal 2024 to 38 [E-2].` exports on both, which isolates the cause to the word after the figure.

## Critical issues

### C1 (medium): `_TO_FIG` reads a scale out of the next word, and it reads the wrong "to"
`app/backend/app/tender/claimcheck.py`, `_TO_FIG` (line 3081) and its use in `_prior_cmp_conflict1` (lines 3056-3065).

1. **Unbounded scale suffix.** The `f` group ends `%?\s?(?:million|billion|bn|m|k)?` with no `\b`, and then `_val` (also unbounded) scales it. So "38 members" and "38 managers" read as 38,000,000, and "38 key" reads as 38,000 (`_val("38 key") == 38000.0`, `_val("38 members") == 38000000.0`). The direction check then fails a true "fell" (H1-H4). The rest of the module already avoids this: `_scale_at` and `_fig_text` require `\b`, and they refuse a bare `m`/spaced `k` on unpriced numbers (T-243/T-246).
   **Fix:** use `_TO_FIG` only to find the position of the first digit. Then take `n2 = _NUM.match(s, pos)` and `f2 = _fig_text(s, n2)`, exactly as the main `am` path does. That also gives the unit test for free.
2. **Wrong "to".** The prefix `^[^;!?]*?\bto` crosses commas, "and/while" clauses and even sentence ends: `[^;!?]` includes ".", so `Turnover rose from £3.41m in fiscal 2024. Our margin fell to £0.6m` gives pcc True. Any later "cut to / fell to / to invest" figure of another metric becomes Y (H5, H6). The build note calls the window "the same clause", but the regex does not enforce that.
   **Fix:** restrict the prefix to the dating residue the fallback is meant for. After `_strip_years`, allow only something like `(?:\s|[(),]|in|during|for|the|fiscal|financial|year|fy|restated)*` before `\bto\s+`. That still covers every DIR_ATTACKS shape ("(FY2024) to", "fiscal 2024 to", "in FY2024, to", "in the 2024/25 financial year to", "in FY24/25 (restated) to"), with "to reach/around" kept by the modifier group. At minimum, stop the prefix at `.(?!\d)`, `, (and|while|but|whereas)` and at any digit.
3. **Tests to add:** H1-H6 as honest controls that must export. Keep the existing DIR_ATTACKS, which must still block.

## Suggestions (non-blocking; all of these also export on main, so they are residual leaks, not regressions)

- **S1: obfuscations the fold still misses.** These export on both main and the branch against `| 2024 | £3.41m | | 2025 | £3.82m |`:
  - Armenian o `dօwn` and small-capital o `dᴏwn`. The `_HOMOGLYPH` table is an allowlist.
  - Combining grapheme joiner `d͏own` and combining low line `d̲own`. These are category Mn, not Cf. After NFKC you can drop Mn safely, because precomposed accents survive NFKC as single code points.
  - Hangul filler `downㅤfrom`.
  - HTML emphasis `<b>£3.41m</b>`, markdown link `[£3.41m](#x)` and escaped `\£3.41m`.

  Cheap wins: drop Mn after NFKC, add U+3164/U+115F/U+2800 to the strip set, and strip `</?(b|strong|em|i|u|code)>`, `\\` and `[..](..)` to their text. Consider the Unicode confusables skeleton (TR39) for the letters in the cue words instead of a hand table.
- **S2:** `A11 "Turnover rose from £3.82m (FY2024), thanks to 12 new contracts, to £3.41m (FY2025)"` blocks today, but only through another rule. The fallback takes the bare "12" and then gives up on unit mismatch rather than looking at the next "to". After C1's prefix restriction, this row should be checked again.
- **S3:** the swapped-years-without-direction-conflict leak `rose from £3.41m fiscal 2025 to £3.82m fiscal 2024` still exports, as the build note says. Keep it on the board with item B.
- **S4 (perf, fine):** at 20k repetitions the to-flood takes 0.13 s (main 0.08 s), the cue-flood 0.34 s (main 0.12 s) and the fold-flood 0.03 s. Growth is linear, with no backtracking blowup: `_TO_FIG` is anchored with `^`, runs on a 160-char slice and its modifier alternation is unambiguous. The fallback calls `_strip_years(sp[end:])` on the whole remainder per cue, which repeats the `after` computation. Slice before stripping, or reuse `after`. That costs at most `_COVER_FIG_CAP` x n.
- **S5:** folding runs a second full `_prior_cmp_conflict1` (including `_quote_cells`) whenever the quote contains `*`/`_`, which covers most markdown-table quotes. That is acceptable, but note the cost doubling in the docstring.

## Bar check

| bar | result |
|---|---|
| tighten only (nothing that blocks on main exports here) | PASS (structural; 0 flips across my probe and the builder's 2,720-row grid; claimcheck suite green) |
| no over-block of honest plain-text claims | **FAIL** (H1-H6, through the `_TO_FIG` fallback) |
| performance-safe | PASS (linear; worst probe 0.34 s at 20k repetitions) |

## Re-check 1 (round 1: code e47038f4, head 67e884e3)

**Verdict: PASS.** C1 is fixed. The bar (tighten only, no honest plain-text over-block, linear time) is met.

What changed:
- `_TO_FIG` is now `match`-anchored. Before "to" it allows only dating leftovers: whitespace, `(),`, a year token, and the words in/during/for/the/fiscal/financial/year/fy/restated.
- The figure is now read with `_NUM.match` + `_fig_text`, so scale words need a word boundary.
- A new fold-expansion guard makes `_prior_cmp_conflict` return True when folding makes the claim longer than `2*len+16`.

None of the regex alternatives can match the same text (whitespace/punctuation vs digits vs whole words), so the engine cannot backtrack catastrophically.

Evidence (separate detached worktrees of main e9adc798 and of origin 67e884e3):
- `pytest -q -o addopts="" -n 4 tests/ -k claimcheck`: **7592 passed, 50 xfailed, 0 failed**. This includes the 63 tests in `test_tender_claimcheck_t344.py`, of which 9 are new: H1-H6, two variants, a control, and the guard test.
- New probe of 19 rows, run on main and on the branch:
  - The six C1 honest rows, plus "enough to invest £0.6m", plus a cross-sentence "Costs fell to £0.6m": all now pcc False. Each one is the same on main and the branch (export/export, or block/block where another rule blocks on main too).
  - Honest plain rows newly blocked: **0**. The honest rows that block on both main and the branch ("in the year to March 2024 to", "2024/25 financial year to", "2024–25 to", "to 1,500 m²") block because of other rules, not this change. They are not regressions.
  - Block-on-main to export-on-branch flips: **0**.
  - Attacks newly blocked: fiscal swap, (FY2024) swap, "to reach", and bold + fiscal. These went from export to BLOCK, with pcc True.
  - Attacks still blocked by other rules on both: "FY ending", "financial year ended March 2024 to", "thanks to 12 new contracts, to".
- Timing: five hostile shapes together (a flood of dating words before "to", a "(FY2024) to" flood, a cue flood, a "㎡" fold-expansion flood, and an "in in in" flood). At n=2,000: 0.15 s on the branch (0.08 s on main). At n=20,000: 2.31 s on the branch (1.68 s on main). Scaling is near-linear and in step with main. There is no regex blowup. The new guard returns True straight away for the expansion flood.
- Guard against honest text: a claim with "1,200m²" and "½" does not trigger it (pcc False). Characters that more than double the text under NFKC do not occur in honest claim text, so failing closed is acceptable.

Still open (not blockers, and the same on main): the S1 fold gaps (Armenian/small-capital letters, Mn marks, Hangul filler, HTML emphasis, markdown links), item B, and the S3 swapped-years leak with no "in".
