# T-438 review: reap the worker with waitpid and fail closed on ECHILD

- Branch: `p/sme-council-tender-drafting/T-438`, head `b0a684c7` (one commit on main)
- Files: `app/backend/app/tender/parse_broker.py` (`_reap`, `run_worker` finally), `app/backend/tests/test_tender_parse_broker.py` (2 new tests)
- Reviewer: reviewer agent, 2026-12-12
- Origin: suggestion 1 in `reviews/T-433-review.md`

## Verdict: PASS

## Evidence

- `tests/test_tender_parse_broker.py`: `73 passed, 12 skipped, 1 warning in 24.74s` (71 before, plus the 2 new tests). All 12 skips are `needs root, setpriv and uids 10001, 10002 and 10003`, which are unchanged and are the real-uid path that this container cannot run.
- `-k "final_reap or reaped_elsewhere or timed_out"`: `4 passed` in each of 3 back-to-back runs.
- **The test catches the bug it targets.** CPython 3.13's `Popen._try_wait` calls the module-level `os.waitpid` (subprocess.py line 2044) and turns ChildProcessError into `sts = 0` (line 2050). So with the old `proc.wait`, the monkeypatched `waitpid` in `test_echild_at_the_final_reap_discards_the_output` would produce returncode 0 and the output would be trusted. The `out is None` assertion would fail on main's code and passes on this branch.

## What was checked and holds

1. **ECHILD fails closed.** `_reap` sets `gone` and `returncode = -SIGKILL`. `run_worker` checks `gone` and returns None before it reads `returncode`. Because `returncode` is non-None, Popen's `__del__` / `_cleanup` never `waitpid` the pid again, which matches T-433 Re-check 1.
2. **Exit codes are unchanged.** `os.waitstatus_to_exitcode` returns a negative signal number or the exit code, the same convention Popen uses. `test_final_reap_keeps_real_exit_codes` covers a clean exit with output and a SIGTERM death reported through `failure["signal"]`. Stopped statuses cannot occur because WUNTRACED is not passed, so `waitstatus_to_exitcode` cannot raise ValueError.
3. **Locking.** `_reap` runs with `reap` held, as `proc.wait(_KILL_WAIT)` did before. The hold time is the same (at most `_KILL_WAIT`, polling every 10 ms). The timer has already been cancelled and its `_kill_group` checks `returncode` or `gone` under the same lock. No new lock is added, so there is no deadlock.
4. **Timeout path.** `returncode` stays None, so `run_worker` returns None, as before. Popen may then poll the pid from `__del__` / `_cleanup`, but that is safe: the process is still our unreaped child, so its pid cannot have been reused.
5. **No other reap sites.** Nothing else in the module calls `proc.wait`, `poll` or `communicate`.

## Critical issues

None.

## Suggestions (non-blocking)

1. **Stale comments.** `_kill_group`'s docstring (parse_broker.py line 375: "the single place that reaps (proc.wait)") and the `gone` comment (line 447: "reaped outside proc.wait") still name `proc.wait`. Change both to `_reap`.
2. **Remaining narrow window, documentation only.** An external reaper that acts between the WNOWAIT `waitid` and `_kill_group` can still cause a `killpg` on a freed pgid. That cannot be closed from userspace without pidfds. `os.pidfd_open` plus `signal.pidfd_send_signal` would target the process, not the pid. That is an option for later, not for this task.
