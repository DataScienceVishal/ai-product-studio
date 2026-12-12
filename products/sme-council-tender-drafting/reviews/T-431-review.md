# Review: T-431 (broker enforces the worker wall clock across uids)

Branch `p/sme-council-tender-drafting/T-431`, head 08b18a97. Reviewer: reviewer agent, 2026-12-12.

## Verdict: CHANGES

The direction is right and the lock + `waitid(WNOWAIT)` scheme is correct. But the killer runs as **the same uid as the
worker it is meant to kill** (ruid = euid = suid = 10002). That means the worker can SIGSTOP the killer before the killer
reaches `killpg`. The broker cannot recover from that: `killer.kill()` and the `proc.kill()` fallback both get EPERM. The
45 s wall clock is bypassed again and the slot is held, which is the T-430 M1 problem this task is meant to close. I
reproduced it (evidence below). The fix is small, and I tested a version of it.

## Tests run (own worktree /tmp/rev-T431, as root, uids 10001-10003 present)

```
$ python -m pytest -p no:cacheprovider tests/test_tender_parse_broker.py tests/test_health_broker.py
70 passed in 22.74s
$ python -m pytest ... -k "another_uid or wall_timeout" -v
3 passed
```

The new root test would fail on main. I swapped main's `parse_broker.py` into the worktree and ran it again.
`test_wall_clock_kills_a_worker_of_another_uid_and_its_children` fails with `TimeoutError: timed out` in `ask`. So the
test really runs the launch.sh BROKER_SETPRIV profile with seccomp installed, and it guards against M1. (I restored the file
afterwards.)

## What is correct

- **Pid-reuse safety.** The main thread waits with `waitid(WEXITED|WNOWAIT)` (parse_broker.py:333) and reaps only under
  `reap` (338). `_kill_group` checks `proc.returncode` under the same lock. While the leader is an unreaped zombie its pid,
  and so its pgid, cannot be recycled. No other code reaps the worker: `subprocess._cleanup` only polls Popen objects that
  were dropped, which this one never is. I found no deadlock. The timer and `finally` take only `reap`, and the killer wait
  is bounded at 5 s.
- **Killing a zombie-only group.** `killpg` on a group whose only member is the zombie leader succeeds (exit 0). Normal
  parses therefore log nothing.
- **Cost of the post-exit killer.** Measured under the real setpriv profile and seccomp: a trivial parse end to end has a
  median of 34 ms, and the killer alone (python -I startup as uid 10002) averages 10.5 ms. That is negligible next to a real
  parse. Defence in depth is acceptable here, but note it is mostly redundant: parse_worker.py:104 sets
  `RLIMIT_NPROC (0,0)`, so a real worker cannot fork grandchildren. Fix 1 below removes most of the cost anyway.
- SECURITY.md describes what the code does. Fix 1 changes the mechanism, so that paragraph will need its wording updated.

## Critical issues

### 1. The worker can freeze the killer, so the wall clock is bypassed and the slot leaks (parse_broker.py:292-307)

**What happens.** `Popen(user=10002, group=10002)` gives the killer ruid = euid = suid = 10002. Any uid-10002 process can
send it a signal: the worker itself, a concurrent worker, or a grandchild. With code execution inside the worker (the threat
the sandbox exists for), the worker loops `kill(-1, SIGSTOP)` or targets its siblings. That freezes the killer.

**Why the broker cannot recover.** `killer.wait(5)` times out. Then `killer.kill()` raises PermissionError, because the
broker (uid 10003) cannot signal a uid-10002 process; that is the original M1. The `except OSError` falls through to
`proc.kill()`, which is also EPERM. `_kill_group` returns, and `run_worker` blocks for ever in `_wait_without_reaping`.
The `proc.kill()` fallback can never work in production.

**Reproduced.** The broker ran under the exact BROKER_SETPRIV profile, with `make_undumpable`,
`clear_ambient_capabilities` and `install_seccomp(10002,10002)`, `wall_timeout=1`. The worker SIGSTOPs every sibling
process (same parent) in a 1 ms loop:

```
parse_broker: cannot kill the worker group (PermissionError)
run_worker still blocked after 12s (wall clock 1s): True
  PID  PPID STAT ELAPSED CMD
26746 26743 Ss        12 /usr/bin/python3 -I /tmp/rev431-exp/stopper.py txt 1 10 10
```

