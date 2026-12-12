# T-430 review: broker restart loop exit-status logging, log limits, RLIMIT_CORE

Reviewer run, 2026-12-12. Branch `p/sme-council-tender-drafting/T-430`, head reviewed `febd59ef` (code commit `ba51d2db`).
Diff: `git diff origin/main...origin/p/sme-council-tender-drafting/T-430` (6 files, +170/-6).

## Verdict: CHANGES

One blocking item: the new root test `test_a_killed_broker_is_restarted_by_launch_sh_and_the_kill_is_logged` is flaky (5 failures in about 68 parametrised runs, both the SIGSYS and SIGKILL cases). The product change itself is correct; the fix is test-only and small.

## Summary

- `launch.sh` loop: `rc=$?` is captured immediately after the broker command (the `>/dev/null` redirect does not change `$?`), `[ "$rc" -eq 159 ]` is quoted, both echo lines are fixed strings except the integer `$rc`, and they go to stderr (container log). The single-quoted `sh -c` body contains only double quotes, so there is no quoting break in the outer single-quoted string. `/bin/sh` here is dash, which reports a signal death as 128+n (SIGSYS 31 -> 159, SIGKILL -> 137); bash does the same. The loop still restarts after every exit (`sleep 1; done`), including status 0. No user content or secrets can reach these lines.
- `parse_broker.py`: the three older peer-triggered lines now go through `log_limited` (shared 5 per 60 s budget). Only the integer peer uid is interpolated. Correct.
- `parse_worker.py`: `RLIMIT_CORE (0, 0)` in `set_limits`, set before parsing. Correct; hard limit 0 so the worker cannot raise it back.
- `SECURITY.md`: accurate description of the new lines, the 159 signal and orphan limits.

## Evidence

Environment: root, Python 3.13.18, Postgres 16 local (`pg_isready` accepting), users 10001-10003 already present (`getent passwd 10001 10002 10003` -> t10001/t10002/t10003). Venv at `/opt/t430-review-venv` from `requirements-dev.txt` (a venv under a 0700 scratch dir fails the root tests with `PermissionError` because uid 10003 cannot exec the interpreter; that is an environment issue, not a product bug).

1. Broker and health tests on the branch:
   `python -m pytest -rs tests/test_tender_parse_broker.py tests/test_health_broker.py` -> `77 passed, 1 warning in 26.94s`, 0 skipped (root tests ran).
2. New tests fail on main: with `launch.sh`, `parse_broker.py`, `parse_worker.py` checked out from `origin/main` and the branch's tests, all 8 new tests FAILED (3 rate-limit tests, core-dump test, 2 non-root loop tests, both root restart params). Files restored afterwards; tree clean.
3. Flakiness: first targeted run (`-k "rate_limited or core_dumps or launch_sh or killed_broker"`) had `FAILED ...killed_broker...[31-killed by SIGSYS (status 159]`. Repeating `-k killed_broker`: 6/6 runs pass, then a 25-run loop failed at run 2, then 20 runs gave 1 SIGSYS + 2 SIGKILL failures. Failure:
   ```
   >   assert r.stdout.strip() == "CONNECTED", r
   E   ConnectionRefusedError: [Errno 111] Connection refused
   tests/test_tender_parse_broker.py:1153
   ```
4. Full suite (13,747 tests claimed in the build note) was not re-run by the reviewer; the change is confined to the broker, worker rlimits and launch.sh, all covered by (1).

## Critical issues

### C1. Race in the root restart test (tests/test_tender_parse_broker.py:1142 and :1153)

Why: a broker killed by SIGSYS or SIGKILL never runs its cleanup, so the old `parse.sock` stays on disk. The wait loop at line 1142 accepts "new pid and `parse.sock` exists", which is true as soon as the new python process appears, before it has installed seccomp, unlinked the stale socket (`parse_broker.py:306`), bound and called `listen` (`:310-313`). The connect at line 1153 then hits the stale or not-yet-listening socket and gets `ECONNREFUSED`. About 7% failure rate measured; a flaky gate test on main will block unrelated merges and train people to re-run red tests.

Fix (test-only): make the readiness check "connect succeeds", not "file exists". For example, retry the uid-10001 connect for up to about 5 s (loop on `ConnectionRefusedError`/`FileNotFoundError` inside the `setpriv` child, or poll from the test), or wait until the socket inode changes from the pre-kill `os.stat(...).st_ino` before connecting. Re-run `-k killed_broker` at least 30 times to show it is stable.

## Suggestions (non-blocking)

- S1. The log limiter is one shared budget, so a uid-10001 flood of bad requests can hide `refused a peer with uid N` or `a worker failed` lines for the minute (noted in the build note). Consider a per-message-key budget (a small dict keyed by the fixed prefix) so each kind gets its own 5 per minute. Low risk today since only uid 10001 can reach the socket.
- S2. The SIGKILL line reads "exited with status 137"; adding "(killed by signal 9)" for any `rc > 128` would make container logs easier to read for an operator. Optional.
- S3. `_loop_script()` extracts the loop with a regex; it fails loudly if reshaped, which is acceptable. Moving the loop body into a variable in launch.sh (e.g. `BROKER_LOOP='...'`) would make it trivially extractable, if launch.sh is touched again.
- S4. Production consequence of the same race the test exposed: for about a second after a restart the app gets `ECONNREFUSED`, which already fails closed (`parse_failed`) per SECURITY.md. No change needed; just confirming the product behaviour is safe.

## Security

No new endpoints. No user content in any new log line (only the integer exit status and integer peer uid). Core dumps of a worker holding tenant document content are now disabled. No secrets touched.

## Re-check 1 (head f03b37d7, code 8f6a0546): PASS

What changed since 751aca89: the root restart test now probes with a real `connect` before accepting the new broker (stale-socket race closed), allowing 10 s; `launch.sh` adds `elif [ "$rc" -gt 128 ]` -> `launch.sh: parse broker killed by signal $((rc - 128)) (status $rc), restarting` (159 keeps its SIGSYS line, checked first); the non-root loop test adds status 137; SECURITY.md records security M1 (broker cannot kill uid-10002 workers, wall clock not enforced, residual, fix is T-431), I1 (PR_SET_DUMPABLE 0 is the real core-dump guard, RLIMIT_CORE a backup), I2 (no 159 is not proof of no compromise); the `parse_worker.py` comment matches I1.

Checks:
- C1 resolved. The probe connects as root; the broker refuses uid 0 with a fixed rate-limited line and closes, which is harmless and has no "SIGSYS" in it, so the `("SIGSYS" in text) == (sig == SIGSYS)` assertion still holds.
- Loop quoting: `$((rc - 128))` is inside the single-quoted body, so the inner dash evaluates it; the only interpolated values are integers. Restart behaviour unchanged.
- Docs: the T-403 "enforces the 45 s wall clock itself" claim and the T-430 orphan sentence are corrected; the new text matches the security gate's findings.

Evidence (root, Python 3.13.18, Postgres 16, users 10001-10003 present, venv `/opt/t430-review-venv`):
- `pytest -rs tests/test_tender_parse_broker.py tests/test_health_broker.py` -> `77 passed, 1 warning in 57.45s`, 0 skipped.
- `-k killed_broker`, 32 runs in a loop: `32 PASSED [31-killed by SIGSYS (status 159]` and `32 PASSED [9-killed by signal 9 (status 137]`, 0 failed (before this fix: 5 failures in about 68).
- Full suite not re-run by the reviewer (the change is limited to this test, one shell line and comments/docs).

Verdict: PASS. S1 (per-kind log budget) and security L1 remain non-blocking follow-ups, and M1's code fix is T-431.
