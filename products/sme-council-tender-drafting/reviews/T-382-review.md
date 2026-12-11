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

## Re-check 2 (7e9f7251)

Scope: `git diff 61878af0 7e9f7251`: `test_worker_is_not_dumpable_while_it_reads_the_upload` in
app/backend/tests/test_tender_ingest.py (lines 1169-1211) and `on.push.paths` in
.github/workflows/sme-council-tender-drafting-ci.yml (line 12).

### Test change: PASS
- Still proves T-272 C1. The probe stands in for the worker through the real `ingest.run_worker` spawn path, calls the
  real `parse_worker.make_undumpable()`, forks a child with the same uid that also calls it, and the parent then
  tries `open("/proc/<child>/mem")`. When not root, `PermissionError` is required. Root is exempt (CAP_SYS_PTRACE), and
  the root-independent `PR_GET_DUMPABLE == 0` assertion is still there.
- Run as root: 2 passed (`-k dumpable`).
- Run as non-root (`setpriv --reuid=65534 --regid=65534 --clear-groups`, on a copy of the product tree): 2 passed; 20
  repeated runs all passed, so no flakiness seen.
- Mutation, run as non-root on the copy: made `make_undumpable()` return early. The test fails on `dumpable == 1`.
  With that assertion also removed, the new check fails by itself: `assert 'opened' == 'PermissionError'`. So it
  is not a no-op, and it catches the control being removed. Copy deleted afterwards; the worktree was never edited.
- Flakiness and process handling: the dumpable flag is per-mm and fork copies it, so the child is undumpable from
  the moment it exists. The `sleep(0.2)` race cannot cause a false "opened". `finally` always writes the pipe and
  calls `waitpid(pid)`, so no zombie is left. The child exits with `os._exit(0)`, and if the parent dies it gets EOF
  on `read`. On CI the runner is non-root and pytest runs without sudo, so the assertion really runs there.
- Minor (not blocking): the comments "let the child reach make_undumpable()" and the child's own call suggest a race
  that does not exist; one line saying the flag is inherited across fork would be clearer. In the child, wrap the
  body in `try/finally: os._exit(...)` so an exception can never fall through into the parent's code path.

### Paths narrowing: CHANGES
- It does still trigger on the workflow file and on `products/sme-council-tender-drafting/app/**`.
- But the backend suite depends on product files outside app/ that are not docs:
  - `products/sme-council-tender-drafting/eval/`: the autouse `_ledger_anywhere` fixture in
    app/backend/tests/conftest.py:242-245 imports `eval.ledger` for every test. About 30 test modules import
    eval.score, eval.run, eval.tune_v2, eval.t341_live and the eval/probes/*, harness, replay_data and
    extraction_known_limits files.
  - `products/sme-council-tender-drafting/demo-data/`: test_tender_demo_seed.py:16.
  - `products/sme-council-tender-drafting/reviews/T-350b-fresh.py`: test_tender_claimcheck_t350b.py:176.
- With 7e9f7251, a push that changes only eval/ (for example ledger.py or score.py) or only demo-data/ gets no CI
  run, so a regression can reach main with no red signal. That is a loss of coverage compared with 61878af0. (My
  suggestion 1 above caused this by proposing `app/**` without checking these imports.)
- Fix (line 12):
  `paths: ["products/sme-council-tender-drafting/app/**", "products/sme-council-tender-drafting/eval/**",
  "products/sme-council-tender-drafting/demo-data/**", "products/sme-council-tender-drafting/reviews/*.py",
  ".github/workflows/sme-council-tender-drafting-ci.yml"]`. Better still, move T-350b-fresh.py under app/backend/tests
  and drop the reviews clause. Update the line-2 comment to match.

### Verdict: CHANGES
Only the paths gap is left. The test change is good to merge as it is. Once the paths are widened as above this
is a PASS, and no re-run of the test analysis is needed.
