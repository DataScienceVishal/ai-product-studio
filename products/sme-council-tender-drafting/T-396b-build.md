# T-396b: DB outage no longer looks like sign-out (B-4)

## What changed
- `app/backend/app/errors.py`: handlers turn `OperationalError` and `DBAPIError(connection_invalidated)` into 503 `service_unavailable`
  ("We can't reach our database right now. Please try again in a minute.") with `Retry-After: 30`. The exception text is never returned or logged (only the type). Other DBAPI errors stay 500. `current()` does not catch DB errors, so `/api/auth/me` gives 503, not 401.
- `app/frontend/src/App.tsx`: only a 401 (or SESSION_ENDED) signs out. Any other failure of the session check shows an outage screen ("We can't reach the service right now", "Your work is safe. Try again in a minute.", Try again button) with a quiet 15 s auto retry (cleared on success/unmount). No redirect to /login; /privacy, /terms, /help and sign-in pages still render. api.ts already surfaces the server message for non-401 errors.
- Tests: `app/backend/tests/test_t396b_db_outage.py` (4), 5 new vitest tests in `App.test.tsx`.

## Verify
- `cd app/backend && python -m pytest tests/test_t396b_db_outage.py tests/test_spa.py tests/test_auth.py tests/test_platform.py tests/test_hardening.py -q` (needs local Postgres, studio/studio)
- `cd app/frontend && npm test` (306 passed) and `npm run build`
- `python3 app/scripts/check_built_html.py app/frontend/dist/index.html`
