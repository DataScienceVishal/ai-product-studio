# T-388 security gate: parse worker uid, launcher, deploy workflow

- **Branch:** `p/sme-council-tender-drafting/T-388` at `b7f5b4fd`, diff against `main`
- **Reviewer:** security (Opus). Config and code only. Azure was not touched.
- **Verdict:** **CHANGES**: 1 Medium, 3 Low, 2 Info.
- **T-389 L2:** **partly closed.** The worker side is done and verified (details below). Three parts are still open:
  - the jobs now run as root (M1);
  - the app process can now become uid 0 (L1);
  - nothing at runtime proves the worker ran as uid 10002 (L3).

## What I checked and ran

I ran this locally as root, with the real uids 10001 and 10002, using the branch's `app/launch.sh` exactly as the container would. The environment held a fake `AZURE_OPENAI_API_KEY` and `DATABASE_URL`. The probe script is `app_side.py` in my scratchpad, and it was not committed.

| Check | Result |
|---|---|
| App process after `launch.sh` | uid/gid 10001, groups 10001. CapInh, CapPrm, CapEff, CapAmb and CapBnd are all `00000000000000c0` (SETUID and SETGID only). NoNewPrivs 0. |
| Real `ingest.run_worker("txt", ...)` with `PARSE_WORKER_UID=10002` | `ok: true`, text parsed |
| Worker started exactly as `_run` starts it (`env={}`, user/group 10002, `extra_groups=[]`): before `drop_privileges` | uid 10002, CapEff/CapAmb `c0` |
| The worker's environment | `{"LC_CTYPE": "C.UTF-8"}` only (set by Python). **No AI key, no DB URL.** |
| Worker after `set_limits`, `make_undumpable` and `drop_privileges` | CapPrm, CapEff and CapAmb all 0, NoNewPrivs 1 |
| Worker tries `setuid(0)`, `setuid(10001)`, `setgid(0)` | all `EPERM`. **It cannot get root back or become the app uid.** |
| Worker reads `/proc/<app pid>/environ` | `EACCES` |
| Worker execs a setuid binary (`su`) | blocked. In my run the `RLIMIT_NPROC` limit stopped the exec first. NoNewPrivs=1 would block it anyway. |
| `setpriv` missing from PATH | `launch.sh` prints `exec: setpriv: not found` and exits 127. **The container does not start (fails closed).** |
| Runtime bounding set without SETUID/SETGID | `setpriv: setresuid failed`, exit 127. Fails closed. |
| Runtime starts the container as non-root with no capabilities | `setpriv: initgroups failed`, exit 127. Fails closed. |
| App running without capabilities, `PARSE_WORKER_UID=10002` | `PermissionError`, then `{"ok": false, "code": "parse_failed"}`. Fails closed, with no fallback to the app uid. |
| `PARSE_WORKER_UID=abc` | `parse_failed` |
| The app itself, holding the capabilities, calls `setresuid(0,0,0)` | **allowed.** Uid becomes 0 (CapEff still `c0`), and as uid 0 it opened a root-owned 0644 file for writing. See L1. |

- **Pytest:** `pytest tests/test_tender_ingest.py` did not run here because `psycopg` is not installed (the conftest imports it). `infra/test-tender-deploy.sh` did not run either, because `az`/`bicep` are missing. The live probe above covers what `test_worker_drops_capabilities_and_sets_no_new_privs` asserts.
- **Workflow** `.github/workflows/sme-council-tender-drafting-deploy.yml`: I read it in full and diffed it against `_starter-deploy.yml`, which already passed a gate. The only changes are names, paths and the removal of `deploy_shared`.

## Findings

### M1 (Medium): the migrate, purge and cancels jobs now run as root with the default capability set
- **Where:**
  - `app/Dockerfile`: `USER root` plus `ENTRYPOINT ["/usr/local/bin/launch.sh"]`.
  - `app/infra/main.bicep:626-631` (`command: ['alembic']`), `:672-680` and `:717-725` (`command: ['python']`).
- **Detail:** in Container Apps, a container's `command` replaces the image ENTRYPOINT, as it does in Kubernetes ([Container Apps command override](https://azureossd.github.io/2024/01/17/Container-Apps-Using-the-command-override-option), [Tech Community](https://techcommunity.microsoft.com/blog/appsonazureblog/command-override-in-azure-container-apps-container-app-job/4082514)). So all three jobs skip `launch.sh` and run as uid 0 with every default runtime capability.
  - Before T-388 they ran as `appuser`, because the Dockerfile had `USER appuser`. This is a least-privilege regression.
  - These jobs hold the most sensitive credentials in the product: the migrate job's managed identity is the DB migration admin, and the cancels job holds the Stripe key and the DB URL.
  - It also contradicts the claim in `app/SECURITY.md` and in the Dockerfile comment that "the app is never root".
  - The same applies to local `docker run --entrypoint ...`, `docker exec` (it now defaults to root) and the Dockerfile `HEALTHCHECK` (it runs as root under Docker; Container Apps ignores it).
