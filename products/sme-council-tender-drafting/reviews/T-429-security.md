# T-429 security gate: parse broker seccomp kill on disallowed id changes, rate-limited peer logging

Branch `p/sme-council-tender-drafting/T-429`, head `eb892c54`, diffed against `main` (`git diff main...eb892c54`: 4 files, parse_broker.py, its tests, app/SECURITY.md, T-429-build.md). Tested as root in a detached worktree; the main worktree was not checked out.

**Verdict: PASS** (no blocking findings; two Info notes, no board task needed).

## Evidence

- Test suite: `python3 -m pytest -q tests/test_tender_parse_broker.py` all passed as root, including the real `launch.sh` chain and the root-only kill tests (`test_the_filter_kills_ids_other_than_the_workers_even_where_the_kernel_would_allow_them`, `test_as_root_with_the_setuid_capability_the_filter_kills_setresuid_0_but_not_the_worker_switch`).
- Independent probe (raw `syscall()`, as root, filter installed with worker ids 10002/10002 in a forked child):

| Call | Result |
|---|---|
| setresuid(0,0,0) | SIGSYS (31), process killed |
| setfsuid(0), setfsgid(0) | SIGSYS, killed |
| setgroups(1,[0]) | SIGSYS, killed |
| setgroups(0) | allowed |
| setresuid(10002,-1,-1) | allowed |
| setuid(0x1_00002712), high word set | allowed. The kernel truncates uid_t to 32 bits, so it is 10002: no bypass |
| setgroups(size = 1<<32) | allowed. The kernel reads `int gidsetsize`, so it is 0: same as setgroups(0), harmless |
| x32 setuid(0) (nr 0x40000000+105) | EPERM, not executed |
| unshare(CLONE_NEWUSER) | EPERM (unchanged) |
| clone3 | ENOSYS (unchanged) |
| setuid(0) from a second thread | whole process killed (KILL_PROCESS, not KILL_THREAD) |
| setuid(0) in a grandchild forked after the filter | grandchild killed by SIGSYS: inherited |

## Checks

1. **BPF correctness: PASS.** The only change is the jump target from `deny` to the new `idkill` label (RET KILL_PROCESS) on the setgroups size check and on every id-argument mismatch. The arch check (non-x86_64, including i386 `int 0x80`, is killed), the x32 JSET, the namespace branches and the jump-range guard (`0 <= d <= 255`, else ValueError, so install fails closed) are unchanged. Low-word loads (offset 16 + 8i) match the kernel's 32-bit `uid_t`/`gid_t`/`int` arguments, as the probe shows. x32 still returns EPERM rather than kill, which is not a bypass because the syscall never runs.
2. **Kill semantics inherited and acceptable: PASS.** The filter is inherited by threads and children. The Popen child does only setgroups(0), setregid(10002,10002) and setreuid(10002,10002), all allowed. CPython 3.12 (the runtime image is `python:3.12-slim`) does not use vfork when ids change, so a kill could only ever hit the child. The worker's `drop_privileges` uses only `prctl`/`capset` and makes no id syscalls. A hostile document running code in a worker that tries an id change now dies, gets a non-zero returncode and fails as `parse_failed`. It cannot kill the broker.
3. **Logging: PASS.** The new lines are fixed strings: `dropped a silent peer after 5s` and `dropped a peer on <ERRNO NAME>`, the name coming from `errno.errorcode`, never `str(exc)`. The test checks that the text "secret peer text" is absent. A shared fixed window allows 5 lines per 60 s, under a lock. `TimeoutError` is the right catch on 3.12.
4. **SECURITY.md residual: PASS.** In `launch.sh`, line 46 is `sh -c 'while :; do ...; sleep 1; done'` with no `set -e` inside, so a SIGSYS death restarts the broker after 1 s. The restarted broker unlinks the stale `parse.sock` and binds again. While the broker is down, `ingest.run_worker` catches the OSError from connect and returns `parse_failed`. It never falls back to an in-process parse. `/healthz` shows `down`. The text accurately says x32 is EPERM, namespaces are EPERM and clone3 is ENOSYS.

## Info (non-blocking)

- I1: `refused a bad request`, `refused a peer with uid N` and `a worker failed...` are still logged without a rate limit. This predates T-429. They are fixed strings with no peer data, and only uid 10001 (or root) can reach the socket directory (mode 2750, group 10001), so only a compromised app could flood them. SECURITY.md's "these lines are limited" refers only to the two new lines, which is accurate. Optional: route them through `log_limited` too.
- I2: "in-flight parses on that broker are lost" is accurate. Workers orphaned by a broker kill lose their wall-clock timer but still end at their RLIMIT_CPU (parse_worker.py line 102) and RLIMIT_AS. The doc could say so in one clause.
