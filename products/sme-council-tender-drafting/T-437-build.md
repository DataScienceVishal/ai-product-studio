# T-437 build: single failure line per killed worker, runner back-off floor

Branch `p/sme-council-tender-drafting/T-437`.

- `app/backend/app/tender/parse_broker.py`: `run_worker(..., failure=None)` no longer logs a separate "worker killed by <SIG>" line for non-SIGSYS deaths; it stores the name in `failure["signal"]`. `Broker.handle` writes the one shared-budget line: "a worker failed, timed out or produced too much output (killed by SIGTERM)". SIGSYS still uses `log_sigsys`, unchanged.
- `app/backend/app/tender/runner.py`: new `LOOP_BACKOFF_MIN = 0.5`; back-off base is `max(poll, 0.5)`, so `poll_seconds=0` gives 0.5, 1, 2, ...
- Tests: `test_worker_killed_by_signal_reports_its_name_without_its_own_log_line` (replaces the old direct-log test), new `test_killed_worker_spends_one_shared_budget_line_with_the_signal_name` (12 SIGTERM-killed workers give exactly 5 lines, each with the name), new `test_loop_error_backoff_is_floored_when_poll_is_zero`. `test_worker_failed_lines_are_rate_limited` and the SIGSYS tests are unchanged and pass.
- `T-435-build.md`: runner test count corrected from 4 to 3.

## Verification

Command (in `app/backend`): `.venv/bin/python -m pytest -q` (pyproject addopts is `-q`, so the final summary line is suppressed). Counted from the progress output: 13669 passed, 73 skipped, 31 xfailed, 0 failed, 0 errors; run reached 100%.
Targeted run before the full run: parse_broker and ai tests with `-k "worker or loop or sigsys or signal"` all green.

Commit sha: see `git log -1` on the branch (the sha cannot be written inside the commit it describes).
