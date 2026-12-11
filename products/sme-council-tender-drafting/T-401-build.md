# T-401 build note: T-389 L1 and L3

**L3.** `requirement_evidence` in `app/backend/app/routes/tender.py` now calls `_rate(request, me, "search")`, sharing the evidence-search bucket per tenant.

**L1.** `app/backend/app/routes/account.py` `/api/account/export`:
- Rate limit: new `account_exports_per_hour` (default 3) in `config.py`, key `account_export:{tenant}`, 3600 s window, through the existing limiter `check` (429 `rate_limited` plus `Retry-After`).
- Streaming: `tender_export.iter_tender_export` yields each table as a lazy iterator of row dicts (column selects, `yield_per(account_export_chunk_rows)`, default 500). The route writes the JSON in pieces (`StreamingResponse`, `application/json`). Output has the same keys and order as before (`tenant`, `users`, `subscription`, the ten tables, `ai_tokens_this_month`), compact separators.
- Design choice: the generator opens its own session from `app.state.db.sessions` and closes it in `finally`. FastAPI versions differ in when a `yield` dependency (`get_db`) closes relative to a streamed body, so relying on the request session would be risky; a private session is always correct. Users, tenant and subscription (small, bounded by team size) are read in the handler before streaming; if the DB fails mid-stream the connection is cut (JSON incomplete), which a client sees as an invalid file, not a truncated-but-valid one.
- There was no download filename header on this route before, so none was added or changed.
- `tender_export()` (whole dict) is kept; existing tests use it and it is the reference in the new equality test.

**Tests added:** `tests/test_account_export_stream_t401.py` (3: iterator equals whole builder at chunk sizes 1/5/12/500 with 12 evidence rows; HTTP export parses, equals the reference, chunk size 2 with 7+ rows, no other-tenant data; 429 after the limit, other tenant unaffected) and one in `test_tender_caps_t253.py` (per-requirement route shares the search bucket, 429, other tenant unaffected).

**Command:** from `app/backend`: `TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/tender_test python -m pytest -q`
**Result:** full backend suite, 13,560 passed, 0 failed, 66 skipped, 31 xfailed (counted from the progress dots; the config prints no summary line). Includes the 4 new tests. Frontend untouched, so not run.
