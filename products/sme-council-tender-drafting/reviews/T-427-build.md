# T-427 build: make the soft-cap once-a-day test prove the lock (T-426 S1)

## Changed
`test_soft_cap_warning_is_logged_once_across_threads` in
- products/sme-council-tender-drafting/app/backend/tests/test_hardening.py
- products/_starter/backend/tests/test_hardening.py

The old 16-thread barrier test passed even with the lock removed (the GIL hid the race). New test: the test
acquires `_soft_cap_lock` itself, starts 2 worker threads on `_warn_over_soft_cap`, joins with a 0.3 s timeout and
asserts both are still alive, no warning logged and `_soft_cap_warned_on` still None. It then releases the lock, joins,
and asserts exactly one warning and `_soft_cap_warned_on == day`. No sleeps. S3 untouched.

## Remove-the-lock check (temporary, not committed; both products)
`with _soft_cap_lock:` replaced by an unlocked check-and-set:
    AssertionError: workers must block on _soft_cap_lock
    assert False  (workers finished at once; "sign-ups over soft daily cap" already logged)
    1 failed, 75 deselected
With the lock restored: passes.

## Totals (`pytest -p no:cacheprovider -n 3`)
- starter backend: 894 passed, 1 skipped
- tender backend: 13625 passed, 61 skipped, 31 xfailed (11m16s)
