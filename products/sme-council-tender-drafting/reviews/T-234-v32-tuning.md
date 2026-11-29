# T-234: prompt v3.2 tuning (builder, 2026-11-29)

Branch p/sme-council-tender-drafting/T-234. `DRAFT_SPEC_V32` ("draft:v3.2") in `app/tender/draft.py`, INACTIVE: `DRAFT_SPEC` is still v2 (SHA c87c456a...3d1b), v3 (201f14d3...51cc) and v3.1 (294d87b8...50cf) SHAs unchanged (pinned in tests), `current_freeze_problems()` returns `[]` (tested). v3.2 SHA: `9ccb640abaf30f6fb64b8766d7b48f6d2685cd6501a0edb441c7e2b50c23cfa7`.

## What v3.2 is
v3.1 with: (1) the rule 6 sentence "If a passage says the firm does not provide a service, that cited negative is the answer: do not add a marker for that service" deleted (the "only sub-parts the question names, at most one marker each" part is kept); (2) rule 5 gains "When the question asks for a figure, level, certificate or commitment and the cited passage gives a smaller, partial, older or different one, write what the passage supports with its citation AND add one [NEEDS FIRM INPUT: ...] marker for the gap. Never present the passage's figure as meeting the asked one."; (3) rule 4 gains "Do not add purposes, benefits, mechanisms, reasons or absolutes ("always", "all", "ensures") that the cited passage does not state." Wording is generic (a test checks held-out and dev-trap wording is absent).

Budget: scored_l3 1.50 -> 1.25, group `tuning_v32` $0.25 (phase T5) added, total 6.00 (budget.json, ledger.APPROVED_GROUPS and budget tests updated; recording_l3 1.45 >= 1.20 assertion kept). `python -m eval.tune_v3 run --tag v32k6 --spec v3.2 --k 6` (results `eval/results/t234/v32k6/T5.jsonl`).

## Run
One live run, claim check on, k=6, 19 of 19 items (3 demo packs x 3 questions + DT01-DT10), 0 errors, 0 over word limit, wall 308 s. No second run (not needed to finish; budget left $0.148). No S01/S05/S09 or TR items used. v2 and v3.1 numbers are the T-233 recorded runs (`v2k6_t233`, `v31k6`), same items; v3.1 never ran DT10, so the comparison below is on the 18 common items, with v3.2's 19-item figure given separately.

## Table (same 18 items: 9 demo, 9 dev DT01-DT09)
| Metric | v2 | v3.1 | v3.2 |
|---|---|---|---|
| Uncited sentences (A4 scorer) | 0 / 112 | 0 / 121 | 0 / 109 |
| Dev drafts with a marker | 7/9 (no marker: DT01, DT06) | 8/9 (no marker: DT05) | 8/9 (no marker: DT02) |
| Demo drafts with a marker | 2/9 | 4/9 | 4/9 |
| Checker flag rate (flagged / claims) | 0.050 (6/119) | 0.049 (6/123) | 0.071 (8/113) |
| Markers written (total) | 12 | 14 | 19 |
| Median words (all / demo / dev) | 62 / 182 / 20 | 58 / 161 / 18 | 57 / 164 / 20 |
| Purpose / mechanism additions seen | none seen | none seen | 1 candidate (DT03, below) |
| Task spend | n/a ($0.33 for T-233 v2+v3 runs) | $0.106 | $0.102 |

v3.2 on all 19 items: uncited 0/110, dev markers 8/10 (no marker: DT02, DT10), demo 4/9, flags 8/115 (0.070), median words 48 / 164 / 19.5. The earlier published v2 figure (8/10 dev, 0.050 over 121 claims) uses DT10 and a slightly different claim count; the 18-item view above is the like-for-like one.

## Readings
- Rule 2 (partial figure): the one tuning item that tests it is DT10 ("6 of 7 managers in date"). v3.2 wrote "Managers complete equality awareness training every 3 years and 6 of 7 are in date. [E-10]" with NO marker. v2 and v3 run 1 added a marker for the remaining manager. So the new rule did not make the drafter mark a partial figure on the only item that exercises it. Evidence for rule 2 on the A8 trap class (TR21-TR30) cannot be measured on tuning items by design.
- Rule 1 (negative then marker): works in the intended direction for DT05 (v3.2 marker present, v3.1 had none) and DT07 (negative plus limit marker). But DT05 now over-marks: three markers for one named sub-part (one each for cash-in-transit, close protection and vehicle specification), two of them for services the passage says are not provided. At-most-one-per-sub-part did not hold. DT02 lost its marker: "We do not hold Disability Confident Leader accreditation. [E-3]" alone (v2 and v3.1 added a date-awarded marker, which is arguably an invented gap, so this is a debatable miss, not a clear regression).
- Rule 3 (no added purposes/absolutes): a cue scan (ensure, always, all, every, so that, to improve, to reduce and similar) over all 18 drafts found nothing that adds a purpose or mechanism in v2 or v3.1. In v3.2 one candidate: DT03 "All suppliers are sent our modern slavery questionnaire HF-MS-09. [E-27]" (the absolute "All"; I did not re-check E-27, the claim checker did not flag it) and "No suspected cases of modern slavery were identified in 2025/26. [E-9]" (cited, not verified). The rows 10, 11, 33, 44, 68, 69 class is held-out and not measured here; on tuning items there is no visible purpose/mechanism problem to remove, so rule 3 cannot show a gain either.
- Flag rate rose 6 -> 8 flags (0.050 -> 0.071). On 18 items this is inside the noise seen between v3 runs (0.134 vs 0.107), but it is the wrong direction. Uncited stays 0. Length is unchanged from v3.1.

## Caveats
One run, 18-19 items: the dev-marker difference between prompts (7/9, 8/9, 8/9) is inside v2's known 7-9/10 noise. Nothing here is a significant difference in either direction. The held-out failure classes (A6c purpose/mechanism rows, A8 partial traps) are not on tuning items, so the main intended gains of v3.2 are unmeasured; the only direct probe (DT10) went against it.

## Recommendation
**Keep draft:v2; do not freeze v3.2 for the next freeze as it stands.** The deleted-sentence fix is correct and tested (no rule skips a marker after a cited negative) and brought DT05 and DT07 right, but rule 2 failed its one direct test (DT10 answered with a partial figure and no marker), over-marking returned on DT05 (3 markers), flag rate is not better than v2 (0.071 vs 0.050), and there is no measured gain on any tuning metric. Options if the Studio Lead wants to continue: iterate to a v3.3 that states rule 2 as a procedure (compare the passage's number with the asked number; if they differ write the figure and the marker) and restates one-marker-per-named-sub-part ahead of rule 5; tuning_v32 has $0.148 left, enough for one more 19-item run (about $0.10). Alternatively, adopt only the rule-6 sentence deletion into a later v2.x if v2 itself is ever reopened: it is the one change with a clear correctness argument. Not freeze-ready either way: tuning items cannot show the A6c or A8 gains.

## Spend
Run $0.1022 (T5, group tuning_v32 $0.1022 of $0.25, $0.1478 left). Ledger total $3.9069 of $6.00 (tuning 1.2655, scored 0.8421, recording 0.4764, scored_l3 0.5825 of 1.25, recording_l3 0.2046 of 1.45, tuning_v3 0.4335, tuning_v32 0.1022). Ledger grew by appended rows only. The local demo tenant's ai_cache was cleared by the run (local scratch DB only); reseed before any demo.
