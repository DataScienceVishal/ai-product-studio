# T-408 review: T-406 suggestions S1-S4

Branch `p/sme-council-tender-drafting/T-408` at 9f5f865c, diff against `origin/main` (merge base 7e265329). Reviewer: reviewer agent, 2026-12-12.

**Verdict: PASS**

## Summary

Four small changes, all as the T-406 review asked:

- S1: the root chain test's docstring now says what the test really does. It calls `make_undumpable()` and `clear_ambient_capabilities()` directly; `main` is covered elsewhere.
- S2: `parse_broker.clear_ambient_capabilities` (parse_broker.py:68) now raises `OSError(ctypes.get_errno(), ...)`, and a new unit test checks that the errno is passed through.
- S3: the root chain test reads the worker's CapInh too and asserts the value it observed (`c0`). A comment explains why that is harmless.
- S4: the ingest log-format fixture uses an all-zero `cap_eff`, which is the realistic value.

There are no product behaviour changes beyond the errno, and nothing touches launch.sh.

## errno correctness (S2)

- The libc handle is created with `ctypes.CDLL(None, use_errno=True)`, so ctypes swaps the C `errno` into its private thread-local copy right after the foreign call.
- `ctypes.get_errno()` is read in the `raise` expression straight after the `!= 0` comparison. No other foreign call runs in between, so the value cannot be overwritten.
- I checked this live in the container: `CDLL(None, use_errno=True).prctl(47, 99, 0, 0, 0)` returns -1 and `get_errno()` gives 22 (EINVAL).
- The new test monkeypatches `ctypes.CDLL` with a fake whose `prctl` calls `ctypes.set_errno(EPERM)` and returns -1. It asserts `ei.value.errno == EPERM` and that the message contains `PR_CAP_AMBIENT_CLEAR_ALL`. That is correct, and the exception's `str()` now reads `[Errno 1] prctl(...) refused`.

## Tests (evidence)

- Venv created per the build note: `python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt`. `pip install -e .` fails to build, but it isn't needed because tests run from the backend directory.
- uids 10001-10003 exist (`tp1000x`), and we are root, so the `@ROOT` tests run for real.
- Run with `PATH=$PWD/.venv/bin:$PATH .venv/bin/python3 -m pytest -v tests/test_tender_parse_broker.py tests/test_tender_ingest.py`:
  **152 passed, 0 failed, 0 skipped**. That includes all root tests: the S1/S3 chain test, the launch.sh test, the broker-uid test and the compromised-worker test.
- Run with `.venv/bin/python -m pytest ...` (venv not on PATH): 2 failed, the broker-uid and compromised-worker tests, with `pgrep` exit 1 in `_broker_pid`. The builder saw 3; the cause is the same.

## Root-test diagnosis: test harness artifact, not a product bug

- `_broker_pid` (tests/test_tender_parse_broker.py:487-490) runs `pgrep -f "^{sys.executable} -I .../parse_broker.py "`.
- launch.sh starts the broker with `PY="$(command -v python3 || command -v python)"`, which is resolved from PATH.
- When pytest runs as `.venv/bin/python`, `sys.executable` is `.../.venv/bin/python`, but launch.sh resolves `/usr/local/bin/python3` (or `.venv/bin/python3` if the venv is on PATH). The two strings never match, so pgrep finds nothing even though the broker is running.
- I confirmed this by running launch.sh by hand. The broker was up as uid 10003: `18993 10003 /usr/local/bin/python3 -I /tmp/tender-launch-.../parse_broker.py .../parse.sock 10001 10002 10002`.
- It is not missing capabilities or a setpriv problem: setpriv, the ambient caps and the socket all work.
- When the interpreter names agree (`.venv/bin/python3` with the venv first on PATH), all root tests pass.
- In production `PY` and the broker are the same interpreter, so launch.sh is fine.

## Critical issues

None.

## Suggestions (non-blocking)

1. **S2 test does not pin `use_errno=True`.** The fake `CDLL` accepts `**k` and ignores it, so if someone drops `use_errno=True`, the test still passes while the real errno would be stale. Fix: have the fake assert `k.get("use_errno") is True`.
2. **`make_undumpable` (parse_broker.py:56) still raises `OSError` without an errno.** Apply the same `ctypes.get_errno()` pattern for consistency.
3. **Make `_broker_pid` robust to the interpreter path.** Match on `-I {d}/backend/app/tender/parse_broker.py {d}/run/parse.sock` without the `^{sys.executable}` prefix, or pass `PY` explicitly via an env var that launch.sh honours in tests only. Then the root tests don't depend on how pytest was invoked. Until then, run them with `PATH=.venv/bin:$PATH .venv/bin/python3 -m pytest`.
4. The build note says "fail identically on main ... environmental". That is right, but the cause is the pgrep pattern, not the container. Worth correcting in HURDLES if logged.
