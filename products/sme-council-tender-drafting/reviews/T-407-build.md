# T-407 build note

## Changed
- app/SECURITY.md (T-403 section, Residual): the "at worst ask it to start workers as 10002" claim is corrected. Code execution inside the broker (uid 10003, CAP_SETUID/CAP_SETGID) can setresuid(0) and own root's files (security L3). Precondition and the seccomp mitigation are stated. The "broker is not health-checked" sentence was dropped.
- app/backend/app/tender/parse_broker.py: seccomp BPF filter (`build_seccomp_filter`, `install_seccomp`, ctypes prctl, no dependency), installed in `main()` after no_new_privs/undumpable/ambient clear and before the accept loop.
  - Checks arch == x86_64 (else KILL_PROCESS), refuses x32 numbers with EPERM.
  - setuid/setreuid/setresuid/setfsuid and the gid forms: every id arg (low 32 bits) must be the worker id or 0xffffffff, else EPERM. setgroups only with size 0. Everything else allowed.
  - Non-x86_64: skipped with one log line. x86_64 install failure: broker exits 1 (fail closed).
  - Popen(user=, group=, extra_groups=[]) uses setgroups(0), setregid, setreuid: confirmed workers still start as 10002 under the filter (root test).
  - A connect-then-close (no header) is now handled quietly (MSG_PEEK sees EOF, no log line, slot freed).
- app/backend/app/routes/health.py: `parse_broker` in /healthz ("ok"/"down"/"off"), connect-only probe, 0.5 s timeout, SO_PEERCRED uid must equal PARSE_BROKER_UID. Status code stays DB-driven. ERROR "health check: parse broker unreachable" at most once per 60 s.

## Tests
- tests/test_health_broker.py (new, 7): off, ok, wrong uid, unset uid, down keeps 200 and rate-limited log, quick answer, real broker survives probes quietly and frees slots.
- tests/test_tender_parse_broker.py (+8, +1 assertion): unprivileged tests that tell filter from kernel (worker id set to a foreign id so setuid(own uid) gets EPERM only with the filter), own ids allowed, no worker ids, root test under the broker's exact setpriv capabilities (setresuid/setuid/setreuid/setresgid/setgid/setgroups([0]) refused, setgroups([]) and worker-id switch allowed, Popen as 10002 works), non-x86 skip, main fails closed, main order; launch.sh broker status asserts `Seccomp: 2`.
- Broker/health/platform files first: 65 passed, then 61 passed after the final edits.
- Full backend suite (`-n 3`, junit /tmp/t407-junit.xml): 13639 passed, 61 skipped, 31 xfailed, 0 failures, 0 errors (junit tests=13731, skipped=92 incl. xfail), 701 s.

## Notes
- Sandbox setup only: users 10001-10003, a local Postgres role `studio`, pytest-xdist were installed in the container.
- Not done: Azure Container Apps check that its default seccomp profile leaves prctl(PR_SET_SECCOMP) allowed (docker default does); if refused, the broker exits and the container does not start (fail closed by design). The filter does not restrict other syscalls.
