# Review: p/sme-council-tender-drafting/T-396b (5852b5fe) - B-4 DB outage shows Sign in

**Verdict: CHANGES**

## Summary
Mostly right. The frontend now treats only a 401 as signed out. Any other failure of `/api/auth/me` shows an outage screen with Try again and a 15 s auto-retry. The backend maps DB errors to 503 with `Retry-After` and never returns the exception text. Handler order is fine: Starlette picks handlers by MRO, so `OperationalError` matches before `DBAPIError`, and `raise exc` from `_dbapi` reaches `RequestContext`'s last-resort 500, which logs the traceback. Rollback still happens: `get_db`'s `finally: db.close()` rolls back. `team.py` rolls back explicitly before it re-raises. CSP is fine: there are no inline styles, and `check_built_html.py` passes. The problem is that catching every `OperationalError` is too broad, and it breaks an existing test.

## Evidence
- Frontend `npm test`: 8 files, **306 passed**. `npm run build` worked. `check_built_html.py`: ok.
- Backend `test_t396b_db_outage.py test_team.py test_spa.py test_auth.py test_platform.py test_hardening.py`: **2 failed, 277 passed, 1 skipped**.
  - Failing: `tests/test_team.py::test_a_non_deadlock_operational_error_is_not_swallowed_as_409[flush]` and `[revoke]` (`assert 503 == 500`).
  - Both tests pass on `main` (2 passed). The build notes left `test_team.py` out of the verify command.

## Critical issues
1. **`app/backend/app/errors.py:58-65`: every `OperationalError` becomes a "can't reach our database" 503 and loses its traceback.**
   - psycopg maps statement timeouts (`57014 QueryCanceled`), lock timeouts (`55P03`), deadlocks (`40P01`) and serialization failures to `OperationalError`. `db.py` sets `statement_timeout=10s`, so slow queries land here too.
   - `routes/team.py:167-172` re-raises a non-40P01 deadlock or timeout on purpose so it "must not hide". Now it is logged only as `database unavailable OperationalError`, with no SQLSTATE and no stack. That is the test that fails.
   - A 503 status is fine for transient errors (timeouts, deadlocks, serialization). Hiding real bugs (lock-order bugs, slow queries) from the logs is not.
   - Fix, either way:
     - (a) Return 503 only for connection-class failures: `connection_invalidated`, SQLSTATE class `08*`, `57P01`-`57P03`, `53300`, or `orig is None` / pool timeout at connect. Let the others fall through to the 500 path.
     - (b) Keep the 503 for all of them, but log `sqlstate=getattr(exc.orig, "sqlstate", None)` plus `exc_info=True`. The traceback is safe because `hide_parameters=True`, and the old 500 path already logged it. Then update `test_team.py` deliberately, with a reason.
   - Option (a) keeps the team test as it is and is the better fix.

## Suggestions
- `App.tsx` `refresh` (around line 19): unlike `refreshQuiet`, nothing stops a late reply from bringing back a session after sign-out. When `refresh()` fails for a signed-in user (from Billing or verify-email), `outage` becomes true while `me` is set. The hidden 15 s poll then keeps running, and `signOut` / `SESSION_ENDED` never clear `outage`. A `/me` request that is in flight across logout can `setMe(oldMe)`. The impact is small because the next call returns 401 and you land on /login again. Still, call `setOutage(false)` in `signOut` and in the `SESSION_ENDED` handler, and drop late replies the way `refreshQuiet` does.
- The hidden poll while signed in is also unnecessary. Start the interval only when `me === undefined && outage`.
- The Try again button gives no feedback while a retry is running. Disable it, or show "Checking…".
- The backend copy is DB-specific ("can't reach our database"). If you take option (b) above, use a neutral message such as "The service is busy".
- `test_auth_me_with_database_down_is_503_not_401` patches `db.scalar`. Fine as a unit test. An outage-level check (bad DSN or disposed engine) would also cover the connect path, which gives `OperationalError` with `connection_invalidated` False.

## Re-check 1 (54666adb)

**Verdict: PASS**

The tree at `54666adb` was clean: empty `git status` and empty `git diff HEAD`. I did not run the full backend suite; the coordinator is running it.

### Evidence
- `test_t396b_db_outage.py` + `test_team.py` (system python3, local Postgres): **35 passed**. This includes both `test_a_non_deadlock_operational_error_is_not_swallowed_as_409` cases, which failed in the first review.
- Frontend `npm test`: 8 files, **307 passed**. `npm run build`: built. `check_built_html.py`: ok, with no inline script, style or handler.

### Critical issue 1: resolved
- `errors.py` `is_connection_failure` returns 503 only in these cases:
  - `connection_invalidated`
  - SQLSTATE `08*`, `57P01`-`57P03` or `53300`
  - an `OperationalError` with no SQLSTATE (a connect failure)
- A pool `TimeoutError` (which is not a `DBAPIError`) also gives 503 through its own handler.
- Everything else re-raises to the logged 500. That includes `57014`, `55P03`, `40P01` and `40001`, and `test_sqlstate_classes` covers it.
- The log now records the SQLSTATE and the type, and still never the exception text. The response body has no DB text (`test_operational_error_is_503_without_leaking_text`).

### Suggestions: resolved
- `signedOutAt` generation counter:
  - `refresh` drops replies and errors that started before a sign-out.
  - `signOut` and the `SESSION_ENDED` handler bump the counter and clear `outage`.
- The poll now runs only while `me === undefined && outage`.
- The Try again button is disabled and says "Checking…" while a retry runs. A test covers it.

### Remaining nits (not blocking)
- No frontend test proves that a `/me` reply which lands after sign-out is dropped. A one-test addition would lock that in.
- `signOut` bumps `signedOutAt` only after the logout POST resolves. A `/me` request that starts during the POST and returns 200 before it lands is accepted, and is then overwritten by `setMe(null)`. Harmless; noted for completeness.
- The 503 copy is still DB-specific ("can't reach our database"). Now that only real connection failures get it, that is accurate.
