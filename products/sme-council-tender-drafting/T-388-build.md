# T-388 build: tender deploy path (G4 gap 8)

Branch `p/sme-council-tender-drafting/T-388`. Nothing touched Azure: no login, deployment, what-if or resource.

## Changed
- `app/infra/main.bicepparam`: `appName = 'tender'`, image default `acrstudioznp96r.azurecr.io/tender:not-set`, new params for worker settings. The tender copy is its own (`app/infra/`), so the starter's `products/_starter` infra is unchanged.
- `app/infra/main.bicep`: params `aiWorkerThreads` (1..4, default 2), `workerAiTimeoutSeconds`/`workerAiDeadlineSeconds` (180), `parseWorkerUid` ('10002'); web env gets `AI_WORKER_THREADS`, `WORKER_AI_*`, `PARSE_WORKER_UID`. Jobs get none. AI provider azure/fake and `AZURE_OPENAI_DEPLOYMENT` (gpt-5-mini) were already params.
  - Why 2 threads: one replica, 0.5 vCPU, 1 GiB; task threads mostly wait on the model; 2 stays inside the in-process cap (8 calls, 2 per tenant) and leaves web threads free.
- `.github/workflows/sme-council-tender-drafting-deploy.yml`: from `_starter-deploy.yml`; workflow_dispatch only; same `STUDIO_AZURE_APPROVED` gate, main-only OIDC sign-in; PRODUCT/DB_NAME tender; app/ Dockerfile; `TENDER_*` Stripe secrets; no `deploy_shared`.
- Parse worker uid (T-389 L2): `app/launch.sh` (new entrypoint; root only for `setpriv`, then uid 10001 with only CAP_SETUID/CAP_SETGID), Dockerfile (user 10002 existed; entrypoint added, `USER root` for the launcher only), `parse_worker.drop_privileges()` (clears ambient caps, zero capset, no_new_privs; real worker process only) plus a test. Network isolation is NOT done (needs CAP_SYS_ADMIN).
- `app/infra/README.md` ADR link fixed and a tender "Releasing" note; `HANDOVER.md` section 8 rewritten (pending list); `README.md`, `app/SECURITY.md`, tender CI (runs the new test; comment updated).
- `state/BUDGET.md` unchanged: resources are the approved list.

## Tests
- `app/infra/test-tender-deploy.sh`: compiles `main.bicep` and `main.bicepparam` locally (Bicep 0.32.4, same as CI) and asserts appName, image repo, AI_WORKER_THREADS > 0, PARSE_WORKER_UID not 0/10001, WORKER_AI_*, job and identity names (<= 32 chars), no secret value inline (secretRef only, securestring params, no secret-shaped literals), Dockerfile/launcher, workflow shape. **37 passed, 0 failed**; a mutated params file (starter, 0 threads, uid 10001) gives 6 FAILs.
- Existing: `test-bicep-identities.sh` all checks passed, `cost-guard.sh` OK, `test-deploy-role.sh` 67 passed, `test-db-setup.sh` 33 passed, `bash -n *.sh` OK, actionlint 1.7.12 clean on the new workflow and tender CI.
- Full tender backend suite (148 files, 4 parallel processes, Postgres 16 on port 5435, removed after): **13,479 passed, 61 skipped, 31 xfailed, 0 failed** (1766+5503+3029+3181 passed). The T-387 review counted 15,529; I did not find why (its count came from progress output); all four processes exited 0.
- Launcher check, local, real uids: app 10001 CapEff/CapAmb `c0`; worker (uid 10002) before `c0`, after all zero, NoNewPrivs 1.

## Risky, for the reviewer
1. Container Apps behaviour of `launch.sh` is unproven: it assumes the container starts as root with the default capability set. If not, parse fails closed (`parse_failed`) and the log names CAP_SETUID. First deploy check: upload a text file.
2. The image is not built here (Docker daemon not running); `setpriv` comes from util-linux in `python:3.12-slim`.
3. The backend suite count differs from T-387's.
4. A deploy smoke check that a parse ran as uid 10002 (T-389 L2) is not added.
5. T-389 asks for a re-gate on the deployed config.
