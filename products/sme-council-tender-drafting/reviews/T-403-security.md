# T-403 security gate: parse broker (closes T-388 L1?)

Branch `p/sme-council-tender-drafting/T-403` at `f2ab1f24`. Checker: security. Date: 2026-12-11.

## Verdict: **CHANGES**

The app side is fixed: the app process now holds no capabilities and cannot become root. **T-388 L1 is closed.** But the
design puts the broker and the parse workers on the **same uid (10002)**. That lets a compromised parse worker take over
the broker and read every other tenant's later uploads (H1, below). The worker uid split exists to contain exactly this
case (a hostile document that gets code execution in the parser), so this is a regression against T-388/T-389 and it
blocks merge.

Nothing is deployed and no secret is exposed, so nothing is urgent. Vishal does not need a ping.

```
container (root only inside launch.sh)
  sh loop (10002) -> broker (10002, dumpable, owns /run/tender-parse) -> worker (10002) <- hostile PDF/DOCX
                         ^  same uid: the worker can signal it, ptrace it, pidfd_getfd its fds, and replace parse.sock
  app (10001, no caps)  --SCM_RIGHTS fd-->  whatever is listening on parse.sock
```

## Method

I ran everything as root in this sandbox, using the real `app/launch.sh` and real local uids 10001 `appuser` and 10002 `parser`.
I copied the code to a world-readable directory (`/tmp/t403sec`), because uid 10002 cannot enter the 0700 scratchpad. I used
`TENDER_PARSE_DIR` / `TENDER_PARSE_BROKER` overrides only. Probe scripts are committed next to this file:
`T-403-security-peer-probe.py` (peer attacks), and `T-403-security-evil-worker.py` + `T-403-security-takeover-driver.py`
(simulated parser compromise, H1).

## Findings

### H1 (High): a compromised parse worker can steal concurrent uploads from the broker and permanently replace the broker

**Precondition:** code execution inside the worker, for example from a pypdf or python-docx bug triggered by a hostile upload.
These parsers are pure Python, which makes this less likely, but containing this case is the stated purpose of the uid 10002
worker. In H1's repro the worker applies the real worker's own sandbox first: the same rlimits (including RLIMIT_NPROC 0 and
FSIZE 0), PR_SET_DUMPABLE 0 and no_new_privs.

The broker runs as uid 10002, is dumpable (`/proc/<broker>` is owned by `parser`), and owns the socket directory. The
worker has the same uid, so with no capabilities it can do the following.

1. **Copy other tenants' upload descriptors out of the broker.** The worker calls `pidfd_open(getppid())` then
   `pidfd_getfd` on each fd. The broker holds every in-flight upload fd for the whole request (up to 45 s). Live result
   (tenant A's request was in flight while the attacker's ran):
   `steal => ... "STOLEN FROM BROKER: fd5:b'VICTIM tenant-A confidential bid price GBP 412,000' | fd7:b'STEAL'"`.
2. **Persistent takeover.** The worker sends `kill -9` to the sh restart loop and the broker, unlinks `parse.sock` (it owns
   the directory), binds its own listener, and sets mode 0660 (the setgid directory gives it group 10001). The wall clock lived
   in the broker that it just killed, so the fake broker lives on (`etimes` showed it still running after the driver had
   finished, until I killed it). `ingest.run_worker` accepts its forged replies, because the only identity check is
   `_proc.uid == 10002`, and the app does not check the server's SO_PEERCRED. Live result:
   `tenantC_via_run_worker => {"ok": true, ... "FAKE BROKER LOOT: tenant-C secret method statement..."}`
   `tenantD_via_run_worker => {"ok": true, ... "FAKE BROKER LOOT: tenant-C secret method statement... || tenant-D harmless upload..."}`
   So tenant D received tenant C's document text. The attacker can also send everything out over the network (the worker has
   no network isolation) and inject chosen text into any tenant's drafts, which is a prompt-injection path into the LLM
   features.

