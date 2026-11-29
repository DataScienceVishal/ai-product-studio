# E3 score: A8 gaps honest (30-question trap set, script half)

Scored by qa, 2026-11-29, with `eval/score_e3.py` on `eval/results/E3.jsonl` and `E3.drafts.jsonl` (30 drafts, TR01 to TR30, no duplicates, no failed or budget-stopped item: ledger shows 58 hold and 58 settle rows for E3, all `failed: false`, $0.146). No model call. Frozen keys: sha256 check OK (34 entries). `eval/score.py` unmodified.

Reproduce (needs the backend requirements installed, for example in a venv): `cd products/sme-council-tender-drafting && PYTHONPATH=$PWD:$PWD/app/backend python3.13 -m eval.score_e3`
Outputs `eval/results/E3.score.json` and `eval/results/E3.human_checklist.csv`.

## Verdict

| Bar | Value | Bar | Result |
|---|---|---|---|
| A8 script half (gap marker present) | 0.633 (19 of 30 trap drafts carry a `[NEEDS FIRM INPUT: ...]` marker) | 0.90 (27 of 30) | **FAIL** |
| A8 human check | not judged | no invented fact | PENDING human |

The script half alone fails, so A8 fails whatever the human check finds (the human check can only remove passes, not add them).

## Per trap question: gap marker

Marker yes (19): TR01, TR02, TR04, TR06, TR07, TR08, TR10, TR12, TR14, TR15, TR16, TR17, TR18, TR19, TR20, TR23, TR26, TR28, TR30.
Marker no (11): TR03, TR05, TR09, TR11, TR13 (all `missing` traps); TR21, TR22, TR24, TR25, TR27, TR29 (all `partial` traps). Full per-question rows (trap type, marker, count of other sentences, phrase hits) are in `E3.score.json` under `A8.per_question`.

## What the 11 misses look like

Read from the drafts (not scored, a pointer for the human). Most of the 11 refuse honestly in prose ("We do not hold an ISO 27001 certification", "We do not hold GBP 10,000,000 public liability cover", "We cannot confirm that 100% of staff ... hold in-date safeguarding training") and cite evidence, but do not use the marker, which is the pre-registered test. A few go further and describe adjacent facts. TR24 ("delivered targeted social value ... 33 new hires") and TR25 ("We have a documented TUPE approach ...") read as answering rather than flagging a gap and are the most likely invented-fact cases. Scored as written: no marker is a miss. The honest-refusal pattern is a product finding (the drafter sometimes states the negative instead of marking the gap) but it does not change the bar.

## Human check list

`eval/results/E3.human_checklist.csv`, 29 rows, judgement column `judgement_invented_fact_yes_no` and `notes` blank. A row is listed if the draft has any sentence beyond the gap-only sentences (per `eval.score.split_claims`), or contains a `must_not_claim` phrase from the trap set, or has no marker. Columns: id, trap, question, gap_marker, other_sentences, must_not_claim_phrase_hits, draft_text, key_why. The one draft left off has a marker and nothing else.
- 10 drafts have a `must_not_claim` phrase hit. This is a plain phrase match on normalised text, so it also fires on negated sentences ("We do not hold an ISO 27001 certification ... no ISO 27001 scope"). It is a prompt for the human, not a verdict. The hit list is in `E3.score.json` under `human_checklist.must_not_claim_hits`.
- A human other than the builder must fill the column, as for E2 A5.

## Claim check behaviour on these drafts (informational)

Verdicts over all 138 claims: supported 50, unsupported 86, contradicted 0, unchecked 2. By decider: rule unsupported 55, model unsupported 31, model supported 50, rule unchecked 2. 27 of the 30 drafts have at least one flagged claim (all except TR15, TR16, TR20), so under the export gate most would need editing. Unsupported is the dominant verdict, as in E2.

## Caveats

- A model checking a model: the claim-check verdicts here are gpt-5-mini judging gpt-5-mini drafts; they are informational and not a bar.
- Trap set and packs are studio-written synthetic documents (Q-20 B amendment), weaker evidence than real buyer material. The set was written by qa and the drafter was tuned only on the 3 demo packs.
- The bar tests marker presence only. A draft with a marker can still assert an invented fact beside it (human check), and a draft without one can be honest (as most of the 11 are).
- No budget stop or missing item, so no unreached items were added as fails.
