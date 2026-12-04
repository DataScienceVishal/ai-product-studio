# T-328 review: fail-closed wall-clock guard around apply_rules (L3 of T-321)

Branch `p/sme-council-tender-drafting/T-328`, head `6a3d0e95`, against `origin/main`. Reviewer gate.

## Summary

The design is right, and it matches the decision: a forkserver child, killed at 10 s, used only by `check_draft`, with plain
`apply_rules` unchanged. Within the time limit the results match `apply_rules`, timeouts and crashes fail closed, children are
reaped, it is safe to call from threads, and it works under the real `uvicorn` console-script entrypoint. One error path does not
fail closed. If `Process.start()` raises, the `finally` block raises `AssertionError`, which hides the real error, skips closing
the pipes, and escapes `apply_rules_guarded`. The build note says start failure fails closed, and no test covers it.

## Evidence

- `tests/test_tender_claimcheck_t328.py`: 11 passed in 2.93 s (py3.12 venv, `-o addopts=""`).
- All 43 claim-check test files (`tests/test_tender_claimcheck*.py`, `-x`): **6930 passed, 49 xfailed, 0 failed** in 510 s.
- Probe, serial: 200 guarded calls on 2 drafts were identical to `apply_rules` (by `vars()`), 9.4 ms per call warm, fd delta 0.
- Probe, threads: 16 threads x 25 calls each gave 0 errors and 0 differences in 1.3 s. fd delta 0, `active_children()` was
  empty, and `ps --ppid` showed only the resource tracker and the forkserver, with no zombies or leftover children.
- Real entrypoint: I ran an ASGI probe under the venv's `uvicorn` console script (`__main__.__file__` = `bin/uvicorn`, the same
  shape as the Dockerfile `CMD ["uvicorn", "app.main:app", ...]`). 20 guarded calls per request all matched `apply_rules`: 73 ms
  per call on the first request (forkserver start), then 23 ms. The forkserver exited when uvicorn shut down. Each child re-runs
  `bin/uvicorn` as `__mp_main__`. That is safe because the script checks `__name__`, but it re-imports `uvicorn.main` and click
  in every child, so a call costs about 23 ms, not the 6 to 7 ms in the build note. It works under pytest too: the suite above
  ran through it.
- Failure modes (probe `p2`):
  - Timeout: covered by the test, and a child that never reads gets a 180 KB payload and still times out after 1.1 s. Fails closed.
  - Child raises: EOFError, fails closed.
  - Unpicklable input: caught, fails closed.
  - Garbled result and `os._exit(3)`: covered by the tests, fail closed.
  - **`start()` raises OSError(24): `AssertionError: can only join a started process` escapes.** See C1.
  - Child returns `("ok", [])` for a non-empty draft: the guard accepts it and `blocking([])` is False. See S1.
- Unguarded `__main__` script (`python probe.py` with no `if __name__` check): each child re-runs the script, the nested call
  fails, and every check fails closed. That is safe but would block everything. No `python -m app.maintenance` job or script
  calls `check_draft` (grep), so the only production path is uvicorn, which is fine.

## Critical issues

**C1. Start failure escapes as `AssertionError` instead of failing closed.**
`app/backend/app/tender/claimcheck.py`, the `finally` in `apply_rules_guarded` (about lines 3714 to 3727). When
`proc.start()` raises (EMFILE, ENOMEM, forkserver gone, `daemonic processes are not allowed to have children`), `proc._popen`
is None. `is_alive()` returns False, then `proc.join(5.0)` asserts. The `AssertionError` replaces the original exception, the
pipe-closing loop never runs (both fds leak until GC), and the caller gets an exception instead of an all-`unchecked` result.
This does not open the gate. `run_check`'s `finally: finish_check` sends the pack back to `drafting`, and the runner marks the
task `failed/internal` with tokens 0, so the model tokens already spent on that draft go unrecorded. But it breaks the stated
contract that every failure returns `blocking()` True, and it would show up exactly when the host is under pressure. Repro:
monkeypatch `cc._rules_ctx().Process.start` to raise `OSError(24, ...)` and the call raises
`AssertionError can only join a started process`.
Fix: only join a process that started, for example `started = False` and then `proc.start(); started = True`, with all
terminate, kill and join under `if started:`. Or wrap the whole reap block in `try/except Exception` and log it, so the
pipe-closing loop always runs and the function always reaches `return _fail_closed(...)`. Add a test for start failure
(monkeypatched `start` raising `OSError`) that asserts a fail-closed result and no exception.

