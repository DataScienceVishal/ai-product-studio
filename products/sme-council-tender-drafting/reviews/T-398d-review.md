# T-398d review: F3/F4 outage e2e (`tender_outage.cjs`, `db_proxy.py`)

Reviewer: reviewer agent, 2026-12-12. Branch `p/sme-council-tender-drafting/T-398d` at `78910e15`, diffed against `origin/main`.

## Verdict: CHANGES

One blocking issue. The F3 scenario is flaky: it failed 1 of my 5 targeted runs. Whether it passes depends on a 0.1 s race, and when the race goes the other way the test's own "draft again" step is refused with 409. Everything else is sound.

## Scope check
- `git diff --name-only origin/main...branch -- app/backend app/frontend` is empty, so no product code changed.
- Test hooks cannot ship. `e2e_app.py` and `db_proxy.py` live under `app/tests/e2e/`. Only `scripts/e2e.sh` references them (`git grep`). The `Dockerfile` copies only `backend/app`, `backend/migrations`, `alembic.ini` and the frontend build. `.dockerignore` excludes `tests` and `backend/tests`. Both hooks are off when their env var is unset, and `e2e.sh` puts the flag files in the run's private log dir.

## Evidence
- Targeted runs, `E2E_ONLY=tender_outage bash scripts/e2e.sh`, run in a separate worktree. Logs are in the reviewer scratchpad.
  - Run 1: exit 0. Draft ended `failed (internal)`.
  - Run 2: **exit 1**. Draft ended **`done`**, then `E2E FAIL (tender database down under a running task (F3)): page.waitForResponse: Timeout 30000ms exceeded`. The API log shows `POST /api/packs/<id>/draft 409` at 17:33:30.481.
  - Runs 3, 4, 5: exit 0, all `failed (internal)`.
- Full suite with `E2E_ONLY` unset: exit 0 in 144 s, 21 `E2E PASS`, 0 FAIL. It ran tender_flow, all 8 scenarios including tender_outage (last), and core_flow.
- After every run, ports 8000, 4173 and 15432 were free and no `db_proxy`/`uvicorn e2e_app` process was left.

## Critical issues

### C1. F3 is non-deterministic, and the `done` outcome breaks the test (`app/tests/e2e/tender_outage.cjs` lines 57-59 and 85-91)
```js
down();
release();
await page.waitForTimeout(OUTAGE_MS);
```
`down()` only writes the flag file. The proxy's `watch()` notices it and cuts connections within up to 100 ms. `release()` runs straight away, and the held AI call polls every 100 ms. So in some runs the model answers and the handler commits its drafts before the proxy cuts. In run 2 the final `UPDATE ... status='done'` commit landed but its acknowledgement was lost (`ai task final write failed; retrying` at 15.082), so the task shows as `done`. The scenario says "the model answers into the outage", but the timing does not guarantee that.

When the task ends `done`, every question already has a draft. The step "the same pack can be drafted again" then clicks "Draft the answers", and the API correctly answers `409 nothing_to_draft` (`routes/tender.py:511`). `queueTask` waits for a 202 that never comes, and the test fails after 30 s. The test accepts `done` in its assertion at line 75 but cannot actually get past `done`. The build note's 3 green runs were the `failed` branch every time.

Fix (test-only):
1. Make the outage real before the model answers. After `down()`, wait until `/healthz` returns 503, as F4 already does (line 108), and only then call `release()`. That makes `failed` the normal path.
2. Make the "worker alive" step work for both outcomes. If the first draft is `done`, prove the worker is alive with a task that is allowed to run, for example `POST /api/requirements/<id>/redraft` on one question via the UI Redraft button. Alternatively, assert that `POST /draft` returns 409 `nothing_to_draft` and queue a redraft. Keep the `done` branch, because a commit whose acknowledgement is lost can still land even after step 1.
3. Optional, but it closes a data-integrity gap: on `done`, assert that drafts really exist for the pack's questions, for example through `GET /api/requirements/<id>/draft`. That way `done` is never a false claim.

