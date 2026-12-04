# T-329 build note: linear absolute_missing (M4), passive cue source of truth, cue audit

Branch `p/sme-council-tender-drafting/T-329`, code commit `e56bca95` (the commit that adds this note is the branch head).
Files: `app/backend/app/tender/claimcheck.py`, `app/backend/tests/test_tender_claimcheck_t329.py` (46 tests).

## What changed
1. **M4, `absolute_missing`.** New `_AbsCtx` holds per-call lookups: evidence tokens indexed once (stem -> positions), `near_positive` / `near_negator`
   memoised per anchor (total work is sum of occurrences x 21-token window = linear), `_row_backed` (constant for a call) run at most once,
   and the `always` / `never` answers and `set(toks)` hoisted out of the loop. Output is unchanged. `_near_positive`, `_near_negator`,
   `_row_backed` stay as they were (tests call `_row_backed`).
2. **Found by the audit (item 3): the passive cue.** In `added_purpose_missing` the "review" positions were rebuilt and windows rescanned for each
   passive match: 3.0 s for 3,000 distinct "wN is reviewed" subjects against 30 KB of "review q " evidence. Now the set of stems within
   `REVIEW_WINDOW` before any "review" is built once per call (0.05 s).
3. **Single source of truth.** The `_ADDED_CUES` passive entry is now `_PASSIVE_RX` itself (test asserts identity and pattern). Invariant
   comment added above `_PASSIVE_TAIL`.

