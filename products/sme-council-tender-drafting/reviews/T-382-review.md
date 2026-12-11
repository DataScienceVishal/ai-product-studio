# Review: p/sme-council-tender-drafting/T-382 (f9b1888e)

Verdict: **PASS**

## Summary
Adds `.github/workflows/sme-council-tender-drafting-ci.yml`, a build note and two README cell edits. The workflow is
`_starter-ci.yml` with `products/_starter` replaced by `products/sme-council-tender-drafting/app`. A mechanical diff
against the starter (sed-substituted) shows only these intentional differences: header comment and name, trigger path
widened to `products/sme-council-tender-drafting/**`, backend timeout 15 -> 35, e2e timeout 15 -> 25, e2e `if` adds the
T-382 branch, and the `test-deploy-workflow.sh` step is removed.

## Evidence
- Every referenced path exists on the branch: backend/requirements{,-dev}.txt, alembic.ini, infra/test-db-setup.sh,
  Dockerfile, frontend/package-lock.json, scripts/check_built_html.py, tests/e2e/package-lock.json, scripts/e2e.sh
  (mode 100755), all five bicep/bicepparam files, test-bicep-identities.sh, cost-guard.sh, test-deploy-role.sh.
- Action SHAs (checkout, setup-python, setup-node, cache, upload-artifact) and the Postgres 16 digest are byte-identical
  to the starter.
- `permissions: contents: read`; no secrets; no `pull_request_target`; the only `${{ }}` expressions are `github.ref`
  (concurrency group), `runner.os`, `hashFiles(...)`, `runner.temp`, none interpolated into `run:` scripts.
- actionlint 1.7.12 (tarball sha256 8aca8db9... matches workflow-lint.yml's pin): clean, exit 0.
- Worktree checks: frontend `npm ci`, vitest 7 files / 290 passed, `npm run build` OK, `check_built_html.py dist/index.html` OK;
  `test-deploy-role.sh` 67 passed; `bash -n` on all infra/*.sh clean.
- Omission justified: `test-deploy-workflow.sh` defaults to `$here/../../../.github/workflows/_starter-deploy.yml`, which
  from `products/<slug>/app/infra` resolves to `products/.github/...`; reproduced: "no workflow at ..." exit 2. It also
  hard-codes `_starter-ci.yml` and `products/_starter`, and no tender deploy workflow exists.
- Routes the image job curls exist (`/livez` in routes/health.py; `/verify-email` served by the SPA fallback in errors.py).
- Timeouts: backend 35 min for a 10-min local Postgres run (13,456 tests) is a reasonable ~3x margin; e2e 25 OK.
- e2e `if`: only main, workflow_dispatch, or pushes whose ref starts with `refs/heads/p/sme-council-tender-drafting/T-382`. Sane.

Not run by me: backend pytest (10 min, Postgres), docker image, Playwright, bicep compile, pip-audit. The first CI run
on the branch is the real check; merge only after it is green (CLAUDE.md section 9).

## Critical issues
None.

## Suggestions
1. Trigger path `products/sme-council-tender-drafting/**` (line 12) is wider than the starter's equivalent
   (the app folder). Doc-only commits to reviews/, NEXT.md, build notes, specs will run the full 35-min backend
   suite plus image/infra jobs. Prefer `products/sme-council-tender-drafting/app/**`.
2. Remove the T-382 branch clause from the e2e `if` (line 111) after merge, as the comment says; track it on the board
   so it does not linger. `startsWith` would also match a future T-3820..T-3829 branch.
3. Open a board task to add a tender deploy workflow and re-enable `test-deploy-workflow.sh` with an explicit path
   argument (and fix its default path depth for products/<slug>/app).
4. README test counts (820 backend, 203 frontend) are stale (13,456 / 290); refresh in a docs pass.
5. Later: pytest-xdist could cut the backend job well under 10 min if Actions minutes matter.
