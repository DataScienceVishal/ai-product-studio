# T-431 build: broker enforces the worker wall clock across uids

Problem (T-430 security M1): in production the broker is uid 10003 with only CAP_SETUID/CAP_SETGID and workers are uid 10002, so
`proc.kill()` from the timer and from `finally` got EPERM. The 45 s wall clock was never enforced and a sleeping worker held one of
the 2 slots for ever.

## Changed (`app/backend/app/tender/parse_broker.py`), fix round 1
- Round 0 used a killer process running as uid 10002; the security gate and reviewer showed a worker can SIGSTOP it (same uid), so the
  wall clock was bypassed and the slot held. Replaced by `_Killer`: one broker thread (lazy, only with worker ids) that sets ONLY its own
  effective uid via raw `syscall(117, -1, 10002, -1)` (glibc's wrapper would change every thread). Real/saved uid stay 10003, so the worker
  cannot signal or ptrace it; it never switches back. The seccomp filter allows (-1, worker, -1); the thread is created after the filter is installed.
- `_kill_group(proc, ids, reap)` (timer and `finally`): without ids `os.killpg`; with ids it queues the pgid to the killer thread (5 s bounded wait).
  Kills only while the leader is unreaped, under the `reap` lock. After a normal exit this is a cheap queued killpg, no process spawn.
- Every wait is bounded: stdout is read with select until wall_timeout + 5 s, the exit wait polls waitid(WNOHANG|WNOWAIT) to that deadline,
  `proc.wait` has a 5 s timeout, then `run_worker` returns None (the caller frees the slot) and logs.

## Tests (round 1 additions)
- `test_a_worker_that_stops_every_process_it_can_signal_is_still_killed` (worker SIGSTOP/SIGKILLs every pid it can, for 3 s): parse_failed in < 10 s, no uid-10002 process left, broker alive.
- `test_the_killer_threads_euid_change_is_per_thread`: /proc/self/task/<tid>/status shows 10003/10002/10003/10002 for the thread and 10003 x4 for the main thread.
- The first two tests below are from round 0 and now run against the thread killer.
- New root-only `test_wall_clock_kills_a_worker_of_another_uid_and_its_children`: broker started under the launch.sh BROKER_SETPRIV profile
  (uid 10003, setuid+setgid caps only, no_new_privs), `make_undumpable`, `clear_ambient_capabilities`, `install_seccomp(10002,10002)`,
  worker uid 10002 that also spawns a sleeping child, wall_timeout 1 s. Asserts parse_failed in < 10 s, no new uid-10002 process remains,
  broker alive.
- On main's run_worker it FAILS (TimeoutError in `ask`: the broker never replies, the worker is never killed). With the fix it passes.
- Existing `test_worker_wall_timeout_is_enforced_by_the_broker` (no ids) still passes via the killpg path.
- Test env note: created users 10001-10003 and a local Postgres in the sandbox so root tests run.


## Full backend suite (fix round 1, final tree)
tests=13742, failures=0, errors=0, skipped=92.