## Equivalence evidence (old code kept verbatim in the test file)
- `old_absolute_missing` (main's function, module names prefixed): 144 hand cases (24 x levels 1-3 x evidence / None); 6,000 random structured
  (claim x evidence, levels 1-3; 3,383 with flags); 3,000 random with independent token lists (1,442 with flags); 1,500 through
  `added_purpose_missing` with the old function swapped in. Pieces: all/each/every/always/never/none/nobody/no one/"no X is", numbers,
  "every 6 months", "each other", "all times", "at all"/"after all", quoted phrases (straight and curly), tables with full and partial counts, evidence None and "".
- `old_added_purpose_missing` (old passive loop): 3,000 random cases, 1,424 with passive flags, identical.
- All identical, 0 differences.

## Timings (this sandbox, 30 KB repeat, evidence 30 KB, level 3, direct call of `absolute_missing`)
| claim repeat | evidence | old | new |
|---|---|---|---|
| all | prose | 119.1 s | 0.23 s |
| all | table | 111.6 s | 0.19 s |
| each | prose | 90.2 s | 0.15 s |
| each | table | 90.7 s | 0.16 s |
| every | prose | 75.5 s | 0.12 s |
(the sandbox is much slower than the reviewer's 3.5-8 s figure, since the old cost grows with evidence length; the remaining rows of the run
were cut off by my time limit. The new numbers for never/none/no one/always are in the table below.)
Work-count test: `_row_backed` runs at most once for 2,000 absolutes; `_stem` calls stay linear.
Tests assert < 0.5 s for 12 attack units x 3 evidence kinds, long evidence, and the passive case.

## Cue audit (item 3): seconds, new tree, 30 KB repeat of the cue phrase, two evidence kinds
`apm` = `added_purpose_missing` level 3, `ppm` = `purpose_phrase_missing`. "lacking" = short evidence without the words; "long" = 30 KB of unrelated prose.
Table taken before the passive hoist: the `passive` row long/apm is 0.35 s there and 0.04 s after the hoist; no other cue changed. Every row is under 0.5 s.
Cues covered: in order to, so that, to <purpose verb>, feed into, rely on, key risk, if target missed, passive, to manage (wide verbs),
so as to, aimed at, which allows, allowing us to, used to, inform, linked to, compiled monthly, the absolutes (all/each/every/always/never/none/no one/no X is/all times/every 6/each other),
quoted, 100%, partial counts, x'liability' chain, long words, hyphen chains, full stops, "for X" tail, "to review".

| input | apm lacking | apm long | ppm lacking | ppm long |
|---|---|---|---|---|
| in order to | 0.04 | 0.04 | 0.00 | 0.02 |
| so that | 0.03 | 0.04 | 0.00 | 0.01 |
| to ensure | 0.04 | 0.05 | 0.00 | 0.01 |
| feed into | 0.03 | 0.04 | 0.00 | 0.01 |
| rely on | 0.05 | 0.06 | 0.00 | 0.01 |
| key risk | 0.07 | 0.05 | 0.00 | 0.01 |
| if target missed | 0.03 | 0.04 | 0.00 | 0.01 |
| passive (x is reviewed) | 0.03 | 0.35 (0.04 after hoist) | 0.00 | 0.01 |
| passive (a b c d is reviewed then) | 0.03 | 0.19 | 0.00 | 0.01 |
| to manage | 0.04 | 0.04 | 0.00 | 0.01 |
| so as to | 0.03 | 0.04 | 0.00 | 0.01 |
| aimed at | 0.03 | 0.04 | 0.00 | 0.01 |
| which allows | 0.04 | 0.07 | 0.00 | 0.01 |
| allowing us to | 0.03 | 0.04 | 0.00 | 0.01 |
| used to | 0.04 | 0.04 | 0.00 | 0.01 |
| inform | 0.03 | 0.04 | 0.00 | 0.01 |
| linked to | 0.03 | 0.04 | 0.00 | 0.01 |
| compiled monthly | 0.03 | 0.04 | 0.00 | 0.01 |
| all | 0.20 | 0.25 | 0.00 | 0.01 |
| each | 0.16 | 0.20 | 0.00 | 0.01 |
| every | 0.13 | 0.17 | 0.00 | 0.01 |
| always | 0.10 | 0.14 | 0.00 | 0.02 |
| never | 0.11 | 0.12 | 0.00 | 0.01 |
| none | 0.17 | 0.20 | 0.00 | 0.01 |
| no one | 0.14 | 0.16 | 0.00 | 0.01 |
| no staff is | 0.08 | 0.09 | 0.00 | 0.01 |
| all times | 0.10 | 0.13 | 0.00 | 0.01 |
| every 6 months | 0.10 | 0.10 | 0.00 | 0.01 |
| each other | 0.11 | 0.12 | 0.00 | 0.01 |
| quoted "all staff" | 0.01 | 0.03 | 0.00 | 0.01 |
| 100% | 0.03 | 0.06 | 0.00 | 0.01 |
| 76 of 78 | 0.03 | 0.03 | 0.00 | 0.01 |
| x'liability' | 0.02 | 0.03 | 0.00 | 0.01 |
| word | 0.02 | 0.03 | 0.00 | 0.01 |
| a-b-c | 0.03 | 0.04 | 0.00 | 0.01 |
| "a. " | 0.02 | 0.03 | 0.00 | 0.01 |
| for operational cover, | 0.02 | 0.03 | 0.01 | 0.02 |
| to review the audit | 0.02 | 0.03 | 0.00 | 0.02 |

Also checked: passive with 3,000 distinct subjects x review-rich evidence (old 3.0 s, new 0.05 s).

## Suite
Full backend suite on the final code tree (py3.12 venv from requirements-dev.txt plus pytest-xdist, local Postgres 16, `pytest -q -n 4 -o addopts="" -rA`):
**9245 passed, 2 skipped, 46 xfailed, 0 failed, 0 errors** (11 min 25 s). (T-328b quoted 9173 passed / 49 xfailed; main has moved since, and this run adds the 46 new tests.)
`pytest tests/test_tender_claimcheck_t329.py`: 46 passed in about 26 s.

## Reviewer notes
- The risk is exactness: read `_AbsCtx` against `_near_positive` / `_near_negator` (anchor-indexed windows, same k = 10 / 8, same stem sets) and the
  `row_backed` memo (claim stems and evidence are fixed within a call, so the result cannot differ between absolutes).
- Not run: the offline `eval.replay_*` checkers (not part of this task's bar); the differential tests cover the changed function and the public entry.
