# T-234 review: prompt draft:v3.2 (inactive), tuning_v32 budget line, one T5 tuning run

Reviewer, 2026-11-29. Branch `p/sme-council-tender-drafting/T-234`, tested head `537c151f7d2b3f9039c8b6c0e4065079defd06e4`, diff `git diff origin/main...537c151` (14 files, +303 / -22).

## Verdict: PASS

No critical issues. The change is inactive, the earlier prompts and the freeze gate are untouched, spend is inside its new cap and matches the ledger, no held-out item was used, and every number in `reviews/T-234-v32-tuning.md` reproduces from the committed results files.

## Tests

Fresh per-run Postgres 16.15 database (role studio/studio, created and dropped by conftest), Python 3.13 venv from `requirements-dev.txt`, all `AZURE_OPENAI_*` variables unset:

`cd products/sme-council-tender-drafting/app/backend && pytest -q -o addopts=""` -> **1829 passed, 1 skipped, 0 failed** (382 s).

## Checks and evidence

| Check | Result |
|---|---|
| `DRAFT_SPEC` still v2 | Yes: `test_v32_is_registered_inactive_and_earlier_shas_unchanged` asserts `DRAFT_SPEC is DRAFT_SPEC_V2`; passes. |
| v2 / v3 / v3.1 SHAs unchanged | Yes: the `_PINNED_V2_SHA`, `_PINNED_V3_SHA`, `_PINNED_V31_SHA` constants are not in the diff and the tests that check them pass. The v3.2 SHA `9ccb640a...cfa7` is pinned and differs from all three. |
| Freeze gate unaffected | `R.current_freeze_problems() == []` is asserted and passes; `T5` is asserted absent from `R.LIVE_PHASES`; `R.PHASES` excludes T4/T5 (test_tender_eval). |
| Budget | budget.json and `ledger.APPROVED_GROUPS` agree: scored_l3 1.25, tuning_v32 0.25 (phase T5), sum 6.00. Decision is logged on main (`state/DECISIONS.md` "2026-11-29T19:25Z run 6ec2"). |
| Ledger is append-only | The first 1896 lines of the branch ledger are byte-identical to `origin/main`; 76 rows appended, all phase T5. |
| Ledger rows vs cap and reported spend | 38 holds, 38 settles, every hold settled; 0 failed, 0 charged-at-worst, 0 unpriced; model gpt-5-mini only. T5 settles sum to $0.102247 (report $0.1022). Recomputed from tokens with `Ledger.spent()`: total $3.906851 (main $3.804603 = `start.json`); per group tuning 1.2655/1.27, scored 0.8421/0.85, recording 0.4764/0.48, scored_l3 0.5825/1.25, recording_l3 0.2046/1.45, tuning_v3 0.4335/0.45, tuning_v32 0.1022/0.25. All under cap; matches the report's spend section exactly. |
| No held-out items | The T5 ledger labels and results cover only S04, S08, S12 (3 questions each) and DT01-DT10. No S01/S05/S09 or TR01-TR30. The v3.2 wording test also rejects held-out and dev-trap vocabulary. |
| Report numbers vs T5 results | Re-ran `python -m eval.tune_v3 report --v32 v32k6` and an 18-item (DT10 excluded) recomputation over `t233/v2k6_t233`, `t233/v31k6` and `t234/v32k6`. All match: uncited 0/112, 0/121, 0/109; dev markers 7/9 (DT01, DT06 missing), 8/9 (DT05), 8/9 (DT02); demo 2/9, 4/9, 4/9; flags 6/119 0.050, 6/123 0.049, 8/113 0.071; markers 12, 14, 19; median words 62/182/20, 58/161/18, 57/164/20. The 19-item v3.2 line (0/110, 8/10, 4/9, 8/115 = 0.0696, 48/164/19.5) matches too. The quoted DT10, DT05, DT02 and DT03 drafts are verbatim. |
| Secrets | No keys, tokens, endpoints or passwords in the diff. |

The recommendation (keep v2, do not freeze v3.2) follows from the evidence: DT10, the only direct probe of the partial-figure rule, came back with no marker, and DT05 produced three markers.

## Suggestions (non-blocking)

1. **The v3.2 additions to rules 4 and 5 mostly repeat text that is already there.** `app/backend/app/tender/draft.py:165-171`. In the rendered prompt, rule 4 already says "Never add a purpose, reason, mechanism ... or absolute ... that the passage does not state", and the new sentence says the same thing again. Rule 5 already opens with "When the passage gives a smaller, partial or different figure ... AND add a marker", and the new sentence restates it at the end of the rule. The only real change is the deleted rule 6 sentence, which is probably why rules 2 and 3 showed no effect. If a v3.3 is tried, rewrite these rules (for example as the step-by-step check the report proposes) instead of adding more sentences. The report should also say that the "added" rules are mostly restatements.
2. **The test's `finally` block hard-codes T2's defaults.** `tests/test_tender_draft_v3.py` (`test_tune_v3_spec_v32_uses_phase_t5_group_tuning_v32_and_its_own_directory`) resets `T2.OUT/PHASE/TASK_CAP_USD` to the literal `t229`/`T3`/0.45. It should save the original values and restore those, so it cannot leak state if tune_v2's defaults change.
3. **`--spec v2` in `eval/tune_v3.py` still runs as T4/tuning_v3**, which has only $0.0165 left. That is the pre-existing behaviour and is safe (the cap refuses), but a short comment would help. Separately, `report` needs `--v32` while `run` uses `--spec v3.2`. That asymmetry is easy to get wrong.
4. **No test drives the T5 task cap to refusal.** Add one offline test, using a temporary ledger near $0.25, that shows a T5 hold is refused at the tuning_v32 cap, like the L3E2 refusal suggestion in the T-233 review.
5. **`test_budget_json_must_match_the_pinned_groups` changes two caps at once**, so it would pass even if only one of the checks worked. That is pre-existing; consider changing one value per case.
6. **The run cleared the local demo `ai_cache`.** NEXT.md and run_summary already say to reseed. Keep that in the hand-off so the next demo does not start cold.

## Merge note

You can merge after this PASS. Merging changes no runtime behaviour: v3.2 is registered but not active.
