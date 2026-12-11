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
