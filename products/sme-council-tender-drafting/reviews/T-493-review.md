# Review: p/sme-council-tender-drafting/T-493 (eb304147)

Reviewer: reviewer agent, 2026-12-15. Diff: `git diff origin/main...origin/p/sme-council-tender-drafting/T-493`, without state/ files. Changed: `app/backend/app/tender/claimcheck.py` (+49/-5), `tests/test_tender_claimcheck_t493.py` (new), one row moved in `tests/test_tender_claimcheck_t490c.py`, TESTPLAN.md, T-493-build.md.

## Verdict: PASS

## Summary
This branch closes C-1 (stacked scale words) and C-3 (unread unit words) from the T-492 review, plus B-492-2 (more spellings in the extra-figure check). It also reads "millions", "billions" and "thousands" as plural scale words, for pound figures only. I compared main and the branch on two exhaustive spelling grids: **164,666 claim/evidence pairs, 0 invented-figure exports on the branch** (main has 17,815), 0 exceptions, and **0 honest pairs that export on main but block on the branch** (736 more honest pairs now export: 480 in grid A, 256 in grid B). Repeated runs of the targeted tests (different orders, hash seeds and xdist counts) were all green. The "thousands" vs "250k" failure could not be reproduced, and the changed code has no order-dependent state (see 4). Nothing blocks the merge. Some unread words outside the narrow set still let an invented figure export, as they do on main (F-1).

## Evidence

### 5. Test run (scratchpad worktree at eb304147, scratchpad venv, `requirements-dev.txt`)
- `pytest -o addopts="" -q -p no:randomly -n 8 tests -k "claimcheck or tender"` (from app/backend): **14,557 passed, 72 skipped, 55 xfailed, 0 failed, 0 errors** in 8m20s.
  - My first attempt errored at setup on every DB test (14,617 errors) because the local Postgres cluster was down. I started it and gave the local `studio` test role CREATEDB, which conftest needs. This was an environment issue, not the branch.
- Targeted files t493 + t490c + t492 (310 tests), 12 runs: hash seeds 7919..47514 and 5..44444, pytest-randomly on (seeds 11, 222, 3333, 44444, 5, 66 and two unseeded runs) and off, `-n` 0/2/3/4/8. **310 passed in all 12 runs.**
- `test_narrow_and_read_plurals_export` (holds the reported `£250 thousands-£250k` row) on its own, 20 times: 11 passed in every run.

### 1. Stacked words and unique tokens
- `_unreadable_end` applies only when the figure is a pound figure, not a percentage, and is followed by either (a) a read scale word plus another scale-like word, or (b) a word from `_UNREAD`. It then takes in any further `_STACK` words. Every `_STACK` alternative is non-empty, so the `while` loop always advances, runs in linear time and cannot spin.
- The token is `f"{d}?{n}"`, where `d` holds only digits and dots and `n` comes from a module-level `itertools.count()`. Other tokens never contain "?", and the "?" splits the token into (d, n) unambiguously, so an unreadable token cannot equal a readable figure, the bare digits, or another unreadable token. In `figures_in`, a claim figure finds no match (block) and an evidence figure backs nothing. Every `_fig_key ==` comparison (`_cover_conflict`, `_cover_bound`, the scope_figs and `cand_by_key` count paths, `_same_fig_other_role`) only fails to match. I traced each one: a miss leads to "not backed" or "no conflict found". The claim figure still has to pass `figures_in`, so a miss never lets a figure through. `_conflicts` sees an unreadable quote figure as a rival figure, which also fails closed. `next()` on a count cannot raise. Under fork, two processes can produce the same counter value, but tokens are never compared across processes.
- Grid result: 9 stacked claims x 9 evidence spellings and the reverse (in the tests), plus my grid of 15 stacked and mixed forms ("£5 thousand million", "£5m k", "£5 b k", "£5 mil m", "£5 millions thousand", ...) glued, spaced and NBSP. **No export against any other spelling.**

### 2. Plurals read (main vs branch, `apply_rules`; claim "We hold insurance of X [E-1].", evidence the same sentence with Y)

| claim | evidence | main | branch |
|---|---|---|---|
| £250 thousands | £250 | EXPORT | block |
| £250 | £250 thousands | EXPORT | block |
| £5 millions | £5 | EXPORT | block |
| £5 | £5 millions | EXPORT | block |
| £5 billions | £5 | EXPORT | block |
| £250 thousands | £250 MM / £5 millions vs £5 mm | EXPORT | block |
| £5 billions | £5m; £5 millions vs £5bn / £5k / £5,000; £250 thousands vs £250m | block | block |
| £5millions / £5(NBSP)millions | £5m | block | EXPORT (correct) |
| £250 thousands | £250 thousand (and reverse) | block | EXPORT (correct) |
| 250 thousands (no £) | 250,000 / 250 | block | block |
| 640 thousand litres | 640,000 litres (T-361 C5h) | block | block |
| 640 thousands litres | 640 litres | EXPORT | EXPORT (bare number, unchanged by design) |
| 5 millions (no £) | 5,000,000 / 5 | block | block |
| £5 Millions / £5 MILLIONS | £5m / £5,000,000 | block | block (capitalised claim, already fails closed on main, like "£5 Million") |

Role and year:

| claim | source | main | branch |
|---|---|---|---|
| insurance £250 thousands | turnover £250,000, insurance £5m | block | EXPORT |
| insurance £250 thousands | insurance £5m; in 2019 £250,000 | block | EXPORT |
| insurance £250k | (same) | EXPORT | EXPORT |
| In 2024 turnover £5 millions | 2023 £5,000,000; 2024 £4m | block | block |
| insurance £5 millions | turnover £5, insurance £2m | EXPORT | block |

