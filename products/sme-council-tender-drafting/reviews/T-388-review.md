# T-388 review: tender deploy path (bicep params, worker settings, launch.sh, deploy workflow)

Reviewer gate. Branch `p/sme-council-tender-drafting/T-388`. Asked to review **b7f5b4fd**. While I was reviewing, a second commit **fbf7b07c** ("T-388 security fixes", 17:01:10 UTC) landed on the branch in the same worktree, partway through my first test run. Both commits are reviewed below, each tested in its own detached worktree. No Azure was touched.

## Verdict: **CHANGES**

- **b7f5b4fd: CHANGES.** The three Container Apps jobs run as **root with the default capability set** (H1).
- **fbf7b07c: CHANGES.** It fixes H1 correctly, but it breaks an existing CI check: `test-bicep-identities.sh` fails 1 check (H2), so the tender CI goes red. Fixing H2 is a one-line test update. After that, and with the tests green, I expect PASS. M1 can be a tracked follow-up (already written up in `NEXT-T-388.md`).

## Findings

### H1 (High, b7f5b4fd; fixed in fbf7b07c): the jobs bypass launch.sh and run as root
`app/Dockerfile` switches the image to `USER root` with `ENTRYPOINT ["/usr/local/bin/launch.sh"]`. But `app/infra/main.bicep` (b7f5b4fd lines 626, 672, 717) gives each job a `command:` (`alembic`, `python`, `python`). In Container Apps, `command` replaces the image ENTRYPOINT (Kubernetes semantics), so `caj-tender-migrate`, `caj-tender-purge` and `caj-tender-cancels` run as uid 0 with the default capabilities. On main they ran as `appuser`. This makes things worse than main and contradicts "the app itself never runs as root".
**Fix (done in fbf7b07c):** `command: ['setpriv']` with `--reuid=10001 --regid=10001 --init-groups --inh-caps=-all --bounding-set=-all --no-new-privs --` in front of the original program. I ran exactly those args locally as root: uid 10001, CapEff, CapBnd and CapAmb all 0, NoNewPrivs 1, and `os.setuid(0)` raises EPERM. Good.

### H2 (High, fbf7b07c): the existing CI check `test-bicep-identities.sh` now fails
`app/infra/test-bicep-identities.sh` lines 80-84 still assert `$c.command == ["python"]` and `$c.args == ["-m","app.maintenance","cancels"]`. Output on fbf7b07c: `FAIL cancels job: python -m app.maintenance cancels, container 'cancels', same image variable as the purge job` (1 check failed). The tender CI runs this script (`sme-council-tender-drafting-ci.yml` line 192), so the branch would go red. **Fix:** update that check to expect `["setpriv"]` and args ending in `-m app.maintenance cancels` (with the `noCapsLauncher` prefix), then rerun CI.

