# T-431 build: broker enforces the worker wall clock across uids

Problem (T-430 security M1): in production the broker is uid 10003 with only CAP_SETUID/CAP_SETGID and workers are uid 10002, so
`proc.kill()` from the timer and from `finally` got EPERM. The 45 s wall clock was never enforced and a sleeping worker held one of
the 2 slots for ever.

## Changed (`app/backend/app/tender/parse_broker.py`)
- New `_kill_group(proc, ids, reap)`, used by both the timer and `finally`. With worker ids it spawns
  `python -I -c "os.killpg(pgid, 9)"` via `Popen(user, group, extra_groups=[], env={})` (5 s wait, `log_limited` on failure, falls back to
  `proc.kill()`); without ids it calls `os.killpg`. The whole group dies, grandchildren included.
- Race: kill only while the leader is unreaped (a zombie leader keeps its pid, so the pgid cannot be reused). The main thread now waits
  with `waitid(WEXITED|WNOWAIT)` (no reap) and reaps only under the `reap` lock, which the killer also takes and re-checks
  `proc.returncode` under. Timer firing during `wait` is therefore safe.
- Seccomp: the killer's setgroups(0)/setregid/setreuid to 10002 are exactly what the filter allows (the test runs with it installed).

## Tests
- New root-only `test_wall_clock_kills_a_worker_of_another_uid_and_its_children`: broker started under the launch.sh BROKER_SETPRIV profile
  (uid 10003, setuid+setgid caps only, no_new_privs), `make_undumpable`, `clear_ambient_capabilities`, `install_seccomp(10002,10002)`,
  worker uid 10002 that also spawns a sleeping child, wall_timeout 1 s. Asserts parse_failed in < 10 s, no new uid-10002 process remains,
  broker alive.
- On main's run_worker it FAILS (TimeoutError in `ask`: the broker never replies, the worker is never killed). With the fix it passes.
- Existing `test_worker_wall_timeout_is_enforced_by_the_broker` (no ids) still passes via the killpg path.
- Test env note: created users 10001-10003 and a local Postgres in the sandbox so root tests run.

## Full backend suite (final tree)
`python -m pytest -q -p no:cacheprovider --junitxml=...` in `app/backend`: tests=13740, failures=0, errors=0, skipped=92 (13648 passed).
