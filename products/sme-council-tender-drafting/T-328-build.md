# T-328 build note: fail-closed wall-clock guard for apply_rules (L3 of T-321 review)

## What
`apply_rules_guarded(draft, model_claims, passages, outside_ids, *, time_limit_s=RULES_TIME_LIMIT_S)` in `app/backend/app/tender/claimcheck.py`. `check_draft` uses it on both branches (rules-only and model). Plain `apply_rules` is unchanged (eval harnesses, verdicts identical). Limit: `RULES_TIME_LIMIT_S = 10.0` (module constant only; no settings hook).

## Design
- Child process from a `multiprocessing` forkserver context; the server preloads the claimcheck module, so a call is a fork, not a re-import. No plain fork from the threaded app.
- Inputs and the result travel over a Pipe. The parent `poll(limit)`s (not `join`, so a big result cannot deadlock the pipe). On overrun: `terminate()`, `kill()` if still alive, always `join` (reaped).
- Fail closed on timeout, child crash (EOF), non-zero exit, unpicklable or garbled result, or failure to start: one `unchecked` / `factual` / decided_by `rule` claim per non-empty sentence (`sentence_spans` + `strip_marks`, cited ids from the sentence); a draft with no non-empty sentence gets one claim for the whole draft. Distinct reasons for timeout and crash. `blocking()` is True.
- Warning log carries failure kind, tenant id, draft length, limit and elapsed only; no draft text.
- Test hook: private `_target` argument (tests only); production never passes it.

## Tests (`app/backend/tests/test_tender_claimcheck_t328.py`, 11 tests, all pass, about 3 s)
identical to `apply_rules` on 5 drafts (incl. gap marker and empty); child sleeping past a 0.5 s limit returns all-unchecked + blocking in under 8.5 s with no live children; tiny limit on a 29 K-space draft fails closed; child crash and garbled result fail closed; empty/blank draft fail-closed is never empty or supported; `check_draft` (provider=None) goes through the guard with the tenant id.

## Suite
Full backend suite, py3.12 venv (pyproject needs >=3.12; the sandbox default 3.11 was not used), local Postgres 16, `python -m pytest -q -x -p no:cacheprovider`: ran to 100 %, 9152 passed, 2 skipped, 49 xfailed, 0 failed, 0 errors (counted from the progress dots; the summary line is suppressed because addopts has -q as well). Wall clock 14 min 20 s. No baseline run on main was done; the guard adds about 7 ms per check_draft call (below), so it is a negligible share of that time. No global opt-out of the guard exists in tests.

## Cost per call (measured, warm forkserver, short draft)
guarded about 6 to 7 ms under pytest, 22 to 25 ms warm under the real `uvicorn` console script (each child re-runs `bin/uvicorn` as `__mp_main__`; first request about 0.7 s for the forkserver start); plain apply_rules about 0.13 ms. First call in a process also pays the forkserver start (roughly 0.5 to 0.8 s including the preload import).

## Residual risks
- The child can still burn up to 10 s of one core per draft before the kill (recorded in ADR 0002). M1 to M3, L1, L2 are not fixed here.
- I could not reproduce a real M1 slowdown on this Python with the review's input shape (the plain call took ms), so the timeout path is proven with a child-side sleep, not a real regex.
- forkserver re-runs the parent's `__main__` file as `__mp_main__` in each child (standard multiprocessing). Fine for uvicorn (`python -m` or console script, both guarded by `__name__`); if `__main__` is not a file (e.g. `python -`), children fail to start and the guard fails closed (safe, but every check would be blocked). Worth a deploy smoke test with the real entrypoint.
- Per-call process memory: child inherits the preloaded module only (not the app's connections).

## Review follow-up (T-328 review CHANGES)
- C1 fixed: only a started process is terminated/joined, reaping is wrapped, both pipe ends are always closed; test fakes `Process.start` raising OSError(24) and gets a fail-closed result.
- S2 fixed: the child catches every exception around `apply_rules` and sends only `("err", <type name>)`; nothing reaches stderr. Test: draft text in the exception message appears in neither stderr nor the log; the warning logs `child_<TypeName>`.
- S4 tried and dropped: adding `"__main__"` to the forkserver preload gave no gain under uvicorn (22 to 25 ms warm either way, same results, still fail-closed), because the preparation data makes each child re-run the main file regardless. Left as `[__name__]`.
- S1 kept for parity: `apply_rules` itself returns `[]` for a gap-marker or punctuation-only draft, so the guard accepts a child's `[]` (comment in code). A child cannot be distinguished from the real function there; only our own child code can produce it.
- S3 (note only): the limit starts after `start()` and `send()`; payloads are bounded (about 30 KB draft plus passages), 180 KB was seen not to block.

Final suite on the review-fix tree (head below): 9154 passed, 2 skipped, 49 xfailed, 0 failed, exit 0, 14 min 23 s (includes all claimcheck files and the 13 t328 tests).
