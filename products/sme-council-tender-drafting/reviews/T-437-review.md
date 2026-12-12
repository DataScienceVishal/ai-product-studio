# T-437 review

Branch `p/sme-council-tender-drafting/T-437`, reviewed at sha 40edad1e (`git diff main...origin/p/sme-council-tender-drafting/T-437`, 6 files, +59/-14).

**Verdict: PASS**

## Summary
- `parse_broker.run_worker` no longer logs its own "worker killed by <SIG>" line for non-SIGSYS deaths; the name goes into an optional `failure` dict and `Broker.handle` writes one `log_limited` line: "a worker failed, timed out or produced too much output (killed by SIGTERM)". SIGSYS still goes only through `log_sigsys` (own 60 s limiter). Only the signal name is logged, no document content or paths (the new test asserts `tmp_path` is absent from stderr).
- `Runner._loop_error`: base is `max(poll, LOOP_BACKOFF_MIN=0.5)`, so `poll_seconds=0` gives 0.5, 1, 2 ... capped at 30 s.
- `T-435-build.md` runner test count corrected 4 -> 3.

## Caller check (signal deaths never silent)
`grep -rn "run_worker("` over `app/` and `tests/`: the only production caller of `parse_broker.run_worker` is `Broker.handle` (parse_broker.py:520), and it passes `failure=failure`. (`ingest.run_worker` is a different function, the client side.) `Broker.handle` logs on every `out is None and not busy` path, so a non-SIGSYS signal death always yields exactly one shared-budget line with its name. Early returns inside `run_worker` (oversize output, failed reap) skip the signal check, as before, and still get the generic line from `handle`. The `OSError` path is unchanged.

## Evidence
In `app/backend`, Postgres 16 accepting on /var/run/postgresql:5432:
`.venv/bin/python -m pytest -p no:cacheprovider tests/test_tender_parse_broker.py tests/test_tender_ai.py -rA -o addopts=""`
-> `128 passed, 12 skipped, 1 warning in 23.91s`, 0 failed (the 12 skips need root/setpriv/uids 10001-10003). The `ERROR` lines in `-rA` output are captured log records from passing tests, not test errors.
New/changed tests passed: `test_worker_killed_by_signal_reports_its_name_without_its_own_log_line`, `test_killed_worker_spends_one_shared_budget_line_with_the_signal_name` (12 killed workers -> exactly 5 lines, each with "(killed by SIGTERM)"), `test_loop_error_backoff_is_floored_when_poll_is_zero`; unchanged `test_worker_failed_lines_are_rate_limited`, `test_sigsys_is_logged_outside_the_quiet_budget_once_per_window`, `test_a_real_sigsys_death_reaches_the_sigsys_limiter` still pass.
Full suite not re-run by the reviewer; builder's 13669 passed / 0 failed count is from progress dots because addopts `-q` hides the summary line. Pass `-o addopts=""` next time to get a real summary.

## Critical issues
None.

## Suggestions (non-blocking)
1. `parse_broker.py:389` `failure: dict | None = None`: a future caller that omits it gets a signal death with no name logged anywhere (the function returns None silently). Safer default: when `failure is None`, fall back to `log_limited(f"worker killed by {name}")`, or make the parameter required. Today's single caller passes it, so not blocking.
2. A SIGSYS death still produces two lines: the `log_sigsys` line plus the generic shared-budget "a worker failed..." line from `handle` (without a signal suffix). This matches "SIGSYS keeps its own limiter" and is the same as before; worth a comment, or set `failure["signal"]="SIGSYS"` too so the generic line names it.
3. The new broker test filters out lines containing "suppressed"; fine, but asserting the suppressed-count line appears in a later window would pin the budget behaviour end to end.
