# T-316 (part a + S2-S4) build note

## Change
- `app/backend/app/tender/claimcheck.py`, rule 6, first branch only: an uncovered sentence that cites nothing (`not ids`) and holds no `fact_triggers` hit now gets verdict `unsupported`, decided_by `rule`, reason `UNCOVERED_FACT_FREE_REASON` ("No claim covered this sentence and it holds no figure, name or code; the signer may sign it as true with a source note."). `fact_triggers` already blanks `[NEEDS FIRM INPUT: ...]` markers (via `_BLANK_KEEP`), so no change to it. Cited or fact-bearing uncovered sentences, the partial-clause `unchecked` and "No claim covered the facts" stay `unchecked`.
- unc_ops opinion pass (T-293b) does not filter on verdict, so it still turns these entries into `opinion` within the cap; over the cap they stay `unsupported` (attestable).
- `eval/score_attest.py` score(): refuses (SystemExit) unless result row ids equal probe ids, no duplicates (S2).

## Tests
- New `tests/test_tender_claimcheck_t316.py`: 21 tests (three example sentences, attestable via GateClaim, fact triggers digit/£/year/code/name/% stay unchecked, cited stays unchecked, T-252 example blocks unattested, contradicted hard, gap marker not a fact, over-cap, switch off blocks).
- `tests/test_eval_score_attest.py`: 17 tests (S2 refusal test, S3 hard_reason assert, S4 surfaced==len(invented) test); existing score() calls now pass a matching probe set.
- Existing tests changed (all still assert blocking):
  - test_tender_claimcheck.py::test_unchecked_sentence_detector_triggers: "We care about quality." now `unsupported`; the cited sentence stays `unchecked`.
  - test_tender_claimcheck_t252.py::test_m3_draft_blocks_when_the_model_skips_the_commitment: guarantee sentence now `unsupported` with the new reason.
  - test_tender_claimcheck_t252.py::test_uncovered_opinion_sentence_is_unchecked (renamed ..._is_unsupported): "Our team is proud of its record." now `unsupported`.

## Suite
`cd app/backend && python -m pytest -q -n 4 -o addopts=""` (local Postgres 16, python3.13 venv) on the final code tree: **8811 passed, 1 skipped, 46 xfailed, 0 failed** (339 s). The first run, before the three test updates, had exactly those 3 failures and nothing else; test_code_scan_still_linear passed both times.

## Offline replay of eval/results/t315/v2.jsonl (no model, no spend)
Stored claims keep post-rule verdict, reason, cited ids and span, so the new rule is replayed on them (5 claims flip; the opinion-cap pass is not replayed, which can only help).
- Before: honest hard-blocked 2 (S315-06, S315-13), median 0, BAR1 PASS 15/15, BAR2 PASS.
- After: honest hard 0; 8 drafts need 0 attestations, 14 need <=2, 1 needs >2 (S315-06); median 0; BAR1 PASS 15/15, BAR2 PASS (max per draft not capped by the bar; median 0).
Approximate: real drafts would need a fresh model run to confirm.