- **Repro:** compile `main.bicep`, then look at the job templates: each has a `command` and no `launch.sh`. The image's default user is root.
- **Fix:**
  - Run every job through a launcher that drops to 10001 with **no** capabilities. For example:
    ```
    command: ['setpriv']
    args: ['--reuid=10001', '--regid=10001', '--init-groups', '--inh-caps=-all', '--bounding-set=-all', '--no-new-privs', '--', 'alembic', 'upgrade', 'head']
    ```
    The jobs never parse uploads, so they need no capabilities. Alternatively, add a `launch.sh --no-caps` mode.
  - Add a `test-tender-deploy.sh` assertion that every job's `command[0]` is the launcher, and not `python` or `alembic`.

### L1 (Low): the app process holds effective CAP_SETUID/CAP_SETGID, so code execution in the app can become uid 0
- **Where:** `app/launch.sh`, which grants ambient SETUID/SETGID, so they are effective in uvicorn.
- **Repro:** the probe above. `os.setresuid(0,0,0)` succeeds in the app process. As uid 0 it owns, and can rewrite, every root-owned file in the image: code under `/app`, site-packages, `/etc/passwd`, and `launch.sh`.
- **Limits:**
  - The bounding set stays at SETUID/SETGID, so it gains no other capability.
  - It is per-replica and ephemeral.
  - An attacker with code execution in the app already holds the app's secrets.
- **Impact:** persistence and tampering inside the replica, and a larger surface for escaping the container. Rated Low because code execution in the app is the precondition.
- **Fix (preferred):** a parse broker.
  - `launch.sh` starts a long-lived parse server as uid 10002 with no capabilities (`setpriv --reuid=10002 ... --inh-caps=-all --bounding-set=-all --no-new-privs`), with an empty environment.
  - The app then runs as 10001 with no capabilities and `--no-new-privs`, and talks to the broker over a socketpair or a unix socket.
  - The broker forks one short-lived worker per upload, as today.
- **Fix (minimum if the broker is deferred):** accept this as a documented residual in `app/SECURITY.md` and fix L2.

### L2 (Low): `worker_ids()` accepts uid 0 or the app's own uid
- **Where:** `backend/app/tender/ingest.py:100-115`.
- **Detail:** the app now has CAP_SETUID, so `PARSE_WORKER_UID=0` would run the parser as uid 0 (owner of all image files) without any warning. `PARSE_WORKER_UID=10001` would silently restore the original T-248 L4 / T-389 L2 exposure. Only the Bicep parameter is checked (`test-tender-deploy.sh:40`). An environment override on the container would bypass that check.
- **Fix:**
  - In `worker_ids()`, refuse `uid <= 0`, `gid <= 0` and `uid == os.getuid()`, then log an error and fail closed with `parse_failed`.
  - Add tests for 0, the app's own uid, and negative values.

### L3 (Low): no runtime evidence that deployed parses run as uid 10002, and the build note's failure mode is wrong
- **Missing check:** the T-389 L2 fix asked for "a deploy smoke check that a parse runs as uid 10002". It is still open: `app/SECURITY.md` says so, and the workflow only runs `smoke.sh`.
- **Wrong failure mode:** `T-388-build.md` risk 1 says that if Container Apps does not start the container as root with the default capabilities, then "parse fails closed (`parse_failed`)". It does not. **The whole container fails to start** (`setpriv` exits 127; repro above). That is still fail-closed, but the symptom is different: the revision is unhealthy, the smoke check fails, and the release stops before traffic moves.
- **Fix:**
  - At startup, when `PARSE_WORKER_UID` is set, spawn a tiny probe through `_run`. Log `parse_worker_uid=<n> cap_eff=0 nnp=1` (no personal data), and refuse readiness, or log at ERROR, if the uid differs or capabilities remain.
  - Have the deploy smoke step check that log line or a non-sensitive health field.
  - Correct the build note.

### I1 (Info): the worker still has network egress
This is documented. Network isolation needs CAP_SYS_ADMIN, which Container Apps does not give. With an empty environment and no `/proc` access to the app, there is no credential to exfiltrate. The worker can only send out the bytes of the upload it is already parsing, which belong to the same tenant.

### I2 (Info): `drop_privileges` runs only when `stream is None`
That is correct for the real worker (stdin). Tests that call `main()` with a stream skip it by design, and the new subprocess test covers the real path.

## Deploy workflow: PASS

