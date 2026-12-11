# NEXT T-379
Done: see T-379-build.md. Left: lead runs the full suite and reviewer gate. Optional: "not only ... but also", "twice as many X and Y" (i11, i16 export raw), prose-only evidence for coordinated claims, widening _MEASURE (customers, clients, contracts, sites, vehicles) once a probe proves no honest regression.

## Round 3 (run 0fcf hand-off, 2026-12-11)
Reviewer re-check 1 on 3448c1d4: CHANGES (reviews/T-379-review.md Re-check 1). Existing 443 probe rows: 0 flips. Two new flips vs main:
- y03 invented exports: "Staff turnover and budget doubled" — Income row backs "turnover" via the income/revenue/turnover synonym group. Fix: expand synonyms only when no cited row matches the conjunct's own head words (Staff turnover row exists, so use it).
- y09 honest blocks: "Health & safety training hours doubled" with an extra "Training hours" row — that row disables the combined-row shortcut. Fix: only a measure-noun conjunct's own row turns the shortcut off.
Then: add tests for y03/y09, reviewer re-check 2, full suite -n 3 on the exact head (no full suite has completed on this branch yet; the 3448c1d4 run was stopped at hand-off), merge.
Env: venv /home/user/venv-t379 needs re-creating in a fresh container (+ pytest-xdist; tests need Postgres cluster 16 with role/db studio/starter_test).

## Round 4 (run 0fcf hand-off 05:13Z)
Round 3 (e4cabdfc) fixed y03/y09; reviewer re-check 2 (af81a08f) CHANGES on one probe: z04 invented "Budget and personnel doubled" (Staff row +25%, decoy "Personnel budget £k" row doubles) exports on raw+production, main blocks. Cause: shortcut check at trendclaims.py:534 uses `h & _MEASURE` and "personnel" is not in _MEASURE. Reviewer fix: test `_syn_expand(h) & _MEASURE` (or add all synonym words to _MEASURE). Add a z04 test, rerun all 11 probe files (0/0 bar), reviewer re-check 3, then full suite -n 3 on the exact head (none has completed yet; the e4cabdfc run was stopped at hand-off, no failures seen up to that point), merge.
