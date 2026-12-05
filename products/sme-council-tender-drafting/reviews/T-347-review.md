# T-347 review: trend pair must share the claim's metric and be past

Branch `p/sme-council-tender-drafting/T-347` at 0e12c68f, against origin/main 351e4043. Reviewer: `reviewer` (independent re-run; the builder's numbers were not trusted).

## Verdict: CHANGES

The target rows block and no row goes block->export, so the change only tightens, as required. But the new future-word test reads the metric's own label.
As a result, honest council rows ("Planning applications", "Scheduled collections", "Project pipeline", "Targets met") now block, even when the quote states the
rise outright. This is a council product, so that matters. Also, the metric binding accepts one shared word, so close variants of m04 and the other-label shape still
export.

## Evidence (all commands re-run by the reviewer)

| Check | Command | Result |
|---|---|---|
| T-304-r1 attack set | `python3 -I reviews/T-304-r1-attack.py <backend>` on a main worktree and the branch, JSON diffed | 145 rows. main 140 blocked, branch 144. Block->export: **0**. Export->block: m04 (INV), f03 (INV), r3x-24 (INV), r2-20 (EDGE). Only export left: p08 (HON). Matches the build note. |
| T-293e attack set | same, `reviews/T-293e-attack.py` | 187 rows. main 173, branch 173, **0 flips** either way. |
| New tests | `pytest tests/test_tender_claimcheck_t347.py` | branch 19 passed. The same file on main: 16 failed, 3 passed. |
| Claimcheck suites | `pytest tests/ -k claimcheck -n 8` on branch | 7871 passed, 28 skipped, 50 xfailed, 0 failed (233 s). The full suite was not re-run here because it needs Postgres. |
| Fresh variants | `reviews/T-347-variants.py` (reviewer-written, 25 attack + 10 honest) | See below. |
| Honest council rows and timing | `reviews/T-347-honest-perf.py` | 5/5 honest rows newly block. All timings are below 0.2 s. |
| by-year and clock | `reviews/T-347-byyear-clock.py` (patches `cc.time.gmtime`) | See critical issue 3. |

### Fresh variants (B = block, E = export)

The three groups below are other-sentence metric, plan/future wording, and other-label colon form.

**Other-sentence metric: 5 of 8 block on the branch, 0 of 8 on main**
- Leaks (E on the branch):
  - "Repairs reported were 610 in 2023. Repairs completed were 820 in 2024."
  - "Resolution time was 4.2 days in 2023. Response time was 3.1 days in 2024."
  - "Recycled tonnage was 4,000 in 2023. Waste tonnage was 3,100 in 2024."
- All three share one word with the claim's metric (repairs, time, tonnage). `_t_metric_bound` accepts any single shared stem.

**Plan/future: 7 of 9 block on the branch, 3 of 9 on main**
- Leaks:
  - "Recycling should reach 60% in 2027 from 45% in 2023." ("should" is not in the list, and there is no future-year check without "by").
  - "Sites: 9 in 2023, rising to 14 by 2027 under our growth strategy." This exports through the older "quote says it itself" route at the top of
    `_trend_unbacked`, which `_t_future` never sees. That route was not touched by this change, but it is the same f03 shape.

**Other-label colon form: 7 of 8 block on the branch, 0 of 8 on main**
- Leak: "Missed collections - 4,000 (2023). Collections - 5,400 (2024)." This is the same one-shared-word problem.

**Honest: 10 of 10 have the same result on main and the branch** (8 export, and 2 already blocked on main). So the builder's own honest forms are safe.

## Critical issues

### 1. Future words match the metric label, so honest council rows block
`claimcheck.py:3206` (`_T_FUT`), used at `:3241` over the whole clause span, which includes the label.

`_T_FUT` contains noun senses: plan(ning), target(s), budget(s), pipeline, scheduled, goals, outlook. In a council tender these are everyday metric names. On the
branch they now block. Main exports all five of these:
- "Planning applications decided 2023: 950; 2024: 1,200."
- "Planning applications decided **rose from 950 in 2023 to 1,200 in 2024**." The quote states the trend outright, and it still blocks.
- "Scheduled collections 2023: 4,000; 2024: 5,400."
- "Project pipeline value 2023: £2.2m; 2024: £3.1m."
- "Targets met 2023: 12; 2024: 18."

None of these are in either attack set. Attack-set HON rows r3h-02 and r3h-04 test the same words in tables, where the new rule does not apply, so the sets did not
catch this. Every honest "planning" metric in a council bid becomes a manual fix.

**Fix:** before running `_T_FUT`, remove from the span the words that appear in the claim's own metric (`metric`, or the stems in `want`). Also add these five rows
as HON tests. Optionally, require a verb or marker reading for the noun-ambiguous words ("plan to", "target of", "budgeted", "pipeline of").

### 2. Metric binding accepts any one shared word
`claimcheck.py:3267`: `return any(_t_stem(w) in want for w in ws)`.

"Repairs reported" backs "Repairs completed". "Resolution time" backs "Response time". "Missed collections" backs "Collections". These are the m04 and r3x-24 shapes
with a common head noun. The build note says "fresh variants of any metric fall out of it", but 4 of 16 fresh other-metric variants still export.

**Fix:** require every claim metric word's stem to appear in the earlier clause, not just one. Also treat a non-filler qualifier in the earlier clause that is
absent from the claim ("missed", "reported", "recycled") as a different metric. Add the four leaks above as tests.

### 3. "by <year>" is treated as future even for past years; the clock matters only in a corner
`claimcheck.py:3249`: `if y >= time.gmtime().tm_year or not others or y > max(others)`.

Because of `y > max(others)`, any "by <year>" later than the other year in the span counts as future, including past years. So "Turnover: £2.41m in 2023; £2.97m by
2024." and "Turnover 2023: £2.41m; 2024: £2.97m (by 2024 year end)." now block on the branch (main exports both), although 2024 is in the past (today is
2026-12-05).