| Check | Evidence |
|---|---|
| Trigger | `workflow_dispatch` only. No push, PR or schedule trigger. |
| Permissions | Top-level `contents: read`. `id-token: write` only on the jobs that sign in to Azure. |
| Input injection | `ai_provider` and `billing_provider` are `choice`. `require_email_verification` and `mock_checkout` are `boolean`, mapped to the literals `'true'`/`'false'`. `rollback_to` (free text) goes only through `env: TARGET` (line 516) and is checked against `^ca-${PRODUCT}--[a-z][a-z0-9-]{0,40}[a-z0-9]$` before use. No `${{ inputs.* }}` or `${{ github.event.* }}` appears inside a `run:` script. |
| Secrets | Passed through step `env` only, never on the command line. Tokens are masked with `::add-mask::` after an empty check. Azure sign-in uses OIDC (no stored password), the federated credential is limited to `main`, and the `STUDIO_AZURE_APPROVED` variable is checked. |
| Pinned actions | `actions/checkout@3d3c42e5…` (v7.0.1) and `azure/login@a641126d…` (v3.1.0), pinned by full SHA. |
| CI change | Adds `test-tender-deploy.sh` as a run step on the compiled templates, with no secrets. |

## Section summary
- **Parse worker uid, capabilities and environment:** PASS. No AI key or DB URL in the worker's environment, it cannot regain root or the app uid, and it fails closed in every failure mode I tried.
- **Container and job privileges:** FAIL (M1, L1).
- **Configuration validation:** FAIL (L2).
- **Deploy evidence:** FAIL (L3).
- **Workflow:** PASS.

Board tasks are needed for M1 (blocks go-live) and for L1, L2 and L3. Nothing is exposed right now: nothing is deployed and no secrets were found. No urgent ping is needed.

---

## Re-check 1: `fbf7b07c`. Verdict: **PASS** (L1 stays open as an accepted pre-go-live Low)

I re-ran everything locally as root with the real uids 10001 and 10002, against the branch's `launch.sh`, `main.bicep` and backend. The probe scripts are `app_side.py` and `l2.py` in my scratchpad, and were not committed.

| Item | Status | Evidence |
|---|---|---|
| M1: jobs run as root | **Closed** | All three jobs now run `command: ['setpriv']` with `args: noCapsLauncher + program`. Running that exact launcher as root gives uid 10001, groups 10001, CapPrm, CapEff, CapBnd and CapAmb all 0, NoNewPrivs 1, and `setuid(0)` returns EPERM. `test-tender-deploy.sh` has 4 new assertions (command is setpriv, the launcher string, every job uses it, the programs are unchanged). I could not compile Bicep here (no `az`/`bicep`), so I rely on the builder's 41/41 run. |
| L2: `worker_ids` accepts 0 or the app uid | **Closed** | Under `launch.sh`, `PARSE_WORKER_UID` set to `0`, `-5` or `10001` gives `(-1,-1)`, then an ERROR log, then `parse_failed`. `PARSE_WORKER_GID=10001` (the app's gid) gives `(-1,-1)`. `10002` gives `(10002,10002)` and the parse succeeds. |
| L3: no runtime evidence of uid 10002 | **Closed for merge** | A real parse logs once: `parse_worker_uid=10002 cap_eff_before=00000000000000c0 cap_eff_after=0000000000000000 configured_uid=10002`. A reported uid of 10001 against a configured 10002 means the parse is refused. A missing `_proc` while a uid is configured also means refused. The build note now gives the correct failure mode (the whole container fails to start). The first-deploy smoke step is a manual log check, in `HANDOVER.md` and `infra/README.md`, not an automated workflow step. That is acceptable before the first deploy, and it should become automated once a deploy exists. |
| L1: the app holds effective SETUID/SETGID | **Open (accepted)** | Re-verified: the app can still call `setresuid(0,0,0)` and write root-owned files. The residual is documented in `app/SECURITY.md`, and the fix plan with its verification steps is in `NEXT-T-388.md`. |
| Worker isolation (re-run) | Unchanged, PASS | The worker's environment is `{"LC_CTYPE": "C.UTF-8"}` only. After the drop its capabilities are all 0 and NoNewPrivs is 1. `setuid(0)` and `setuid(10001)` return EPERM, and reading `/proc/<app>/environ` returns EACCES. A real text parse returns `ok: true`. |

**Is L1 acceptable for merge?** Yes, as a pre-go-live Low. My reasons:
- Exploiting it first needs code execution in the app process, and that process already holds every secret in its environment.
- The extra power is uid-0 file ownership inside one ephemeral replica. The bounding set stops it gaining any other capability.
- Nothing is deployed, and a deploy needs Vishal's approval anyway.

It must be fixed (the parse broker) or explicitly accepted by Vishal before real customer data is uploaded, which means before G4/G5 go-live. **Board task needed:** "T-388 L1 parse broker: app runs with zero capabilities", marked as blocking go-live.

**Info (new):**
1. The `_proc` line is reported by the worker itself, so a compromised worker could forge it. It works as a configuration check, not as an attestation. That is acceptable, because the uid switch is enforced by the kernel regardless.
2. If a job ever ran an image older than T-388 (whose default user is `appuser`), `setpriv --init-groups` would fail with exit 127 (verified). That fails closed. Tender has no such images, so this matters only if images built before T-388 are ever used for a rollback.
