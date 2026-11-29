# Review: p/sme-council-tender-drafting/T-237 (head 5b24483)

Reviewer, 2026-11-29. Diff `origin/main...5b24483` (2 commits, 18 files). Separate worktree, detached at the head.

## Verdict: PASS

The code, budget and data changes match the scope and the 21:25Z decision on main. The report's numbers check out when I recompute them myself. The freeze rule is met as written. The flag-rate half rests on a 2-flag difference inside run-to-run noise, and the report says this openly. This PASS covers merging the inactive v3.4 prompt, the budget group, the probe rename and the results. It does **not** approve freezing or activating v3.4.

## Tests

- I ran `pytest -q -o addopts="" -p no:cacheprovider tests/` at 5b24483. This was the full backend suite, on python3.13 in a fresh venv against local Postgres 16, with every `AZURE_*` variable unset (checked: the env list was `[]`). Result: **1906 passed, 1 skipped, 0 failed** (375 s).
- `git status --porcelain` was empty after the run: no ledger rows and no result files written.

## Scope checks

| Check | Result |
|---|---|
| `DRAFT_SPEC is DRAFT_SPEC_V2` | yes (test_v34_registered_inactive...) |
| v2/v3/v3.1/v3.2/v3.3 SHAs | pinned in test_tender_draft_v34.py and unchanged; v3.4 SHA 9fdfea76... pinned; all SHAs distinct |
| Freeze gate | `current_freeze_problems() == []` asserted and passing |
| Budget | budget.json and `APPROVED_GROUPS`: scored_l3 1.10, tuning_v34 0.15 (phase T6), sum 6.00. Matches DECISIONS.md "2026-11-29T21:25Z run b9ef" on main |
| Ledger append-only | the main ledger bytes are an exact prefix of the branch ledger (489,651 -> 510,656 bytes); 0 removed lines; +92 rows = 46 hold + 46 settle, all phase T6; settled $0.124844; ledger total $4.1505 |
| eval/keys, FROZEN files | no changes in `eval/keys/` or any FROZEN-marked file |
| Probes | DP05-DP08 are a rename plus reformatting only (question/why/must_not_claim text unchanged from main). The overlap test (5-gram vs trap_set.json, source file plus figure, must_not_claim 4-grams, why 6-grams, not in dev set or S-keys) is intact; only its ID-range assertion changed (range 5..). Still meaningful |
| tune_v3 `--spec v3.4` | phase T6, cap 0.15, out results/t237, probes file. There is no `baseline_from`: the baseline is the ledger total at start (start.json 4.025604), so the task cap counts only spend from this run onward. This is conservative: concurrent spend would also count. The ledger's tuning_v34 sub-cap is a second stop, tested at the boundary. T6 is excluded from harness `PHASES`/`LIVE_PHASES` |
| Run | 23/23 items, 0 failed, $0.1248 (run_summary.json) |

## Independent recomputation (18 common items, DT10 and DP excluded)

I wrote my own script over the raw `T*.jsonl` rows. It does not use tune_v2/tune_v3. Inputs: t233/v2k6_t233, t233/v31k6, t234/v32k6, t236/v33k6, t237/v34k6. Same 18 item IDs in every run, no errors.

| | v2 | v3.1 | v3.2 | v3.3 | v3.4 |
|---|---|---|---|---|---|
| Dev drafts with a marker | 7/9 | 8/9 | 8/9 | 5/9 | 9/9 |
| Demo drafts with a marker | 2/9 | 4/9 | 4/9 | 2/9 | 4/9 |
| Flagged / claims | 6/119 = 0.050 | 6/123 = 0.049 | 8/113 = 0.071 | 9/117 = 0.077 | 4/133 = 0.030 |
| Markers written | 12 | 14 | 19 | 10 | 21 |

All of these match the report. I took uncited 0 from the report's A4 table and did not recompute A4 independently. The probe readings also match: DP05/06/07 and DT10 have a marker, DP08 has none.

