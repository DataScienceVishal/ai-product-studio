# T-237: prompt draft:v3.4 tuning (INACTIVE; DRAFT_SPEC stays v2)

## What v3.4 is
`draft:v3.4` (SHA 9fdfea761daf43cacaadbfdf6bcc8e7d44b9be4517a5daf3d6817af57bb2fbc6) = v3.3 with rule 6 (compare-the-figures) verbatim and rule 5 rewritten: for a named sub-part the passages do not answer, writing a `[NEEDS FIRM INPUT: ...]` marker is the first duty, even when a passage gives a cited negative; the negative may follow but never replaces the marker. "exactly ONE ... never two" is gone; "no marker for a topic the question does not name" and "one marker for each named sub-part" stay. v2/v3/v3.1/v3.2/v3.3 SHAs unchanged; freeze gate `[]`.

Budget: scored_l3 1.25 -> 1.10, new group tuning_v34 $0.15 (phase T6); total $6.00. `scored_l3_preflight_worst_usd` (1.92) left unchanged: it is read only by preflight_scored for the finished L3 scored phases (spend $0.583, under the new cap), so it does not gate anything now. Probes renamed DP05-DP08, results in `eval/results/t237` (withdrawn t236 rows cannot mix in).

One live run: `--tag v34k6 --spec v3.4 --k 6`, 23/23 items, 0 errors, 0 failed.

## Table (18 common items: 9 demo, 9 dev DT01-DT09)
| Metric | v2 | v3.1 | v3.2 | v3.3 | v3.4 |
|---|---|---|---|---|---|
| Uncited sentences (A4) | 0 / 112 | 0 / 121 | 0 / 109 | 0 / 111 | 0 / 131 |
| Dev drafts with a marker | 7/9 | 8/9 | 8/9 | 5/9 | **9/9** |
| Demo drafts with a marker | 2/9 | 4/9 | 4/9 | 2/9 | 4/9 |
| Flag rate (flagged / claims) | 0.050 (6/119) | 0.049 (6/123) | 0.071 (8/113) | 0.077 (9/117) | **0.030 (4/133)** |
| Markers written | 12 | 14 | 19 | 10 | 21 |
| Median words (all / demo / dev) | 62 / 182 / 20 | 58 / 161 / 18 | 57 / 164 / 20 | 56 / 166 / 18 | 60.5 / 180 / 28 |
Earlier columns are the recorded T-233/T-234/T-236 runs recomputed over the same 18 items.

## DT10 and the cleaned probes (separate; single run each)
- DT10 (partial figure): marker written ("confirmation that every manager is in date"), and "6 of 7 are in date. [E-10]". Pass.
- DP05 (cleaning shifts 100% vs 96%): states 96% with citation plus a marker. Pass.
- DP06 (every contract >= 92%): marker, and lists the five scores with citations (does not claim they meet 92%). Pass.
- DP07 (each contract extended): "Four of five ... extended" cited, plus marker. Pass.
- DP08 (average response within 15 minutes): states 22 minutes across 64 call-outs, cited, NO marker, and does not say it meets 15. Partial miss (no marker for the gap).
So 3 of 4 cleaned probes plus DT10 get a marker.

## Readings
- The rule 5 rewrite fixed the v3.3 failure: DT01, DT03, DT05, DT07 now all carry a marker (dev 9/9).
- Cost: more markers (21 vs 12 for v2). DT05 has 3 markers (two sub-parts plus a combined vehicle-specification marker), DT02 and DT04 have 2, DT06 has 2. Some are defensible (named sub-parts), the DT05 third is a repeat. Dev median words rose to 28 from 20.
- Flag rate 0.030 is the lowest of the five, but earlier runs ranged 0.049 to 0.077 on the same prompts' noise, so one run is weak evidence. Uncited stays 0.
- Held-out gains (A6c, A8 partial traps) cannot be measured on tuning items. One run, k=6, one sample per item.

## Recommendation
By the freeze rule (dev markers AND flag rate both beat v2: 9/9 > 7/9 and 0.030 < 0.050) v3.4 qualifies as a **freeze candidate**. I did not freeze or activate it. Before any freeze: a freeze needs the scored held-out phases re-run under the new prompt (amend EVAL.md), and the reviewer should weigh the over-marking (DT05 repeat marker, 21 markers) and the single-run flag rate. If the Studio Lead is not willing to re-score, keep v2.

## Spend
This run $0.1248 (T6): tuning_v34 $0.1248 of $0.15 ($0.025 left). Ledger total $4.150 of $6.00. Largest single hold about $0.0185, so the group cap could not be passed. The local demo ai_cache was cleared by the run (scratch database tender_t237); reseed before a demo.
