# T-410 build: follow-ups S-1, S-2, S-3 from the T-409 review

Branch `p/sme-council-tender-drafting/T-410`, off origin/main (ab39670a). Test code only; no product code changed.

## What changed (`app/backend/tests/`)
- **S-1 `test_tender_claimcheck_t346.py`.** New helper `per_call(fn, min_elapsed=0.05, repeats=5)`: each repeat loops `fn` until
  at least 0.05 s has elapsed and divides, and the minimum over 5 repeats is used. Both `*_scale_linearly` tests that carried the
  `+ 0.05` slack now use it and compare per-call times with a ratio and a small floor, no absolute slack:
  - slice B (400 -> 1,699 chars, 4.25x): `big <= 9 * max(small, 5e-5)`. Measured linear ratios 2.0 to 4.8x; quadratic is about 18x.
  - slice A (1,000 -> 5,000 chars, 5x): `big <= 12 * max(small, 2e-4)` (same 12x as before; floor 0.2 ms). Quadratic is about 25x.
  - Slice C already had a 0.02 floor and no 0.05 slack; left alone.
- **S-2.** `status-long-label` is now `("a " * n)[:n - 12] + " was stable."` (12 = len(" was stable.")). Checked: the 1,699-char
  input keeps its suffix after the `[:1699]` cut; measured ratio is still 2.0x (same grammar at both sizes).
- **S-3 `conftest.py`.** Session-scope autouse fixture `_stop_forkserver_at_teardown` calls
  `multiprocessing.forkserver._forkserver._stop()` (private, used by CPython's own tests; wrapped in try/except).

## S-1 sensitivity evidence
Scratch pytest plugin (outside the repo, not committed) replaces `tp.parse_passage` with a busy-wait of `k * len(text)^2` seconds
before the real call. Slice B `scale_linearly` (13 cases):

| injected cost | old test (origin/main) | new test |
|---|---|---|
| k = 1.7e-9 (about 4.9 ms at 1,699 chars) | 13 passed | 10 failed, 3 passed |
| k = 5e-9 (about 14 ms at 1,699 chars) | 13 passed | 13 failed |

At the lower cost the 3 that still pass are `status-long-label`, `stops`, `colons`: their clean ratio is only about 2x because the
parse is dominated by a large fixed cost, so a 4.9 ms term is not yet enough to cross 9x. They fail at 14 ms. Everything else is caught at
under 5 ms per parse; the old test passed even at 14 ms.

## Flake runs
`pytest -k scale_linearly tests/test_tender_claimcheck_t346.py` (31 tests: slices A, B, C) x12 consecutive runs: 31 passed every time
(13.5 to 15.0 s each). The full suite run below also passed them.

## S-3 ps evidence
Root cause: `apply_rules_guarded` starts a forkserver that preloads `app.tender.claimcheck`. It exits only after it notices the
parent is gone, so it outlives pytest briefly (seconds; it shows as state R, ppid 1). It is not a permanent leak, but a runner or a
local shell sees it right after the run. Check: `pytest tests/test_tender_claimcheck_t328.py`, then `ps` for the forkserver at once.
- Before (5 runs): 1 orphan each time (`python -c from multiprocessing.forkserver import main ...`, ppid 1, state R).
- After (5 runs): 0 each time.
- Full suite, before the fix: 1 orphan right after exit, 0 after 3 s. Full suite after the fix: 0 at +0, +3, +10, +30 s.

## Full backend suite (exact branch tree, commit 330a4c84 code; this doc is the only later change)
`cd products/sme-council-tender-drafting/app/backend && pytest` against local Postgres 16:
- **13,647 passed, 61 skipped, 31 xfailed, 0 failed, 0 errors in 20m07s.** JUnit: tests=13739 failures=0 errors=0 skipped=92 (61 skipped + 31 xfail).
- Note: a first baseline run with the venv under `/tmp/claude-0/...` had 1 failure,
  `test_tender_parse_broker.py::test_a_worker_spawned_by_a_broker_that_keeps_setuid_has_no_capabilities_before_the_drop`
  (PermissionError: the unprivileged uid 10003 cannot read a venv inside a root-only directory). Environmental, not code; with the venv
  in `/opt/venv410` it passes.

## For the reviewer
- `_forkserver._stop()` is a private CPython API; fine for tests, guarded by try/except so it cannot fail a run.
- The new thresholds were chosen from measured clean ratios (table above); re-run the flake loop if CI hardware is very different.

## Round 2 (reviewer CHANGES: load flake)
Code SHA d7edb2a2c25b758da56c7c648c7bab2c74e13d59.
- **Blocker fixed.** `per_call` now measures `time.thread_time()` (this thread's CPU time) instead of `perf_counter`. Checked that the
  timed code runs in-process on the calling thread: slice A times `blocks` -> `apply_rules` (not `apply_rules_guarded`, which is the
  only forkserver user) and slice B times `tp.parse_passage`; neither starts a subprocess, so CPU time misses no work.
- **Flake runs, `-k scale_linearly` (31 tests):** idle 12/12 passed (14.0 to 14.4 s each); under 8 parallel busy loops on 4 vCPU
  12/12 passed (31 to 41 s each). Busy loops were stopped afterwards (verified).
- **Sensitivity re-check** (busy-wait injection uses CPU, so thread_time sees it), slice B, 13 cases: k=1.7e-9 (about 4.9 ms/parse) 11 failed,
  2 passed (old test passed 13/13); k=5e-9 (about 14 ms/parse) 13 failed.
- **Suffix fix.** `words-then-open` now `[:n - 13]` and `caption-then-table` `[:n - 24]` (lengths of their suffixes); verified the suffix
  is the last text of the 400 and 1,699 inputs.
- **Full backend suite on the final tree** (/opt/venv410, local Postgres 16): 13,647 passed, 61 skipped, 31 xfailed, 0 failed, 0 errors in
  15m58s; JUnit tests=13739 failures=0 errors=0 skipped=92. Forkserver orphans after exit: 0 at +0, +3, +10, +30 s.