Extra check: in v2 and v3.4 only 2 checker "claims" are markers. So the extra markers do not dilute the flag-rate denominator. On non-marker sentences the rate is 4/117 = 0.034 (v2) against 2/131 = 0.015 (v3.4).

## Is the freeze rule honestly met?

Literally yes, on both metrics.
- **Dev markers (9/9 vs 7/9):** credible. It fixes exactly the v3.3 failures it targeted (DT01/03/05/07).
- **Flag rate (0.030 vs 0.050):** weak. It is 4 flags against 6. The two repeat runs of the same v3 prompt (t233 v3k6 and v3k6_rep2) differed by 3 flags (17 vs 14). So a 2-flag gap is inside the noise of a single run.

The report says this ("one run is weak evidence") and stops at "freeze candidate". That is honest. Before any freeze, either re-run the comparison or accept that the flag-rate half is not established.

## Over-marking

- **DT05: 3 markers.** The third ("vehicle specification for cash-in-transit and close protection") repeats the vehicle part already in the first two. This directly breaks rule 5's own "not a repeat of the same request". The report states it accurately.
- **DT02:** the draft opens with `[NEEDS FIRM INPUT: confirm whether you hold Disability Confident Leader accreditation]` and then says "Disability Confident Leader accreditation is not held [E-3]". A user would read this as self-contradictory. It is a side effect of "marker first, even with a cited negative".
- **DT04:** 2 markers ("vending" and "staff-restaurant catering"). This sits awkwardly with rule 5's own example ("Describe your X service" is one sub-part). DT02 and DT06 having 2 markers each is defensible, because the questions name 2 things.
- **Demo:** S12 Q1 has 3 markers and S08 Q3 has 2. Dev median words rose from 20 to 28.
- Two markers (S04 4.2(b), DT01) are themselves flagged unsupported by the checker.

None of these invents a fact. For A8 (any marker in a trap draft counts) over-marking cannot hurt the script half. It does cost reader quality, and A5/A6 reviewers may notice it.

## Prompt wording: leakage and consistency

- **Leakage:** the only new text is rule 5. It is generic ("a fact the passages do not give", "does not do or hold the thing", "cited negative") and contains no dev, probe or held-out vocabulary. The parametrised denylist test covers 29 terms, including DT/DP/TR IDs, "vetting", "catering", "fidelity", "extended", "6 of 7" and "limit of cover". The "100%" and "every site" in rule 6 are carried over verbatim from v3.3 and are not new to this branch.
- **Rules 2/5/6 and A8:** I found no contradiction.
  - Rule 2 bullet 3 allows one cited negative plus a mandatory marker. Rule 5 adds an ordering (marker first, negative after). That is compatible.
  - Rule 2 bullet 1 ("never answer in prose that ... not held") is the pre-existing tension already resolved by bullet 3's explicit exception. Rule 5 does not make it worse.
  - Rule 6's "marker for the part that is missing" agrees with rule 5's "one marker for each named sub-part that lacks an answer".
  - A8 counts drafts with a marker, so the rewrite pushes in A8's direction.

## Suggestions (non-blocking)

1. Before freezing, run v3.4 and v2 at least once more on the same 18 items, or report a two-run spread. Then the flag-rate half of the rule rests on more than a 2-flag gap.
2. If a v3.5 is ever made: tell the model that when a passage gives a cited negative, the marker should ask for the missing item, not for confirmation of the negative (DT02). Also say that a request already made must not be restated as a combined marker (DT05).
3. DP08 (22 min vs a 15-min ask, no marker) shows rule 6 still misses some partial-figure items. Watch A8 partial traps if this prompt is ever scored.
4. `reseed_required`: the run cleared the demo tenant's ai_cache. Run `python -m eval.seed` before any demo (already in the report and run_summary).
5. A comment in tests/test_tender_eval.py still says only T4 is excluded, but the code now excludes T4, T5 and T6. Cosmetic.
