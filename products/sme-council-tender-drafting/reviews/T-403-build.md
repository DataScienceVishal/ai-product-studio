# T-403 build: parse broker, the app holds no capabilities (security gate L1)

Branch `p/sme-council-tender-drafting/T-403` (from main, not merged). Plan: `NEXT-T-388.md` item 2; finding: `reviews/T-388-security.md` L1.

## Design

```
container start (root, default caps)
  launch.sh
   |-- mkdir /run/tender-parse  (10002:10001, 2750)
   |-- setpriv 10002, no caps, env -i:  sh loop --> parse_broker.py  (listens on parse.sock, 0660 parser:appuser)
   |-- wait for the socket (10 s, else exit 1)
   '-- exec setpriv 10001, no caps, no_new_privs --> uvicorn app      (PARSE_BROKER_SOCKET, PARSE_WORKER_UID=10002)

upload:  app --[len+JSON header + SCM_RIGHTS(ro fd)]--> broker --fork--> python -I parse_worker.py  (env={}, stdin=fd, uid 10002)
         app <--[len + worker stdout | {"ok":false,"code":"parse_failed"}]-- broker
```

- Broker (`app/tender/parse_broker.py`, stdlib only): SO_PEERCRED must equal 10001 (else closed, no reply); strict header validation (exact four keys, kind pdf/docx/txt, bounded ints, no bools, header at most 512 bytes, exactly one fd, extra fds closed); 5 s recv timeout; at most 4 concurrent workers (extras get parse_failed) and 16 connections (extras closed); 45 s wall clock and 40 MiB output cap enforced by the broker; every exception is contained per connection.
- `ingest.run_worker`: with `PARSE_BROKER_SOCKET` set it only talks to the broker (connect error, timeout, short or oversize reply, bad JSON, wrong reported uid: `parse_failed`; no in-process fallback). `_proc` uid check kept; `PARSE_WORKER_UID` is the expected uid; `worker_ids` L2 validations kept. Without the socket the old direct path is unchanged (with a uid it needs caps, else fails closed as before).
- `parse_worker.drop_privileges` is now a harmless no-op beyond no_new_privs when it starts with zero caps (verified: the probe shows worker `cap_eff` 0 before and after).
- `launch.sh` has test-only overrides `TENDER_PARSE_DIR` and `TENDER_PARSE_BROKER`.

## Files changed

- new `app/backend/app/tender/parse_broker.py`, `app/backend/tests/test_tender_parse_broker.py` (36 tests)
- `app/launch.sh`, `app/Dockerfile` (comments), `app/backend/app/tender/ingest.py`, `parse_worker.py` (docstring only)
- `app/SECURITY.md` (T-403 section, L1 closed), `HANDOVER.md` (broker note, smoke line now expects `cap_eff_before=0...0`), `app/infra/test-tender-deploy.sh` (launch.sh assertions), `app/infra/main.bicep` (description text only; env vars unchanged, launch.sh exports `PARSE_BROKER_SOCKET`)

## Tests

See the commands and counts at the end of this file.

## Root-probe evidence (real `launch.sh`, uids 10001 and 10002 created locally with useradd)

```
{"uid": 10001, "cap": {"CapInh": "0000000000000000", "CapPrm": "0000000000000000", "CapEff": "0000000000000000",
 "CapBnd": "0000000000000000", "CapAmb": "0000000000000000"}, "nnp": "1", "escaped": false, "ok": true,
 "worker": {"uid": 10002, "cap_eff": "0000000000000000", "cap_eff_after": "0000000000000000"}, ...}
```
`escaped: false` means `os.setresuid(0,0,0)` raised PermissionError. Also asserted: socket `10002:10001 0660`, directory `2750`, broker and loop run as `parser`, no root process left, broker CapBnd 0 and NoNewPrivs 1, broker environ holds only PATH/PWD, uid 65534 gets "denied" on connect.

## Known limits and risks

