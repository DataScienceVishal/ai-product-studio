# T-403 review: parse broker (security gate L1)

Reviewer, 2026-12-11. Branch `p/sme-council-tender-drafting/T-403` at f2ab1f24, `git diff main...HEAD` (11 files, +813/-37).

**Verdict: CHANGES** (one High finding: the broker shares uid 10002 with the workers it starts, so a compromised worker can take over the broker and see or forge every other tenant's parse.)

## Summary

The change does close L1. The app now runs as 10001 with no capabilities, an empty bounding set and no_new_privs. The broker protocol is careful:
- length-prefixed header with a 512-byte cap;
- exactly one SCM_RIGHTS fd, with extra fds closed and MSG_CTRUNC/MSG_TRUNC refused;
- strict key and int validation that also rejects bools;
- recv timeouts, a wall clock and an output cap enforced by the broker;
- bounded workers and connections, with exceptions contained per connection;
- `close_fds=True` on the worker Popen, so the non-CLOEXEC fds from `recvmsg` do not leak into sibling workers.

On the app side, broker mode never falls back to the in-process worker, and the `_proc` uid check is kept. The shell quoting in the `sh -c` restart loop is correct: the values are passed as positional parameters and are never interpolated.

The design has a gap the old one did not have. Before, no long-lived uid-10002 process existed: each worker was undumpable and short-lived. Now the broker is a persistent uid-10002 process that holds every in-flight upload fd and owns the IPC endpoint the app trusts. It is **dumpable**, and the directory it listens in is **writable by uid 10002**. Code execution in a worker from a malicious PDF/DOCX is exactly the threat the worker sandbox exists for, and it now gives access to other tenants' uploads.

## Tests run

Postgres 16 local, `TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/tender_test`, `-o addopts=""`.

- `tests/test_tender_parse_broker.py tests/test_tender_ingest.py` in the worktree: **141 passed, 1 failed**. The failure is `test_launch_sh_leaves_the_app_with_no_capabilities_and_the_worker_as_10002`, which fails with "the parse broker did not start". The cause is the environment: the worktree sits under `/tmp/claude-0` (mode 0700), so uid 10002 cannot reach `parse_broker.py`.
- Copied the product to a world-traversable dir and ran `tests/test_tender_parse_broker.py` there: **36 passed**, including both root-only launch.sh tests.
- Repro for H1, run as root with the real `launch.sh` and uids 10001/10002:
  - A process running as 10002 with no caps and no_new_privs (exactly what a worker is) listed `/proc/<broker>/fd`, which gave `['0'..'5']`. The broker is dumpable, so `/proc/<broker>/fd/N` and `/proc/<broker>/mem` are reachable.
  - The same process ran `os.unlink(parse.sock)` and rebound its own listening socket at the same path. That succeeded, because the dir is `10002:10001 2750` and its owner has write permission.

## Critical issues

### H1 (High): a compromised parse worker can hijack the broker and read or forge other tenants' parses
- **Where:**
  - `app/launch.sh:23-26`: the directory is owned by 10002 with mode 2750, so uid 10002 can unlink and replace `parse.sock`.
  - `app/backend/app/tender/parse_broker.py:121-139`: the broker never calls `PR_SET_DUMPABLE 0`.
  - `app/backend/app/tender/ingest.py:220-235`: the app does not verify who it is talking to.
- **Why it matters:** workers run as 10002, the same uid as the broker, and they have network access (no isolation, per SECURITY.md). A parser exploit in one tenant's upload can then do any of the following:
  - (a) open `/proc/<broker>/fd/N` (or read the broker's memory) to get other tenants' in-flight uploads;
  - (b) unlink `parse.sock` and bind an impostor that receives every later upload fd from the app and returns forged text, which becomes a cross-tenant prompt-injection channel into tender drafts. The `_proc.uid == 10002` check cannot catch this, because the impostor is 10002 and the field is self-reported anyway;
  - (c) kill the broker and its loop, which stops parsing for every tenant until the container restarts.

  On main, the only 10002 processes were undumpable single-request workers, so this is a regression in tenant isolation, traded for closing a Low finding.
- **Fix (all three):**
  1. Call `prctl(PR_SET_DUMPABLE, 0)` at the top of `parse_broker.main` and fail closed if it is refused. Reuse `parse_worker.make_undumpable`. This also stops `/proc/<pid>/mem` and fd access from sibling workers.
  2. Make the socket path non-writable by 10002:
     - root in `launch.sh` creates the listening socket (for example a small `python3 -I -c` bind as root), sets it to `root:10001 0660` inside a root-owned `0750 root:10001` directory, and hands the listening fd to the `sh` loop, so each restarted broker inherits it (fd 3) instead of binding;
     - the broker then never needs write access to the directory.
  3. Recommended: in `_run_via_broker`, check the server's `SO_PEERCRED` uid equals `PARSE_WORKER_UID` (cheap protection against any other uid). Add a test that a uid-10002 process can neither unlink the socket nor list `/proc/<broker>/fd`.

## Suggestions (Low)

- **L-a** `app/launch.sh:31-32`: the broker's stdout and stderr go to `/dev/null`, and the broker logs nothing. Crashes, restarts and refusals are invisible in Container Apps logs. Send a one-line reason per refusal or crash to stderr and keep stderr attached. The env is already empty, so nothing secret can leak.
- **L-b** `app/launch.sh:17,23`: `rm -rf "$DIR"` runs as root on a path taken from `TENDER_PARSE_DIR`, a test-only override, in the production entrypoint. Refuse any value that is not under `/run/` or a `mktemp` prefix, or drop the override and have tests pass a flag.
- **L-c** `parse_broker.py:186`: when the broker is saturated, the app gets `parse_failed` rather than `busy`, which is indistinguishable from a bad document. Reply `{"ok": false, "code": "busy"}` and map it in ingest. Today the app's slots (`parse_workers` ≤ 2 per process) keep this rare, but several uvicorn workers can reach 4. Note also that 4 × 512 MiB workers exceed the 1 GiB container if they are ever reached.
- **L-d** `/healthz` does not probe the broker. If the `sh` loop dies, every parse fails until a restart. A cheap connect-only probe in the health endpoint would surface it.
- **L-e** `tests/test_tender_parse_broker.py:352,384`: the root-only launch.sh tests fail instead of skipping when the checkout is not traversable by uid 10002, as happened in this sandbox. Add that condition to the `skipif` (for example `os.access` checked as 10002, or a probe `setpriv ... test -r parse_broker.py`).
- **L-f** `parse_broker.py:59-63`: the body read loop is bounded by RECV_TIMEOUT per recv, not in total. A peer sending one byte every 4.9 s can hold a connection slot for about 40 minutes. Only uid 10001 can connect, so this is minor; a total deadline would make it bounded.

## Gate items

- Correctness of protocol framing, fd passing, timeouts and fail-closed behaviour: PASS.
- Shell quoting: PASS.
- Ingest fallback rules: PASS.
- Tenant isolation: **FAIL (H1)**.
- Tests: good behavioural coverage. Add tests for H1 and fix L-e.

## Re-check 1

Branch at cf651a74. I read `git diff ac73f533..HEAD` and ran `tests/test_tender_parse_broker.py` and `tests/test_tender_ingest.py` as root with Postgres: 148 passed, 0 failed, 0 skipped (72+72+4 progress dots; the summary line is suppressed by the config). The root-only `launch.sh` tests ran here.

### Findings from the first review

| Finding | Status | Evidence |
|---|---|---|
| H1 (a): read the broker's fds or memory | Closed | `parse_broker.main` calls `make_undumpable()` first and fails closed. The broker is now uid 10003, not the worker uid. The test checks that uid 10002 and 65534 get `PermissionError` on `/proc/<broker>/fd` and `/proc/<broker>/mem`. |
| H1 (b): replace the socket | Closed | `/run/tender-parse` is `10003:10001 2750`, so uid 10002 cannot enter it. The app checks the server's `SO_PEERCRED` uid against `PARSE_BROKER_UID` before it sends the fd, and fails closed if the variable is unset. Both are tested with an impostor socket. |
| H1 (c): kill the broker or loop | Closed | The loop and the broker are uid 10003, so a worker cannot signal them. The adapted evil-worker test confirms this. |
| L-a | Closed | stderr stays attached, with one log line per refusal or failure. |
| L-b | Closed | The `case` guard allows only `/run/tender-parse` or `/tmp/tender-launch-*/run` with no `..`. |
| L-c | Closed | The broker replies `busy`. Ingest passes it through only in broker mode, and the route maps it to 503 with Retry-After. `MAX_WORKERS` is now 2, which fits the 1 GiB container. |
| L-d | Open (accepted) | There is still no broker probe in `/healthz`. The build notes list it. |
| L-e | Closed | The tests copy the code to a world-readable directory and skip cleanly. |
| L-f | Closed | There is now a total 10 s header deadline. |

### New findings

- **M1 (Medium, follow-up, not blocking): workers inherit CAP_SETUID and CAP_SETGID through the ambient set.**
  - **Where:** `launch.sh` gives the broker `--ambient-caps=+setuid,+setgid`. A uid change from 10003 to 10002 that never passes through 0 keeps capabilities, and ambient capabilities survive `execve`.
  - **What I saw:** I reproduced the setpriv chain. The child spawned with `Popen(user=10002)` had CapEff, CapPrm and CapAmb all set to `c0`, and `setresuid(10001)` succeeded. That means it could take the app's uid and read the app's `/proc/<pid>/environ` (the AI key and the DB URL).
  - **Why it is contained today:** `parse_worker.main` calls `drop_privileges()` (ambient clear, capset to zero, no_new_privs) before it reads stdin, and fails closed if that is refused. The launch test also asserts `cap_eff_after == 0` end to end.
  - **Why it still matters:** one piece of userland code is the only thing stopping an any-uid escape. On main, the kernel gave workers no capabilities at all.
  - **Fix:** in `parse_broker.main`, after `make_undumpable()`, call `prctl(PR_CAP_AMBIENT, PR_CAP_AMBIENT_CLEAR_ALL)` and fail closed. The broker keeps the two capabilities in its permitted and effective sets for `setresuid`. A worker's `execve` then starts it with zero capabilities from the kernel, and `drop_privileges` becomes true defence in depth. Add a test that the worker's `cap_eff` before the drop is `0000000000000000`, and update the test comment at about line 507.
- **L-g:** the `parse_worker.drop_privileges` docstring still says the broker "holds no capabilities" and calls the drop a "harmless no-op" in the container. Both statements are now wrong. Fix the wording along with M1.

### Verdict: PASS

H1 is closed with tested evidence, and the tests are green. M1 should be a follow-up task, done before G4. It is not exploitable today, because the capabilities are dropped before any untrusted input is read.