### M1 (Medium, both commits; open, written up in `NEXT-T-388.md`): the web app can become root at will
`app/launch.sh` leaves uvicorn (uid 10001) with **effective** CAP_SETUID and CAP_SETGID (CapEff `c0`, checked locally). Any code execution in the web app can therefore `setuid(0)`. I checked this: under `launch.sh`, `os.setuid(0)` succeeded, and the process then rewrote a root-owned 0644 file. The app code in the image is root-owned, so a compromise could persist in the replica until it restarts. The bounding set is cut to setuid and setgid, so no other kernel capability can be gained. The parse worker itself is properly confined: `drop_privileges` zeroes every set and sets no_new_privs before it reads the upload. So the T-389 L2 goal (a compromised *parser* cannot read the app's environ) is met. But "the app process is never root" (Dockerfile, launch.sh, SECURITY.md T-388 section, HANDOVER section 8) overstates it: the app is not root, but it is one syscall away from root. **Fix:** the parse broker described in `NEXT-T-388.md`, or a small helper with file capabilities that can only exec the worker as 10002. Until then, reword the docs to "uid 10001 holding CAP_SETUID/CAP_SETGID (can become any uid)". Not blocking a private demo, but it must be closed or documented before G4.

### M2 (Medium, both commits): the build notes describe the wrong failure mode for launch.sh
`T-388-build.md` "Risky 1" says that if the container lacks root or the capabilities, "parse fails closed (`parse_failed`)". That is not what happens: `launch.sh` is `set -eu; exec setpriv ...`, and setpriv exits **127** with nothing started. Local evidence:
- started as non-root: `setpriv: initgroups failed: Operation not permitted`, rc 127;
- CAP_SETUID missing from the bounding set: `setresuid failed`, rc 127;
- no arguments: rc 1.

This **fails safe for privilege**: it never execs anything as root. But it **fails closed for the whole app**: the revision crash-loops. The deploy workflow smoke-tests the candidate before moving traffic (`smoke.sh`, deploy yml lines 436-451), so a later release would be stopped there. On the first deploy, though, there is no older revision to keep serving, so the demo would be down. Container Apps does give the default Docker capability set (which includes SETUID and SETGID), so this is unlikely to bite. **Fix:** correct the note, and make the first post-deploy check "the revision is Running and a text upload parses". In fbf7b07c the parent also refuses a parse when the worker reports a uid other than the configured one, and logs `parse_worker_uid=` once. Good.

### L1 (Low): the smoke test does not exercise a parse
`smoke.sh` checks health and pages only. A wrong worker uid or missing capabilities would show up only as `parse_failed` on upload. Add a text-upload parse to the deploy smoke test (the builder lists this as item 4).

### L2 (Low): launch.sh is only checked by grep
`test-tender-deploy.sh` checks the launcher with grep. CI runners have root through sudo, so add a runtime check: run `sudo app/launch.sh sh -c 'id -u; grep CapEff /proc/self/status'` and assert `10001` / `c0`, plus a negative case run as non-root that must exit non-zero.

### L3 (Low): one assertion in the workflow check is meaningless
In the embedded Python in `test-tender-deploy.sh`, `assert "STARTER_" not in text and "environment:" not in text.replace(...) or "      environment:" not in text` means nothing useful (`replace` is a no-op, and `or` binds loosely). Change it to `assert "STARTER_" not in text`.

### Info: other docker side effects
With `USER root`, `docker exec` and the Docker `HEALTHCHECK` run as root locally. Container Apps ignores HEALTHCHECK, so this is local only.

## Checks that passed
- **Workflow** (`sme-council-tender-drafting-deploy.yml`): I diffed it against `_starter-deploy.yml`. The only differences are the names (PRODUCT and DB tender, app/ paths, `TENDER_*` Stripe secrets), the dropped `deploy_shared` step, and messages pointing to `_starter-deploy` for shared resources.
  - It is triggered only by `workflow_dispatch`.
  - It has the `STUDIO_AZURE_APPROVED` gate and a main-only check before every `azure/login`.
  - Permissions: top level `contents: read`; `id-token: write` only on the two jobs that sign in.
  - Actions are pinned to the same SHAs as the starter (`actions/checkout@3d3c42e5…` v7.0.1, `azure/login@a641126d…` v3.1.0).
  - No secret is written inline.
  - actionlint 1.7.12 is clean on both workflows.
- **Bicep (0.32.4)**: `main.bicep` and `shared.bicep` build with no errors on both commits.
  - `test-tender-deploy.sh`: **37 passed, 0 failed** on b7f5b4fd, **41 passed, 0 failed** on fbf7b07c.
  - `test-bicep-identities.sh`: all passed on b7f5b4fd; **1 failed on fbf7b07c (H2)**.
  - `cost-guard.sh`: OK.
  - `test-deploy-role.sh`: 67 passed.
  - `test-db-setup.sh`: 33 passed.
  - `bash -n` on every script and `launch.sh`: OK.
  - The web app gets `PARSE_WORKER_UID`; the jobs do not.
- **AI_WORKER_THREADS=2 is sensible.** It is bounded 1..4 (`config.py` has ge=0 le=4; the template requires at least 1 so tasks can't be queued and never run). The deployment is one replica of 0.5 vCPU and 1 GiB. The threads mostly wait on I/O, and calls are capped by `ai_concurrent_calls=8` and 2 per tenant. `WORKER_AI_*` is 180 s, below the 600 s lease. Caveat: `minReplicas: 0` means the runner only exists while the replica is up. A task started just before scale-in can be cut off and is retried after its lease expires, so queued work waits for the next visit. That is acceptable for the demo; mention it in HANDOVER.
- **`drop_privileges` is correct**: ambient clear (tolerates EINVAL), capset v3 to zero, then `PR_SET_NO_NEW_PRIVS`. Any refusal raises, which gives `parse_failed`. It is called after `make_undumpable` and before the upload is read. Locally, under launch.sh, the worker went from `c0` to all-zero with NoNewPrivs 1.
- **fbf7b07c `worker_ids()`** refuses uid or gid ≤ 0 or equal to the app's own (fail closed). The `_proc` uid cross-check refuses a parse when the worker ran as the wrong uid, including when it sent no `_proc`. `_proc_logged` is not thread-safe, but the worst case is a duplicate log line.

## Tests (exact)

Fresh venv (`pip install --require-hashes -r requirements-dev.txt`, Python 3.13.18, pytest 9.2.0). Throwaway Postgres 16.15 on **port 5436** (trust auth, `/var/lib/postgresql/t388rev`, fsync off). **It was stopped and its data directory deleted afterwards**, along with the temporary worktrees. The 148 files were split into 4 pytest processes balanced by test count. I used `-o addopts= -q` so pytest prints the real summary line, and `--junitxml` for an exact tally.

| Commit | Collected (`--collect-only`) | passed | failed | skipped | xfailed |
|---|---|---|---|---|---|
| main 7369823e | 13,570 (148 files) | n/a | n/a | n/a | n/a |
| **b7f5b4fd** run 1 (4 procs; fbf7b07c landed in the last 35 s, so run 2 is the authoritative one) | 13,571 | **13,479** | 0 | **61** | **31** |
| **b7f5b4fd** run 2 (isolated worktree, 8 procs on 4 CPUs) | 13,571 | 13,476 | 3 (timing; pass on rerun) | 61 | 31 |
| **fbf7b07c** (isolated worktree, 8 procs on 4 CPUs) | 13,578 | 13,485 | 1 (timing; passes on rerun) | 61 | 31 |

The 4 failures in the 8-process runs are all wall-clock assertions under CPU oversubscription (8 processes on 4 CPUs): `test_tender_claimcheck_t321.py::test_apply_rules_30kb_span_length_quote_is_fast` (3.5 s vs < 3 s) and `test_tender_claimcheck_t317c.py::test_30kb_many_tiny_units_is_fast` (1.6 s vs < 1 s). Rerun alone, those two files gave **124 passed** on each commit. The 4-process run had 0 failures. In every run, passed + failed + skipped + xfailed equals the collected count exactly.

## The test-count discrepancy (13,479 vs T-387's 15,529)

**The builder's count is correct; T-387's count is wrong.**
- The suite collects **13,570** tests on main and on T-387's commit `fbfd7e30`: `git diff fbfd7e30 main -- app/backend/tests` is empty.
- The branch collects **13,571**: one new test, `test_worker_drops_capabilities_and_sets_no_new_privs` (`test_tender_ingest.py` 98 → 99).
- The builder's 13,479 + 61 + 31 = 13,571, the collected count exactly, and matches my run exactly. It also agrees with the earlier T-383 figure (13,456 passed + 62 skipped + 31 xfailed).
- T-387's total, 15,529 + 60 + 37 = 15,626, is **2,056 more outcomes than there are tests**. One pass over 148 files cannot produce that. There are no subtests or extra parametrization: collection lists the same files and counts on both commits, with no collection errors and no conftest skip.

T-387 counted outcomes "from the progress output" because `addopts = "-q"` plus `-q` hides the summary line. Two things are likely: one or more files were run in two of its four shards (double-counting would also explain +6 xfailed, since `test_tender_claimcheck_t271b.py` has exactly 6), or a hand tally was wrong. It kept no logs, so I cannot name the exact cause. In my logs the dots on the progress lines equal the passed count exactly (13,479), so progress output read correctly gives the right number.

**Recommendation:** count full-suite runs with `-o addopts= -q` (the summary line) or with `--junitxml`, check that the total equals `--collect-only`, and correct the 15,529 figure in `T-387-review.md`.

## Re-check 1 (3ef5aca9): **PASS**

The branch head is now `3ef5aca9`: `4153d0ed` (reviewer fixes) plus a merge of origin/main. The merge brought in only review and board files. Since fbf7b07c, the only code changes under `app/` are a test docstring, `test-bicep-identities.sh`, `launch.sh` and Dockerfile comments, and SECURITY.md. I tested in a fresh detached worktree at 3ef5aca9, with no Azure.

- **H1 (jobs as root): closed.** Unchanged since fbf7b07c. All three jobs use `command: ['setpriv']` + `noCapsLauncher`. Locally that gives uid 10001, CapEff/CapBnd/CapAmb all 0, NoNewPrivs 1, and `setuid(0)` returns EPERM.
- **H2 (identities test red): closed.** `test-bicep-identities.sh` now expects `["setpriv"]` and args that contain `noCapsLauncher`, `app.maintenance` and `cancels`. Result: all checks passed.
- **M1 (app holds CAP_SETUID/SETGID): accepted and tracked.** I found no "never root" claim left in the Dockerfile, launch.sh, SECURITY.md, HANDOVER, T-388-build.md or infra/README. They now say "not root, but keeps CAP_SETUID and CAP_SETGID until the parse broker lands". The broker is T-403 and NEXT-T-388.md item 2; security accepted it as a pre-go-live item. It must close before any real customer data.
- **M2 (failure-mode wording): closed.** The build note, launch.sh, Dockerfile, SECURITY.md and NEXT now say that setpriv exits 127 and the container does not start.
- **Infra tests at 3ef5aca9 (Bicep 0.32.4):**
  - `main`, `shared` and `deploy-role` bicep plus both bicepparam files compile with no errors.
  - `test-tender-deploy.sh`: **41 passed, 0 failed**, both building its own templates and with CI-style file arguments.
  - `test-bicep-identities.sh`: **all checks passed**.
  - `cost-guard.sh`: OK.
  - `test-deploy-role.sh`: **67 passed**.
  - `test-db-setup.sh`: **33 passed**.
  - `bash -n` on all `*.sh` and `launch.sh`: OK.
  - actionlint 1.7.12 is clean on both tender workflows.
  - `test-deploy-workflow.sh` fails ("no workflow at …/_starter-deploy.yml"). This is the known starter-only script with a wrong default path, left out of the tender CI on purpose (CI header lines 6-8). It is not a regression.
- **Builder shard logs (`/tmp/run388_{0..3}.log`):**
  - They hold progress output only. Each ends with `exit 0` and has no summary line.
  - I counted the progress characters myself: passed 1,773 + 5,503 + 3,029 + 3,181 = **13,486**; skipped 4 + 24 + 23 + 10 = **61**; xfailed 1 + 10 + 10 + 10 = **31**; F/E **0**.
  - Total **13,578**, which equals `/tmp/collect388.log` ("13578 tests collected") and my own collect count. The claim checks out.
  - The logs were written at 17:22-17:24, after the 17:19 commit.
  - No backend code changed since fbf7b07c. My own isolated full run of fbf7b07c (13,485 passed + 1 wall-clock flake that passes alone, 61 skipped, 31 xfailed) agrees.
- **Builder's note: `test-tender-deploy.sh` fails 2 checks when `AZURE_OPENAI_DEPLOYMENT` is set but empty.**
  - Reproduced. In two-argument mode, the parameters file is compiled from whatever environment the caller has. With `AZURE_OPENAI_DEPLOYMENT=` it fails "AI deployment is gpt-5-mini by default".
  - The second failure ("database url parameters are empty…") came from my sandbox's own placeholder `AZURE_OPENAI_API_KEY` leaking into `build-params`, not from the empty deployment name.
  - Self-build mode (no arguments) is hermetic (`env -i`) and passes even with the variable set empty.
  - The tender CI build step sets none of these variables, and the deploy workflow falls back to `gpt-5-mini` when the secret is empty (`secrets.AZURE_OPENAI_DEPLOYMENT || 'gpt-5-mini'`).
  - **Low; not a blocker, and fine to fix later:** have CI run `build-params` under `env -i` (or let the script always build its own parameters file), so the default-value assertions cannot pick up the caller's environment.
- **Nit:** a blind replace garbled the docstring of `test_worker_ids_refuses_root_and_negative` (`test_tender_ingest.py` line 1260). It now reads "(the parse fails, the parse fails)". Change it to "(the parse fails; the worker never runs as root)" in any later commit.

**Verdict: PASS.** It can merge once CI on the branch is green. Open follow-ups: T-403 (parse broker), the hermetic build-params for CI, a smoke-test parse step after the first deploy, and the docstring nit.