- Not run on Azure Container Apps. Relies on root at start having CAP_SETUID/SETGID/SETPCAP/CHOWN (default set). If not, the container fails to start (fail closed).
- `az` and `bicep` are not installed here: `infra/test-tender-deploy.sh` and `test-bicep-identities.sh` could not run in full (the script stops at "bicep build failed"). Only the new launch.sh assertions were run by extracting them; all passed. CI should run the full script.
- The broker is not restarted by anything above it: if the `sh` loop itself is killed (only uid 10002 or root can), parses fail closed until the container restarts. Container health is `/healthz` only; it does not probe the broker.
- The 4-worker broker cap is separate from the app's own slot count (`configure`); if the app is configured with more than 4 slots, extras would get `parse_failed` instead of `busy`.
- Workers of different requests share uid 10002 (as before); `make_undumpable` and the anonymous 0600 inode remain the cross-request protection. The app can still ask the broker to parse anything it likes.
- No network isolation for the worker (unchanged).

## Test commands and counts

Postgres 16 local (`pg_ctlcluster 16 main start`, role studio, db tender_test), as CI (`python -m pytest -q`, no xdist):

```
cd app/backend
export TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/tender_test
python3 -m pytest tests/test_tender_parse_broker.py -q      # 36 passed (incl. the 2 root-only launch.sh tests, which ran: sandbox is root)
python3 -m pytest -q                                        # full suite on the final code tree
```
Full suite: 13533 passed, 61 skipped, 31 xfailed, 0 failed (counted from the progress dots, since the repo's `addopts = -q` plus `-q` suppresses the summary line). Only docs and this report changed after that run.


## Fix round 1 (review T-403-review.md and security gate T-403-security.md, both CHANGES)

H1: the broker shared uid 10002 with the workers. Now:

```
launch.sh (root)  mkdir /run/tender-parse (10003:10001, 2750)
  uid 10003 `parsebroker`: sh loop -> parse_broker.py   caps: setuid+setgid only, no_new_privs, env -i, PR_SET_DUMPABLE 0
        |  per request: Popen(user=10002, group=10002, extra_groups=[]) -> parse_worker.py (drop_privileges clears the 2 caps)
  uid 10001 `appuser`: app, no caps. Checks SO_PEERCRED(server) == PARSE_BROKER_UID (10003) before sending the fd.
  uid 10002 `parser`: workers only. Cannot enter the socket directory; cannot signal, ptrace or pidfd_getfd uid 10003.
```

Supervision: the restart loop runs as uid 10003 too (it is the same setpriv chain), so uid 10002 cannot kill or replace it; the broker does not supervise itself (simpler, no extra fork logic).

Also fixed: total 10 s header deadline (L1); `busy` reply mapped to 503 (review L-c); MAX_WORKERS 4 to 2 (1 GiB container); broker logs one stderr line per refusal or failure, stderr stays attached (L-a); `TENDER_PARSE_DIR` is validated (production path or `/tmp/tender-launch-*/run`, no `..`) before root's `rm -rf` (L-b); root tests copy the code to a world-readable temp dir, skip cleanly if uid 10001 cannot run python, look for the broker python process rather than the loop and assert the socket exists (L2, L-e). Not done: broker health probe in `/healthz` (L-d, listed as open).

Evidence from the re-run probes (real `launch.sh`, local uids 10001-10003), all asserted by tests in `test_tender_parse_broker.py`:
- broker: Uid/Gid 10003, Groups empty, CapEff = CapBnd = `00000000000000c0`, NoNewPrivs 1, environ only PATH/PWD/OLDPWD/_.
- as uid 10002 and 65534: listing `/proc/<broker>/fd`, reading `/proc/<broker>/mem`, connecting to and unlinking `parse.sock` all `PermissionError`.
- adapted evil worker (copy of the security gate's, run as the real worker spawned by the broker): `kill(0)`, `kill(9)` on the broker, kill of the loop, `/proc/<broker>/{fd,mem,environ}`, listing the socket dir, unlink, connect: all `PermissionError`; `pidfd_getfd` returned -1 for fds 0-7; the socket and broker were still there afterwards.
- app: all five capability sets 0, NoNewPrivs 1, `setresuid(0,0,0)` refused; parse through the broker ok; worker `cap_eff` `00000000000000c0` before and `0000000000000000` after `drop_privileges`, uid 10002.
- imposter socket served by another uid: the app sends no descriptor and returns `parse_failed`; unset `PARSE_BROKER_UID` also fails closed.
- `test-tender-deploy.sh` still cannot run in full here (no az or bicep); its image/launch.sh section was run by extraction and passes.

Full backend suite on the final tree (`cd app/backend; TEST_DATABASE_URL=... python3 -m pytest -q`): 13539 passed, 61 skipped, 31 xfailed, 0 failed (counted from the progress dots).
