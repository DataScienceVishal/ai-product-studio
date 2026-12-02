# Review: p/sme-council-tender-drafting/T-293-cap (commit 62aabd1f)

**Verdict: PASS**

## Summary

Moves $0.05 of the Q-19 $6.00 eval budget from `recording_l3` (1.15 -> 1.10) to `sealed_m3` (0.30 -> 0.35) in `eval/budget.json` and `eval/ledger.py` `APPROVED_GROUPS`, adds a provenance note and comment, and updates the test pins. 6 files, +14/-13. No product code changed.

## Evidence

- Targeted tests: `/usr/bin/python3 -m pytest tests/test_tender_eval.py tests/test_tender_l3.py tests/test_tender_draft_v3.py tests/test_tender_run_m3.py` -> **355 passed in 49.75s**, exit 0.
- Total: `sum(cfg.group_caps.values()) == 6.0 == cfg.total_cap`. Checked by loading the config, and also pinned in four tests.
- No other cap changed. The diff touches only the `recording_l3` and `sealed_m3` values. `budget.json` and `APPROVED_GROUPS` match each other.
- Stale pins: I grepped the product's `.py`, `.json` and `.sh` files for `1.15`, `0.30`, `0.29`, `0.298`, `149_000` and `145_000`. The hits left over are unrelated: `test_tender_l3.py:94` is a synthetic scored_l3 ledger, `test_tender_eval.py:134` is an R1 hold, `test_tender_l3.py:187` is an L3E4 spend. Old figures also appear in the historical `NEXT-T-262.md` and `NEXT-T-293*.md` notes. Those are hand-off notes, not pins.
- Real ledger after the change:

| group | cap | spent | left |
|---|---|---|---|
| recording_l3 | 1.10 | 0.2046 | 0.8954 |
| sealed_m3 | 0.35 | 0.2101 | 0.1399 |
| total | 6.00 | 4.7348 | 1.2652 |

  No group is over its cap.
- T8 preflight: $0.1399 is left, which covers the $0.101 worst case with $0.039 to spare. `run_m3.preflight` takes the smaller of the group remainder and the total remainder, and the total remainder is $1.27, so it does not bind.
- Refusal tests in `test_tender_run_m3.py` still sit at the edge:
  - The preflight refusal test puts 174,000 output tokens on the ledger ($0.348 of $0.35 spent, $0.002 left). The run gets exit 7 with 0 calls.
  - The mid-run stop test puts 170,000 output tokens on the ledger ($0.34 spent, $0.01 left). That is less than the $0.019 per-call hold, so the run gets exit 8 with 0 calls. The test asserts `spent == approx(0.34)`.
- recording_l3 coverage: L3R1 ($0.157) and L3R2 ($0.047) have already run. `run.py` runs a group-level preflight only for the `scored` and `scored_l3` groups, so recording phases are guarded only by the per-call ledger hold. The smaller cap breaks no preflight.
  - The remaining unspent worst case is L3R1 $1.04 + L3R2 $0.35 = $1.39, which is more than the $0.895 left. That was already true at 1.15 ($0.945 left).
  - A full worst-case L3R1 re-run (1.20) never fit, at 1.15 or at 1.10.
  - At the observed costs, a re-run of both phases (about $0.21) fits more than 4 times over. No phase becomes impossible to run.

## Critical issues

None.

## Suggestions (non-blocking)

1. `test_tender_l3.py:27`: the comment says "R1 alone (1.20) fits", but 1.20 is more than the cap of 1.10 (and was more than 1.15 before this change). This is a pre-existing error. Reword it to something like "R1+R2 worst 1.60 > cap 1.10; recording phases rely on the per-call hold, not a group preflight".
2. The NEXT notes planned $0.06 (1.15 -> 1.09). The commit moves $0.05. That is fine, because $0.14 covers the $0.101 worst case. Record the actual figure in `state/DECISIONS.md` so the notes and the budget agree.