## Suggestions (not blocking)

- **S1. Accepting `[]`.** `(kind == "ok" and value == [])` passes a child's empty list for any draft, and `blocking([])` is
  False. Today only our own child code can produce it, so the risk is low. But the guard exists to be distrustful. Accept `[]`
  only when the draft has no non-empty sentence (the same check `_fail_closed` makes); otherwise treat it as garbled.
- **S2. Draft text can reach stderr.** If `apply_rules` raises in the child, multiprocessing's `_bootstrap` prints the full
  traceback, exception message included, to stderr, which goes to the container logs. The probe showed
  `ValueError: bad sentence: SECRETDRAFT ...`. Messages like `int()`'s "invalid literal ... '<text>'" would include tenant text.
  In `_rules_child`, catch `BaseException`, log only the type name, and `os._exit(1)`. The parent's own warning log is clean: it
  logs the kind, tenant id, length, limit and elapsed time only.
- **S3. The limit does not cover `start()` and `send()`.** `poll(time_limit_s)` only starts after `start()` and the full
  `send()`. With payloads bigger than the socket buffer and a child stuck before `recv` (a slow `__mp_main__` import), the parent
  blocks without a limit. Payloads today are bounded (a 30 KB draft plus passages) and 180 KB did not block, so this is low risk.
  Document it, or send from a helper thread.
- **S4. Per-call cost under uvicorn.** Add `"__main__"` to `set_forkserver_preload` (`["__main__", __name__]`). The forkserver
  then imports `bin/uvicorn` once, and children skip the per-fork `__mp_main__` re-run, which should bring 23 ms back towards
  7 ms. Re-measure under uvicorn and correct the build note's "6 to 7 ms" either way.
- **S5. Test gaps.** Add the start-failure test (C1), a small thread-concurrency test (N threads, asserting results match and
  `active_children()` is empty), and a reaping assertion after the crash and garbled tests. The tiny-limit M1 test probably
  times out during process start rather than in the regex, which is fine for fail-closed but does not prove the regex is killed.
  The sleeper test covers the kill.
- **S6. Unbounded children.** N concurrent checks start N children, each with up to 10 s of CPU. Today `ai_worker_threads` bounds
  this. A module-level `BoundedSemaphore` would make the bound explicit.

## Verdict

CHANGES. Fix C1 and add its test. S1 and S2 are cheap and worth doing in the same pass.

## Re-check 1 (head b6752503)

- **C1: fixed.** The process is joined only if `started`, the reap block is wrapped in `try/except` with a type-only log line,
  and the pipe-closing loop always runs. My `p2` probe now gets a fail-closed result when `start()` raises `OSError(24)`
  (`blocking` True, log `OSError`). The new `test_start_failure_fails_closed` covers it.
- **S2: fixed.** `_rules_child` catches `BaseException` and sends back only `("err", type name)`, and the parent logs
  `child_<Name>` only when the name is an identifier. The new test drives the real `_rules_child` with a raising `apply_rules`
  and asserts that neither stderr nor the log contains the draft text or a traceback. (My own probe target bypasses
  `_rules_child`, so its traceback is expected and does not count against this.)
- **S1: accepted as parity.** On this branch, plain `apply_rules` returns `[]` for a gap-marker draft and for a
  punctuation-only draft, so the guard has to accept `[]` to stay identical to it. The check is `isinstance(value, list)` and
  every item is a `CheckedClaim`, with a comment saying why.
- **S3 and S4:** noted. The build note now gives 22 to 25 ms per call under uvicorn, which matches my 23 ms.
- Tests: `test_tender_claimcheck_t328.py` 13 passed. All claim-check files (`-x`): **6932 passed, 49 xfailed, 0 failed** in
  428 s. My serial and thread probes still match `apply_rules` exactly (200 serial calls, 16 x 25 thread calls, 0 diffs), with
  fd delta 0 and no live children.

Verdict: PASS
