PASS

# T-377 review: close sealed_t341, pin Q-24 phases, S3 fix

Branch `p/sme-council-tender-drafting/T-377`, head 8e3800d3 (code 67ae00e2), diff against origin/main. Reviewer: reviewer agent, 2026-12-11.

## Summary
The diff is small and does what T-377 asks. `sealed_t341` is closed in both `APPROVALS["Q-24"]["closed"]` (eval/ledger.py:89) and eval/budget_q24.json:12. `APPROVAL_PHASES` pins the phase of each group for Q-23 and Q-24 (ledger.py:92), and `load_budget_config` enforces it (ledger.py:187-190). The S3 change in eval/t341_live.py:404-436 writes a failed row when attempt 1 was paid and attempt 2 was refused by the cap. The tests follow the T-342 pattern: test_eval_ledger_q23.py:31 already used `dataclasses.replace(..., closed_groups=frozenset())` for a test-only open copy. No spend path is loosened.

## Evidence
- In the worktree at 8e3800d3: the 12 test files that touch `load_budget_config`/`APPROVALS`/budget_q2*, plus test_tender_claimcheck_t340 and test_tender_eval_keys, gave **685 passed, 1 skipped, 0 failed**. test_eval_t341_live + test_eval_ledger_q23 + test_eval_* + test_tender_eval gave **351 passed**.
- The committed ledger_q23.jsonl has 60 T11 rows (T-341's run). The rewritten cap test accounts for them.
- No model calls and no network were used.

## Checks
1. **Production refuses sealed_t341.** `test_real_q24_config_is_closed_for_both_groups_and_refuses_holds`: a T10 or T11 hold raises "closed", nothing is written, `remaining == 0`, and preflight refuses. `test_real_q24_run_exits_7_and_makes_no_call`: exit 7, 0 provider calls, no ledger file.
2. **Editing the JSON alone cannot reopen it.** ledger.py:193 requires the closed set to equal the pinned `APPROVALS` set exactly. Tests cover `closed: false`, a missing `closed` key, an added phase, a moved phase and swapped phases (all raise `BudgetConfigError`). Switching to the Q-23 config cannot open T11 either, because Q-23's phases are pinned to T10 and its group is closed. `open_ledger` (t341_live.py:311-315) also requires Q-24.
3. **The test-only open config cannot leak.** It exists only inside the test module, built with `dataclasses.replace` on an in-memory `BudgetConfig`. Production always goes through `open_ledger -> load_budget_config(CONFIG)`, which rebuilds the closed set from the file and checks it against `APPROVALS`. Nothing persists the copy.
4. **S3 is correct.** A refusal on attempt 1 (`stopped and not errors`) still breaks with no row, so a rerun starts fresh. Test: `..._attempt_1_writes_no_row...`. A refusal on attempt 2 after a paid failure appends "BudgetExceeded", writes `error_type="failed"` with the attempt-1 tokens and usd, and then breaks with exit 8. A rerun skips the draft (`_done`), so it makes 0 more calls. Test: `p.n == 1` after the rerun. The trade-off is that such a draft is final and is scored as missed (planted) or clean (honest), the same as the existing PREREG rule for a draft that failed twice (t341_live.py:175, 335). It is recorded in the code comment and in T-377-build.md, and it shows up in `failed_drafts` with its errors list. This is acceptable: it can only cost one extra call, and the group is now closed anyway.
5. **S4 pin is enforced.** It is checked after the caps check and before the closed check. The pin is compared as sorted tuples per group, so reordering cannot get around it and adding a phase fails. `test_phase_lists_are_pinned_in_code` also asserts `APPROVAL_PHASES` covers every approval except Q-19.
6. **The changed pre-existing test still means something.** `test_q24_cap_equals_q23_total_minus_what_q23_settled` still checks that T10's settled spend is within its pinned cap. It now also checks that T11's settled spend is greater than 0 and within $0.364, that the file holds only T10 + T11, that the total is at most $0.50, and that `remaining` equals `min(sub-cap left, total left)`. It uses an open copy only so it can compute `remaining` (the real config gives 0, which the new tests assert). It only reads the committed ledger and never holds.

## Critical issues
None.

## Suggestions (non-blocking)
- S1 (low) t341_live.py:335: the comment "a draft that failed twice is final" now also covers "failed once, then refused by the cap". Update it, and the PREREG wording if it is quoted in the T-341 report.
- S2 (low) In the S3 row, `attempts == 2` but only 1 call was made (attempt 2 was refused before its call). `errors[-1] == "BudgetExceeded"` makes this clear, but a reader counting calls from `attempts` would get it wrong. Consider `calls_made` or setting attempts to the calls actually made.
- S3 (low) `test_q24_cap_equals...` builds a live (non-dry) `Ledger` on the committed `ledger_q23.jsonl` with an open config. It only reads today, but a future edit that holds would write to the committed ledger. `dry_run=True` (if `spent`/`remaining` still read rows in dry mode) or a copy in tmp_path would remove that risk.
- S4 (info, pre-existing, out of scope) The Q-19 phase lists are still not pinned (excluded from `APPROVAL_PHASES`). Money is bounded by Q-19's pinned caps and total and its own ledger. Pin them if Q-19 is ever touched again.

## Verdict
PASS. Both Q-24 groups are closed in code and file, the phase pin works, the S3 fix is right and its trade-off is documented, tests are green, and no spend path is loosened.
