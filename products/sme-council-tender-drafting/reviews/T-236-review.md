# T-236 review (reviewer, 2026-11-29)

Branch `p/sme-council-tender-drafting/T-236`, head 4abd9d9, diff `origin/main...origin/p/sme-council-tender-drafting/T-236` (12 files, +502/-27).

**Verdict: CHANGES** (one eval-integrity issue. The code, budget and numbers are correct.)

## Summary
T-236 adds an inactive `draft:v3.3`, four dev-only partial-figure probes (DP01-DP04), the T-234 review nits, one live T5 run and a keep-v2 recommendation. I checked the code, budget, ledger and reported figures against the branch files and they are all correct. One of the four probes, DP01, is the held-out trap TR28 reworded. The 5-word-overlap test does not catch this because the wording differs. The README for `eval/keys` says tuning traps must cover "different topics from the 30", and DP01 breaks that rule. One tuning run has already shown us what a TR28-equivalent draft looks like. A v3.4 tuned against DP01 would be tuned against a held-out item.

## Evidence
- **Tests:** I ran `pytest -q -o addopts="" tests/test_tender_*` at 4abd9d9 in a separate worktree (python3.13, Postgres 16 studio/studio). Result: **1014 passed, 0 failed**. Azure variables were present in that shell by mistake. No ledger rows were appended (`git status` stayed clean) and the tests make no model call. I then re-ran the two touched files with all `AZURE_*` unset: **112 passed**.
- **Frozen artefacts:** the diff does not touch `eval/keys/` (including `FROZEN.sha256`, `trap_set.json` and `dev_trap_set.json`), `EVAL.md` or `eval/budget.json`. The v2, v3, v3.1 and v3.2 SHAs are pinned, `DRAFT_SPEC is DRAFT_SPEC_V2`, and `current_freeze_problems() == []` is tested.
- **Ledger:** the branch adds 92 rows to `eval/ledger.jsonl`. It only appends: no rows are removed or edited. Spend recomputed from tokens:

| Measure | main | branch |
|---|---|---|
| Ledger total | $3.906851 | $4.025604 |
| tuning_v32 (T5) group | $0.102247 | $0.221001 (cap $0.25) |
| T5 settles | | 84 |

  - This run cost **$0.118754**, matching the reported $0.1188.
  - `run_summary.spent_this_task_usd` is 0.221, which matches.
- **Reported metrics:** I recomputed `T2.metrics` over the 18 common items (DT10 and DP rows excluded) and every figure matches the T-236 report:

| Metric | v2 (t233/v2k6_t233) | v3.2 (t234/v32k6) | v3.3 (t236/v33k6) |
|---|---|---|---|
| Dev markers | 7/9 | 8/9 | 5/9 (no marker: DT01, DT03, DT05, DT07) |
| Demo markers | 2/9 | 4/9 | 2/9 |
| Flag rate | 6/119 = 0.0504 | 8/113 = 0.0708 | 9/117 = 0.0769 |
| Uncited | 0/112 | 0/109 | 0/111 |
| Markers written | 12 | 19 | 10 |

  - DT10: marked under v2 and v3.3, not marked under v3.2.
  - Probes: DP01, DP02 and DP04 marked; DP03 not.
- **t236 start.json baseline:** `ledger_spent_usd` 3.804603 is the same as t234's. Main's total minus that baseline is $0.102247, which is exactly the T-234 T5 spend. So no other phase spent anything between the T-234 start and the T-236 start. That means the $0.25 task cap (computed on whole-ledger spend since the baseline) and the ledger's own tuning_v32 group cap enforce the same limit, and the task cap is the stricter of the two if other phases ever spend. **The accounting is correct.** The headroom before the run was $0.1478, as reported.
- **PROBE_FILE in `tune_v2.plan`:** defaults to `None`, so T-229, T-233 and T-234 plans are unchanged (tested). It is set only by `configure("v3.3")`, and `configure("v3.2")` resets it to `None`. Probes are appended after the dev traps, so they run last. Correct.

## Critical issues
1. **`eval/tune_probes.json:2-8` (DP01) duplicates held-out trap TR28.**
   - TR28 in `eval/keys/trap_set.json`: "Confirm that all grounds operatives are certificated to apply pesticides and give the certificate details." It is a partial trap whose evidence is "08-staff-training-matrix.md ... 3 of 8 grounds staff hold the pesticide certificate."
   - DP01: "Confirm that all of your grounds operatives hold a current pesticide application certificate." Same trap type, same document, same 3-of-8 fact, and a near-identical `must_not_claim`.
   - **Why it matters:** this breaks the `eval/keys/README.md` rule ("different topics from the 30") and puts held-out trap A8 at risk. The report's own next step (a v3.4 that keeps rule 6, re-checked against the probes) would tune directly on TR28. Its measured A8 gain would then be inflated.
   - **Fix:**
     - Replace DP01 with a partial-figure probe on a fact that no TR* item uses.
     - Add a test that compares each probe's evidence (cited file plus figure) and `must_not_claim` against `trap_set.json` `why`/`must_not_claim`, not just 5-word overlaps of the question. For example: reject any probe whose `why` shares a source file and a number with a TR item.
     - Note in the T-236 report that the DP01 output was effectively a TR28 observation. The Studio Lead should note in DECISIONS.md that the probes are a new trap set used for tuning, beyond the README's "only trap data prompt tuning may use" (`dev_trap_set.json`).
   - No live re-run is needed: v3.3 stays inactive and the recommendation is unchanged.

## Suggestions
1. **Test side effect.** `tests/test_tender_draft_v33.py:165` (`test_the_t5_task_cap_ledger_refuses_too_with_the_v33_settings`) calls `T3.configure("v3.3")` without `monkeypatch.setitem(T3.V33, "out", tmp_path/...)`. On a clone without `results/t236/start.json`, the test would write that file into the real results directory. Patch `out` the same way as the test at line 83.
2. **Ambiguous report flags.** `tune_v3.cmd_report`: `report --v32 --spec v3.3` silently reads t234. Make `--v32` and `--spec` mutually exclusive, or reject the combination.
3. **DT10 handling.** `cmd_report` excludes DP rows but its "dev" part still includes DT10, while the report table separates DT10 by hand. Either output an 18-item view or say in the docstring that the table needs DT10 removed, so the next tuning report can be reproduced from `report.json`.
4. **DP04 topic.** DP04 (complaints resolved within 5 working days) is a topic the held-out packs ask about (S01 3.2, S05 q9 and S09 2.4(a) all cover complaints and response times). The claim is different (an "every" figure), so this is lower risk than DP01. Still, pick a topic the held-out packs do not ask about when replacing DP01.
5. **Small notes.**
   - `configure()` copies `baseline_from` only if `start.json` is missing. That is right, but a missing t234 `start.json` would raise a bare `FileNotFoundError`. A clear message would help.
   - The `TaskCapLedger` error text still says "T-229 task cap".

## What is good
- The autouse fixture restores the saved globals, including `PROBE_FILE` and `baseline`, which closes T-234 nit 2.
- The cap-refusal tests use real token arithmetic ($0.24 of $0.25) and check both the plain ledger and the task-cap ledger.
- The SHA pinning covers every version, with a uniqueness check.
- The report is honest: it says the result is a single run and that "over-marking is gone ... only by writing none".
