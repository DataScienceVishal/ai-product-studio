# T-413 round 2 build note

Fixes review C1 (blocking) and S1, S3, S4.

- C1 server: at the wall-time cap `_export_stream` now raises `ExportDeadline` (after the WARNING) instead of returning, so no final `more_body: False` chunk is sent; uvicorn closes the socket unterminated. Note: the request-logging middleware logs it as "unhandled error" and does not re-raise once the response has started.
- C1 client: new `apiJsonDownload` (`frontend/src/api.ts`) reads the body as text and throws on a parse failure (`export_incomplete`) or an aborted read (`network`); both export buttons in `pages/app.tsx` use it, so nothing is saved as `{}`.
- S1: clock injected via module-level `_clock` in `routes/account.py`; the test patches that, not `time.monotonic`.
- S3: `Settings` rejects `account_export_max_seconds >= account_export_slot_max_age_seconds`.
- S4: SECURITY.md residual updated (about 4 owner sign-ups to hold both global slots; abort semantics).
- New tests: backend 3 new (truncated stream raises, config check, no-deadline case) plus the deadline test rewritten; vitest 5 new.

## Tests (exact final tree)
- Backend, Python 3.13, local Postgres: `TEST_DATABASE_URL=... python -m pytest -q -p no:cacheprovider --junitxml=...` gives tests 13,675, failures 0, errors 0, skipped 97, passed 13,578.
- Frontend: `npx vitest run` gives 12 files, 346 passed. `npx tsc --noEmit` clean.
- Review ran Python 3.12; this run used 3.13.

Head sha: see the pushed branch head (the commit adding this file).
