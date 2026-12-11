# T-401 security re-check (T-389 L1 and L3)

**Branch:** `p/sme-council-tender-drafting/T-401` vs `origin/main`. **Verdict: CHANGES.** L3 is closed. The L1 rate limit and the flat memory both work. But the streamed export now holds **two of the ten pooled DB connections for as long as the client keeps the socket open**, so two free sign-ups can starve every tenant (M1 below). On `main` the same attack holds none.

Environment: FastAPI 0.165.0, Starlette 1.10.0, uvicorn 0.54.0, SQLAlchemy 2.1.9, local Postgres. Pool `db_pool_size=5`, `db_max_overflow=5`, `pool_timeout=10`, `idle_in_transaction_session_timeout=15s` (`config.py:31-34`, `db.py:41`). Probes ran against a live uvicorn server. The scripts were kept out of the repo, as the brief asked: one probe, one disconnect probe and one comparison run on `origin/main`.

| Check | Result | Evidence |
|---|---|---|
| New tests | PASS | 4/4 new tests pass. The related subset (`-k "export or evidence or account or caps or tenant or isolation"`): 1305 passed, 0 failed, 26 skipped, 7 xfailed |
| L1 rate limit 3/hour per tenant | PASS | Live: export calls 2, 3 and 4 by the same tenant returned `200, 200, 429`. The 429 body is `{"error":"rate_limited","message":"Too many attempts...","request_id":...}` with `Retry-After: 3596`. Another tenant still got 200. The check runs after `Depends(owner)` (`account.py:61-63`) |
| L1 flat memory | PASS | Same tenant with 20,000 pages of about 2 KB (export 44.2 MB). tracemalloc peak: streaming iterator 2.5 MB, old `tender_export` 98.8 MB |
| Tenant isolation of the streamed queries | PASS | All 10 `_TABLES` queries use `.where(model.tenant_id == tenant_id)` (`tender_export.py:45`). Users (`account.py:64`), `subscription_of` (`deps.py:60`) and `tokens_this_month` (`ai.py:643-644`) all filter by tenant. The tenant id is taken from `me` before the stream starts. There is no RLS or session context that the private session could miss. Live: the 20,050-row export had 0 rows with a foreign `tenant_id` and no "beta" anywhere in the body. Beta's export contained no "alpha" |
| L3 evidence route shares the search bucket | PASS | `_rate(request, me, "search")` is called before any DB work (`tender.py:539`). Same key `tender_search:{tenant}` as `/evidence/search` (`tender.py:175`). The test interleaves both routes and gets 429 on each after 3 calls; another tenant is unaffected. The only other `search_evidence` caller is the AI draft worker (`draft.py:539`), which is bounded by the AI task slot, so it gives no bypass |
| Error-message leaks | PASS | A mid-stream failure cuts the body (invalid JSON); the client sees no error text. Server logs carry a traceback with SQLSTATE only ("details hidden", `hide_parameters=True`) and no row data. Minor noise: every abandoned or stalled export logs `ERROR unhandled error ... response already started` plus a pool reset error |
| New DoS | **FAIL (M1)** | See below |

## M1 (Medium, new in T-401): stalled export clients exhaust the shared DB pool

- **Cause 1:** in this FastAPI version, a `yield` dependency used by a `StreamingResponse` closes only after the body finishes. So the request's `get_db` session stays checked out for the whole stream, already in a transaction from `subscription_of` and the users select. The stream's own session (`account.py:39`) is the second slot.
- **Cause 2:** the stream session holds its connection across every `yield`, so it moves at the client's pace. Postgres kills both backends after 15 s idle in transaction, but **the pool slots stay checked out** until the response ends. uvicorn has no send timeout, so a client that never reads holds the slots indefinitely.
- **Cause 3, disconnect leak:** when the client closes the socket, the generator's `finally` (`db.close()`) does not run. The stream slot stays checked out until Python's cyclic GC runs. Probe: after close, `checkedout` stayed at 1 for 60 s and dropped to 0 only after `gc.collect()`.
- **Probe numbers:**
  - One stalled export: pool `checkedout=2` at 1, 5, 10 and 14 s; still 2 at 25 s after Postgres had killed both backends.
  - 2 tenants × 3 stalled exports (within the rate limit): `checkedout=10/10` ("Current Overflow: 5"). An unrelated tenant's `GET /api/account/usage` then took 10.0 s and returned **503 `service_unavailable`**.
  - A slow reader taking 64 KB every 5 s held 2 slots for the full 60 s it was watched.
  - **Same attack on `origin/main`:** 10 stalled exports held `checkedout=0`, `/healthz` 200. The old route built the body before sending, so it cost memory (L1) but no connections.
- **Cost to attack:** 5 concurrent exports, which is 2 owner sign-ups at 3 exports each, take the whole replica's pool. The 3/hour limit does not cap how long each export is held. Azure Container Apps ingress timeouts may bound the hold in production, but that was not tested here and should not be relied on.
- **Fix, any one of these that holds no pooled connection across a client-paced `yield`:**
  - (a) Read the head, then `db.close()` the request session in the handler (or drop `get_db` from this route). Fetch each chunk with a short-lived session using keyset paging (`WHERE tenant_id=:t AND id > :last ORDER BY id LIMIT :n`), closing the session before yielding.
  - (b) Spool the export to a temporary file under one bounded DB pass, then stream the file.
  - Also add a small process-wide concurrency cap on exports, for example a semaphore of 2 that returns 429 when full.
  - Make sure cleanup does not depend on GC.
  - **Regression test:** start an export with a non-reading client and assert `engine.pool.checkedout() == 0` within a few seconds, both while it stalls and after it disconnects.

## Not new, noted

- No total character cap on tender pack text (the T-389 optional extra), as `app/SECURITY.md` T-401 already says.
- The `app/SECURITY.md` T-401 residual ("an abandoned export holds one connection until the server notices") understates the problem: it is two connections, held while the client stays connected, and one of them is held after disconnect until GC.
