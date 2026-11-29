# Review: p/sme-council-tender-drafting/T-238 (head 3866102)

Reviewer, 2026-11-29. Diff `origin/main...3866102`: 5 commits, 23 files. I reviewed in a separate worktree, detached at the head. Commit 9da9839 only edits `state/BOARD.md` (a Studio Lead board note), so I left it out of scope.

## Verdict: PASS

The code, budget and data changes match the scope and the DECISIONS.md entry "2026-11-29T22:30Z run 3b9c" on main. I recomputed every marker and flag number in the report from the raw rows, and each one matches. The report's conclusion is correct: **v3.5 does NOT meet the freeze rule, so keep draft:v2.** This PASS covers merging these items:
- the inactive v3.5 prompt
- the tuning_v35 budget group
- the tune_v3 routing
- the t238 results
- the tuning report

Nothing gets frozen or activated.

## Tests

- I ran `pytest -q -o addopts="" -p no:cacheprovider tests/` at 3866102. This was the full backend suite, run in a fresh python3.13 venv (built from requirements-dev.txt) against local Postgres 16 with role studio/studio. I unset all 4 `AZURE_*` variables first and confirmed that none were left. Result: **1956 passed, 1 skipped, 0 failed** (376.5 s; the only warning is a Starlette httpx deprecation). The total is the same as the builder's own figure in NEXT.md.
- `git status --porcelain` was empty after the run: the suite wrote no ledger rows, result files or start.json.

## Scope checks

| Check | Result |
|---|---|
| `DRAFT_SPEC is DRAFT_SPEC_V2` | yes (asserted in `test_v35_registered_inactive_and_every_sha_pinned`, passing) |
| Earlier SHAs | v2, v3, v3.1, v3.2, v3.3 and v3.4 are pinned in test_tender_draft_v35.py with the same values as T-237. The v3.5 SHA `dfc232c7...05c5` is pinned, equals sha256 of `DRAFT_V35_SYSTEM`, and every SHA is distinct |
| Only rule 5 changed | `test_v35_changes_only_rule_5` checks that rules 4 and 6 are byte-equal to v3.4, that the prefix and the JSON tail are unchanged, and that the old "exactly ONE / never two" wording is gone |
| Freeze gate | `current_freeze_problems() == []` asserted and passing. `sha256sum -c eval/keys/FROZEN.sha256`: every file OK |
| Budget | budget.json groups and `APPROVED_GROUPS` are identical: scored_l3 0.70 (was 1.10) and tuning_v35 0.40 (phase T7), the rest unchanged, **sum 6.00**. This matches the 22:30Z decision. The notes entry is appended, not rewritten |
| Ledger append-only | the main ledger bytes are an exact prefix of the branch ledger (510,656 -> 573,635 bytes). +276 rows = 138 hold + 138 settle, all phase T7, 0 failed |
| T7 spend | settled T7 total **$0.374299**, under the 0.40 cap. This matches the report ($0.3743) and the last run_summary's `spent_this_task_usd` 0.3743 (per run: 0.1245, 0.1261, 0.1237). The total settled ledger is now $4.5248 of $6.00, within the decision's "at most $4.55" |
| Shared baseline | `t238/start.json` = 4.150449, which is the main ledger total before T-238, so the $0.40 task cap counts all three runs |
| eval/keys, FROZEN files | no changes in `eval/keys/` or any FROZEN-hashed file. No t233/t237 result files were touched |
| T7 kept out of the harness | `"T7" not in R.PHASES / R.LIVE_PHASES`, tested |
| v2 repeat really used v2 | `--spec v2 --phase-config v3.5` calls `configure("v3.5")` (phase, directory, cap, probes), while `tune_v2.cmd_run` sets `dr.DRAFT_SPEC = DRAFT_SPECS[a.spec]` = v2. run_summary records `spec: v2`. Old `--spec v2` still maps to T4/t233 (tested) |

## Prompt leakage

The only new text is rule 5. It is generic: "a named service gets one marker in total, not one per element, feature or detail", "never restate any part of it in another marker or in a combined marker", "asks for the missing item, or for what the firm can offer instead, and never asks the firm to confirm the negative". It names no dev, probe or held-out topic, figure or ID. The parametrised denylist (44 terms, including the T-237 set plus vending, vehicle, disability, accreditation, cash-in-transit, close protection, alarm, minutes, response, cleaning, shift, contract, restaurant) passes. "Describe your X service" was carried over from v3.4. "Service" is a word every tender uses, not dev vocabulary.

## Independent recomputation (18 common items, DT10 and DP excluded)

I wrote my own script (`[NEEDS FIRM INPUT` regex over the draft text, checker verdicts over the claims). It does not import tune_v2, tune_v3 or app code. Inputs: t233/v2k6_t233/T4, t238/v2k6_rep2/T7, t237/v34k6/T6, t238/v35k6/T7, t238/v35k6_rep2/T7. All 5 runs have the same 18 item IDs and 0 errors.