**Before T-403** a compromised worker could not persist: the app held the timer, and RLIMIT_NPROC 0 blocks fork. It could
not intercept later uploads either. Only the short pre-`make_undumpable` window on sibling workers was a residual.

**Repro:** `T-403-security-evil-worker.py` is a copy of `parse_worker.py` that simulates the RCE. Put it in place of
`app/tender/parse_worker.py` in a copy of the tree, then run
`sh launch.sh python3 -I T-403-security-takeover-driver.py` with `TENDER_PARSE_DIR`/`TENDER_PARSE_BROKER` pointing at the
copy.

**Fix (recommended):**
- Give the broker its own uid (for example 10003 `parsebroker`), distinct from the worker's 10002.
- Let the broker keep only CAP_SETUID and CAP_SETGID: bounding set cut to those two, no ambient, no_new_privs after the
  spawn setup. Spawn workers with `Popen(user=10002, group=10002, extra_groups=[])`.
- The broker calls `prctl(PR_SET_DUMPABLE, 0)` at start.
- Socket directory `10003:10001` mode 2750.
- The app checks `SO_PEERCRED` of the server == 10003 before sending the fd, and keeps the `_proc.uid == 10002` check.

The capabilities then sit in a ~200-line stdlib process that only uid 10001 can reach, with a strictly validated 512-byte
header, not in the app. L1 stays closed. A worker can no longer signal, ptrace, pidfd_getfd or impersonate the broker.

**Smaller stop-gaps if that is rejected (not sufficient on their own):**
- A broker that is undumpable stops part 1 only.
- A root-owned socket directory stops the socket swap but not the kill (the fallback is a DoS that fails closed).

**Retest:** rerun the takeover driver. Both the `steal` and the `takeover` steps must fail, and tenant C and D must get
their own text.

### L1 (Low): slow-loris holds a broker connection for about 42 minutes

`read_request` has a 5 s timeout per `recv`, but no overall deadline for the 512-byte header. Live: a peer that sends the
length and fd, then 1 byte every 4 s, was `still connected after 32 s, 8 bytes`. The bound is about 512 × 5 s ≈ 42 min per
connection, so 16 such connections refuse every parse for that long. Only uid 10001 can connect (verified), and a compromised
app can already deny service, so this is Low.

**Fix:** a single deadline for the whole header (for example 5 s from accept).

### L2 (Low, test quality): the root launcher tests depend on where the checkout lives and one can pass vacuously

- With the worktree under a 0700 directory, `test_launch_sh_leaves_the_app_with_no_capabilities_and_the_worker_as_10002`
  fails (`launch.sh: the parse broker did not start`). The cause: uid 10002 cannot read `pb.__file__`. Run here:
  **1 failed, 35 passed**. CI and the builder (a readable path) pass.
- In the same run `test_other_uids_cannot_reach_the_broker_and_its_environment_is_empty` passed, even though no broker was
  running. Its `pgrep -f "parse_broker.py <d>/parse.sock"` matches the **sh restart loop**, and it never asserts that the
  socket appeared.

**Fix:** copy `parse_broker.py` and `parse_worker.py` into the 0755 temp dir. Assert that the socket exists. Pick the
`python3 -I` process, not the loop.

### Info

- If the broker cannot start, the sh loop keeps retrying after `launch.sh` exits 1. In a container that is moot (PID 1 exits).
- The broker is not health-checked, and killing the loop leaves parses failing closed until the container restarts. Both are
  already documented.
- The 4-worker cap is separate from the app's slot count. This is documented.
- `SECURITY.md` T-403 says "a hostile document is contained by the worker's uid". This must be corrected or qualified until
  H1 is fixed.

## Checklist (live evidence)

