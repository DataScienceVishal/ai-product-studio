# T-378 build: T-377 review lows

Branch `p/sme-council-tender-drafting/T-378`. Offline, no model calls, no spend.

- S3 (cap test): `test_q24_cap_equals_q23_total_minus_what_q23_settled` now reads a tmp copy of `ledger_q23.jsonl`. A new last test in the module, `test_committed_q23_ledger_is_never_written_by_this_module`, checks the committed file is byte-identical to its hash at import.
- S1 (comment): `_done` in `eval/t341_live.py` now says a draft with a failed row is final, whether it failed twice or failed once and the cap refused attempt 2.
- S2 (attempts): the S3 failed row now has `attempts == 1` (calls actually made). Nothing outside the tests reads `attempts` (the report uses `error_type`, `errors`, `retried_after`), so no scorer change. The refusal is still shown by `errors[-1] == "BudgetExceeded"`. Test updated.
- S4 (Q-19 pin): `ledger.Q19_PHASES` pins all 12 Q-19 group phase lists, taken from the committed `eval/budget.json` (they match the T-xxx history comments). `APPROVAL_PHASES` now covers every approval. Tests: `test_q19_phase_lists_are_pinned_and_enforced` (equal to budget.json; a moved phase raises `BudgetConfigError`) and the updated `test_phase_lists_are_pinned_in_code`.
