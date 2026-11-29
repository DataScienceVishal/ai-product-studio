# Review: p/sme-council-tender-drafting/T-233 (head 8a4765a) vs origin/main

Reviewer, 2026-11-29. Diff `git diff origin/main...8a4765a` (merge base 6ceed7f; `git merge-tree` against origin/main 4becddc is clean).

## Verdict: PASS

No critical issues. Nothing frozen changed, the ledger only grows, tuning stayed on demo and dev items, the report's numbers match the results files, and the full suite is green.

## Summary of what was checked

| Check | Result | Evidence |
|---|---|---|
| 1. Nothing frozen changed | OK | `DRAFT_SPEC is DRAFT_SPEC_V2`; `draft_spec_sha256("v2") = c87c456a...3d1b`, the same as on main. v1 SHA unchanged. v3 is built from the unchanged v2 text, and the `assert ...count(_V2_TAIL) == 1` guard fails loudly if v2 changes. The diff touches no EVAL.md, eval/run.py or eval/tune_v2.py. `current_freeze_problems()` returns `[]` on the branch tree **and** on the merged tree (origin/main + branch, which includes main's new EVAL.md Results (L3) section). |
| 2. Ledger integrity | OK | main has 1498 rows; the branch has 1726. The first 1498 lines are byte-identical to main (`cmp`). The diff has 0 removed lines. The 228 new rows are 114 hold and 114 settle, all `phase: T4` (group `tuning_v3`), all `gpt-5-mini`. Settled total is $0.327597, which matches `start.json` (3.166471) to the current total (3.4941). Group spend against cap: tuning 1.2655/1.27, scored 0.8421/0.85, recording 0.4764/0.48, scored_l3 0.5825/1.50, recording_l3 0/1.45, tuning_v3 0.3276/0.45. Total 3.4941/6.00. Caps sum to 6.00 and are pinned in `APPROVED_GROUPS` and in budget.json (tampering is tested). |
| 3. Test rewrites and preflight | OK, with one suggestion (S1) | The preflight unit tests moved to `cfg_pre` (scored_l3 at 1.95). The logic they test (residual and complete-phase rules) does not depend on the cap, so they still pin the M1 and T-229 behaviour; no assertion was loosened. The rewritten real-ledger test now checks something stronger: every group is at or below its cap, spent + L3R1 worst + tuning_v3 cap fits the total, and caps sum to the total. Live state with the real ledger and the 1.50 cap: L3E3 and L3E4 pass preflight. L3E2 passes because E3/E4 are complete (needed $0.62 against $0.92 free) and would be refused only if E3/E4 were not complete ($1.34). A from-scratch rerun of the whole scored_l3 group (worst $1.92) is now refused. That is intended, since the phases are done and results are committed (DECISIONS 12:50Z), but no test pins it at the real cap. |
| 4. Tuning items | OK | All three T4.jsonl files hold exactly 19 items each: DT01-DT10, S04 (4.1, 4.2(a), 4.2(b)), S08 (Q1-Q3) and S12 (1-3). Ledger T4 labels show the same set. No S01, S05, S09 or TR* string appears in eval/results/t233. `tune_v2.plan` reads only `demo[:DEMO_PACKS]` plus `dev_trap_set.json`, and a test asserts it never touches `heldout` or `trap_keys`. The v3 prompt contains no held-out wording (tested). |
| 5. Report vs results | OK | Every number in the T-233 report table matches report.json and run_summary.json. uncited 0/89, 0/117, 0/119. Flags 6/121=0.050, 18/134=0.134 (dev 12/31), 14/131=0.107 (dev 3/24). Dev markers 8, 8, 5. The no-marker lists (v2: DT01, DT06; v3 r1: DT06, DT07; v3 r2: DT03, 04, 06, 07, 08) were recomputed from the drafts. DT04 has 9 markers in r1 and DT05 has 3 in r2, as the report states. Median words 57/182/23, 85/205/28, 61/211/18.5. Per-run spend is 0.115, 0.102 and 0.110 (from cumulative `spent_this_task_usd`). The "do not freeze v3" recommendation follows from the data. |
| 6. Full backend suite | **1746 passed, 1 skipped, 0 failed** (393.9 s) | python3.13, `-o addopts=""`, Azure env unset. The run used Postgres 16 on localhost:5432 with base DB `rev233`; conftest gives each run its own ephemeral database, and none were left behind. An earlier attempt on a scratch cluster failed (1632 errors) because the scratch directory's permissions were reset under the server, which crashed it. That was an environment problem, not the code. |

## Critical issues

None.

## Suggestions (non-blocking)

- **S1, test gap at the real cap** (`app/backend/tests/test_tender_l3.py`, near the rewritten `test_l3_worst_cases_fit_their_groups_from_the_real_ledger`). Every scored_l3 preflight test now uses `cfg_pre` (1.95), so nothing asserts behaviour at the real 1.50 cap. Add one test with `cfg` (1.50) and two cases: an empty ledger, where `preflight_scored(..., "L3E2", SCORED)` raises (1.92 > 1.50, so a full rerun is refused), and the real ledger with `{"L3E3","L3E4"}` complete, where L3E2 passes. This pins that the re-split blocks a full rerun on purpose.
- **S2, dead soft stop** (`eval/tune_v3.py:23`). `SOFT_STOP_USD = 0.40` is defined and documented ("do not start another replicate...") but never read, so only the hard task cap ($0.45) is enforced in code. The report's claim "never above $0.40 before a call" describes operator discipline, not code. Either enforce it in `main()` before `T2.cmd_run` (refuse when `ledger.spent() - baseline >= SOFT_STOP_USD`) or delete the constant and the comment.
- **S3, test mutates module globals by hand** (`tests/test_tender_draft_v3.py::test_tune_v3_is_pointed_at_its_own_phase_cap_and_directory`). The first `T3.configure()` runs outside the `try`, and the `finally` does not restore `T2.TaskCapLedger.task_cap`. The value is the same (0.45) today, so this is harmless, but `monkeypatch.setattr` would be robust if the caps ever diverge. `configure()` is called twice; once is enough.
- **S4, cosmetic.** `TaskCapLedger` (tune_v2.py:37) still says "T-229 task cap" when refusing T-233 calls. Consider using the phase or task id in the message.
- **S5, docs.** EVAL.md on main says "of the $1.95 `scored_l3` sub-cap". That is historically correct for the run, but after merge a reader sees 1.50 in budget.json. A one-line pointer to the T-233 re-split in the Amendments section would avoid confusion.
- Operational note, already in NEXT.md: the live runs cleared the local demo tenant's ai_cache, so reseed before any demo.