The clock branch only decides when y <= max(others). With the clock patched, the same span ("... by 2026 in the 2027 accounts") returns True for 2025 and 2026 and
False for 2027 and 2030. So the result is non-deterministic across years for the same stored draft. The new tests do not depend on the clock: every PLAN row has
"by Y" with Y greater than the other year.

**Fix:** decide by-year as `y >= current_year` (or "later than the claim's own year"), not "later than the other years". Pass the year in as a parameter (`now_year`)
so tests can pin it. Add a test for a past "by 2024".

## Suggestions
- Add "should", "could", "may", "might" (when they come before a figure or "reach") to the future vocabulary, or add a check that a plain "in <year>" is at or after
  the current year for prose pairs. Two of the reviewer's plan variants depend on this.
- The "quote says it itself" route (`_trend_unbacked`, first `continue`) ignores plan wording ("rising to 14 by 2027 under our growth strategy"). Consider
  applying `_t_future` there as well, in a follow-up task.
- `mw = [w for w in _t_words(...)]` at `:3342` is a no-op list comprehension. Use `_t_words(...)` directly.
- `_t_clause_span` and `_t_metric_bound` duplicate the clause-cut logic. Factor it into one helper.
- `str.find` locates the first occurrence of a figure. If the same figure text appears twice in a unit, the clause tested may not be the one paired. Since this
  fails closed (it only removes backings), it is acceptable, but add a comment saying so.

## Performance
- No catastrophic backtracking. `_T_FUT`, `_T_BYYEAR` and `_T_CLAUSE` are linear alternations.
- Timings, main vs branch:

| Input | main | branch |
|---|---|---|
| 5,000 spaces between the pair | 0.028 s | 0.019 s |
| 5,000 spaces in the claim | 0.017 s | 0.020 s |
| 3 × 5,000 spaces inside "by ... the end of ... fy" | 0.077 s | 0.077 s |
| 2,500 ", and" clause cuts | 0.090 s | 0.106 s |
| 400 figures in one unit | 0.142 s | 0.153 s |
| 400 units | 0.192 s | 0.192 s |

- Every case is under the 1 s bar.
- There is per-pair rescanning (`finditer` over the unit for each candidate pair). It stays bounded by the existing 50-holder and 400-cell caps.

## Security
No new input surfaces, no I/O and no secrets. The change only runs regexes over text that is already folded.
