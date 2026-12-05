# T-354 build note: de-flake the cancel budget timing test

## Cause
`test_a_cancel_slower_than_the_idle_timeout_still_counts_each_attempt_and_escalates` used a 0.3 s idle-in-transaction
timeout and a fixed 0.6 s provider sleep, over ESCALATE_AT (10) sweeps. In every sweep the locked transaction sits idle
between statements (todo select, FOR UPDATE, subscription read, ...) in the test process. Under `pytest -n 8` on a
4-core host any stall of the process over 0.3 s outside the cancel lets Postgres end the transaction at the wrong place,
so a sweep returned something other than {cancelled:0, failed:1} (or the attempt was not counted). Ten chances per run.
No production bug: the code under test behaves as designed; the test's timing margin was too thin.

## Fix (test only, `app/backend/tests/test_cancel_budget.py`)
- Idle timeout 300 ms -> 1000 ms (`IDLE_MS`), so ordinary load stalls no longer reach it outside the cancel.
- The fake provider no longer sleeps a fixed 0.6 s. It polls (50 ms, 30 s ceiling) until the row lock is free
  (`FOR UPDATE SKIP LOCKED` from another session succeeds), i.e. until Postgres really ended the idle transaction,
  then raises TimeoutError. The cancel is therefore slower than the idle timeout by construction, on any host.
- Added an assertion that every attempt took the "recording it in a new one" path (the WARNING from
  `_record_failed_attempt`, count == ESCALATE_AT): proof the locked transaction really was killed mid-cancel.
- Unchanged: result == {cancelled:0, failed:1} each sweep, attempts 1..10, distinct last_attempt_at, last_error,
  exactly one CRITICAL "operator" line at ESCALATE_AT.
- Cost: the test now takes about 10 s (was about 6 s).

## Evidence
- Full backend suite, `python -m pytest -n 8 -rA` (Postgres 16 local, 4-core host at load average 10-15 from the suite
  plus another builder's runs): **10681 passed, 25 skipped, 50 xfailed, 0 failed, 0 error** (916 s).
- Loop: `tests/test_cancel_budget.py` run 28 times (24 sequential runs started with the full suite, plus a second loop
  with `-n 4` after it): 28 of 28 passed (3 tests each), no failure, while the host was saturated.
- I could not reproduce the original failure before the fix in the few pre-fix runs I made; the cause above comes
  from reading the code path (10 idle-exposed sweeps with a 0.3 s margin), and the fix removes that margin.
