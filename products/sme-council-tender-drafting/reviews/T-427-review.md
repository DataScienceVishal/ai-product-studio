# Review: p/studio/T-427 (head 5cfd206e)

**Verdict: PASS**

## Summary
Test-only change addressing S1 from T-426-review.md. `test_soft_cap_warning_is_logged_once_across_threads` (tender + starter, identical) now holds `_soft_cap_lock` itself, starts two workers, and asserts they block (alive after `join(0.3)`, no log, `_soft_cap_warned_on` still None), then releases and asserts exactly one warning and `_soft_cap_warned_on == day`.

## Evidence
- Diff scope: only the two `tests/test_hardening.py` files and `reviews/T-427-build.md` changed. No product code.
- `tests/test_hardening.py` run 5x in each product: rc=0 every time (76 tests per file).
- Mutation: replaced `with _soft_cap_lock:` with `if True:` in `app/routes/auth.py` (both products). Test fails in both: `AssertionError: workers must block on _soft_cap_lock` (test_hardening.py:923). Restored with `git checkout`; `git status` clean; test passes again.
- Also catches a partial regression (check outside lock, set inside): both workers would pass the check, then log twice, failing `len == 1`.
- State isolation: `_soft_cap_warned_on` reset via `monkeypatch.setattr` (auto-restored); the lock is released in `finally` even if an inner assertion fails; workers are daemon threads so a regression cannot hang the session.
- Determinism: with the lock present, workers cannot finish while it is held, so the 0.3s join cannot cause false failures. Only timing is the join timeout.
- Full suites not rerun by reviewer (time box); builder reports tender 13625 passed / 0 failed, starter 894 passed. The change touches one test only and the full hardening files are green.

## Suggestions (non-blocking)
- In the mutated case a very slow runner could let both workers still be alive at 0.3s, giving a false pass on the first assertion; the later `len == 1` check usually still catches it. Acceptable.
- The two test files are duplicated by design (starter mirror); keep them in sync.

## Critical issues
None.
