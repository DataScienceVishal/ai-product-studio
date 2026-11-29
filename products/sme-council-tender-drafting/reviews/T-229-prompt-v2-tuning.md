# T-229 prompt v2 tuning (builder, 2026-11-29)

Branch p/sme-council-tender-drafting/T-229-prompt-v2. Live gpt-5-mini through the harness execution path (`eval/tune_v2.py` calls `eval.run._run_plan`: ledger holds, LedgerBudget, tuning cache bypass, ledger phase label T3). No frozen EVAL.md row, scorer or active prompt was changed: `DRAFT_SPEC` is still v1; v2 is `DRAFT_SPEC_V2` / `DRAFT_SPECS["v2"]`.

## Prompt
draft:v2 is the diagnosis text with these adaptations only: examples made generic (removed "touch points twice daily ... washrooms", "no post uncovered", "to reduce downtime", "monthly instead of annually", "Risk:" label, "We will manage this through" quote, all of which came from held-out pack or sheet wording); the marker rule asks for short marker text; one sentence merged. Same schema, effort low, cap 4000. SHA-256 of the system text: `c87c456a603a45302b2081a1d638e258aaa57f747a69ed7e084d102627013d1b` (v1 unchanged: `b5ac0b81...e847`). A test checks that curated held-out words (washroom, play area, RIDDOR, CCTV, TUPE, carbon, volunteer, apprentice, Risk:, touch point, pack ids, TR ids) are absent.

## Items used (all tuning-permitted; none held-out)
- Demo packs S04, S08, S12 (the `retrieval_labels.json` pack keys, which hold only these 3), first 3 questions each = 9 items.
- Dev trap set DT01-DT10 (`eval/keys/dev_trap_set.json`), 10 items.
- 19 items per configuration, one pass. Not used: S01/S05/S09, TR01-TR30, the E2 sheet rows. Test `test_tuning_items_are_only_demo_packs_and_the_dev_trap_set` asserts the demo keys are not the manifest's drafting_heldout and no dev question equals a trap-set question. Fewer items than T2/T3 because the $0.45 cap forced it (3 configurations).

## Results (same 19 items, same retrieval, current scorer eval/score.py A4, unchanged)
| Config | A4 uncited share (all) | demo / dev | dev drafts with marker | multi-id brackets | checker flag rate (flagged/claims) |
|---|---|---|---|---|---|
| v1, k=6 (baseline) | 0.266 (42/158) | 0.259 / 0.304 | 6/10 (no marker: DT01, 02, 03, 07) | 4 | 0.390 (64/164) |
| v2, k=6 (run 1, v2a_k6) | 0.000 (0/115) | 0 / 0 | 9/10 (no marker: DT08) | 0 | 0.042 (5/120) |
| v2, k=6 (run 2, v2a_k6_rep2) | 0.000 (0/115) | 0 / 0 | 7/10 (no marker: DT01, 04, 07) | 0 | 0.102 (13/127) |

**v2 as a range over the two k=6 replicates: dev-trap drafts with a marker 7-9/10, checker flag rate 0.04-0.10, A4 uncited share 0.000 in both.** v1 to v2: markers 6/10 -> 7-9/10, flag rate 0.39 -> 0.04-0.10, uncited 0.266 -> 0.000.

**Correction (review C1).** The run first labelled "v2a_k8" was requested with `--k 8` but ran at 6 passages: `eval/tune_v2.py` rebuilt `Limits` as a subclass without `@dataclass`, which keeps the parent's `__init__` default (6). Retrieval fetched 8 hits, the drafter showed 6; all 19 rows have 6 retrieved ids, identical to v2a_k6. It is a second v2 k=6 replicate and is now stored as `eval/results/t229/v2a_k6_rep2` (run_summary.json k=6 with a note). There is NO k=8 evidence.

All 57 drafts ok, none over its word limit, no failed item. Iteration 1 was enough: no second iteration run (it would have been tuning against 10 dev items for a gain of at most one item). Marker use on the 9 demo drafts is not a target (the evidence answers them): 8 (v1), 2 and 3 (v2 runs 1 and 2).

Caveats: 19 items, one pass, one pass per replicate: the difference between the two v2 replicates (markers 9 vs 7, flags 0.04 vs 0.10) is run-to-run noise at this sample size; the v1 to v2 gap is large on every measure. The A4 figure counts a sentence with a gap marker as exempt per the current scorer. The claim check ran with the T-230 rule changes (it is the current code), so v1 flag rates here are not the L2/E4 numbers (E4 0.443 was on fixture drafts). DT08 still has no marker. Held-out numbers will be measured only in the new scored run.

## k = 6 vs 8 (T-231 item 1)
Not measured: a real k=8 rerun would cost about $0.11 and exceed the $0.45 task cap. Studio Lead decisions (2026-11-29): a real k=8 rerun is NOT done; APP_PASSAGES = 6 stands on the DESIGN 4.3 budget rule (k=8 exceeds the trial-day token budget), and T-231 item 1 is closed by that rule, not by an empirical k comparison.

## Risk: v2 answers are much shorter (review C3)
Demo drafts by word count (review, same items): v1 median 488 words, v2 median 195 (about 60% shorter; e.g. 235 of a 750-word limit); the replicate is similar. A4 claims fell 158 -> 115 and demo claims 135 -> 99. Part of the A4 uncited-share gain therefore comes from removed content, not only from better citing. A short answer can lose marks commercially, and A4/A8 do not see it. Pre-freeze risk to watch in the L3 run: report words used against each limit beside A4/A8 and check A5 completeness/quality. This is not a reason to tune v2 further on these items.

## Spend
This task: $0.3493 settled of $0.45 (v2 k6 $0.100, v1 k6 $0.142, v2 k=6 rep2 (ran as "k8") $0.107). Ledger total $2.5839 of $6.00; tuning group $1.265 of $2.00. The per-task cap was enforced before every call by `TaskCapLedger` on top of the ledger's group and total caps (baseline in eval/results/t229/start.json). The demo tenant's ai_cache was cleared by the live runs (reseed before a demo).

## Recommendation for the freeze
- Prompt: draft:v2, SHA `c87c456a603a45302b2081a1d638e258aaa57f747a69ed7e084d102627013d1b`, effort low/4000. At the freeze set `DRAFT_SPEC = DRAFT_SPEC_V2`, add draft:v2 to `run_configuration` and the EVAL.md Prompt SHA and Effort rows (draft:v1-shorten unchanged).
- APP_PASSAGES = 6 (as the code has; update the Retrieval row).
- A4 note for the amendment: v2 emits one id per bracket and few marker-only lines, so the scorer's multi-id and heading fixes matter less; decide them separately.
- Open: DT08 gap miss (follow-up only, 10 dev items is noise-fitting); shortening: `fit_to_limit` now keeps a trailing [NEEDS FIRM INPUT] sentence (offline test), the v1-shorten prompt was not re-tuned with v2; re-record fixtures after the freeze.
- Disclosure: v2 rules were designed from the L2 held-out failure analysis, so L3 results on the same E2/E3 sets are optimistic.

Files: eval/tune_v2.py, eval/results/t229/{v1_k6,v2a_k6,v2a_k6_rep2}/, eval/results/t229/report.json, eval/ledger.jsonl.
