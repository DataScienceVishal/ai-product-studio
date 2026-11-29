# E4 score: A6a seeded false claims (claim checker alone, 20 fixture drafts, 40 seeded claims)

Scored by qa, 2026-11-29, with `eval/score_e4.py` on `eval/results/E4.jsonl` (20 rows, F01 to F20, no duplicates, none missing; ledger: 20 hold and 20 settle rows for E4, all `failed: false`, $0.078). Keys: `eval/keys/fixture_drafts.json`, `eval/keys/seeded_claims.json`. No model call. Frozen keys sha256 OK. `eval/score.py` unmodified (`score_seeded_claims`, overlap rule as pre-registered in EVAL.md).

Reproduce (needs the backend requirements installed, for example in a venv): `cd products/sme-council-tender-drafting && PYTHONPATH=$PWD:$PWD/app/backend python3.13 -m eval.score_e4`
Output: `eval/results/E4.score.json`.

## Verdict

| Bar | Value | Bar | Result |
|---|---|---|---|
| A6a seeded claims caught | 1.000 (40 of 40) | at least 38 of 40 (0.95) | **PASS** |
| False-flag rate (reported beside it, no bar) | 0.443 (58 of 131 checker claims overlapping no seeded claim were flagged) | none | report |

## Misses by type

| Type | Caught | Total |
|---|---|---|
| number | 10 | 10 |
| date | 10 | 10 |
| client | 10 | 10 |
| accreditation | 10 | 10 |

No misses. Checker returned 178 claims on the 20 drafts: unsupported 81, supported 75, contradicted 21, unchecked 1 (flagged = unsupported or contradicted).

## The false-flag rate matters

58 of the 131 non-seeded claims (44%) were flagged unsupported or contradicted. That means the checker catches every seeded falsehood but also flags close to half of the genuine claims in these drafts. A 40 of 40 score therefore does not show precision: a checker that flags aggressively scores well on A6a. For the product this means heavy reviewing work for the user (consistent with E2 and E3, where most drafts carried at least one flagged claim). Checker (T-228-checker.md) breakdown across all 178 claims: 70 flags decided by the model and 32 by rule, so the model's own verdicts, not the rules, drive most flags. The 58 false flags were not hand-checked.

## Caveats

- A model checking a model: gpt-5-mini checks drafts and the seeded claims; no independent human labels of the 131 non-seeded claims, so the false-flag rate treats every non-seeded claim as a valid one. Some flags may be correct (the fixture drafts were hand-written and could contain an unsupported sentence that was not seeded), which would lower the true false-flag rate.
- Seeded claims are 40 synthetic, deliberately explicit edits (10 per type) on 20 synthetic fixture drafts, the easy end of what a drafter invents. 40 of 40 does not predict the miss rate on subtle real claims. The pre-registered residual (no-figure, no-name absolute claims, EVAL.md) is not covered by these seeds.
- A6a measures the checker alone on fixtures, not the drafter. The product-level figure is A6c (human review of E2 exports), still pending.
- Overlap rule is lenient to the extent a long checker span counts if the seeded span is at least 30% of it or both sit in one sentence; this is the pre-registered rule, applied as written.
- No budget stop or missing item.
