# T-377 build: close sealed_t341, pin Q-24 phases, fix S3

Branch `p/sme-council-tender-drafting/T-377`. Code commit `67ae00e24d380058bc25649b357df1724c1360a8` (the commit after it only adds this note).

## What changed
- Close: `sealed_t341` added to `APPROVALS["Q-24"]["closed"]` (eval/ledger.py, comment records T-377, 2026-12-11) and `"closed": true` in eval/budget_q24.json. Both Q-24 groups are now closed; the real config refuses every hold.
- S4: new `APPROVAL_PHASES` in eval/ledger.py pins each group's phases for Q-23 and Q-24 (T10, T11); `load_budget_config` refuses a file that moves or adds a phase.
- S3: in eval/t341_live.py, when attempt 1 failed (paid) and attempt 2 is refused by the cap, the failed row is now written (errors end with `BudgetExceeded`) and the run stops with exit 8. A rerun skips that draft, so it cannot make up to 2 more calls. A refusal on attempt 1 still writes no row.
- Tests (tests/test_eval_t341_live.py): `cfg24` is now a test-only copy with sealed_t341 re-opened (`dataclasses.replace`), used by the 13 run-loop and hold tests; `real_cfg24` is the production config. New tests: real config closed for T10 and T11 with no ledger write, exit 7 with no call, edited config cannot reopen sealed_t341 or move phases, phase lists pinned, S3 (two cases). `test_q24_cap_equals...` now accounts for T-341's settled spend in the committed ledger.

## Evidence
- Before the fix of the tests: 13 failed, 59 passed in the two ledger/t341 files. After: 76 passed (t341 file alone 59 passed after the S3 tests).
- Full suite on 67ae00e2 (`pytest -q -n 3 -o addopts=""`, local Postgres 16): **13190 passed, 55 skipped, 31 xfailed, 0 failed** (424 s).
- No model calls, no network, zero spend.
