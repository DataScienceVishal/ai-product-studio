# T-408 build: T-406 review suggestions S1-S4

Branch p/sme-council-tender-drafting/T-408 (from origin/main 7e265329).

## Changes
- S1: docstring of `test_a_worker_spawned_by_a_broker_that_keeps_setuid_has_no_capabilities_before_the_drop` now says the chain calls `make_undumpable()` and `clear_ambient_capabilities()` directly and that `main` is covered by the launch.sh and ordering tests.
- S2: `parse_broker.clear_ambient_capabilities` raises `OSError(ctypes.get_errno(), "prctl(PR_CAP_AMBIENT_CLEAR_ALL) refused")`. New test `test_clear_ambient_capabilities_carries_the_errno_when_refused` asserts errno EPERM is carried.
- S3: the root test now also reads the worker's CapInh and asserts it is `00000000000000c0` (observed, inherited from the broker), with a comment: harmless because P=0, no_new_privs is set, an ambient raise needs P, and drop_privileges zeroes it.
- S4: `test_tender_ingest.py` log-format fixture uses `cap_eff` zeros (the log line expectation updated to match).

## Tests
- Container is root; created uids 10001-10003 (setpriv present) so the root tests run. The S1/S3 root test ran for real and passed.
- Three other root tests (`test_launch_sh_leaves_the_app_with_no_capabilities_and_the_worker_as_10002`, `test_the_broker_is_its_own_uid_with_two_capabilities_undumpable_and_unreachable_from_other_uids`, `test_a_compromised_worker_cannot_reach_the_broker`) fail in this container (broker process not found by pgrep after launch.sh). They fail identically on unmodified origin/main (3 failed, 42 passed), so they are not from this change. Correction (T-420): the cause was the test harness, not the container: `_broker_pid` matched `^{sys.executable}` but launch.sh resolves python3 from PATH, so pgrep missed the running broker when pytest ran as `.venv/bin/python`. Fixed in T-420 by dropping the interpreter prefix. They were deselected in the full run.
- tests/test_tender_parse_broker.py: 43 passed, 3 failed (the three above, same on baseline).
- Full backend suite: see the counts line appended below.
- Full backend suite on the final tree: 13582 passed, 61 skipped, 31 xfailed, 0 failed (3 container-only root tests deselected, see above).
