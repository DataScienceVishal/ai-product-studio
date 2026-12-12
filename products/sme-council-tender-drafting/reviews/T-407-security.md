# T-407 security gate: broker seccomp uid/gid allowlist (closes T-403 L3?)

Branch `p/sme-council-tender-drafting/T-407`, head `cd767adb`. Checked 2026-12-12 as root in the sandbox (x86_64, kernel 6.18, users 10001-10003).

## Verdict: CHANGES

The direct route in L3 is closed: code running in the broker can no longer `setresuid(0)`. But the filter can be bypassed through a **user namespace**. The broker can still take **any gid, including 0**, and **any non-root uid** (for example the app's 10001). Root uid is out of reach only because the kernel needs CAP_SETFCAP to map uid 0 (`verify_root_map`), and the bounding set happens to drop that capability. The seccomp filter does nothing to stop it.

## Evidence

Probe: `reviews/T-407-security-userns-probe.py`. It runs with launch.sh's exact `BROKER_SETPRIV` as uid 10003, clears the ambient set, and calls the branch's own `install_seccomp(10002, 10002)`. It then simulates code execution inside the broker.

```
broker ids (10003, 10003, 10003) ['CapEff: 00000000000000c0', 'NoNewPrivs: 1', 'Seccomp: 2', 'Seccomp_filters: 1']
DIRECT setresuid(0) -> [Errno 1] Operation not permitted      # filter works
DIRECT setresgid(0) -> [Errno 1] Operation not permitted
DIRECT setgroups([0]) -> [Errno 1] Operation not permitted
setfsuid(0) -> fsuid stays 10003                              # filter works
=== UMAP=10002 0 1   (fork; child unshare(CLONE_NEWUSER); broker writes the child's maps)
parent uid_map '10002 0 1' [Errno 1] Operation not permitted  # kernel verify_root_map (no CAP_SETFCAP), not seccomp
parent wrote gid_map '10002 0 1'                              # allowed: broker has CAP_SETGID in the parent ns
child setresgid(10002) ok (outer gid 0)                       # passes the filter: the argument is 10002
-rw-r--r-- 1 10003 0 32 /tmp/t407-probe                       # file created with OUTER gid 0
=== UMAP=10002 10001 1
parent wrote uid_map '10002 10001 1'
child (in ns) ids (10002, 10002, 10002)
-rw-r--r-- 1 10001 0 32 /tmp/t407-probe                       # file created as the APP's uid 10001, gid 0
```

As outer uid 10001, reading the app's `/proc/<pid>/environ` was refused (EACCES), because the probe is in a child namespace. File ownership and signals as 10001 still work, and so does any root-group-accessible file as gid 0. That is less than the root takeover in L3, but the stated guarantee ("after this the broker can only become the worker") is false.

## Findings

**M1 (CHANGES): user-namespace bypass of the uid/gid allowlist.** The filter checks only the id passed to the syscall, which is the id inside the namespace. `unshare(CLONE_NEWUSER)`/`clone(CLONE_NEWUSER)`/`clone3` are still allowed, and the broker's CAP_SETUID/CAP_SETGID in the parent namespace lets it write any non-root uid_map and any gid_map, including 0.

Fix:
- In the same filter, return EPERM for `unshare` and `clone` when flag bit `CLONE_NEWUSER` (0x10000000) is set.
- Return ENOSYS for `clone3` so glibc falls back to `clone`, the way Docker's default profile does.
- Optionally return EPERM for `setns`.
- Add a root test that tries `unshare(CLONE_NEWUSER)` after `install_seccomp` and expects EPERM.

Workers inherit the filter, which is fine: Popen uses fork/vfork/clone without NEWUSER.

**L1: SECURITY.md wording is inaccurate.** It says "on x86_64 a failure to install makes the broker exit, so `launch.sh` refuses to start the container". In fact `Broker()` binds the socket before `install_seccomp`, and `main` returns 1 without unlinking it. `launch.sh` only waits for `-S $SOCK`, so the app still starts, and the `sh` loop keeps restarting a broker that cannot install the filter. Parsing still fails closed (connect refused, `/healthz` reports `down`). Fix: install before `Broker()` binds the socket (no input is read before that, so this is safe), or reword the claim. Also, the root-uid block rests on the kernel's CAP_SETFCAP rule and on CAP_SETFCAP staying out of the bounding set. Say so.

## Checked and fine
- **Arch:** anything other than x86_64 (i386 `int 0x80`, AUDIT_ARCH_I386) hits KILL_PROCESS. x32 numbers (bit 0x40000000) are denied.
- **Arguments:** reading the low 32 bits of each argument is correct, because the kernel truncates to 32-bit `uid_t`.
- **setfsuid/setfsgid** are covered. **setgroups** is allowed only with size 0.
- **Not routes to root:** `capset` cannot exceed the permitted set. `prctl` cannot remove a filter. `ptrace` and `process_vm_writev` against root processes fail (different uid, no CAP_SYS_PTRACE). Setuid binaries give nothing under no_new_privs.
- **Ordering:** the filter is installed in `main` before `serve_forever`, and therefore before any `accept`, before any read of untrusted input and before any thread starts. TSYNC is not needed.
- **Health probe:** the MSG_PEEK health path is bounded by `RECV_TIMEOUT`.
- **Tests:** `pytest tests/test_tender_parse_broker.py tests/test_health_broker.py` as root: 61 passed, 0 skipped.
