# T-238: prompt draft:v3.5 tuning and repeat runs (INACTIVE; DRAFT_SPEC stays v2)

## What v3.5 is
`draft:v3.5` (SHA dfc232c7d80dd07e66c32568e0162895b65f022e3167d2c57732d271286c05c5) = v3.4 with ONLY rule 5 changed (rules 4 and 6 verbatim, tested). The marker stays the first duty. Added, generic wording only: (a) once a marker covers a sub-part, never restate any part of it in another or a combined marker; (b) a named service gets one marker in total, not one per element, feature or detail; (c) after a cited negative the marker asks for the missing item or what the firm can offer instead, never to confirm the negative. The optional rule 6 nudge for DP08 was NOT added (it would have changed a second rule). The denylist test covers v3.5 (44 terms: dev, probe and held-out vocabulary). v2..v3.4 SHAs pinned and unchanged; freeze gate `[]`.

Budget (Studio Lead decision 22:30Z): scored_l3 1.10 -> 0.70, new group tuning_v35 $0.40 (phase T7), total 6.00. `tune_v3 --spec v3.5` writes T7 rows to `eval/results/t238`; the v2 repeat is `--spec v2 --phase-config v3.5` (old `--spec v2` unchanged: T4/t233). All three runs share one `t238/start.json` baseline (ledger total 4.150449 at the first run), so the $0.40 cap counted all T7 spend. T7 is excluded from harness PHASES/LIVE_PHASES.

Live runs (23/23 items each, 0 errors, 0 failed): `v35k6` $0.1245, `v35k6_rep2` $0.1261, `v2k6_rep2` $0.1237. T7 total $0.3743 of $0.40 (task cap counter 0.3743). Ledger total about $4.525 of $6.00.

## Table (18 common items: 9 demo, 9 dev DT01-DT09)
| Metric | v2 (t233 run) | v2 rep2 | v3.4 | v3.5 | v3.5 rep2 |
|---|---|---|---|---|---|
| Uncited sentences (A4) | 0 / 89 | 0 / 118 | 0 / 131 | 0 / 111 | 0 / 103 |
| Dev drafts with a marker | 7/9 | 7/9 | 9/9 | 9/9 | 7/9 |
| Demo drafts with a marker | 2/9 | 2/9 | 4/9 | 5/9 | 2/9 |
| Flag rate (flagged / claims) | 0.050 (6/119) | 0.056 (7/124) | 0.030 (4/133) | 0.053 (6/113) | 0.034 (4/116) |
| Markers written | 12 | 12 | 21 | 21 | 19 |
| Median words (all / demo / dev) | 62 / 182 / 20 | 60 / 189 / 18 | 60.5 / 180 / 28 | 73 / 178 / 23 | 59.5 / 171 / 24 |
Uncited from each run's `report.json` (same A4 scorer; t238/report.json written by `tune_v3 report --spec v3.5 v35k6 v35k6_rep2 v2k6_rep2`; the v2 t233 and v3.4 figures are from their own reports). Other numbers recomputed by an independent script from the raw T4/T6/T7 rows (DT10 and DP probes excluded).

## DT10 and the DP probes (single runs, not in the table)
| | v2 (t233) | v2 rep2 | v3.4 | v3.5 | v3.5 rep2 |
|---|---|---|---|---|---|
| DT10 partial figure | marker | marker | marker | marker | NO marker ("Six of seven ... in date", cited) |
| DP05 shifts 100 vs 96% | not run | marker (confirm 100%) | marker | marker | marker |
| DP06 every contract >= 92% | not run | no marker; lists scores | marker | NO marker; lists scores | marker |
| DP07 each contract extended | not run | no marker; "Four of five" | marker | NO marker; "Four of five" | 3 markers (one per remaining contract) |
| DP08 avg response 15 min | not run | marker | no marker | marker | marker |
(v2 t233 ran before the DP probes existed. One sample per item.) Probes marked: v2 rep2 2 of 4, v3.4 3 of 4, v3.5 2 of 4, v3.5 rep2 4 of 4. v3.5 run 1 misses DP06 and DP07; v3.5 rep2 misses DT10.

## DT02 / DT04 / DT05 marker behaviour
- DT02 (cited negative, accreditation): fixed. v3.4 opened with "confirm whether you hold ..." then said "is not held". v3.5 (both runs) asks only for the missing item ("date awarded" / "status and date awarded") and states the negative after it. (c) works.
- DT04 (vending and staff-restaurant catering): NOT fixed. Both v3.5 runs write 2 markers (vending, staff-restaurant), the same as v3.4. The question names two services, so two markers is arguably correct under rule 5; (b) did not change the behaviour. v2 wrote 1 or 0.
- DT05 (cash-in-transit, close protection, vehicles): partly fixed. The v3.4 repeat of the vehicle-specification request (third marker) is gone in run 1: 2 markers, each pairing one service with the vehicle specification (the vehicle part is still mentioned twice, once per marker). In rep2: 3 markers, cash-in-transit capability, close protection capability and a separate vehicle-specification marker. That third marker is not a restatement of the first two (they no longer mention vehicles) but it is a third marker. So (a) held in 1 of 2 runs in the strict sense and the count is 2 and 3 against v3.4's 3 and v2's 1.
- Other: demo S08 Q3 got 5 markers in rep2 (v3.4: 2), and DP07 got 3 per-contract markers in rep2. Rule 5's "one per named sub-part" does not stop a model splitting a list into per-item markers.

## Readings
- Variance dominates. v3.5 vs its own rerun: dev markers 9/9 vs 7/9, demo 5/9 vs 2/9, flag rate 0.053 vs 0.034. v2 vs its rerun: identical on markers (7/9, 2/9, 12), flag rate 0.050 vs 0.056. The v3.5 pair spread is bigger than the gap to v2.
- Rule 5's marker-first duty held in run 1 (DT01/03/05/07 all marked) and failed for DT01 and DT03 in rep2 (no marker), the same items the v3.3 wording lost.
- Uncited stays 0. Dev and demo medians stay near v2 (rep2) or a little above (run 1, 73 words overall).

## Freeze-rule verdict
Rule: v3.5 qualifies only if on BOTH v3.5 runs dev markers AND flag rate beat BOTH v2 runs.
- Dev markers: v3.5 9/9 beats 7/9 and 7/9; v3.5 rep2 7/9 ties both v2 runs (not a beat). Fails.
- Flag rate: v3.5 0.053 is above v2 (0.050) and below v2 rep2 (0.056), so it does not beat both. v3.5 rep2 0.034 beats both.
**Verdict: v3.5 does NOT qualify. Keep draft:v2.** Nothing was frozen or activated. The v3.4 freeze-candidate claim from T-237 does not survive the second v2 run on dev markers either (v2 rep2 7/9, v3.4 9/9 is one run only); the spread between the two v3.5 runs (dev 9/9 vs 7/9, flag 0.053 vs 0.034) is wider than the gap to v2. tuning_v35 has $0.026 left, not enough for another full run.

## Cautions
- Results are k=6, one sample per item. Held-out gains (A6c, A8) are not measurable here.
- Local demo ai_cache cleared by the runs (scratch database tender_t238): run `python -m eval.seed` before any demo.
