# T-407 review: broker seccomp uid/gid allowlist, /healthz parse_broker probe

Branch `p/sme-council-tender-drafting/T-407` at cd767adb, reviewed against main (`git diff main...HEAD`).

**Verdict: CHANGES** (one high finding: the seccomp allowlist can be bypassed through a user namespace, so the new SECURITY.md claim "after this the broker can only become the worker" is false. The fix is small.)

## Evidence

- `python -m pytest -p no:cacheprovider tests/test_tender_parse_broker.py tests/test_health_broker.py`: 61 passed, run as root in the sandbox.
- Full suite not re-run (caller reports 13639 passed, 0 failed; build note agrees).
- Bypass probe, run as root on kernel 6.18 x86_64. Script at `/tmp/claude-0/.../scratchpad/probe4.py`, not committed. Steps:
  1. Become uid/gid 10003 with only CAP_SETUID and CAP_SETGID in the permitted and effective sets, which matches the broker.
  2. `install_seccomp(10002, 10002)` returns True, and `setresuid(0,0,0)` then gets EPERM as intended.
  3. Fork. The child calls `prctl(PR_SET_DUMPABLE,1)` and `unshare(CLONE_NEWUSER)`.
  4. The parent, which still has CAP_SETUID and CAP_SETGID in the initial namespace, writes `uid_map "10002 10001 1"` and `gid_map "10002 0 1"`.
  5. The child calls `setresgid(10002,…)` and `setresuid(10002,…)`. The filter allows both because the argument is 10002. The kernel maps them to kuid 10001 and kgid 0.
  6. The child reads a `root:root 0640` file. **Read succeeded.**
- Mapping uid 0 (`uid_map "10002 0 1"`) was refused with EPERM. This comes from the kernel rule since 5.12 that mapping root needs CAP_SETFCAP, not from the filter. Full root is therefore still blocked. Any gid (0, `shadow`, and so on) and any non-root uid can still be reached.

## Critical issues

### H1. The seccomp allowlist checks namespace-relative ids, so user namespaces bypass it (parse_broker.py:71-160, SECURITY.md:1185)

- **Where:** `build_seccomp_filter` compares the syscall argument with 10002. In a user namespace the broker created, that argument is translated through a uid_map/gid_map that the broker itself wrote using its CAP_SETUID and CAP_SETGID in the parent namespace.
- **What it allows:** code running inside the broker can take kgid 0 or the gid of any group (for example `shadow`, which can read `/etc/shadow`), and any non-root kuid.
- **Why it matters:** this is exactly the post-compromise path T-407 was meant to close. The SECURITY.md text and the comment at parse_broker.py:359 ("after this the broker can only become the worker") overstate the protection.
- **Fix:** in the same filter, before `ALLOW`:
  - return EPERM for `unshare` (272) and `setns` (308) without conditions. Neither the broker nor its workers need them.
  - return EPERM for `clone` (56) when `args[0]` low word has `CLONE_NEWUSER` (0x10000000) set. Use `JSET`.
  - return **ENOSYS** (not EPERM) for `clone3` (435), because its flags sit in a user-memory struct the filter cannot read. glibc and CPython fall back to `clone` or `vfork` on ENOSYS.
- **Tests to add:**
  - a root test that repeats the probe above and asserts `unshare(CLONE_NEWUSER)` fails with EPERM under the filter;
  - an unprivileged test that `os.unshare(os.CLONE_NEWUSER)` is refused after `install_seccomp` in a forked child;
  - a check that `Popen(user=10002, …)` still works.
- **SECURITY.md:** update the residual to list the namespace syscalls.

## Checked and correct

- **Arch check:** `seccomp_data.arch` is at offset 4 and is checked against AUDIT_ARCH_X86_64, otherwise KILL_PROCESS. An i386 `int 0x80` call is killed.
- **x32:** `JSET 0x40000000` on `nr` returns EPERM for every x32 syscall. That is correct.
- **Offsets:** `args[i]` low word is at `16 + 8*i`, which is right for little-endian x86_64. Only the low 32 bits matter because the kernel truncates `uid_t`/`gid_t` to 32 bits and `setgroups` size to `int`.
- **Syscall numbers:**
  - uid calls: setuid 105, setreuid 113, setresuid 117, setfsuid 122.
  - gid calls: setgid 106, setregid 114, setresgid 119, setfsgid 123.
  - setgroups 116.
  - All correct, with the right argument counts (1/2/3/1).
