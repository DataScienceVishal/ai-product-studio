# Review: p/sme-council-tender-drafting/T-422

Reviewer: reviewer agent, 2026-12-12. Diff: `git diff origin/main...origin/p/sme-council-tender-drafting/T-422` (test file only, +12/-5).

## Summary
`ask()` in `app/backend/tests/test_tender_parse_broker.py` now returns None when `sendmsg` raises BrokenPipeError or
ConnectionResetError. Before, that error broke the wrong-uid test 1 time in 10 when the broker closed a rejected peer before the client
sent. The inline `ere` lambda is now the module-level `_ere()` with a docstring, and its behaviour is unchanged. Only test code changes.

## Evidence
- Run as root (uid 0) from `app/backend` with `/usr/bin/python3 -m pytest -q tests/test_tender_parse_broker.py`, 5 times: every run
  showed 47 passes and no failures.
- `-k wrong_uid`, 20 times: all passed.

## The three questions checked
1. **Does swallowing send errors weaken other tests?** No.
   - Every other caller except one passes the reply straight to `json.loads(...)` (lines 102, 125-132, 148, 181, 191, 199, 209,
     221, 224, 227, 362). If the send fails, they get None, and `json.loads(None)` raises TypeError, so the test still fails loudly.
   - Line 138 (the wrong-uid test) is the one that should treat "closed before or during send" the same as "closed without a reply".
   - Line 359 is the exception. That background thread throws away the reply. A failed send used to show up only as a
     thread-exception warning, so this test was never checked on that path before either. The `busy` assertion on line 362 still
     proves the slot was taken.
2. **Is there a race left on the body recv?** Nothing that could make a test pass when it should fail.
   - On Linux AF_UNIX, data already queued is returned before a pending ECONNRESET, so a reply the broker wrote before closing can
     still be read.
   - A ConnectionResetError on the body recv is not caught and raises, which is loud.
   - A short body hits `break` and returns a truncated payload. `json.loads` then fails on it, which is also loud.
3. **Should any test assert the reply is not None?** Not needed: `json.loads` already does that job at every caller that parses the
   reply. Optional: line 359's thread could keep its reply and assert it is `{"ok": true}` after `t.join()`.

## Critical issues
None.

## Suggestions (non-blocking)
- Line 359: collect the background reply into a list, as line 221 does, and assert on it after `join()`.
- The body loop's `break` on EOF could `return None` to be consistent with the header loop. Today it is still loud, because of
  `json.loads`.

## Verdict
PASS
