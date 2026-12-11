# T-401 review: T-389 L1 (account export) and L3 (per-requirement evidence rate limit)

Branch `p/sme-council-tender-drafting/T-401`, diff `origin/main...HEAD` (commits e9212d00, c851e4d1). Reviewer: code reviewer, 2026-12-11.

## Verdict: CHANGES

L3 is correct and tested. L1's rate limit is correct. L1's streaming does not do what the build note and SECURITY.md say: **there is no server-side cursor**, so each table is still fully buffered in process memory. The request session also stays checked out and idle in a transaction for the whole stream. Both need fixing before merge. Neither is a tenant-isolation or data-leak problem.

## Evidence

Environment: a fresh venv from `requirements-dev.txt` (FastAPI 0.165.0, Starlette 1.10.0, SQLAlchemy 2.1.9, psycopg 3.3.9) and local Postgres.

- New and related tests: `pytest tests/test_account_export_stream_t401.py tests/test_tender_caps_t253.py tests/test_team.py tests/test_tenancy.py tests/test_tender_model.py tests/test_tender_t199.py tests/test_ratelimit*.py`: **159 passed**, 0 failed.
- I wrote reviewer probes in a scratch copy of the backend. They drive the ASGI app by hand and are not committed. Results:
  - Cursor kind with the code as written, `db.execute(stmt).yield_per(3)`: psycopg `Cursor` (client side), and `pg_cursors` = 0 while it is being iterated. With `stmt.execution_options(yield_per=3)` instead: `ServerCursor`, `pg_cursors` = 1.
  - Pooled connections checked out while the body streams: **[1, 2]**. The request session from `get_db` is held until the response finishes.
  - Client disconnects after the second body chunk: the pool returns to 0 checked out, so the stream session is closed. OK.
  - Error part-way through the stream (an exception raised after 200 values): status 200 was already sent, the body is cut short (`more_body` still true), the error is logged as `unhandled error`, and the pool returns to 0. That is acceptable. Truncated JSON fails to parse, so the client cannot mistake it for a complete export.
  - Slow client: I set `idle_in_transaction_session_timeout` to 1 s on the stream session (production uses 15 s) and stalled the client for 2 s. The body is invalid JSON after 1328 bytes, because Postgres killed the transaction and the next query failed.

## Critical issues

### C1. `yield_per` is applied after execution, so there is no server-side cursor and memory is not bounded by one chunk
`app/backend/app/tender_export.py:48`: `db.execute(stmt).yield_per(chunk_rows)`.

In SQLAlchemy 2.x, calling `Result.yield_per()` after the statement has run only changes how buffered rows are handed out. The statement has already run on a normal psycopg client cursor, and libpq has already pulled the **entire table's result** for the tenant into memory (probe: `Cursor`, `pg_cursors` = 0). Peak memory is therefore the largest table (`document_pages` or `evidence_items`, which hold full page and policy text). It is not one 500-row chunk.

This is still better than before, since there are no ORM objects, no whole dict and no whole JSON string. But L1 is not closed as claimed, and `app/SECURITY.md:1189` ("over a server-side cursor ... memory is bounded by one chunk") is inaccurate.

**Fix (preferred):** keyset pagination in short transactions. Per table, loop `select(cols).where(tenant_id == t, id > last).order_by(id).limit(chunk)` and commit or close between pages. This gives truly bounded memory, holds no transaction while the client is slow (it also fixes S1), and behaves the same on any driver.

**Fix (minimal):** `db.execute(stmt.execution_options(yield_per=chunk_rows))`, then correct the SECURITY.md wording and accept S1.

Either way, add a test that fails on the current code. For example, assert that `pg_cursors` is at least 1 during iteration (Postgres path), or that each page query has a `LIMIT`. The current equality test passes with or without streaming, so it does not prove streaming.

### C2. The request session stays checked out, idle in a transaction, for the whole stream
`app/backend/app/routes/account.py:63-64` reads `subscription_of` and the users list on the `get_db` session and never commits. With the pinned FastAPI (0.165), `yield` dependencies are torn down after the response body finishes (probe: 2 connections checked out mid-stream).

So every export holds **two** pooled connections (pool size 5 plus overflow 5). The request connection sits `idle in transaction` and is killed by the 15 s `idle_in_transaction_session_timeout` on any export longer than that, so the final `close()` hits a dead connection, which is then invalidated.

The build note says not depending on the request session's lifetime was the design goal, but the handler still opens a transaction on it.

**Fix:** `db.commit()` (or `db.close()`) right after building `head` in `export()`, or build `head` inside `_export_stream` on the stream session. Add a probe-style test asserting `engine.pool.checkedout() <= 1` during streaming.

## Suggestions (not blocking once C1 and C2 are fixed)

