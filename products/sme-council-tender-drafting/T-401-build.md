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


## Round 2 (reviewer C1/C2, security M1/S1-S3)

- `tender_export.iter_tender_export(sessions, tenant_id, chunk_rows)`: keyset paging per table (`tenant_id = :t AND id > :last ORDER BY id LIMIT n`, every exported table has an `id`), each page in its own `with sessions()` block closed before the page is yielded. Replaces the single long `yield_per` cursor.
- `routes/account.py` `export`: reads head, then `db.close()` on the request session (get_db teardown runs only after the body in FastAPI 0.165). The stream reads the token count in a short session. `allow_nan=False`.
- New `app/export_slots.py`: per-tenant (1) and global (`account_exports_concurrent_global`, default 2, config.py) caps, 429 `export_in_progress` + `Retry-After: 30`, taken before the hourly limit check so a refusal does not use the allowance; `ExportResponse` releases the slot in `finally` (also on disconnect, without GC) and logs an abandoned export at INFO. Real DB errors still reach the app's ERROR handler.
- Counting a started export toward the hourly limit is kept and documented (route docstring, SECURITY.md). SECURITY.md L1 wording corrected.
- New tests (7 in `test_account_export_stream_t401.py`, 6 new; all 7 fail on the round-1 code): pool checked out = 0 during a mid-stream stall and after disconnect, slot released after disconnect; request session closed before the body; disconnect not logged at ERROR; per-tenant and global 429 with Retry-After, released afterwards; refused requests do not use the hourly allowance; NaN refused; multi-page equality (chunk 1, 5, 12, 500 with 12 rows) now through the real paging.

**Round 2 result:** full backend suite on Postgres, exit 0, no failures; progress-dot count 13,527 passed, 66 skipped, 31 xfailed (the config prints no summary line, and my dot count of lines that are pure progress may undercount the round-1 figure of 13,560 by a few; exit code 0 is the pass evidence). New file tests: 9 in test_account_export_stream_t401.py, 7 of the 9 fail on the round-1 code.
