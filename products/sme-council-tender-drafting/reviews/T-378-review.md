PASS

# T-378 review (p/sme-council-tender-drafting/T-378 @ b46c337b vs origin/main)

## Summary
Fixes the four T-377 lows. The diff is small (4 files, +46/-6). It only adds tests, a comment, a cosmetic change to a row field, and a stricter config check. No spend path is loosened. The pinned Q-19 phase check makes Q-19 configs stricter.

## Evidence
- `-n 3`: test_eval_t341_live, test_eval_ledger_q23, all other test_eval_*, test_tender_eval, l3, l4, run_m3, tune_v2, draft_v3*, draft_v4, claimcheck_t340 gave **698 passed, 1 skipped, 0 failed**.
- t341_live + ledger_q23 under `-n 3`, run 3 times: 80 passed each time. t341_live run serially: 61 passed.
- sha256 of eval/ledger_q23.jsonl (8147c1c3...) and eval/ledger.jsonl (79d0d1c2...) were the same before and after the runs. `git status` was clean afterwards.

## Checks
- **Q19_PHASES vs loader/budget.json:** the committed eval/budget.json groups and phases match `Q19_PHASES` exactly (I compared them in Python, and the new test asserts the same). The loader compares sorted tuples per group (ledger.py:191-194), so a different order in the JSON is fine. Every PHASE constant a Q-19 runner uses (T3 tune_v2, T4 tune_v3, T8 run_m3, T9 tune_v4, and the E/L3/L4/R phases) is in the pin. No test or script builds an edited Q-19 config that moves phases (I grepped for `["phases"]`). test_tender_l3/l4/draft_v3/v4/run_m3/tune_v2 all pass. budget.json is not changed.
- **attempts:** `row["attempts"] -= 1` only runs when `stopped` is set and `errors` is non-empty. That can only happen when attempt 2 was refused after attempt 1 failed, so the value becomes 1. Outside tests, nothing reads `attempts` (grep: only t341_live.py:372/382/385/410 write it). Scoring and reporting use error_type, errors and retried_after, so results do not change.
- **Guard test under xdist:** the hash is taken when each worker imports the module, and the check runs whenever that worker reaches the test. The "kept last" ordering is not guaranteed under xdist's load scheduling, so the guard may run before some tests in its module on another worker. That makes it weaker, not flaky: it can only fail if the committed file really changes during a run, and that would be a real bug. Nothing in the suite writes ledger_q23.jsonl (the tests that touch T.LEDGER only construct a Ledger or read from it). The S3 tmp copy is correct.
- **Spend:** no caps, closed groups, approvals or runner budgets changed.

## Findings
- L1 (low, cosmetic) tests/test_eval_t341_live.py:275 and :278: `_COMMITTED_LEDGER_SHA` is defined twice (a leftover from an edit). It is harmless, since both compute the same value. Delete line 275.
- L2 (info) The guard's "kept last in the module" docstring is only true for serial runs. Under `-n 3` it can run before other tests in its module. If a stronger guarantee is wanted later, a session-scoped autouse fixture that checks after yield would cover every worker. Optional.
- L3 (info) Stale comment: ledger.py:91 still introduces APPROVAL_PHASES as covering "the non-Q-19 approvals". The T-378 line under it corrects this, but the first line could be reworded.

## Verdict
PASS. Safe to merge. L1 can be cleaned up in the next touch.