- **S1. A slow or stalled reader can truncate the export.** With the current single-transaction design, a stall of more than 15 s in the client's reading (backpressure on a slow link) cuts the export short (probe above, at 1 s). This applies to both the client-cursor and the server-cursor variants. Keyset pagination with a commit between pages removes it. Otherwise, document it as a known limit in SECURITY.md next to the existing "abandoned export" residual. That residual is also slightly wrong: the idle timeout, not disconnect detection, caps how long a connection is held.
- **S2. Failed exports use up quota.** `account.py:62` counts a hit before any work, so a 5xx part-way through still uses one of the 3 hourly exports. Refused (429), 401 and 403 requests do not count, because `owner` runs first and `_local_hit` returns before appending. This is acceptable at 3 per hour. Mention it in the 429 copy or the docs, or raise the default to 5.
- **S3. NaN.** `_json` (`account.py:32`) uses the default `allow_nan=True`, while FastAPI's `JSONResponse` used `allow_nan=False`. A NaN in a float column would now produce invalid JSON instead of a 500. This is unlikely, but `allow_nan=False` matches the old behaviour.
- **S4. Snapshot.** `head` (users and subscription) and the tables are read in different transactions. Under READ COMMITTED each statement had its own snapshot before as well, so this is not a regression.
- **S5. Test strength.** The "no trace of the other tenant" check (`test_account_export_stream_t401.py`, `"beta" not in r.text.lower().replace("alpha", "")`) is weak on its own. The per-key equality with the scoped `tender_export` above it is what actually proves isolation, so this is fine. There are no tests for the disconnect or error paths. Consider adding a test where the generator raises part-way and asserting the session is closed.
- **S6. SQLite.** The product and tests run on Postgres only (`conftest.py`), so SQLite behaviour is moot. With keyset pagination, the code would not depend on the driver anyway.

## What is correct

- **L3:** `routes/tender.py:539` calls `_rate(request, me, "search")` before any DB work. It uses the same key as `/api/evidence/search` (`tender_search:{tenant}`) and is checked per tenant. `test_requirement_evidence_shares_the_search_bucket` covers the shared bucket, the 429 with Retry-After, and that other tenants are unaffected. It passes.
- **Tenant isolation:** every streamed query is `select(cols).where(model.tenant_id == tenant_id)` (`tender_export.py:45`), with the same tables and column set (`_SKIP`) as `tender_export`, and `tenant_id` comes from the authenticated `me`. `tokens_this_month` is called with the same id.
- **JSON structure:** the keys and their order match the old response (`tenant`, `users`, `subscription`, the ten tables, `ai_tokens_this_month`). The writer handles empty tables (`[]`) and the trailing commas correctly. The HTTP test parses the body and compares every table with `tender_export`, with a chunk size of 2.
- **Rate limit:** `owner` runs before `limiter.check`, so non-owners and anonymous callers consume nothing. A 429 does not consume. The per-tenant key is correct.
- **Cleanup:** the stream session's `finally: db.close()` runs on normal completion, on error and on client disconnect (probes: the pool returns to baseline).

---

## Re-check 1 (round 2: commits 0507174b, 51e094e0), 2026-12-11

### Verdict: PASS

C1 and C2 are fixed, and so are security M1 and my S1-S3. The full backend suite is green on Postgres, with exactly the expected +10 tests over `origin/main`. No blocking issues remain. Two follow-ups are listed below (R1, R2). They are worth a board task but should not hold the merge.

### Full suite, run as CI runs it (`python -m pytest -q -p no:cacheprovider --junitxml=...`, `TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/tender_test`, Python 3.12.3, FastAPI 0.165.0, Starlette 1.10.0, SQLAlchemy 2.1.9, local Postgres)

| junit | tests | failures | errors | skipped (of which xfail) | passed | exit |
|---|---|---|---|---|---|---|
| branch head `51e094e0` | 13,663 | 0 | 0 | 97 (66 skip + 31 xfail) | **13,566** | 0 |
| `origin/main` `f335f13e` (separate worktree) | 13,653 | 0 | 0 | 97 (66 skip + 31 xfail) | **13,556** | 0 |

- Diffing the test IDs gives 10 tests only in the branch and none only in main. No test changes status between the two.
- The 10 branch-only tests are the 9 in `test_account_export_stream_t401.py` (3 from round 1 and 6 new) plus `test_tender_caps_t253::test_requirement_evidence_shares_the_search_bucket` (round 1).
- There are no backend changes on `main` since the merge base `c3482ec5`; `main` only gained frontend and e2e changes. So branch = main + 10 is exactly what to expect.
- The builder's "13,527" was an undercount from counting progress dots: the real figure is 13,566, 39 more. Round 1's "13,560" was correct (13,556 + 4). Nothing dropped.

### Probes (scratch `tests/test_probe_t401.py` in a copy of the branch, not committed; ASGI driven by hand)

