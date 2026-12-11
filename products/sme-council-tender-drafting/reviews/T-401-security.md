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

## Re-check 1 (round 2, commits 0507174b and 51e094e0)

**Verdict: PASS.** M1 is closed: a stalled or vanished export client now holds no pooled DB connection, and the slot is released on every path tested without relying on GC. One new **Low** (L-R1 below): a stalled reader holds a global export slot with no time limit, so 2 tenants can block every other tenant's export for as long as they keep their sockets open. Fix it in a follow-up task; it does not need to block the merge.

Environment as round 1 (FastAPI 0.165.0, Starlette 1.10.0, uvicorn 0.54.0, SQLAlchemy 2.1.9, local Postgres; pool 5 + overflow 5). Live uvicorn in-process, raw sockets with `SO_RCVBUF=4096` that read only the response head. Attackers alpha and beta each had 20,000 pages of 2 KB (about 40 MB export), so the body cannot fit in socket buffers. The probe script was kept out of the repo, as before.

| Check | Result | Evidence |
|---|---|---|
| New tests | PASS | `test_account_export_stream_t401.py`: 9/9 passed on Postgres |
| Stalled-export pool probe (2 tenants x 3 stalled exports) | PASS | Per tenant: `200, 429, 429` (`export_in_progress`, `Retry-After: 30`). Pool `checkedout()` sampled every 0.25 s for 180 s (734 samples): max 1, the last samples 0. The 1 is transient (the probe's own requests during the window). Round 1 was 10/10. Unrelated tenant `GET /api/account/usage`: **200 in 0.023 s** (round 1: 503 after 10.0 s). `/healthz` 200 |
| Disconnect probe | PASS | GC **disabled** (`gc.disable()`), then all 6 sockets closed with RST: both slots released within 0.1 s, pool max 0 afterwards, and gamma's export then returned 200. Graceful FIN close: released within 0.1 s, pool 0. Client that sends the request and closes at once: slots 0, pool 0 |
| Slot release on exceptions before the body | PASS | `subscription_of` patched to raise: 500 `internal_error`, slots 0, pool 0 |
| Slot release on exception after headers | PASS | First page query patched to raise: body cut off (client `RemoteProtocolError`, which is the documented behaviour), slots 0, pool 0 |
| Slot release when the hourly limiter 429s | PASS | Delta's next exports: `200, 429 rate_limited x4`, slots 0 after each, and gamma's export then got 200. The 18 `export_in_progress` refusals delta got during the stall did not use its hourly allowance (its 3 counted were the 500, the cut-off export and the 200) |
| Tenant isolation in the paged queries | PASS | Every page is `select(cols).where(model.tenant_id == tenant_id)` plus `id > :last` (`tender_export.py:45-47`). `tenant_id` comes from `me` before the stream starts. The token count uses `tokens_this_month(db, tenant_id)` in its own session (`account.py:52-53`). Live: gamma's export had 0 rows with a foreign `tenant_id` and no alpha or beta text, with both 40 MB tenants streaming at the same time |
| Global cap used as a lockout | **Low (L-R1)** | See below |

### L-R1 (Low, new in round 2): stalled readers hold the global export slots without a time limit

- **What happens:** `ExportSlots` releases a slot only when the response ends. Nothing bounds how long that takes. The code has no deadline or minimum-throughput check, and uvicorn has no send timeout. With the global cap at 2, two tenants that each start one export and stop reading leave every other tenant with `429 export_in_progress`.
- **Measured:** a third tenant asked every 10 s for 180 s and got 429 every time (18/18). The slots were still held when the probe disconnected. **Locally, the hold is unbounded.**
- **Production bound (not tested):** the Container Apps ingress (Envoy) has a documented default 240 s request idle timeout. That may end a fully stalled stream after about 4 minutes. A slow reader that takes a few bytes per minute is not idle and is not bounded by it. Do not count on the ingress.
- **Cost to the attacker:** 2 owner sign-ups and 1 export each. The hourly limit of 3 does not help, because one export is enough to hold a slot.
- **Why Low:** only the owner-only account export is affected. It is available again as soon as the attacker disconnects. There is no data exposure, the DB pool is not touched (unlike M1), and the rest of the app keeps working. A UK GDPR access request has a one-month response window and can also be served by support.
- **The cap scope:** the caps are per process. That is fine with one uvicorn worker and `maxReplicas = 1`. More replicas raise the global total, which is acceptable.
- **Fix, any one of these:**
  - (a) A wall-clock deadline per export (for example 10 minutes; at 40 MB that still allows about 70 KB/s). When it passes, end the body (truncated) and release the slot.
  - (b) A per-send timeout in `ExportResponse` (`asyncio.wait_for(send(message), 30)`), so a stalled reader is dropped within 30 s.
  - (c) Key the global cap so one tenant cannot hold more than a fair share. The per-tenant cap of 1 already does this, so (a) or (b) is the actual fix.
  - **Regression test:** a non-reading client releases its slot within the timeout, and another tenant's export then gets 200.

M1 from round 1 is **closed**. The round-1 noise item, the ERROR logs on abandoned exports, is also gone: a disconnect is now logged at INFO, and only the deliberately injected page failure logged at ERROR.
