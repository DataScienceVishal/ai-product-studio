# T-435 / T-432 build note

Branch `p/sme-council-tender-drafting/T-435`.

## What changed
- `app/backend/app/tender/runner.py`: `Runner._loop` backs off on consecutive errors (poll, doubling, capped at `LOOP_BACKOFF_CAP` = 30 s, reset on any successful `run_one`), waiting via `stop_event.wait`. The "ai worker loop error" log is limited to one line per `LOOP_LOG_WINDOW` (60 s) per process under a lock; traceback only on the emitted line; the next emitted line carries "(N similar errors suppressed)".
- `app/backend/app/tender/parse_broker.py`: `run_worker` logs the termination signal name for a negative returncode (`signal_name`, unknown numbers give "signal N"). -31 (SIGSYS) goes through its own limiter `log_sigsys` (one line per 60 s, "(N similar suppressed)"), outside the shared 5/min `log_limited` budget. Other signals use `log_limited`; normal non-zero exits are unchanged. No document content or paths logged.
- Tests: 4 in `tests/test_tender_ai.py` (back-off doubling/cap, log window + suppressed count + traceback, loop reset/stop), 5 in `tests/test_tender_parse_broker.py` (signal names, SIGTERM name, normal exit no signal line, SIGSYS outside budget with suppressed count, real SIGSYS death).

## Tests
Command: `cd app/backend && .venv/bin/python -m pytest -q` (Postgres 16 started locally, user studio)
Result (final tree, exit 0): 13667 passed, 73 skipped, 31 xfailed, 0 failed (counted from the progress dots; this pytest config prints no summary line). Duration 17m50s.
Lint: the repo has no ruff config; `ruff check --select F,E9` on the four touched files: see commit notes (default rules show 291 pre-existing findings in the wider tree).

## Commit
See `git log -1` on the branch (sha reported in the hand-back).
