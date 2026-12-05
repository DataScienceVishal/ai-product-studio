# Review: p/sme-council-tender-drafting/T-354 (head e018be29)

Verdict: **PASS**

## Summary
Test-only de-flake of `tests/test_cancel_budget.py::test_a_cancel_slower_than_the_idle_timeout_still_counts_each_attempt_and_escalates`.
`git diff origin/main...HEAD --stat`: only `app/backend/tests/test_cancel_budget.py` and `T-354-build.md`. No production change.

## What the test proves, before and after
- Before: 0.3 s idle timeout, provider sleeps a fixed 0.6 s. The premise (Postgres kills the locked transaction during the
  cancel) was assumed, not checked, and a process stall elsewhere could kill it at the wrong statement.
- After: 1000 ms idle timeout; the fake provider polls from a separate session with `FOR UPDATE SKIP LOCKED` until the row
  lock is free, i.e. until Postgres has really terminated the idle transaction, then raises `TimeoutError`. The cancel is
  slower than the idle timeout by construction.
- New assertion: exactly `ESCALATE_AT` (10) WARNINGs "could not record a failed cancel in the locked transaction"
  (emitted at `app/routes/billing.py:276`, `_record_failed_attempt` except branch). This proves every attempt took the
  fresh-transaction path, which is the behaviour under test. Strictly stronger than before.
- Unchanged assertions: per-sweep result, attempts 1..10, distinct non-null `last_attempt_at`, `last_error` contains
  `TimeoutError`, one CRITICAL at `ESCALATE_AT`.

## Hang check
The poll loop is bounded (30 s ceiling per attempt, 50 ms step), then raises. The lock-check session rolls back each time.
No unbounded wait.

## Evidence (this review, Postgres 16 local, 4 cores, load average about 10 from other runs)
- 5 sequential runs of `tests/test_cancel_budget.py`: 3/3 passed each.
- 1 run with `-n 4` (file given twice): all passed.
- 4 concurrent invocations of the file: all passed (teardown 76-117 s there is session-level test-database cleanup under
  contention, not the test; in an isolated run teardown is 0.14 s).
- Isolated run: target test call 10.67 s (build note said about 10 s).

## Suggestions (non-blocking)
1. If the 30 s ceiling is ever hit, `AssertionError` is raised inside the provider and the sweep may catch it as an
   ordinary cancel failure, so the test keeps going (up to 10 x 30 s = 300 s) before failing on the WARNING count or
   `last_error` check. Bounded, but slow and the message is indirect. Consider recording a flag and failing fast after
   the sweep, or a lower ceiling (e.g. 10 x IDLE_MS).
2. `_SlowDown.idle_seconds` is stored but unused; drop it or use it for the ceiling.
3. Build note admits the original flake was not reproduced; the root cause is inferred. Fine for a test-only change,
   and the new premise assertion would surface any different cause.
