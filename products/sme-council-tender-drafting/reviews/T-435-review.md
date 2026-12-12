# Review: T-435 / T-432 (branch `p/sme-council-tender-drafting/T-435`, commit 583e1d21)

Reviewer, 2026-12-12. Diff: `git diff main...HEAD` (runner.py +28/-2, parse_broker.py +33, 9 new tests, build note).

## Verdict: PASS

## Summary
- **T-435 (runner.py `_loop` / `_loop_error`)**: on an exception the loop now waits `poll * 2^(n-1)` (exponent clamped at 10, capped at `max(30 s, poll)`) via `stop_event.wait`, then `continue`s; `failures` resets to 0 on any `run_one` return. First wait equals the old behaviour (one poll), so a single transient error is no slower than before. `stop()` sets the event, which wakes `wait` at once, so shutdown stays responsive even at the 30 s cap (well inside the 5 s join). The "ai worker loop error" line is limited to one per 60 s per process under a module lock; the log call happens outside the lock but inside the caller's `except` block, so `exc_info=True` captures the right traceback. Suppressed count is carried on the next emitted line. Matches the task.
- **T-432 (parse_broker.py `run_worker`)**: after the worker is reaped, a negative returncode logs `worker killed by <SIGNAME>`; -31 goes to `log_sigsys` (own lock, own 60 s window, suppressed count), every other signal to `log_limited`. Only the signal name is logged; no path, header or document content (test asserts `tmp_path` absent). Early `return None` paths (oversize output, failed-kill deadline) skip the new block, so they add no lines. Normal non-zero exits unchanged.

## Evidence
- `.venv/bin/python -m pytest -q tests/test_tender_parse_broker.py tests/test_tender_ai.py` (Postgres accepting on /var/run/postgresql:5432): all passed, 0 failed (some pre-existing root-only skips).
- `-rA -k` on the new tests: all 9 PASSED: `test_signal_name_known_unknown_and_nonnegative`, `test_worker_killed_by_signal_logs_its_name_on_the_shared_budget`, `test_normal_nonzero_exit_logs_no_signal_line`, `test_sigsys_is_logged_outside_the_quiet_budget_once_per_window`, `test_a_real_sigsys_death_reaches_the_sigsys_limiter`, `test_loop_error_backoff_doubles_and_is_capped`, `test_loop_error_log_is_one_line_per_window_with_suppressed_count`, `test_loop_backs_off_resets_on_success_and_stop_stays_responsive`. The 3 skips in that selection are pre-existing root/setpriv tests.
- Full suite not re-run (builder reports 13667 passed, 0 failed, 17m50s); the change is confined to two functions and the targeted files are green.

## Critical issues
None.

## On the builder's flag (wall-clock SIGKILL on the shared budget)
A wall-clock kill now spends 2 lines of the shared 5/min budget (`worker killed by SIGKILL` from `run_worker` plus `a worker failed, timed out or produced too much output` from `Broker` line 529). A peer that sends slow documents could already drain the budget; this only lowers the number of such events needed from 5 to 3. It cannot hide a SIGSYS line, because SIGSYS has its own limiter (proved by `test_sigsys_is_logged_outside_the_quiet_budget_once_per_window` and the real-death test, both of which exhaust the shared budget first). Not blocking. See suggestion 1.

## Suggestions (non-blocking)
1. `parse_broker.py:433`: the SIGKILL line is redundant with the line-529 failure line for wall-clock kills. Either skip `log_limited` for SIGKILL (the broker sent it) or fold the signal name into the line-529 message so each failure costs one budget slot.
2. `runner.py:262`: with `poll_seconds=0` the back-off is always 0, so a DB outage becomes a hot loop (log is still limited). Production uses the 2.0 default and nothing passes `poll_seconds`, so this is theoretical; a floor such as `max(self.poll, 0.5)` for the base would close it.
3. `runner.py:254`: `or _loop_log["last"] == float("-inf")` is redundant (`now - (-inf)` is `inf`); harmless.
4. `test_loop_backs_off_resets_on_success_and_stop_stays_responsive` replaces `stop_event.wait`, so it checks the wait sequence but not real wake-up on `stop()`. `Event.wait` guarantees that, so acceptable; a 1-thread test calling `stop()` during a 30 s back-off and asserting join < 1 s would make the claim literal.
5. Build note says 4 new tests in `test_tender_ai.py`; there are 3 (8 total plus `test_signal_name...` = 9 is right overall only if the broker file has 5, which it does). Correct the note.
6. Suppressed loop errors lose their tracebacks for up to 60 s, including errors of a different type than the one logged. Acceptable per task; worth a word in the runbook.