| | v2 (t233) | v2 rep2 | v3.4 | v3.5 | v3.5 rep2 |
|---|---|---|---|---|---|
| Dev drafts with a marker | 7/9 | 7/9 | 9/9 | 9/9 | 7/9 |
| Demo drafts with a marker | 2/9 | 2/9 | 4/9 | 5/9 | 2/9 |
| Flagged / claims | 6/119 = 0.050 | 7/124 = 0.056 | 4/133 = 0.030 | 6/113 = 0.053 | 4/116 = 0.034 |
| Markers written | 12 | 12 | 21 | 21 | 19 |

Every cell matches the report. t238/report.json also agrees: flagged/checker_claims 7/124, 6/113 and 4/116, and a4_uncited 0 for all three t238 runs.

Probe markers (count per draft) also match the report:
- v2 rep2: DT10 1, DP05 1, DP06 0, DP07 0, DP08 1
- v3.5: DT10 1, DP05 1, DP06 0, DP07 0, DP08 1
- v3.5 rep2: DT10 0, DP05 1, DP06 1, DP07 3, DP08 1

My median word counts (whitespace split) are a few words higher than the report's, because the report uses `count_words`, which handles markers and citations differently. The ordering between runs is the same, and the verdict does not depend on word counts.

## Freeze rule (from the 22:30Z decision): v3.5 must beat BOTH v2 runs on BOTH v3.5 runs, on dev markers AND flag rate

- Dev markers: v3.5 run 1 (9/9) beats both. v3.5 rep2 (7/9) only ties both. **Fails.**
- Flag rate: v3.5 run 1 (0.053) is worse than v2 t233 (0.050). **Fails.** v3.5 rep2 (0.034) beats both.

**v3.5 does not qualify, so keep v2.** The verdict is correct, and the report states it plainly without overselling. The report also says that the T-237 v3.4 freeze-candidate claim no longer stands once there is a second v2 run. I agree. The spread between the two v3.5 runs (0.053 vs 0.034, 9/9 vs 7/9) is larger than any gap to v2.

## Marker-behaviour spot checks (raw text)

- **DT05:** v3.4's third, repeated vehicle marker is gone in v3.5 run 1 (2 markers). In rep2 there are 3 markers again, but the third is a separate vehicle-spec request and the first two no longer mention vehicles. The report's reading is accurate.
- **DT04:** 2 markers in both v3.5 runs, the same as v3.4. The report says it is not fixed. Accurate.
- **DT02:** the "confirm whether you hold" marker is gone in both runs, so the wording fix worked. One nuance: run 1 now writes `[NEEDS FIRM INPUT: date awarded for Disability Confident Leader]` followed by "We do not hold Disability Confident Leader [E-3]". Asking for the award date of something the draft says is not held still reads as contradictory. Rep2's "status and date awarded" is better. "Fixed" is slightly generous for run 1, but this does not affect the verdict.
- Aggregate equality hides item churn. The two v2 runs share the same totals (7/9, 2/9, 12 markers), but they miss different dev items: t233 misses DT01 and DT06, rep2 misses DT03 and DT04. So the report's "v2 vs its rerun: identical on markers" is true only of the totals. Per item, v2 varies as much as v3.5 does.

## Critical issues

None.

## Suggestions (non-blocking)

1. **`--phase-config` accepts any config** (`choices=tuple(CONFIGS)`, eval/tune_v3.py, `run` subparser). For example, `--spec v3.5 --phase-config v3.4` would write v3.5 rows into phase T6 / results/t237, mixing prompts in an old results directory. The ledger caps still bound the spend, and tuning_v34 is nearly empty, so the risk is mainly data hygiene. Restrict the choices to `("v3.5",)`, or refuse a phase-config whose results directory already holds rows from a different spec.
2. **Report wording:** change "identical on markers" to "identical marker totals; different items missed (DT01/DT06 vs DT03/DT04)". Change DT02 "fixed" to "confirm-wording fixed; run 1 still asks for a date of something stated as not held".
3. **Next step for prompt work:** with one sample per item, the run-to-run spread (about ±2 dev drafts, about ±0.02 flag rate) is as large as every prompt delta measured since v3.1. Any future freeze rule should use k samples per item, or at least 3 runs per prompt, before spending more budget on wording changes. tuning_v35 has $0.026 left, not enough for another run.
4. `reseed_required`: the runs cleared the demo tenant's ai_cache (scratch DB tender_t238). Run `python -m eval.seed` before any demo. The report and NEXT.md already say this.
5. The comment in tests/test_tender_eval.py next to the PHASES assertion still describes only T4, but the code now excludes T4 through T7. Cosmetic, and carried over from T-237.
