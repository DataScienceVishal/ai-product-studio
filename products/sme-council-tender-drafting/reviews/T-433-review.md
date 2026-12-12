# T-433 review: parse_broker stale kill requests, killer setup log, ECHILD fail-closed, failure-less signal log

- Branch: `p/sme-council-tender-drafting/T-433`, head `d3cedf03` (one commit on main)
- Files: `app/backend/app/tender/parse_broker.py`, `app/backend/tests/test_tender_parse_broker.py` (4 new tests, section "T-433")
- Reviewer: reviewer agent, 2026-12-12

## Verdict: CHANGES

One small, newly introduced defect on the ECHILD path (critical 1). It defeats part of what item 3 is meant to guarantee, and the fix is one line plus a test assertion. Everything else is correct.

## Evidence

`.venv/bin/python -m pytest -p no:cacheprovider -o addopts="" -q -rs tests/test_tender_parse_broker.py` (run as root):

```
71 passed, 12 skipped, 5 warnings in 26.08s
```

- The 4 new tests pass on their own: `-k "timed_out or setup_failure or reaped_elsewhere or without_failure"` gives `4 passed, 79 deselected`.
- All 12 skips are `needs root, setpriv and uids 10001, 10002 and 10003`. Those uids do not exist in this container, so the real-uid killer path (ids not None, setresuid to 10002) was **not** exercised here. The new tests use the caller's own uid or ids=None instead.
- The 5 warnings come from existing tests (an unclosed socket ResourceWarning and a Starlette deprecation). None comes from T-433 code.
- A scratch probe (`/tmp/claude-0/-home-user-ai-product-studio/b0907e03-ca57-583f-9cb7-728bacf183e5/scratchpad/echild_probe.py`) runs `run_worker` with `os.waitid` raising ChildProcessError. Output: `out None returncode after run_worker None`, followed by `ResourceWarning: subprocess <pid> is still running` from `Popen.__del__`. This confirms critical 1.

## What was checked and holds

1. **Cancel versus skip-or-kill race (item 1).** The killer thread checks `cancelled`, calls `killpg` and sets `ok` all under `item.lock`. `kill()` sets `cancelled` and reads `ok` under the same lock. `done.set()` runs outside the lock (in `finally`, line 336), so `kill()` can time out in the gap after a successful kill. It then sets `cancelled` uselessly, but it returns `item.ok`, which is read under the lock and is True, so the result is correct. Either the thread has not taken the lock yet (it will see `cancelled` and skip) or it has finished the kill (`ok` is accurate). There is no interleaving where a cancelled request is signalled or a sent kill is reported as failed. `continue` inside `with` inside `try/finally` still runs `done.set()`. Correct.
2. **No deadlock.** Lock order is always reap then item.lock (`_kill_group` holds reap, then `kill()` briefly takes item.lock). The killer thread takes item.lock only and never reap. `_wait_without_reaping` takes reap only in the ECHILD branch and holds nothing else. The timer thread can hold reap for at most `_KILL_WAIT` (5 s) while waiting on the killer, so the main thread may wait up to 5 s but cannot deadlock.
3. **ECHILD path (item 3).** `gone` is set under reap, so a timer `_kill_group` that is mid-check either finishes before it or sees it. Both `_kill_group` calls check `gone` under reap and return without signalling. `proc.wait` is skipped, and `run_worker` returns None before it looks at `returncode`, so CPython's ECHILD returncode 0 is never trusted. Correct, apart from critical 1.
4. **Setup-failure log (item 2).** `log()` (unrated) is called once inside `_Killer._run`. `_killer_for` caches the `_Killer` per uid even when `error` is set, so the line appears at most once per uid per broker process. A peer cannot trigger it again, because later kills go through the cached instance and log only through `log_limited`. The message contains just an errno name.
5. **Signal name without `failure` (item 4).** Line 466 uses `log_limited`, which is right because a worker can choose to die by a signal at will. SIGSYS keeps its own limiter, and callers that pass `failure` are unchanged.

## Critical issues

### 1. The ECHILD path leaves `proc.returncode = None`, so `Popen.__del__` and `subprocess._cleanup` later call `waitpid` on a pid that is no longer ours (parse_broker.py lines 403-405 and 456-457)

**Why it matters.** Before T-433, an ECHILD inside `proc.wait` set `returncode = 0`, so the Popen object was finished. Now `gone` skips `proc.wait` and `returncode` stays None. When `proc` is garbage-collected (right after `run_worker` returns), CPython 3.13's `Popen.__del__` calls `_internal_poll`, which does `waitpid(pid, WNOHANG)`. If that returns 0, the object goes into `subprocess._active`, and every later `Popen()` in the broker polls that pid again through `_cleanup()`.