| Check | Result |
|---|---|
| App CapInh/Prm/Eff/Bnd/Amb, NoNewPrivs | **PASS**: all `0000000000000000`, NoNewPrivs `1`, uid/gid 10001, groups [10001] |
| App `setresuid(0,0,0)`, `setuid(10002)`, `setresgid(0,0,0)` | **PASS**: EPERM for all three |
| Broker and loop identity | **PASS**: both uid/gid 10002, Groups empty, all cap sets 0, NoNewPrivs 1 |
| Broker environ (no secrets) | **PASS**: loop `PATH` only; broker `PATH`, `PWD`. `STUDIO_PROBE_SECRET` and `DATABASE_URL` set on launch.sh did not reach it; the worker gets `env={}` |
| App can read broker `/proc/<pid>/environ`, signal it, write the socket dir | **PASS**: PermissionError for all three. Uid 10002 cannot read the app's environ, mem or fd/0, and cannot signal the app |
| Socket dir / socket | **PASS**: `parser:appuser 2750` / `parser:appuser 660`; still 660 after a broker restart |
| Peer creds (SO_PEERCRED) | **PASS**: 10001 served. 10002, root and 10003-with-gid-10001 get the connection closed with no reply. 65534 gets EACCES on connect |
| Malformed headers | **PASS**: n=0, n=513, n=2^32-1, non-JSON, extra key (`path`), missing key, bool, float, 10^30, negative, `kind` `../../etc/passwd` and `-c`, `[`×500, list, duplicate key with bool, NaN, 2-byte header: all `parse_failed` |
| Descriptor tricks | **PASS**: no fd, 2 fds, 40 fds (CTRUNC), dir fd and socket fd all give `parse_failed`; O_PATH gives a worker `parse_failed`; fd sent on a later piece gives the connection closed; split body works. The broker held only fds 0-3 afterwards (no leak) |
| Path tricks | **PASS**: no path is ever sent. `kind` is allowlisted and limits are ints in argv |
| Silent peer | **PASS**: `parse_failed` after 5.0 s |
| Connection cap | **PASS**: with 16 held, the 17th is reset; 6 s later service is back; 15 held still lets a request through |
| Worker exhaustion | **PASS**: 5 never-closing pipes give the 5th and a concurrent good request `parse_failed`; hung workers are killed at 44 s; then service is normal |
| Slow-loris | **Low (L1)** |
| Restart loop | **PASS**: after `kill -9` of the broker, a new pid serves within about 1 s, and the socket is re-created 660 |
| No lingering root process | **PASS**: only `appuser` (app) and `parser` (loop, broker) remain after start |
| Fail closed | **PASS**: rc≠0 and no app start for each case. No CAP_SETUID gives 127 (`setresuid failed`); no CAP_SETGID gives 127; no CAP_SETPCAP gives 127 (`apply bounding set`); no CAP_CHOWN gives 1; missing broker gives 1 (`did not start`); launch as uid 10001 gives 1; no setpriv on PATH gives 127 (`exec: setpriv: not found`) |
| Worker isolation from other tenants | **FAIL (H1)** |
| M1 job launchers | **PASS**: the `main.bicep` diff changes only a description. The three jobs still use `command: ['setpriv']` + `noCapsLauncher`. Running that launcher as root gives uid 10001, all caps 0, NoNewPrivs 1, `setuid(0)` EPERM. Jobs bypass launch.sh, so no broker is started there. That is fine: they never parse, and direct mode with a uid fails closed |
| Secrets in diff | **PASS**: the `git diff main...HEAD` added lines scan for key/token patterns is clean |
| Unit tests `test_tender_parse_broker.py` | 35 passed, 1 failed, environment-dependent (L2) |

## Sections

- Container and process privileges (app): **PASS** (T-388 L1 closed)
- Parse isolation between tenants: **FAIL** (H1)
- Broker robustness against a hostile app-side peer: **PASS**, with L1
- Fail-closed startup: **PASS**
- Job launchers (T-388 M1): **PASS**
- Tests: **FAIL** (L2, Low)

## Board tasks needed

- **T-403 H1:** separate the broker uid from the worker uid. Make the broker undumpable. The app checks the server's peer uid.
  This blocks the merge of T-403.
- **T-403 L1:** an overall header deadline. It can go in the same change.
- **T-403 L2:** make the root launcher tests independent of the checkout path, and assert on the broker process rather than
  the loop. It can go in the same change.
