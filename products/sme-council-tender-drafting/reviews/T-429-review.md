# Review: p/sme-council-tender-drafting/T-429 (head eb892c54)

Reviewer: reviewer agent, 2026-12-12. Scope: T-407 review suggestions S1-S3 in `app/backend/app/tender/parse_broker.py`, the matching tests, and the `app/SECURITY.md` residual paragraph. Diff: `git diff main...eb892c54` (4 files, +200/-59).

## Verdict: PASS

No critical issues. The filter changes are correct, the allowed worker switch still works, the tests fail if the change is reverted, `log_limited` is thread safe, and SECURITY.md matches `launch.sh`.

## Evidence

- Tests, run as root in a detached worktree at eb892c54 (Python 3.13.18, users 10001-10003 present): `pytest tests/test_tender_parse_broker.py tests/test_health_broker.py` gives **69 passed in 18.33s**, 0 skipped.
- Revert check (main's `parse_broker.py` with the branch's tests): 4 FAILED (`test_the_filter_kills_ids_other_than_the_workers_even_where_the_kernel_would_allow_them`, `test_a_disallowed_id_change_dies_by_sigsys_with_returncode_minus_31`, `test_no_worker_ids_means_only_unchanged_is_allowed`, `test_as_root_..._kills_setresuid_0_but_not_the_worker_switch`), plus 4 ERRORs in the new log tests.
- Mutation checks, one change at a time:
  - setgroups `idkill` changed back to `deny`: 2 failed.
  - ident=None branch changed back to `deny`: 1 failed.
  - ident branch changed back to `deny`: 3 failed.
  - clone3 changed from ENOSYS to KILL: 5 failed, including the Popen/fork and launch.sh tests.
  - rate-limit window never rolls over: 1 failed.
- BPF program simulated in Python from `build_seccomp_filter`:
  - Size: 77 instructions with ids (10002, 10002) and 63 with None. The longest jump is 73, well inside the 8-bit range, and `off()` still raises if it ever exceeds 255.
  - Results with ids (10002, 10002): `setreuid(w,w)`, `setregid(w,w)`, `setgroups(0)`, `setresuid(-1,-1,w)` and `read` are ALLOW. `setgroups(1)`, `setresuid(0,0,0)` and `setfsuid(0)` are KILL_PROCESS. A foreign arch is KILL. unshare, `clone(CLONE_NEWUSER)` and x32 return EPERM (0x50001); clone3 returns ENOSYS (0x50026).
  - Results with None: every id change except `setgroups(0)` is KILL.
  - These are the calls `Popen(user=10002, group=10002, extra_groups=[])` makes (setgroups(0), setregid, setreuid), so the allowed switch still works. The root test also proves it end to end, and so does `launch.sh` (worker reports uid 10002).
- Labels: `idkill` is used only by the setgroups and id-call blocks. `deny` is still used by x32, unshare, setns and clone NEWUSER; `enosys` by clone3; `kill` by the arch check. `kill` and `idkill` emit the same instruction. That is harmless and keeps the two reasons separate, which helps if one of them later becomes RET_LOG or RET_TRAP.
- `log_limited`:
  - The window check and counter update happen under `_quiet_lock`, and `log()` runs outside the lock (good: no I/O under the lock).
  - `time.monotonic()` is read before the lock is taken. A thread that waited on the lock can therefore carry a slightly older `now`, so `now - start` can come out slightly negative. That is harmless: the line is counted in the current window.
  - Tests replace the `_quiet_state` dict through monkeypatch. `log_limited` looks up the module global on every call, so the replacement takes effect.
- Handler: `except TimeoutError` comes before `except OSError` (since Python 3.10 `socket.timeout` is `TimeoutError`, a subclass of OSError, so this order is required). The silent-peer line has a fixed format: `{5.0:g}` prints `5`, which matches SECURITY.md. The other-error line logs only the errno name. EOF stays silent.
- SECURITY.md check:
  - `launch.sh:46` runs the broker in a backgrounded `while :; do ...; sleep 1; done` loop as 10003. The container's PID 1 is the app (`exec setpriv ...`), so a broker kill does not end the container.
  - `Broker.__init__` unlinks a stale `parse.sock` before `bind`, so the restarted broker can rebind after a SIGSYS.
  - `ingest.run_worker` maps OSError and TimeoutError from the broker path to `parse_failed`, which matches "uploads fail closed".
  - The paragraph is accurate.

## Critical issues

None.

## Suggestions (non-blocking)

1. **A broker kill leaves almost no trace** (`app/launch.sh:46`). SIGSYS ends the broker, and nothing records it apart from the 1 s restart. `/healthz` logs `parse broker unreachable` only if a probe lands in that one-second gap. Yet the whole point of S3 is that a kill means compromise. Fix: have the loop record the exit status, for example `"$0" ... >/dev/null; echo "launch.sh: parse broker exited $?" >&2; sleep 1`. A kill then shows up in the container log as status 159 (128+31). Also add one sentence to SECURITY.md saying that the kill is the compromise signal and where it appears.
2. **No test covers the restart that the residual paragraph depends on** (`tests/test_tender_parse_broker.py`). SECURITY.md says a kill "costs a one-second restart", but that claim comes from reading `launch.sh`, not from a test. Add a root test under the real `launch.sh` chain: SIGSYS the broker pid, then assert that a parse through the socket succeeds again within about 3 s.
3. **Two other peer-triggered log lines are still not rate limited** (`parse_broker.py`, `refused a bad request` and `refused a peer with uid {uid}` in `Broker.handle`). Uid 10001 can trigger the first at will, and the socket directory keeps out everyone else, so the risk is low. Route both through `log_limited` so the "a peer cannot flood the log" statement in SECURITY.md covers the whole handler.
4. **Core dumps from killed workers** (`parse_worker.py:101-105`, pre-existing). Workers inherit the filter, so a compromised worker now dies by SIGSYS, which is a core-dumping signal. The worker runs with cwd `/` as 10002 and `RLIMIT_FSIZE` 0, so no core file should be written. Even so, an explicit `resource.setrlimit(resource.RLIMIT_CORE, (0, 0))` costs one line and would also cover a piped `core_pattern` on the host. The broker itself is already undumpable.
5. Test fidelity (pre-existing): the deployment uses uid == gid == 10002, so no test would catch a uid/gid mix-up in `calls`. A unit test of `build_seccomp_filter(10002, 10005)` through a small BPF interpreter like the one used above would cover it without root.

## Process note

During this review the main worktree at `/home/user/ai-product-studio` was switched to `p/sme-council-tender-drafting/T-429` (87dc3fc4, which adds only a board checkpoint on top of eb892c54) and then back to `main`. Separately, a temporary worktree under the shared scratchpad disappeared. Neither was done by this reviewer. The review ran in a detached worktree, and the code under review is the same at both SHAs.