The premise of `gone` is that the pid may already be reused. If it has been reused by **another worker of this broker**, that `waitpid` reaps the sibling worker, and this can happen while the sibling is held as a WNOWAIT zombie between `_wait_without_reaping` returning True and its own `_kill_group`/`proc.wait`. The sibling would then:
- `killpg` a pgid that has just been freed, which is the exact pid-reuse hazard T-431 and T-433 exist to close; and
- get ECHILD in `proc.wait`, so `returncode = 0`, so its output is trusted even if the worker exited with a failure.

The likelihood is low (it needs an external reaper and pid wrap-around onto a sibling inside the window). But this is the defensive scenario item 3 targets, and T-433 introduced it.

**Fix.** Mark the Popen as finished on the ECHILD path so CPython never polls the pid again. For example, in `_wait_without_reaping`:

```python
except ChildProcessError:
    with reap:
        gone.set()
        proc.returncode = -int(signal.SIGKILL)  # any non-None value: stops Popen.__del__/_cleanup from waitpid-ing a pid that is no longer ours; run_worker returns None on `gone` before reading it
    return True
```

Keep `gone`, because `run_worker` still needs it to tell this case apart from a normal exit.

**Test.** In `test_a_worker_reaped_elsewhere_is_not_signalled_and_its_output_is_discarded`, assert `procs[0].returncode is not None` immediately after `_run_dying_worker`, **before** the `finally` that calls `p.wait(10)`. That `p.wait` currently hides the defect. Because of it, the test reaps the real zombie that the mocked `waitid` left behind, so it would need a direct `os.waitpid(p.pid, 0)` (or `os.waitid`) instead of `p.wait`, since `p.wait` becomes a no-op once returncode is set.

## Suggestions (non-blocking)

1. **Remaining ECHILD window in `proc.wait` (line 452, pre-existing).** If something reaps the worker between `_wait_without_reaping` returning True (WNOWAIT) and `proc.wait`, CPython reports returncode 0 and the output is trusted. To close it, reap with `os.waitid(os.P_PID, proc.pid, os.WEXITED)` (or `os.waitpid`) yourself under `reap`. On ChildProcessError set `gone` and the sentinel returncode; on success set `proc.returncode = os.waitstatus_to_exitcode(...)`. This is the same ECHILD-means-fail-closed rule applied at the reap step too.
2. **`test_killer_thread_setup_failure_is_logged_once_and_kills_fail` (test line 1394)** uses `k.kill(os.getpid())`. If this regresses, the result is a SIGKILL to the pytest process group (if pytest leads its group) or a confusing ESRCH. A sacrificial `sleep` child in its own session, as the first test does, would give a clean failure. The test also builds `_Killer` directly. One line through `_killer_for` (with `_killers` monkeypatched to `{}`) called twice would pin the "once per uid" property the log relies on.
3. Each `_Killer(...)` in the tests leaves a daemon thread behind. This is harmless, but worth a short comment so later readers do not worry about the leak.
4. The first new test is well built: it holds `stall.lock` to starve the thread deterministically, so it does not depend on timing beyond the 0.05 s cancel. Keep that pattern.

## Not covered here

The real-uid path (ids set, setresuid to 10002, seccomp filter) is skipped in this container because uids 10001 to 10003 do not exist. T-433 does not change that path's syscall surface. The thread still makes only `killpg` calls, and skipping cancelled requests does not add syscalls. The risk is low, but the lead's full run or CI with those uids should confirm the 12 skipped tests.

## Re-check 1 (head 7da4e92e): PASS

- **Critical 1 is fixed.** `_wait_without_reaping` now sets `proc.returncode = -int(signal.SIGKILL)` under the reap lock, next to `gone.set()`. The timer's `_kill_group` therefore returns early on either check, and `Popen.__del__` / `subprocess._cleanup` see a finished process and never `waitpid` the pid. `run_worker` still returns None on `gone` before it reads `returncode`. The scratch probe now prints `returncode after run_worker -9` and no longer gives the "subprocess ... is still running" ResourceWarning.
- **Tests.** `tests/test_tender_parse_broker.py`: `71 passed, 12 skipped, 1 warning in 25.62s`. All 12 skips are still the real-uid path (`needs root, setpriv and uids 10001, 10002 and 10003`). The 4 T-433 tests passed in 3 more back-to-back runs (`4 passed, 79 deselected` each time).
- **ECHILD test.** It now asserts `procs[0].returncode is not None` straight after `run_worker`, with no masking `p.wait`, and reaps the real zombie with `os.waitpid`.
- **Setup-failure test.** It now goes through `_killer_for` with a fresh `_killers`, checks that the second lookup returns the same cached instance, uses a throwaway `sleep` child and checks it was never signalled, and asserts the log line appears once per uid. Suggestion 2 is addressed.
- **Still open, not blocking:** suggestion 1 (the remaining ECHILD window in `proc.wait`; pre-existing, low) and the 12 skipped real-uid tests, which need CI with uids 10001-10003.