- **Return values and jumps:**
  - ALLOW is 0x7fff0000, ERRNO|EPERM is 0x50001, KILL_PROCESS is 0x80000000.
  - Jump offsets are resolved as label − idx − 1, with a range check of 0..255.
  - The `None` id path allows only −1.
- **Fail closed:** on x86_64 an OSError from `install_seccomp` makes `main` return 1 before serving (tested). Off x86_64 it skips with one log line, which is documented.
- **Workers still start as 10002:** the root test runs Popen under the broker's exact caps and reports uid 10002, and launch.sh asserts `Seccomp: 2`.
- **Test quality:** the unprivileged tests set the worker id to a foreign id, so `setuid(own uid)` fails only because of the filter. They would fail if the filter were removed. Good.
- **Health probe:**
  - `healthz` is a sync `def`, so it runs in the threadpool, not on the event loop.
  - The connect uses a 0.5 s timeout, and the silent-listener test proves a quick answer.
  - The status code stays driven by the DB alone.
  - The log rate limit is under a lock, and the SO_PEERCRED uid check is present.
- **Broker:** the `MSG_PEEK` EOF check runs after the peer-uid check and under the existing `RECV_TIMEOUT`, so a probe frees its slot.
- **state/BOARD.md:** `git diff main...HEAD -- state/BOARD.md` is empty. The two-dot diff only shows that main moved on (T-427 was claimed on main after the branch was cut). Merging will not revert the claim, so this is not a concern.

## Suggestions (low, can go to a follow-up)

- S1. The new `except OSError: return` around `MSG_PEEK` (parse_broker.py:312-316) now drops a peer that connects and stays silent until `RECV_TIMEOUT` without any log line. Consider logging timeouts and staying quiet only on EOF.
- S2. Under the filter, `setfsuid`/`setfsgid` return −EPERM. The libc wrappers report this as an "old fsuid" value rather than an error. This is harmless because the broker never calls them, but a one-line comment would help.
- S3. Consider `SECCOMP_RET_KILL_PROCESS` rather than EPERM for disallowed id changes in the broker. A legitimate broker never makes them, so a hit means compromise, and killing the process gives the health probe a signal. Optional.

## Re-check 1 (head f2491d40)

**Verdict: PASS.** H1 is closed.

- **H1 repro re-run:** run as root, with uid/gid 10003 and only CAP_SETUID and CAP_SETGID, after `install_seccomp(10002, 10002)`. Results:
  - `unshare(CLONE_NEWUSER)` is refused with EPERM.
  - `setns` on `/proc/self/ns/user` is refused with EPERM.
  - Raw `clone(CLONE_NEWUSER|SIGCHLD)` is refused with EPERM.
  - `clone3` returns ENOSYS.
  - Plain `fork` still works.
  - `Popen(user=10002, group=10002, extra_groups=[])` still prints `10002`.
  - The bypass from the first review can no longer start, because its first step (`unshare`) is refused.
- **BPF:**
  - The new checks sit after the arch and x32 checks and before the id checks.
  - The `clone` branch loads `args[0]` low word (the x86_64 flags) and uses `JSET 0x10000000` to jump to deny, otherwise to allow.
  - `SECCOMP_RET_ERRNO|38` is ENOSYS.
  - Labels are still resolved by the same range-checked resolver, so the jump offsets are correct.
- **Fail closed:** `install_seccomp` now runs before `Broker()` binds the socket. A failure therefore leaves no socket and `launch.sh` refuses to start. The test asserts this.
- **Tests:** broker and health files give 64 passed. The new unprivileged test includes a no-filter control case, so it would fail if the filter were removed.
- **Suggestions S1 to S3** from the first review remain optional follow-ups.
