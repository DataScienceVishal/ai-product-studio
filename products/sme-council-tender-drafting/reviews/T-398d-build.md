# T-398d build note: TESTPLAN F3 and F4 as e2e tests

Branch `p/sme-council-tender-drafting/T-398d`. No product code changed (backend/ and frontend/ untouched), so the backend pytest suite was not re-run.

## What
- `app/tests/e2e/db_proxy.py` (new): a small asyncio TCP proxy on 127.0.0.1 between the API and Postgres. While the flag file `E2E_DB_DOWN_FLAG` exists it closes all open connections (checked every 0.1 s) and closes new ones at once. Test-only, nothing that ships uses it.
- `app/scripts/e2e.sh`: starts the proxy (port 15432, `E2E_DB_PROXY_PORT`) after migrations; the API's DATABASE_URL points at it; DB drop/create and alembic go direct to Postgres. The trap kills the proxy and checks its port is free. New `E2E_ONLY="tender_outage"` runs only the named scenarios (skips tender_flow and core_flow), for debugging. The real Postgres cluster is never stopped.
- `app/tests/e2e/e2e_app.py`: second hook `E2E_AI_HOLD_FLAG`: while the file exists each AI call waits (max 120 s). Off when the variable is unset.
- `app/tests/e2e/tender_outage.cjs` (new):
  - F3: confirmed pack, evidence, queue Draft with the model held, wait for `running`, cut the DB, let the model answer into the outage, wait 15 s. During the outage `/healthz` is 503 and `/api/auth/me` is 503 (not 401). Restore; the API serves again; the task settles within 100 s as `done` or `failed` with the reader-facing "did not finish" message (no raw text); packs list and session still work; a second Draft on the same pack completes `done` (worker alive).
  - F4: signed in, cut DB, wait until `/healthz` is 503, reload: the outage page ("We can't reach the service right now", Try again) shows, no Sign in heading or password field, URL unchanged. Try again while down keeps the page. DB back, Try again returns to Tender packs, still signed in.
- `TESTPLAN.md` F3/F4 now AUTO e2e; `NEXT-T-398.md` updated.

## Results
Targeted run (`E2E_ONLY=tender_outage`): both scenarios PASS (about 40 s).
Full suite, two runs of `bash scripts/e2e.sh`: both exit 0, 21 E2E PASS lines each, 0 FAIL (42 in total).

## Findings (no fix made)
1. In F3 the draft task ended `failed (internal)`, not `done`: the model answered while the DB was down and the handler's own DB work then raised, so `run_one` logged "ai task crashed" and recorded failure (the final write was retried and landed after the DB returned, per T-397b). This is clear and retryable (the re-draft works), but a transient DB outage mid-handler is not retried automatically and the reader sees the generic "something went wrong on our side" message. Possible improvement: treat connection-class errors in the handler as transient and re-queue. The test accepts done or failed, as the plan says.
2. During the outage the worker logs one "ai worker loop error" with traceback every ~1 s (2 threads). Noisy but it survives; consider a back-off.
3. Race found while writing F4: connections already pooled by the API survive up to 0.1 s after the flag is set, so the test waits for `/healthz` 503 before reloading. Not a product bug.

## Unverified
- The slow-task message from T-397b (5 min) is not exercised, by design.
- The proxy simulates a dropped/refused connection, not a Postgres that accepts connections but hangs (statement timeout path).

## Review follow-up (C1, S1-S3)
- F3 now waits for `/healthz` 503 after cutting the DB and only then releases the model, so the failed path is the normal one. The "worker alive" step handles both outcomes: on `done` it asserts every question has a draft, that Draft returns 409 `nothing_to_draft`, and queues a per-question redraft that must end `done`; on `failed` it clicks Draft again as before.
- F4 "Try again while still down" waits for the `/api/auth/me` 503 response before asserting. `e2e.sh`: trap installed before the first `setsid`; clear error if the proxy port never listens.
- Runs: `E2E_ONLY=tender_outage` 6 of 6 passed (F3 and F4 each time, the draft ended `failed (internal)` every time). Full suite once: exit 0, 21 E2E PASS, 0 FAIL.
- Unverified: the `done` branch of F3 is not reached now that the race is closed, so its code is unexercised (written from the API contract: 409 nothing_to_draft, redraft 202).
