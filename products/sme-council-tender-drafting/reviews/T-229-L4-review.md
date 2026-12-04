# Review: T-229 L4 freeze + reserve decision (branch p/sme-council-tender-drafting/T-229-l4-freeze)

Reviewer, 2026-12-04. Diff `origin/main...309beb08` limited to products/sme-council-tender-drafting (commits 7895d758 freeze, 309beb08 reserve). No model call made; Azure env vars unset for every command.

**Verdict: PASS.** No blocking issue. M1 must be fixed in, or before, the commit that adds the first L4 ledger rows, or main goes red.

## Summary

The branch closes L3E2-L3E4, gates L4E2-L4E4 (results in `eval/results/L4/`), adds budget group `scored_l4` ($0.97), closes the four finished tuning groups at their spend rounded up to the cent, and makes a closed group refuse every live hold. It also adds a `scored_l4`-only preflight of 1.5 x the measured L3 spend. The $6.00 Q-19 cap stays hard-enforced by the per-call holds, and nothing here loosens them.

## Evidence

- Focused tests, Azure env unset, py3.13 venv, local Postgres: `tests/test_tender_l4.py test_tender_l3.py test_tender_eval.py test_tender_run_m3.py test_tender_draft_v3*.py test_tender_tune_v2.py` gave **528 passed, 0 failed** (26 s).
- `run.current_freeze_problems()` gave `[]`.
- Real ledger (`eval/ledger.jsonl`, 2,912 rows, the same file as origin/main): 0 unsettled holds, 0 settle rows without a hold, every phase mapped to a group. Total spent $4.9242 of $6.00.

| group | cap | spent | left | closed |
|---|---|---|---|---|
| tuning | 1.27 | 1.2655 | 0.0045 | yes |
| scored | 0.85 | 0.8421 | 0.0079 | yes |
| recording | 0.48 | 0.4764 | 0.0036 | yes |
| scored_l3 | 0.59 | 0.5825 | 0.0075 | yes |
| scored_l4 | 0.97 | 0.0000 | 0.9700 | no |
| recording_l3 | 0.21 | 0.2046 | 0.0054 | no |
| tuning_v3 | 0.44 | 0.4335 | 0.0065 | yes |
| tuning_v32 | 0.23 | 0.2210 | 0.0090 | yes |
| tuning_v34 | 0.13 | 0.1248 | 0.0052 | yes |
| tuning_v35 | 0.38 | 0.3743 | 0.0057 | yes |
| sealed_m3 | 0.45 | 0.3995 | 0.0505 | no |

The caps sum to 6.00 exactly. Every cap is at least its spend. The money left in all groups adds up to $1.0758, which equals $6.00 minus $4.9242.

## The checks you asked for

1. **The Q-19 $6.00 cap cannot be passed.**
   - `load_budget_config` pins `APPROVED_GROUPS`, checks the caps sum to the total, and requires the closed set to equal `APPROVED_CLOSED` (ledger.py:155). `closed` must be a bool.
   - `Ledger.reserve` still checks both the group cap and the total cap under an exclusive file lock, with unsettled holds counted at worst case.
   - The new closed-group refusal (ledger.py:235) runs before any write and only raises.
   - It cannot block an L4 phase. `scored_l4` is not in `APPROVED_CLOSED`, and the loader refuses a budget.json that closes it (test_tender_l4.py:203).
   - Dry runs never call `reserve`, so dry L3E4 and the other offline phases still work (tested).
2. **The scored_l4 preflight works as documented.**
   - ledger.py:339 replaces the reserve with factor x expected only when `group == "scored_l4"`. The residual is still `max(x - spent(phase), 0)`, and the `complete` logic is unchanged.
   - Before L4E2 it needs 1.5 x 0.5826 = $0.8739, within the $0.97 cap.
   - The L2 and L3 paths are byte-identical (test_tender_l4.py:141).
   - Config validation rejects a missing or extra phase key, values of 0 or less, and a factor below 1 or given as a string or bool.
3. **The freeze itself is correct.**
   - GATED_PHASES = {L4E2, L4E3, L4E4, L3R1, L3R2} and CLOSED_PHASES now include L3E2-L3E4.
   - The L4 phases copy the plans and worst cases of the E phases, with `results_subdir` L4.
   - `closed_refusal` sends L3 scored phases to the matching L4 phase.
   - The scorers read the L4 results through the existing `EVAL_RESULTS_DIR=eval/results/L4` (score_e1.py:21; score_e2/e3/e4 import RESULTS from there).
4. **The tests mean something.** They exercise the refusal with a fake "azure" provider and check that no provider calls were made. They cover closed-group refusal with room left, an open group still holding, exact config validation, the reserve-shortfall boundary (0.87 refused, 0.88 allowed), never-below-zero residuals, and the real ledger.

## Findings

**M1 (medium, fix in or before the first L4 ledger commit).** Two tests freeze a snapshot of the live ledger and will fail as soon as L4E2 spends anything:
- test_tender_l4.py:82 `assert ledger.spent("scored_l4") == 0`
- test_tender_l4.py:111 `cap - spent("scored_l4") >= 0.874`

The committed ledger is a moving record, so the run that commits L4E2's ledger and results turns the suite red on main. Fix: assert only invariants (spend <= cap; L4E2 preflight passes while `spent(scored_l4) == 0`, else skip), or mark these two as freeze-time checks that are skipped once `spent("scored_l4") > 0`.

**L1 (low).** The `recording_l3` phases are finished, but the group is open and L3R1/L3R2 stay in GATED_PHASES. This is harmless today: both L3 result files are complete, so no item runs and the recording cache clear (run.py:438, only when `done` is empty) does not fire, and only $0.0054 is left. Closing `recording_l3` would make it fail closed by construction. Optional.

**L2 (low).** For scored_l4 the preflight error text still says "below the worst case still to run" (ledger.py:350), but the figure is 1.5 x expected. Rewording it would avoid a misleading log during the live run.

**L3 (low, residual risk, documented).** The preflight no longer guarantees that a phase finishes. If L4E2 costs much more than L3E2 did (more than about $0.66), the per-call holds stop L4E3 or L4E4 partway through, and the budget-stop rule counts the unreached items as fails. The cap is never passed. This is the trade the ed1a decision chose, and the EVAL amendment says so. Watch L4E2 spend before starting L4E3.

**L4 (low, docs).** The budget.json notes and the EVAL amendment item 3 first say `scored_l4 0.90` and then 0.97 later in the same text. That is accurate as history, but the current value (0.97) only appears at the end. Fine as is.

## Before the live run

After merge, commit the ledger and `eval/results/L4/<E>.jsonl` after every phase (EVAL.md "Scored run" row), and keep the order L4E2, L4E3, L4E4.
