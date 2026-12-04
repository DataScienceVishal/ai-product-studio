# T-329 review: linear `absolute_missing` (M4), passive cue single source, cue audit

Branch `p/sme-council-tender-drafting/T-329` (head `62d13c1d`, code `e56bca95`), diff `git diff origin/main...branch`:
`app/backend/app/tender/claimcheck.py` (+72/-10), `tests/test_tender_claimcheck_t329.py` (new, 46 tests), build note.

**Verdict: PASS**

## Summary
- `absolute_missing` now builds a per-call `_AbsCtx`: evidence tokens indexed once (token -> positions), `near_positive` / `near_negator`
  memoised per (anchor, kind), `_row_backed` run at most once, `always` / `never` answers hoisted. I read it line by line against
  main's `_near_positive` (k = 10, `_POS_EQUIV` stems) and `_near_negator` (k = 8, `_NEG_EQUIV` stems): same windows
  `toks[max(0, i-k):i+k+1]`, same sets, same short-circuit order (`near_positive` before `evidence and row_backed`). `ctx` is built from the
  `_complete_marks` result, as the old calls used. `_row_backed` depends only on `claim_stems`, `evidence`, `level`, all fixed per call,
  so the memo cannot change an answer. `always_ok` / `zero_ok` read only the token set. Equivalent by construction.
- Passive subject lookup: old `any(subj in toks[i-30:i] for i in review_positions)` equals `subj in union(windows)`; the union is built
  lazily once per call and only when a match has a subject, so the "no subject" path appends nothing in both. Equivalent by construction.
- `_ADDED_CUES` passive entry is now `_PASSIVE_RX` itself (identity tested). The `_PASSIVE_TAIL` invariant comment is accurate: the first
  `[\w'-]+\s+` must reach whitespace, which is what makes the token-start shortcut in `_passive_matches` sound.

## Evidence

### (1) Independent differential fuzz, two worktrees (not the builder's tests)
Scratch worktrees of `origin/main` and the branch, same py3.12 venv, the same seeded generator run separately in each tree, outputs dumped
to JSON and compared. Vocabulary: all absolutes incl. "no X is/are/left/will be", skip forms ("at all", "after all", "first of all",
"each other", "every 6 months", "all times", "all 12", "all other"), every `_POS_EQUIV` / `_NEG_EQUIV` word, full and partial counts
("16 of 16", "102 / 102", "3/3", "76 of 78", "100%"), straight and curly quotes, tables, apostrophe/hyphen tokens, review words; evidence
None / "" / prose / tables; 20% of cases with a token list independent of the evidence; levels 1 to 3. Each case compares both
`absolute_missing(...)` and the public `added_purpose_missing(...)`.

| run | cases | flagged (abs / apm) | differences |
|---|---|---|---|
| general, seed 4242 | 20,000 | 5,212 / 4,532 (554 passive) | 0 |
| general, seed 99 | 20,000 | 5,162 / 4,598 (524 passive) | 0 |
| passive-focused (1-6 "subj is/are/get/then reviewed", subjects 0-40 tokens before review forms, window-30 boundary), seed 1, levels 1+3 | 8,000 | 4,122 | 0 |
| passive-focused, seed 2 | 8,000 | 4,016 | 0 |

56,000 cases, 0 differences.

### (2) Attack timings, 30 KB claims, branch tree (measured while the full suite ran on 4 workers, so inflated)
Claims: 30 KB repeats of "all staff", "each site q", 3,500 distinct "every wN", "never", "no one", "no staff is", "always", "all times",
2,500 distinct "wN is reviewed", and a mixed unit. Evidence: 30 KB dense-anchor prose ("staff site q w"), 30 KB table, 30 KB "review q",
4,000 distinct words, None. Worst `absolute_missing` 0.22 s ("no one" x dense prose); worst `added_purpose_missing` 0.27 s; passive
distinct subjects 0.05 s. All 50 cells < 0.3 s.
Old baseline (main tree, only a **6 KB** claim against 30 KB evidence): "never" 2.2 s, "no staff is" 1.15 s, so quadratic as M4 said;
the 30 KB old figures in the build note (75-119 s) are consistent with that growth.

### (3) 46 vs 49 xfailed
Legitimate, not from this branch. The branch changes no existing test (`git diff origin/main branch -- tests` = only the new file, which
has no xfail marker; 0 of the 46 XFAIL lines in my run are t329). The 3 were removed by T-327 (`44d5a15c`, merged after T-328 `f9b4adb5`):
`@pytest.mark.xfail(strict=True, reason="known gaps of an additive rule ...")` on a 3-way parametrised `test_known_gaps` became
`test_former_known_gaps_now_flagged` because T-327 implemented those gaps; T-327-build.md already reports 46. 49 - 3 = 46.

### (4) Full backend suite, branch tree
`python3.12 -m venv` + `requirements-dev.txt` + pytest-xdist, local Postgres 16 (`scripts/test-env.sh`), in
`app/backend`: `pytest -q -n 4 -o addopts="" -rfEsx`:
**9245 passed, 2 skipped, 46 xfailed, 0 failed, 0 errors, 5 warnings in 597.98 s.** Skips: `tests/test_spa.py:166` (frontend not built),
`tests/test_tender_l4.py:120` (pre-existing). Matches the builder's counts exactly.

## Critical issues
None.

## Suggestions (non-blocking)
1. `tests/test_tender_claimcheck_t329.py` `old_added_purpose_missing` copies the whole loop body of `added_purpose_missing` but reads the
   live `cc._ADDED_CUES` / `_WIDE_CUES`. A future change to the loop (a new cue kind) will fail this test for a reason unrelated to the
   passive lookup. Add a one-line docstring note that it is a frozen T-329 oracle and may be deleted or updated when the loop changes.
2. `_AbsCtx._anchored` keys the memo by a `key` bool standing in for (words, k). Fine today (k is not a parameter), but if `near_negator`
   ever takes a k, the key must include it. A comment would do.
3. Wall-clock asserts at < 0.5 s: under my 4-worker load the worst cell was 0.27 s, so there is headroom; `_best` of 3 helps. Keep an eye
   on them if CI runners are slower; the work-count test is the stable guard.
4. Builder's cue audit table was made before the passive hoist; the note says so. No other cue showed a slow path in my attacks.

## Security / performance
The change closes M4 (CPU DoS via quadratic claim x evidence work) and the analogous passive path; memory added is O(evidence tokens)
for the index plus O(distinct anchors) for the memo. No new inputs, endpoints, I/O or AI calls.
