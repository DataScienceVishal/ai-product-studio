# T-431 security gate: broker kills the worker group via a killer process

Branch `p/sme-council-tender-drafting/T-431`, head 08b18a97. Reviewer: security agent, 2026-12-12.

## Verdict: CHANGES

M1 is fixed for an honest-but-slow worker, but the killer runs as the worker's uid, so a compromised worker can stop the
killer with a plain same-uid `kill(SIGSTOP)`. When that happens the wall clock is not enforced and the slot is held forever,
which is the M1 attack again. Shown below with a working probe under the real profile.

## 1. Is M1 fixed under the real profile? Yes, for a worker that does not fight back

- The full broker suite passes as root (63 passed, none skipped). The new test
  `test_wall_clock_kills_a_worker_of_another_uid_and_its_children` runs under the production `setpriv` profile (uid 10003,
  CAP_SETUID and CAP_SETGID only, no_new_privs) with `install_seccomp(10002, 10002)`.
- Regression check: with `main`'s `parse_broker.py` swapped in, the same test fails (`ask` times out at the reply), so the
  test really catches M1. With T-431 the request fails in about 1 s and both the worker and its child are gone. The broker
  is not killed by the seccomp filter.

## 2. New attack surface: FAIL (M1-b, Medium)

**M1-b: a compromised worker can SIGSTOP the killer. The kill never happens and the slot stays held forever.**

The killer is `python -I -c "os.killpg(...)"` running as uid/gid 10002, the same uid as the worker. The kernel lets any
same-uid process signal it: the sender's uid or euid matches the target's real uid. The worker's `RLIMIT_NPROC 0` does not
help, because the worker does not need to fork. Python takes tens of milliseconds to start, which leaves plenty of time to
win the race.

Probe (`evil.py` as the worker: it sets the worker's NPROC=0 and CPU=15 limits, sleeps until just before the 1 s clock,
then polls `/proc` for a uid-10002 process whose cmdline has `killpg` and sends it SIGSTOP). Launched through the test's
`DRIVER` and `BROKER_SETPRIV`:

```
no reply after 15.0 TimeoutError
26642 10002 Ss  15 python3 -I .../w.py txt 60 20000 1500000            <- worker alive 14 s past the 1 s clock
26644 10002 T   14 python3 -I -c import os,sys; os.killpg(...) 26642   <- killer stopped
parse_broker: cannot kill the worker group (PermissionError)
```

What happens: `killer.wait(5)` times out, `killer.kill()` gets EPERM (the broker cannot signal uid 10002, which was the
original M1), and the fallback `proc.kill()` also gets EPERM. Both are swallowed. The main thread stays blocked on the
worker's stdout, and after that on `with reap: proc.wait()`, which has no bound. Two such uploads use up both slots, so
every tenant gets `busy`/503. The stopped killer is also left behind as a process that is never reaped.

A same-uid worker could also ptrace the killer. After `execve` with ruid == euid, the killer is dumpable again, and it has
no capabilities, so the subset check passes. SIGSTOP is enough on its own, though.

The things the brief asked about are otherwise fine:
- **Broker signal, memory and fds:** the killer has nothing a worker could use. Its argv is fixed and its environment is
  `env={}`. With `close_fds=True` and stdin, stdout and stderr on `/dev/null`, it has no socket or upload fds. It cannot
  signal the broker (uid 10003). Between fork and exec the child holds copies of the broker's fds and still has
  CAP_SETUID and CAP_SETGID in its permitted set (a non-zero to non-zero uid change keeps them). In that window it is
  undumpable (inherited `PR_SET_DUMPABLE 0`, and `commit_creds` resets dumpability on the euid change), and the worker has
  no capabilities, so it cannot ptrace it or open `/proc/<pid>/fd`. That window also exists for the worker's own spawn, so
  it is not new.
- **Capabilities after exec:** zero. The broker cleared its ambient set at start (T-406), the interpreter has no file
  capabilities, and the uid is not root. The seccomp filter is inherited, and the killer makes no id syscalls.
- **Taking over the killer gains nothing beyond what the worker already has** (same uid, no capabilities, no fds). The
  only effect is the DoS above, but that defeats the purpose of the change.

## 3. Pid reuse: PASS

- `_wait_without_reaping` uses `waitid(WEXITED|WNOWAIT)`, so the leader stays a zombie and its pid, which is also its
  pgid, cannot be reused until `proc.wait()`.
