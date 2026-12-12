# T-410 review: S-1..S-3 test follow-ups from T-409

Branch `p/sme-council-tender-drafting/T-410`, head 5f362055, against origin/main. Tests-only diff: `tests/conftest.py` (+13),
`tests/test_tender_claimcheck_t346.py` (+29/-14), the build note. Reviewer env: Python 3.12.3 in `/opt/venv410`, local Postgres 16, 4 vCPU.

## Verdict: CHANGES

S-2 and S-3 are correct. S-1 replaces one flake with another: the slice B `9x` threshold fails under CPU contention, because
`per_call()` measures wall-clock time and min-of-5 cannot remove contention that lasts longer than a 0.05 s window. The fix is
one line (below) and I measured that it works.

## Evidence

### S-1 flake runs (`pytest -k scale_linearly tests/test_tender_claimcheck_t346.py`, 31 tests)
| load | runs | failing runs | failures |
|---|---|---|---|
| 4 busy loops on 4 vCPU (first batch) | 12 | 1 | `slice_b[words-then-open]` |
| 4 busy loops on 4 vCPU (second batch) | 15 | 0 | none |
| 8 busy loops on 4 vCPU | 15 | **5** | `words-then-open` x4 (small 0.101 ms, big 0.93 ms: **9.2x**), `source-repeat` x1 (0.124 ms vs 1.57 ms: **12.7x**) |

Standalone ratio sampling under 4 busy loops (6 samples per case, `perf_counter`): slice B max ratios reach 8.21 (`caption-newlines`)
and 8.07 (`source-repeat`), so only about 10% headroom under 9x. Slice A max is 7.43 against 12x: fine.
Shared CI runners are often oversubscribed, so this will flake on main the way run 48856863361 did.

### Proposed fix, measured
Use per-thread CPU time instead of wall time in `per_call()` (`time.thread_time()`; both `blocks()` and `tp.parse_passage` run
in-process, not via the forkserver, so all the work is counted). 8 samples each under 8 busy loops on 4 vCPU:

```
perf_counter words-then-open  2.4 4.4 4.7 4.9 4.8 4.7 5.2 6.1
perf_counter source-repeat    7.7 1.9 5.0 4.7 4.2 6.0 4.6 3.7
thread_time  words-then-open  4.8 4.7 4.8 4.8 4.7 4.7 4.8 4.8
thread_time  source-repeat    4.2 4.2 4.2 4.2 4.2 4.2 4.2 4.2
thread_time  caption-newlines 4.2 4.2 4.2 4.2 4.2 4.2 4.2 4.2
```
CPU-time ratios do not move with load, so the 9x / 12x thresholds keep the sensitivity the build note shows while the flake goes away.

## Critical issues
1. **`tests/test_tender_claimcheck_t346.py:602-618` (`per_call`) with the slice B assert at line 965.** Wall-clock timing plus a
   9x threshold fails 5 of 15 runs at 2x CPU oversubscription. Why it matters: it is a flaky gate on main, which is what S-1 was
   meant to fix. Fix: in `per_call`, use `time.thread_time()` instead of `time.perf_counter()` for `t0` and `elapsed`, and say in the
   docstring that CPU time leaves out preemption. Keep the `big < 0.5` absolute cap if you want it, but measure that one with
   wall time or drop it, since CPU time already covers runaway cost. Re-run the 8-busy-loop flake loop (15+ runs) and the
   sensitivity plugin, and add both results to the build note.

## Checked and fine
- **S-2.** `("a " * n)[:n - 12] + " was stable."` has length exactly n. At n=1699 the `[:1699]` cut keeps `" was stable."` (True);
  the old form was 1711 chars and lost it (False). n=400 also keeps it. The fast test's n values (1600, 5000) and the name-only
  `adversarial_b(10)` call are unaffected.
- **S-3.** Session-scope autouse, `yield` then teardown, so it runs after every function and module teardown. CPython 3.12's
  `ForkServer._stop()` takes the lock and returns early when `_forkserver_pid is None` (no server started); otherwise it closes the
  alive fd and waits for the pid. `except Exception` covers the API being missing or renamed. It cannot affect test outcomes because
  it runs only after the last test. Ran `tests/test_tender_claimcheck_t328.py` 3 times: rc=0, 0 forkserver processes left right after
  exit. t346 + t328 together: 0 failures or errors.
- Slice A threshold (12x with a 0.2 ms floor) has headroom under load (max 7.43x seen).

## Suggestions (non-blocking)
- `words-then-open` and `caption-then-table` add their suffix after `[:n]`, so the `[:1699]` cut in the slice B linearity test drops
  the suffix at n=1699, the same bug S-2 fixed for `status-long-label`. Apply the same `[:n - len(suffix)]` pattern.
- A wider size ratio (for example 170 -> 1,699, 10x) would separate linear (about 10x) from quadratic (about 100x) more clearly than 4.25x does.

## Not re-run
The full 13,739-test suite (the build note reports 0 failures and 0 errors). This diff only touches tests, and the changed files pass.

## Re-check 1 (head 5ee37ed1, code d7edb2a2): PASS

Code changes since 33566bb0: `per_call` now uses `time.thread_time()` (docstring updated), and `words-then-open` /
`caption-then-table` are built as `[:n - 13]` / `[:n - 24]` followed by their suffix. Tests only; nothing else changed.

- **The timed code runs in-process (checked).** A scratch script disabled `multiprocessing` `BaseProcess.start`,
  `subprocess.Popen` and `os.fork`, then ran every slice A `blocks(C1, adversarial(5000)[...])` and every slice B
  `tp.parse_passage(adversarial_b(1699)[...][:1699])`. Result: 0 spawn attempts and no errors. `apply_rules_guarded` is never
  called in t346, so thread CPU time counts all the work.
- **Suffix fixes (checked).** `len("£2.97m (2023:") == 13` and `len("| Metric | 2023 | 2024 |") == 24`. At n = 400, 1,600 and
  1,699, the inputs for `words-then-open`, `caption-then-table` and `status-long-label` are exactly n characters long, and each
  still ends with its suffix after the `[:1699]` cut. At n = 5,000 (fast test only, no cut) they are also exactly n characters, so
  the suffix is there.
- **Flake runs under 8 busy loops on 4 vCPU:** `pytest -k scale_linearly tests/test_tender_claimcheck_t346.py` x12. All 12 runs
  passed 31/31 with rc=0. The same setup failed 5 of 15 runs before this fix. The busy loops were killed afterwards (0 left).
- I did not re-run the sensitivity plugin or the full suite. I am relying on the builder's figures: 11/13 cases fail at about 4.9 ms,
  and the full suite of 13,739 tests had 0 failures and 0 errors. CPU-time ratios held at 4.2 to 4.8x under load in the round-1
  measurement, so the 9x and 12x thresholds keep their margin.

The round-1 blocker is resolved. The remaining non-blocking suggestion is a wider slice B size ratio.