The two new role exports come from the known C-2 gap (the support side ignores role), which "£250k" already has on main. They are value-correct readings, not a misread. The year case still blocks.

### 3. Narrow unread set: leaks and honest cost
Grid A (lower-case): 3 figures x 12 read units + 25 unread or stacked forms x 3 spacings (glued, space, NBSP) + 10 grouped figures = 335 spellings, **112,225 pairs: branch 0 leaks / 0 honest blocks / 0 raises**; main 13,569 leaks / 480 honest blocks.
Grid B (capitalised: "Mil.", "MILL", "MIL", "B", "TN", "Tn", "Trillion", "MILLÓN", "MNS", "Thousand Million", "M MIL" ...): **52,441 pairs: branch 0 leaks / 0 raises**; main 4,246 leaks. Honest blocks: 678 on the branch vs 934 on main, **0 new on the branch** (all remaining ones are capitalised claim spellings like "£5 Million", already present on main).
Extra-figure check (claim £5m, source "... £5m (excess £5<sp><unit>)"): every unit in mil, MIL, Mil., MILL, mills, MLNS, Mios, millón, MILLONES, MMs, mm, MM, millions, MILLIONS, m, Million, with each spacing, **blocks on the branch** (main exported 30 of them).

Honest restatements (identical text both sides unless shown):

| claim | evidence | main | branch |
|---|---|---|---|
| £5 per hour / £5m of turnover / £250 each / £5 by / £5 bonus / £5 miles / £5 mileage / £5 to be paid | same | EXPORT | EXPORT |
| £5 bn | £5bn / £5,000,000,000 | EXPORT | EXPORT |
| £12.5m turnover | £12,500,000 turnover | EXPORT | EXPORT |
| £5 million in mill fees | same | EXPORT | EXPORT |
| **£5 b/f** | same | EXPORT | **block** |
| **£5 b** | same | EXPORT | **block** |
| **£5 mill hire** | same | EXPORT | **block** |

The three new blocks are fail-closed and rare in tender prose ("b/f" = brought forward, an accounting term). They are acceptable, but not pinned by a test (S-2).

### 4. Nondeterminism
- The new code adds one piece of global state, `_UNREAD_SEQ`. Its values depend on call order, but a token's only property is that it equals nothing else, and that holds in any order. No lru_cache holds number tokens: the caches are `_all_tokens`, `_table_units`, `_column_ctx` and `_evidence_codes`, keyed on text and returning strings and matches. `_holders` indexes on `min(token)`, and a miss returns [] (fail closed).
- `fact_tokens` returns sets, and `_fig_key` takes `next(iter(...))`. A hash seed could change the result only if a `_fig_text` held two numbers. The new branch of `_fig_text` adds only unit words, so it never holds two.
- The test file has no module state: `_CLAIM_SP` and `_EV_SP` are built once at import, in a fixed order.
- None of the 12 varied runs failed. The most likely cause of the reported one-off failure is a mid-edit tree (`_SCALE` matched "thousands" before `_SCALES` had the key), as the build note says. **I count it as explained, not a flaky gate.**

## Critical issues
None.

## Follow-ups (file as tickets, ranked)
- **F-1 (medium, already on main, not made worse): scale-like words outside the narrow set are still unread, so an invented figure can export.** All of "£5 bln", "£5 bil", "£5 bill", "£5 bns", "£5 mrd", "£5 grand", "£5 thou", "£5 lakh", "£5 crore", "£5 mi" export against "£5" on main and on the branch. "bln" (common in financial press) and "grand" (UK idiom for £1,000) are the realistic ones. Fix: add `bln|bns?|bill?|grand|thou|mrd|lakhs?|crores?` to `_UNREAD_UNIT`. It costs little and uses the same mechanism. Check "£5 bill" (an invoice) for honest cost.
- **F-2 (low, already on main): the extra-figure check reads only the first scale word of a stacked figure.** "(excess £5 thousand thousand)" = £5m in an excess role still exports a £5m limit claim. Unrealistic, but C-1 asked for the same stacked guard in `_UNIT_ALT`. Fix: in `_AFTER_WORD_FIG` callers, treat a unit followed by `_STACK` as the same figure (block).
- **F-3 (low, from T-492 C-2, already on main):** the support side ignores role. The role rows above now apply to "thousands" and "millions" as well.

## Suggestions
- S-1: Lock F-1's current behaviour, or its fix, with tests ("£5 bln" vs "£5", "£5 grand" vs "£5"). The narrow set is a design choice, and the tests should show where it ends.
- S-2: Pin the three new honest blocks ("£5 b/f", "£5 b", "£5 mill hire") as known fail-closed rows, so a later change to `b` or `mill` is a deliberate decision.
- S-3: The build note's "Only adds blocks" for `_UNIT_ALT` is confirmed: the extra-figure grid shows only new blocks.
- S-4: The `_UNREAD_SEQ` comment is clear. Consider one more line saying tokens are never compared across calls or processes, which is why a global counter is safe.

## Checklist
- Correctness: C-1 and C-3 closed both ways, with 0 leaks across 164,666 grid pairs. The plural reading is value-correct and pound-only, so bare numbers and T-361 C5h are unchanged.
- Security: no new surface. This is a pure text check.
- Performance: two extra anchored regex matches per pound figure, linear time, no new caches or I/O.
- Maintainability: decision comments are in place. The tests check behaviour (grids, both sides).

Probe scripts: scratchpad `probe/probe.py`, `probe/run.py`, `probe/fuzz.py`, `probe/fuzz2.py` (not committed).