- `proc.wait()` is the only place that reaps, and it runs under `reap`. `_kill_group` checks `proc.returncode is None`
  under the same lock, so the timer thread cannot signal a reused pgid. Nothing else in the broker calls
  `waitpid(-1)`/`poll()` on the worker.
- New group members can only come from the worker's session. `RLIMIT_NPROC 0` stops a worker after `set_limits` from
  forking or using `setsid` to leave the group.

## 4. SECURITY.md accuracy: FAIL

The Protocol bullet says the broker "enforces the 45 s wall clock … SIGKILLs the worker's whole process group through a
short-lived killer process". That is true only if the worker does not interfere. Against a compromised worker, which is
the threat this control exists for, it does not hold (M1-b). The pid-reuse sentence is accurate.

## Required fix (any one), plus a test

1. **Recommended:** let a dedicated, long-lived broker thread change its own effective uid with the raw syscall
   `syscall(SYS_setresuid, -1, 10002, -1)` (per thread; do not use glibc `setresuid`, which applies to every thread). The
   seccomp filter already allows this. That thread then has ruid=suid=10003 and euid=10002, so its `killpg` on the worker
   group is allowed (sender euid == target uid). A worker cannot signal it, because the worker's uid/euid 10002 match
   neither the thread's ruid nor its suid (10003). It cannot ptrace it either, because the broker is undumpable. Do the same
   for the gid if needed (`SYS_setresgid`, -1/10002/-1). Do not exec anything.
2. Give the broker CAP_KILL (setpriv bounding, inheritable and ambient sets plus `+kill`) and call `os.killpg` directly.
   This is simpler, but a compromised broker could then signal the app. Document that trade-off if you choose it.

Also:
- Put a bound on the final `proc.wait()`, or at least log, so a failed kill does not block silently.
- Add a root test with a worker that SIGSTOPs every other uid-10002 process (or the killer) near the deadline. It must show
  the reply arrives within the clock plus a small margin and that no uid-10002 process is left.
- Update the SECURITY.md bullet to match.

## Low (existing before T-431, for the record)

All workers share uid 10002, so a compromised worker can `kill(-1, SIGSTOP/SIGKILL)` other tenants' concurrent workers
(cross-tenant DoS, not a data read: workers are undumpable). With fix 1 those workers are still killed at the clock.
Per-request uids would remove this; not required for this gate.

## Re-check 1 (head 3979624a): CHANGES (documentation only, the code passes)

The killer is now a broker thread whose effective uid alone is 10002, set with a raw `setresuid(-1, 10002, -1)`. It never
switches back. All waits now have a time limit.

**M1-b is fixed (PASS).** I reran my hostile-worker probe under the real profile (`BROKER_SETPRIV`, seccomp,
`wall_timeout=1.0`). This time the worker loops SIGSTOP over every pid in `/proc` for 10 s. To make sure the killer thread
already existed, a first request created it. Result:

```
reply b'{"ok": false, "code": "parse_failed"}' 1.0      <- returned at the 1 s clock, not 15 s
no uid-10002 process left afterwards
```

From inside the worker I tried each broker thread, killer thread included (4 tids):

| Attempt | Result |
|---|---|
| `tgkill(SIGSTOP)` | EPERM |
| `PTRACE_ATTACH` | EPERM |
| open `/proc/<broker>/task/<tid>/mem` | EACCES |
| `kill(broker)` | EPERM |
| `listdir /proc/<broker>/fd` | EACCES |

This matches the kernel rules:
- Signals: `kill_ok_by_cred` compares the sender's uid and euid with the target thread's real and saved uid, which are
  10003.
- ptrace: `ptrace_may_access` needs the caller's fsuid to equal the target's uid, euid and suid, and the broker's mm is
  undumpable anyway.

**Tests.** `test_the_killer_threads_euid_change_is_per_thread` checks that the main thread is 10003 x4 and the killer
thread is 10003/10002/10003/10002. The suite passed with 65 passed and 0 skipped as root. The three new root tests then
passed 5 out of 5 times on repeat. One earlier full run failed in `_run_under_broker_profile` with an extra uid-10002 pid.
That run overlapped other agents' probes, which also use uid 10002 on this host, so I count it as a flake of the
"no new uid-10002 process" check rather than a product bug.