## Suggestions (non-blocking)
- S1. `tender_outage.cjs` lines 117-120. In "Try again while still down keeps the outage page", `alert.waitFor()` and the Password count run straight after the click. They can pass against the old DOM before the retry request has returned. Wait for the `/api/auth/me` 503 response, for example with `Promise.all([page.waitForResponse(...503), click])`, before asserting.
- S2. `db_proxy.py`. If the proxy fails to bind, nothing reports it directly. You only see it indirectly, when the readiness check fails or the API reports the DB as down. A short port poll on `$proxy_port` after the `setsid` in `e2e.sh` would give a clear message. This is cosmetic, because `port_free` is already checked up front.
- S3. `e2e.sh`. The proxy starts before `trap cleanup EXIT` is installed. The window is two non-failing lines, so it is negligible, but installing the trap before the first `setsid` is cleaner.
- S4. Product follow-ups from the build note. Both are already logged as findings with no fix, and I agree with them:
  - A handler that hits a connection-class DB error should re-queue rather than end `failed (internal)`.
  - The worker loop logs a traceback every ~2 s during an outage: 8 lines across a 15 s outage in my run 2. It needs back-off.

  Put both on the board as tasks so they are not lost.

## What is good
- `db_proxy.py` is correct for its purpose:
  - It binds `127.0.0.1` only.
  - It runs on a single asyncio thread, so there are no leaked threads.
  - It drops live connections, and refuses new ones (accepts, then closes) while the flag exists.
  - It has a 5 s upstream connect timeout.
  - `e2e.sh` kills its process group, and the port-free wait now covers 15432. Verified free after every run.
  - Migrations and admin steps still go direct to Postgres. The real cluster is never stopped.
- The F3 assertions mean something:
  - `/healthz` 503 and `/api/auth/me` 503 (not 401) during the outage.
  - Recovery to 200.
  - The task settles to a terminal state. On `failed`, a reader-facing alert appears with no raw text.
  - Session and packs list still work afterwards.
  - A second task completes `done`.
- The F4 assertions mean something:
  - The outage alert text and the Try again button appear.
  - No Sign in heading and no password field.
  - The URL is unchanged, so there was no redirect to /login.
  - After recovery, Try again returns to Tender packs.
- The `E2E_AI_HOLD_FLAG` hook is bounded at 120 s, and every path clears it in `finally`.
- `E2E_ONLY` unset keeps the full prior list, with tender_outage appended last, which is right because it cuts the DB. The `[ -n "$only" ] || ... || status=$?` chains short-circuit correctly.

## Re-check 1 (head `e6742601`, diff since `5ba137ba`): PASS

I read every change since `5ba137ba`.

**What changed**

- **C1 fixed.** F3 now waits for `/healthz` to return 503 before it calls `release()`, so the model always answers into a real outage.
- **Worker-alive step handles both outcomes.**
  - If the first draft ends `done`, the test checks that every question has a stored draft. It then asserts that `POST /draft` returns 409 and that a per-question `redraft` returns 202.
  - If it ends `failed`, the test queues Draft again through the UI.
  - In both cases, the newest task (status is ordered `created_at desc`) must end `done`.
- **S1 fixed.** The F4 "Try again while down" step now waits for the `/api/auth/me` 503 response before it asserts.
- **S2 fixed.** `e2e.sh` waits up to 5 s for the proxy port. If the port never opens, it prints `db_proxy.log` and exits 1.
- **S3 fixed.** The trap is now installed before the first `setsid`, and `kill` skips any PID that was never set.

**Evidence**

- Five targeted runs (`E2E_ONLY=tender_outage bash scripts/e2e.sh`, scratch worktree at `e6742601`) all passed: exit 0, 2 PASS and 0 FAIL each, draft ended `failed (internal)` every time. Earlier the race showed up in 1 of 5 runs.
- I forced the `done` branch with a scratch-only mutation: release the model 3 s before `down()`. The mutation was not committed and was reverted.
  - Result: exit 0, both scenarios PASS, draft ended `done`.
  - The API log shows `POST /draft 202`, then `POST /draft 409`, then `POST /requirements/<id>/redraft 202`.
  - So the branch that was flaky before now works.
- After every run, ports 8000, 4173 and 15432 were free and no proxy or API process was left.

**Nits (non-blocking)**

- The `done` branch checks a draft for every requirement and redrafts `reqs[0]` without filtering on `kind === "question"`. That is fine with ScriptedFakeAI, which only extracts questions. If the fixture ever produces non-question items, filter on kind.
- The product follow-ups S4 (re-queue on a connection error, back-off in the worker loop) still need board tasks.
