# Review: p/sme-council-tender-drafting/T-229-preflight (7389e23)

Reviewer: reviewer agent, 2026-11-29. Diff: `git diff main...p/sme-council-tender-drafting/T-229-preflight` (4 files: `eval/ledger.py`, `eval/run.py`, `EVAL.md`, `app/backend/tests/test_tender_l3.py`).

## Verdict: PASS

## Summary

The scored preflight now counts each later phase in the group at `max(worst - spent(phase), 0)`. A later phase counts 0 when `_phase_complete` finds that its results file holds every planned item. The phase being run always counts its own residual and is never zeroed, because the loop only covers phases after it. No prompt, frozen config, budget.json or scoring code changed. `current_freeze_problems()` returns `[]` on the branch. The branch merges cleanly into the current main (`git merge-tree`: no conflicts).

## Evidence

- Targeted tests: `tests/test_tender_l3.py` and `tests/test_tender_eval.py` gave **268 passed, 0 failed** (scratch DB `starter_test_rev`, AZURE_OPENAI_* unset). I did not re-run the full suite; the builder reported 1715 passed and 1 skipped.
- `_phase_complete` on main's real files. I copied main's `eval/results/L3/E3.jsonl` (30 rows) and `E4.jsonl` (20 rows) into a scratch results dir outside the worktree and ran the branch code with a `Context` pointed at it. No DB was needed: `draft_trap` and `check_fixtures` read only `eval/keys`.
  - L3E3: plan 30, complete **True**. L3E4: plan 20, complete **True**. L3E2: no file, complete False.
  - Fail-closed checks: a corrupt E3 file gives False, and E3 truncated to 29 of 30 rows gives False.
- L3E2 preflight against main's `eval/ledger.jsonl` (no unsettled holds):
  - Spend so far: scored_l3 $0.2070 (L3E3 $0.1252, L3E4 $0.0818, L3E2 $0). The cap is $1.95, so **$1.743 remains**.
  - New rule: **needs $1.000** (L3E2's worst case only). That passes with $0.743 to spare.
  - The residual rule alone, with no phase marked complete, needs $1.713 (1.00 + 0.535 + 0.178) and also passes. The old rule needed $1.92 and refused.
  - Closed groups on main's ledger are unchanged: tuning 1.2655, scored 0.8421, recording 0.4764, recording_l3 0. The total, $2.7909, equals the sum of the groups.

## Correctness and fail-closed analysis

- **Can it let a run exceed a cap?** No. The preflight is only an early-refusal check. Every call still goes through `Ledger.reserve`, which checks the group and total caps under the file lock and holds the worst case first. An unsettled hold counts at worst case in both `spent(phase)` and `spent(group)`. So the worst that a looser preflight can cause is a budget-stop part-way through a phase (unreached items count as fails, per the T-219 rule). It cannot cause overspend.
- **A phase that spent more than its worst case:** its residual clamps to 0. That is right for a complete phase. For a *partial* later phase that has already overspent (for example through retries at double cap), it understates the risk still ahead. The old rule had the same clamp for the phase being run (`min(spent, worst)`). The consequence is a possible budget-stop, never overspend. It does not apply today, because E3 and E4 are complete and both came in under their worst cases.
- **Exceptions in `_phase_complete`:** a broad `except Exception` returns False, so the phase counts its residual (fail-closed). The bad-JSON and missing-`item` cases are covered by this. `build_plan` raising `PhaseNotReady` (missing keys) is covered the same way.
- **The resume rule is the same one `run_phase` uses**: item ids taken from the results file, failed items included. So a phase marked complete would skip every item if re-run. It cannot spend again unless someone deletes its results file. A live run with ledger rows and no results file is refused, so deleting the file does not reopen it either.
- **`complete` containing the phase being run** is ignored, which is the right behaviour.

## Loosened test (`test_existing_ledger_rows_sum_into_their_closed_groups`)

It still guards what matters:
- Exact sums for the three closed L2 groups.
- `recording_l3 == 0`.
- Every ledger phase maps to a group.
- `scored_l3` is within its cap.

It loses the exact total. Spend booked to a group outside `cfg.group_caps` would already fail the last assertion, so the loss is small. Suggestion S2 restores an exact check.

## Critical issues

None.

## Suggestions (non-blocking)

- **S1** `eval/ledger.py` preflight_scored: phases *earlier* in run order are still ignored. This predates the branch. When phases run out of order, as when L3E4 ran first, the first phase's preflight did not reserve anything for L3E2 or L3E3. A stronger rule would count every unfinished phase in the group whatever the order: the phase being run plus all others not in `complete`. It is moot for L3 now, because only L3E2 is left.
- **S2** `tests/test_tender_l3.py:115`: add `assert ledger.spent() == pytest.approx(sum(by.values()), abs=1e-6)` so the total stays exactly tied to the groups even though L3 spend is moving.
- **S3** `eval/run.py` run_phase: building the `later` list by slicing a list comprehension inside another one is hard to read. A named `names` list would be clearer. Cosmetic.
- **S4** The EVAL.md amendment is accurate. It could add one clause saying that per-call holds still enforce the caps, so this change cannot lead to overspend.
