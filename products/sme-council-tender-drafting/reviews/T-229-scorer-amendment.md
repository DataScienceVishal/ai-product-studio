# T-229 step 1: scorer amendment, informational replay (INFORMATIONAL ONLY, NOT A RESULT)

Dated amendment: EVAL.md "Amendments", 2026-11-29 (T-229 step 1). It applies only to the next scored run under a new freeze. The recorded L2 A4 is **0.816 (417/511), FAIL**, and stands.

Replay, offline, no model call: the 45 L2 E2 drafts (`eval/results/E2.drafts.jsonl`, live ids 1-32, retrieved sets as recorded) through the amended `eval/score.py`:

| Scorer | Claims | Resolved | A4 | Gap-exempt |
|---|---|---|---|---|
| L2 as recorded | 511 | 417 | 0.816 | 20 |
| Amended (informational) | 501 | 438 | 0.874 | 55 |

Bar 0.95: still below it. The diagnosis estimate was 0.869 (438/504); the difference is the marker-only-line exemption and line-level handling. The remaining misses are real uncited prose, which is for prompt v2. Do not cite 0.874 as an A4 result.

Changes: shared parser for citations, heading lines (never claim-shaped lines) dropped before splitting, marker-only lines always exempt, `eg.`/`e.g.` no split in `split_sentences`, `draft._CITE` removed. Tests: `app/backend/tests/test_tender_score_t229.py`.

After reviewer C1 (claim-shaped lines are never headings) the replay figure is unchanged: 438/501 = 0.874. After the re-review C1 widening (lead words we/our/us/all/staff/each/every, we/us anywhere, `fact_triggers`) it is still 438/501 = 0.874 with 55 exempt.
