# Review: p/sme-council-tender-drafting/T-219-r1-fixtures (commit 7eb2025)

Reviewer: reviewer agent, 2026-11-29. Verdict: **PASS**

## Summary

The branch adds 38 recorded AI answers under `app/backend/fixtures/recorded/` (extract 7, draft 16, claimcheck 15), exported by
`python -m eval.run export-recorded` from the live R1 run (`eval/results/R1.jsonl`, 18/18 ok). It changes no code. These become the
demo's recorded cache, read by `seed.load_cache` and `ScriptedFakeAI.recorded_answer`.

The branch is a fast-forward of origin/main (f4769d4, 0 commits behind), so the merged tree is the branch tree:
`1953759b599c996718872859cb237b87cf1ec5f0`.

## Evidence

1. **Format and schema** (script run over all 38 files): every file is valid UTF-8 JSON. Each has exactly the keys
   `{input_tokens, output, output_tokens}`, with positive integer token counts. Every filename is a 64-character lowercase sha256 hex.
   Every `output` validates against its task's model (`ExtractOutput`, `DraftOutput`, `ClaimcheckOutput`). 0 problems.
2. **Content safety**: no U+0000 (raw or `\u0000`). A regex sweep for keys (`sk-`, `api_key`, `Bearer`, `password`, `secret`), URLs,
   `openai.azure` endpoints, email addresses and UK phone numbers found 0 matches. A honorific-name sweep (Mr/Mrs/Ms/Dr) found 0 matches.
   The only proper nouns are the fictional firm (Harrowmere Facilities), fictional places (Fenborough, Tarn Valley), fictional
   subcontractors ("Demo ARC Ltd") and role titles (Contracts Manager, Safety Manager). There is no personal data about real individuals.
3. **Seeding a fresh DB** (`t219_seed`, local Postgres, role studio): `alembic upgrade head` reached 0019. Then
   `python -m eval.seed` ran with a random throwaway DEMO_SEED_PASSWORD, UPLOADS_PER_HOUR=1000 and UPLOAD_PAGES_PER_DAY=100000. It
   reported 32 evidence documents, 3 packs and **`cache_rows: 38`**, and `select count(*) from ai_cache` returned 38.
   **The cache keys match what the demo asks for.** After seeding, a dry `python -m eval.run R1` used ScriptedFakeAI, with every
   AZURE_OPENAI_* variable unset and no live call. Result: 18/18 items ran, 0 failed, in 1.0 s. All 18 outputs in
   `eval/results/dry/R1.jsonl` are byte-identical (sorted-key JSON) to the live outputs in `eval/results/R1.jsonl`. So every
   extract, draft and claimcheck request in the R1 flow hit the recorded cache. The fake heuristics would have given different
   answers. `ai_cache` stayed at 38 rows.
4. **Full suite on the merged tree**: run in `app/backend` against a fresh Postgres DB (`t219_test`), with AZURE_OPENAI_* unset and
   no live calls. Result: **1507 passed, 1 skipped, 0 failed, 0 errors** (1508 tests, about 330 s, run twice with the same result).
   The one skip is `test_spa::test_the_real_vite_build_has_no_inline_script`, which skips because the frontend is not built
   locally. CI checks it in the frontend job.
5. **Freeze gate**: `eval.run.current_freeze_problems()` returned `[]`.

## Critical issues

None.

## Suggestions (non-blocking)

- R1 results rows have no `cached` flag, so the check in step 3 had to compare outputs. A `cached: true|false` field per item in the
  dry results would let a test assert directly that the demo flow is 100% cache hits, and would catch key drift after a prompt
  or schema change. The drift would otherwise show up only as the demo quietly falling back to heuristic answers.
- Add a cheap test that loads every file in `fixtures/recorded/` and validates it against its task model. A future prompt or schema
  change would then fail CI rather than raise `ai_invalid_output` during a demo.

## Verdict

**PASS**. Data-only change. All five checks are green with the evidence above.