**How long the slot stays held.** RLIMIT_CPU of 15 s limits CPU time, not wall time. A worker that sleeps 1 ms between
signals uses a few percent of a CPU, so it holds the slot for many minutes. Two such uploads take both MAX_WORKERS slots,
and every other parse then gets `busy` (503).

A hung killer causes the same leak without an attacker: OOM, or a slow start beyond 5 s on a box under memory pressure.
`_kill_group` makes one attempt and never retries.

**Fix (tested).** Do not give the killer the worker's real and saved uid. Fork a child that changes **only its effective
uid**, then kills:

```python
pid = os.fork()
if pid == 0:
    try:
        os.setresuid(-1, ids[0], -1)   # euid 10002 may signal the worker (kill checks the sender's euid against the target's ruid)
        os.killpg(proc.pid, signal.SIGKILL)
        os._exit(0)
    except BaseException:
        os._exit(1)
os.waitpid(pid, 0)   # bounded wait + kill on timeout: the broker (ruid 10003) CAN signal this child
```

This works for three reasons:
- The child keeps ruid = suid = 10003, so the worker gets EPERM if it tries to signal it.
- The broker shares its ruid, so `kill` and `reap` of a hung killer now work.
- The child inherits non-dumpable, so the worker cannot ptrace it.

The seccomp filter already allows `setresuid(-1, 10002, -1)`, because every argument is the worker id or -1. No exec is
needed, which also removes the 10 ms python startup.

I ran this as a replacement `_kill_group` under the same profile and seccomp, against the same SIGSTOP worker: `returned
None after 1.00s`, killer status 0. A normal parse still returned `{"ok": true}`.

Keep the work in the fork child to async-signal-safe calls: `os.setresuid`, `os.killpg`, `os._exit`, no imports, no
logging. Also:
- Give the broker-side wait a bound. If it times out, `os.kill` the child and retry, so a failed attempt is never final.
- Add a root test that uses a sibling-SIGSTOP worker like the one above. It must fail on this head and pass with the fix.

## Suggestions (non-blocking)

2. **`ChildProcessError` is swallowed (parse_broker.py:271).** If it ever fires, the worker was reaped somewhere else. Its
   pid is then no longer reserved, but `_kill_group` still sees `returncode is None` and would signal that pgid. Unlikely
   today. Safer: when it fires, mark the worker as reaped (for example `proc.returncode = -1` under `reap`) so nothing kills
   by that pid again.
3. **Two killers on a timer path.** When the timer has already killed the group, the `finally` call at :336 spawns a
   second killer, because the worker is still unreaped. That is harmless but wasteful. A `killed` flag set under `reap` would
   skip it.
4. **The test can collide with other runs (test_tender_parse_broker.py:1068).** `_uid_procs(10002) - before` sees every
   uid-10002 process on the host. During this review another agent was running the same test at the same moment, and its
   processes showed up in my listing. Filter by the test's own tree instead: the pgid, or a cmdline under `d`.
5. **Escape by `setsid()`.** A grandchild that calls `setsid()` leaves the process group, so `killpg` misses it. This is
   not a regression, and RLIMIT_NPROC 0 already blocks fork. A one-line note in SECURITY.md would avoid overclaiming.

## Notes added after the coordinator's message

- **The `Z` killer in my repro.** pid 26748, the zombie killer in the listing above, was SIGKILLed by the security gate
  during its own cleanup. That kill is why it shows `Z` rather than `T`. It does not change the result: the broker had
  already logged `PermissionError` and `run_worker` stayed blocked with the worker alive. Earlier, another agent's run of the
  same scenario showed a killer stuck in state `T` (do_signal_stop) for more than 11 s.
- **The builder's planned fix (a broker thread that sets only its own euid).** Two things to check on the next head:
  - glibc and Python `os.setresuid` apply to every thread in the process. Changing one thread's euid needs a raw
    `syscall(SYS_setresuid, ...)`.
  - The seccomp filter kills the process (`idkill`) for `setresuid(-1, 10003, -1)`, because only 10002 and -1 are allowed.
    So the thread can never switch back. It must stay a dedicated, permanent euid-10002 thread, or a forked child as
    proposed in Fix 1.
  - A re-check will follow on the new head.