**Abuse of the euid-10002 thread: PASS.**
- It only runs `_Killer._run`: a `queue.get`, `os.killpg`, and `log_limited`, which prints to the stderr fd that is
  already open, so no permission check is involved.
- It opens no files or sockets and creates no threads or processes, so nothing inherits its credentials.
- Python signal handlers run on the main thread.
- The only other code that could run on it is a CPython GC finalizer triggered there. The broker has no finalizer that
  opens a path, so this is Low and theoretical.
- The killer can only send `SIGKILL` to a pgid taken from `proc.pid`. With euid 10002 it can reach uid-10002 processes
  only.

**Pid reuse: PASS, with one Low.** If `_Killer.kill` gives up after 5 s, the `(pgid, done)` item stays in the queue. A
killer thread that was stalled for more than 5 s (only possible through extreme GIL or CPU starvation, not something a
worker controls) could later `killpg` a pgid that was reaped and reused in the meantime. Only uid-10002 processes, meaning
other workers, could be hit. Suggestion: mark the item cancelled when the wait times out, and have the thread skip
cancelled items.

**SECURITY.md: FAIL (must fix).** The bullet now says "every wait is bounded so a failed kill cannot hold the slot". That
is true, but it leaves out the residual. If the kill fails, for example because the thread's `setresuid` was refused
(`k.error`), `run_worker` returns after `wall_timeout + 5 s`. It frees the slot and leaves the worker running as an
**abandoned, unkillable uid-10002 process**. That process is bounded only by its own RLIMIT_CPU (15 s CPU) and RLIMIT_AS
(512 MiB). Repeated failures could fill the 1 GiB container. The only sign of it is the log line "worker could not be
reaped; giving up on it", which is rate-limited.

Required: add one sentence to that bullet describing this residual and its bounds, and say that the log line is the
signal to restart. Optionally, make the broker exit (the `sh` loop restarts it) when `_Killer.error` is set or a kill
fails, so it fails closed. The code needs no other change for this gate.

## Re-check 2 (head 26bba110, docs only): CHANGES (one wording fix)

The numbers match the code, and the change since 75936f15 touches SECURITY.md only. Checked:
- `MAX_CPU_SECONDS = 15` and `MAX_AS_BYTES = 512 MiB` in parse_worker.py.
- The 5 s killer wait (`_KILL_WAIT = 5.0`) in parse_broker.py.
- The 2-worker limit, and that abandoned workers do not count against it.
- T-433 is referenced.

One statement is wrong. "runs until its own limits end it (15 s CPU, 512 MiB memory)" suggests an abandoned worker has a
bounded lifetime. It does not:
- RLIMIT_CPU counts CPU time only, so a worker that sleeps or blocks is never ended by it.
- RLIMIT_AS limits how much memory the process can have. It does not end the process.

So an abandoned worker can stay alive indefinitely, holding up to 512 MiB. Required wording, or equivalent: "...abandons
the worker, which can stay alive indefinitely (its limits cap it at 15 s of CPU and 512 MiB of memory but do not end an
idle process); abandoned workers do not count against the 2-worker limit, so repeated failures could exhaust the
container's memory until it restarts." Nothing else needs changing.

## Re-check 3 (head e8aadaa4, merge of main/T-430): PASS

This was a read-only check. I ran no tests (the coordinator is running the suite).

**The merged code is the union of the two branches, with nothing lost.**
- In the merged app code, the +/- lines against `main` are, once sorted, exactly the same as T-431's own app-code delta
  (2bf89153..71123b71). So no T-431 hunk was dropped and no T-430 hunk was reverted.
- `launch.sh` and `parse_worker.py` are identical to `main`. That covers T-430's `RLIMIT_CORE 0` and the restart-status
  logging.
- `parse_broker.py` keeps T-430's `log_limited` on the "refused a peer", "bad request" and "a worker failed" lines.

**The docs are accurate.**
- The Protocol bullet has the abandoned-worker wording required in re-check 2, word for word.
- The new "Wall clock (T-430 security M1, fixed by T-431)" paragraph is correct:
  - A broker kill or restart takes the timer and killer threads with it, so orphaned workers have no timer.
  - A sleeping, compromised orphan runs until the container restarts.
  - The restarted broker starts with free slots.
  - `PR_SET_DUMPABLE 0` versus `RLIMIT_CORE` is described correctly.
