# T-382 build note: tender CI workflow

File: `.github/workflows/sme-council-tender-drafting-ci.yml` (modelled on `_starter-ci.yml`; same pinned action SHAs and Postgres digest).
Triggers: push touching `products/sme-council-tender-drafting/**` or the workflow, plus `workflow_dispatch`. Concurrency `tender-ci-${{ github.ref }}`, `permissions: contents: read`.

## Jobs
- backend (35 min): pip install with hashes, `alembic upgrade head && alembic check && alembic downgrade base`, `infra/test-db-setup.sh` (REQUIRE_PG=1), `python -m pytest -q`, pip-audit on `requirements.txt`. Tests use the fake AI by default and need no network or model; only `TEST_DATABASE_URL` is set.
- image (15 min): `docker build -t tender:ci -f products/sme-council-tender-drafting/app/Dockerfile products/sme-council-tender-drafting/app`, then curl checks on `/livez`, CSP header on `/verify-email`, `<div id="root">` on `/`, 404 on `/api/nope` (all exist in the tender app).
- frontend (10 min): `npm ci`, `npm test`, `npm run build`, `check_built_html.py`, `npm audit --omit=dev --audit-level=high`.
- e2e (25 min): on main, manual runs and pushes to `p/sme-council-tender-drafting/T-382*` (remove that pattern after merge). Runs `scripts/e2e.sh` (tender_flow, refusal, limits, unicode, core_flow).
- infra (10 min): bicep compile of shared, main, deploy-role and both bicepparam files, `test-bicep-identities.sh`, `cost-guard.sh`, `bash -n` on `infra/*.sh`, `test-deploy-role.sh`.

## Left out
- `infra/test-deploy-workflow.sh`: it checks the starter's `_starter-deploy.yml` / `_starter-ci.yml`, its default path is wrong from `products/<slug>/app` (exits 2 "no workflow"), and no tender deploy workflow exists. Noted in a comment in the workflow. README Tests table updated to say it is not in CI.

## Local results
- Frontend: `npm ci`, vitest 290 passed in 7 files, build OK, `check_built_html.py` OK, `npm audit` 0 vulnerabilities.
- Backend (Postgres 16 local, Python 3.13, CI uses 3.12): migrations up/check/down OK; pytest 13,456 passed, 62 skipped, 31 xfailed, 0 failed, 10 min wall.
- `test-db-setup.sh` 33 passed; `test-deploy-role.sh` 67 passed; `bash -n` on all infra and scripts OK.
- actionlint 1.7.12 (pinned, checksum verified, as in workflow-lint.yml): clean.

## Not verified locally
Docker image build and curl checks, Playwright e2e, bicep compile and the bicep-identity / cost-guard checks (no `az`), pip-audit, Python 3.12. The first CI run on the T-382 branch is the check. README test counts (820 backend, 203 frontend) are stale; not changed.
