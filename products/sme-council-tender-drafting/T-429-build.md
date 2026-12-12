# T-429 build note: T-407 review suggestions S1-S3 (parse broker)

Branch `p/sme-council-tender-drafting/T-429` (not merged). Code under test: `63d1bb0c`; the commit on top only adds this note. Final tip SHA is in the hand-off message.

Changed (`app/backend/app/tender/parse_broker.py`)
- S1: in `Broker.handle`, EOF on the peek stays silent (health probes). `TimeoutError` logs `dropped a silent peer after <RECV_TIMEOUT>s`. Other `OSError` logs `dropped a peer on <ERRNO_NAME>` (name only, no peer data). The existing `log` was NOT rate-limited, so the new lines go through `log_limited` (5 per 60 s, fixed format, lock-protected).
- S3: disallowed uid/gid changes (setuid/setreuid/setresuid, setgid/setregid/setresgid, setfsuid/setfsgid, setgroups size != 0) now end in a new label `idkill` = SECCOMP_RET_KILL_PROCESS (SIGSYS, returncode -31). `deny` (EPERM) is unchanged for unshare, setns, clone(CLONE_NEWUSER) and x32; `enosys` for clone3 is unchanged (non-fatal fallback). Module comment above the filter updated.
- S2: comment that setfsuid/setfsgid never report errors via errno (libc returns the old id), hence the kill.
- Broker restart check: `app/launch.sh` already runs the broker in a uid-10003 `sh` loop that restarts it after 1 s, so the premise "nothing restarts it" did not hold. No supervisor added. `app/SECURITY.md` residual section now says: a kill costs a one-second restart, `/healthz` shows `parse_broker: down` meanwhile, uploads fail closed, in-flight parses are lost. It also documents the silent-peer log line.

Tests (`app/backend/tests/test_tender_parse_broker.py`)
- Each id-change case now runs in its own child process; violating calls assert SIGSYS (-31), allowed calls (own ids, -1, setgroups size 0, Popen as 10002) still work, the no-filter control case is kept (asserts no SIGSYS; root variant asserts `setresuid(0,0,0)` succeeds without the filter). New cases: setfsuid/setfsgid, an explicit returncode == -31 test.
- New: silent peer logs one fixed line; connect-then-close logs nothing; other OSError logs errno name only; rate limit (5/min, window rolls over).
- Namespace tests (EPERM/ENOSYS) unchanged and still pass.

Test evidence (local Postgres 16, Python 3.13.18 in this container (earlier runs used 3.12), root, test users 10001-10003 created so the root/launch.sh tests run, serial)
- `python -m pytest tests/test_tender_parse_broker.py tests/test_health_broker.py`: 69 passed, 0 skipped.
- Full backend `python -m pytest -q --junitxml`: junit tests=13739, failures=0, errors=0, skipped=92 (992 s). Skips are fewer than the 97 of T-426 because the root-only tests ran here.
- Not run: frontend tests (untouched), non-x86_64 behaviour.

Risk notes
- A compromised broker making a disallowed id call now dies and the loop restarts it after 1 s; an attacker can repeat this, which only costs restarts and gets logged by nothing (the kill is silent in the container log apart from the loop restarting). Not tested on Azure Container Apps.
