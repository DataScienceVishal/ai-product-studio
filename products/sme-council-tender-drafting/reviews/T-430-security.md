# T-430 security gate (run 3cd2, security agent; branch head febd59ef)

**Verdict: CHANGES** (documentation only; code sound).

## Evidence
- `pytest tests/test_tender_parse_broker.py` as root, Postgres 16: 70 passed (27 s), incl. new loop tests (status 1/159/0, real SIGSYS -> 159, real launch.sh broker killed with 31 -> 159 line, with 9 -> 137), three rate-limit tests, RLIMIT_CORE test.
- dash: child killed by SIGSYS gives `$?` = 159 (128+31 on x86_64).
- Wall-clock probe: real `parse_broker.run_worker` under the launch.sh setpriv broker profile (uid 10003, CAP_SETUID/SETGID, no_new_privs), `ids=(10002,10002)`, `wall_timeout=0.5`, worker sleeps 8 s: Timer thread `PermissionError: [Errno 1]` from `os.kill`; `elapsed 8.0s`. Bare `Popen(user=10002).kill()` from same profile: same EPERM.

## Checks
1. Injection / log forging via loop: PASS (fixed single-quoted body, positional args set by root, `$rc` integer, broker lines contain no peer bytes).
2. No user content or secrets in logs: PASS.
3. Rate limiting hiding a critical signal: PASS for this diff (159 line comes from sh loop, not limited); see L1.
4. Core dumps off: PASS in effect, comment inaccurate (I1).
5. Restart abuse: PASS (`sleep 1` caps rate; seccomp reinstalled before bind; fail closed while down). See I2.
6. SECURITY.md accuracy: FAIL (M1).

## Findings
- **M1 (Medium, pre-existing, exposed by T-430):** broker (uid 10003, no CAP_KILL) cannot kill workers (uid 10002): EPERM, so the 45 s wall clock is never enforced under uid separation. Test `test_worker_wall_timeout_is_enforced_by_the_broker` runs without `worker_ids`. A worker compromised via a parser bug that sleeps holds one of 2 MAX_WORKERS slots indefinitely (two -> uploads `busy` for all tenants) and survives broker restart as uid 10002 with network. Other tenants' data still protected (workers undumpable). SECURITY.md T-430 orphan sentence and T-403 "enforces the 45 s wall clock itself" are false in the uid-switch setup. **Required on this branch:** correct both statements and record M1 as residual risk (or fix). **Fix task:** killer child that setresuid(10002) then kill(-pgid, SIGKILL); root test with worker_ids under setpriv asserting elapsed < 10 s.
- **L1 (Low):** single shared 5/60 s log budget, no suppressed count; worker SIGSYS (-31, strong compromise signal) gets the generic rate-limited line, returncode not logged. Recommend logging termination signal, -31 outside budget, suppressed count per window. Board task.
- **I1 (Info):** parse_worker.py ~103 comment "even to a piped core_pattern" is wrong (kernel ignores RLIMIT_CORE for pipe patterns except 1); real guard is PR_SET_DUMPABLE 0 set before stdin read. Fix comment/doc wording.
- **I2 (Info):** 159 catches only forbidden id changes; absence of 159 is not absence of compromise. Add a clause to SECURITY.md.