| # | Check | Result |
|---|---|---|
| P1 | Rows per page query (chunk 3) | evidence page rowcounts `[3,3,3,3,3,3,3,3,3,2]`, 29 items, no duplicate ids. **C1 fixed**: memory is one page. |
| P2 | Stream sessions forced to a 1 s `idle_in_transaction_session_timeout`; client stalls 2 s twice | Valid JSON, all 29 evidence items, no error. **S1 fixed** (round 1: truncated). |
| P3 | During a stall: `pg_stat_activity` idle-in-transaction count, `pool.checkedout()` | `0`, `0`. **C2 / M1 fixed.** |
| P4 | Disconnect, both as `http.disconnect` (ASGI spec 2.3) and as `OSError` on send (spec 2.4, the uvicorn path) | pool 0, slots empty, next export 200 |
| P5 | Error part-way through the stream | 200 already sent, body cut off, logged at ERROR, pool 0, slot released, next export 200 |
| P6 | Handler error before the response (`subscription_of` raises) | 500, slot released by the `except BaseException` |
| P7 | Client gone at the first body chunk | slot released, pool 0 |
| P8 | Concurrent writes after the first evidence page: delete one row already read and one not yet read, insert 6 rows | No duplicates, ordered by id, every row that existed throughout is present exactly once, the deleted-unread row is absent, the deleted-read row is present. Of the inserts, those with ids above the cursor appear and those below do not (ids are uuid4, so this is random). |
| P9 | Request session reused after `close()` | SQLAlchemy reopens on next use, and a second `close()` is a no-op. `get_db`'s teardown is just `db.close()`, and `current` commits before the handler runs (`deps.py:42`), so nothing later uses the session. `/api/account/usage` after an export: 200. |
| P10 | 50 threads call `acquire` for the same tenant | exactly 1 acquired |
| P11-13 | Indexes and keyset cost | See R2 |
| P14 | Request task cancelled while the sync handler is still in the threadpool | **Slot leaked**: the tenant gets 429 `export_in_progress` until the process restarts. See R1. |

**Snapshot semantics (asked for): acceptable.**
- Each page is its own READ COMMITTED read, ordered by a unique, immutable key (`id`). So keyset paging never duplicates or skips a row that exists for the whole export.
- Rows inserted or deleted while the export runs may or may not appear. Tables can also be mutually inconsistent at the edges, for example a draft whose requirement was inserted after `requirements` was paged.
- That matches round 1's per-statement snapshots across tables (my S4). It is documented in SECURITY.md ("Rows inserted or changed while an export runs may or may not appear"). For a GDPR access export taken while the account is in use, this is fine.

**Request-session close:** safe. It runs after every read on that session. `me` was loaded and committed earlier (`expire_on_commit=False`), and only `tenant_id` and already-loaded attributes are used afterwards. The builder's test plus P3 show 0 checked out at the first body byte.

**Slot leak paths:** completion, error, disconnect (both ASGI styles), a pre-response handler error, and a dead socket at the first byte all release the slot (P4-P7). The remaining paths are in R1.

### Follow-ups (not blocking)

- **R1. Slots have no lease, so a missed release is permanent, and a slow reader can hold both global slots.** `app/export_slots.py:67-80` and `routes/account.py:56-67`.
  - (a) P14: if the request task is cancelled while `export()` runs in the threadpool, anyio discards the returned `ExportResponse`. Its `__call__`, and so its `finally`, never run, and the tenant is locked out until restart. Uvicorn does not cancel request tasks on client disconnect, so this is unlikely today. But it fails closed and forever.
  - (b) A client that reads slowly but never stops (a trickle) keeps a slot as long as it likes. Two free-trial owners can keep both global slots (default 2) and refuse every other tenant's export. This is far milder than round 1's M1: no DB connection is held and the rest of the app is unaffected. It does deny GDPR exports, though.
  - Fix: store an acquire time per tenant and treat slots older than N minutes (say 10) as free. Also cap the stream's wall time, for example by checking a deadline in `_export_stream` between pages and stopping (the body is cut off and logged). Add a test that a cancelled handler does not leave the slot held.
- **R2. Keyset cost on three tables without a `(tenant_id, id)` index:** `document_pages`, `claims`, `export_records` (P11). The others get one from their `UNIQUE (tenant_id, id)`.
  - On these three, Postgres runs each page as `ix_<t>_tenant_id` scan + top-N sort over **all** of the tenant's rows (P13 plan: rows=10000, 10001 removed by filter, about 6 ms per page at 20k rows). The whole table therefore costs O(N^2 / chunk).
  - Measured on 20k pages for one tenant, with 300k rows belonging to another tenant: 0.43 s, against 0.16 s with a `(tenant_id, id)` index. At 200k pages it is roughly 400 pages x about 60 ms, still under the 10 s statement timeout per query.
  - Fix: add one migration with `Index(..., "tenant_id", "id")` on those three tables. `document_pages` is the largest table, so it matters most.
- **R3. Doc nit:** SECURITY.md's residual says a stalled client "still holds one request thread". It does not: the sync generator only borrows a threadpool thread for each `next()`, and the stall happens in async `send`. What it holds is a socket and an export slot (R1).
