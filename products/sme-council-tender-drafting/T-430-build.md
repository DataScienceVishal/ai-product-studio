# T-430 build note: T-429 review/security suggestions (broker restart trace, log limits, core dumps)

Branch `p/sme-council-tender-drafting/T-430` (not merged). Code under test: `ba51d2db`; the commit on top only adds this note. Final tip SHA is in the hand-off message.

Changes
1. `app/launch.sh`: the broker restart loop records the exit status on stderr (container log) as a fixed line, `launch.sh: parse broker exited with status N, restarting`; status 159 (128 + SIGSYS, a seccomp kill) is logged distinctly as `launch.sh: parse broker killed by SIGSYS (status 159, seccomp violation: possible compromise), restarting`. No user content or secrets.
2. Tests (`tests/test_tender_parse_broker.py`): non-root, run the real loop text extracted from launch.sh with a fake interpreter (exit codes 1, 159, 0 restart and log; a process that really dies of SIGSYS logs 159). Root (skip cleanly with a reason when not root or uids 10001-10003 are missing), parametrised over SIGSYS and SIGKILL: kill the real broker under the real launch.sh chain, assert a new broker pid appears with a socket, the matching status line is logged (SIGSYS called out only for 159), and uid 10001 can connect again.
3. `parse_broker.py`: "refused a peer with uid", "refused a bad request" and "a worker failed..." now use `log_limited` (same 5 per 60 s budget as T-429). Three tests (40 peers, 12 bad requests, 12 failing workers each log exactly 5).
4. `parse_worker.py`: `set_limits` sets RLIMIT_CORE (0, 0). Test runs set_limits in a child that first raised the limit and reads back (0, 0).
5. `app/SECURITY.md`: documents the exit-status lines and 159 as the compromise signal, that orphaned workers end at their own RLIMIT_CPU and RLIMIT_AS (and have RLIMIT_CORE 0), and the extended log limit.

Test evidence (Postgres 16 local, Python 3.13.18, root, test users 10001-10003 created, venv from requirements-dev.txt, serial)
- Broker tests: `tests/test_tender_parse_broker.py tests/test_health_broker.py`: all passed, 0 skipped (8 new tests; 77 total).
- All 8 new tests FAIL when launch.sh, parse_broker.py and parse_worker.py are reverted to main (checked).
- Full backend suite, `python -m pytest -q --junitxml` on the committed tree: junit tests=13747, failures=0, errors=0, skipped=92 (1205 s). The 92 skips are the same as T-429's.
- Not run: frontend (untouched), Azure Container Apps.

Risk notes
- The loop's `sh -c` script is read out of launch.sh by a regex in the test; reshaping the loop quoting needs the test regex updated (it fails loudly if not found).
- Log limiter is one shared budget of 5/min across all limited lines, so a flood of one kind can hide another kind for the minute. A SIGSYS kill is not affected: it is logged by launch.sh, not the broker.

## Fix round 1 (reviewer CHANGES, security M1/I1/I2)
Code under test: `8f6a0546` (note commit on top only).
- Flaky root restart test fixed: it now waits until a connect to parse.sock actually succeeds (a stale socket file no longer passes), 10 s allowance. `pytest -k killed_broker` run 45 times: 0 failures.
- launch.sh loop: status > 128 other than 159 logs `killed by signal N (status S)`; loop test extended (137 case), SIGKILL root case expects it.
- SECURITY.md: wall clock is NOT enforced under uid separation (broker has no CAP_KILL; M1, fix is T-431), orphan sentence and the "enforces the 45 s wall clock itself" sentence corrected, residual recorded; core-dump wording (PR_SET_DUMPABLE 0 is the real guard, RLIMIT_CORE a backup; comment in parse_worker.py fixed too); 159 only catches forbidden id changes.
- Broker + health tests: 77 passed. Full backend suite (junit): tests=13747, failures=0, errors=0, skipped=92 (1513 s).
