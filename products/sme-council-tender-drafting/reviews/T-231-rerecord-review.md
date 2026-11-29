# Review: p/sme-council-tender-drafting/T-231-rerecord (079fb86)

Reviewer: reviewer agent, 2026-11-29. Scope: `git diff main...p/sme-council-tender-drafting/T-231-rerecord`
(68 files, all under `app/backend/fixtures/recorded/`: 30 added, 31 deleted, 7 modified; 37 fixtures in the tree:
extract 7, draft 15, claimcheck 15).

## Verdict: PASS

## Summary

The branch replaces the recorded demo AI answers with the cache exported from the live L3R1 run (frozen L3 config:
draft:v2, APP_PASSAGES=6, APP_PASSAGE_CHARS=1700). No code changes. Every fixture validates, the formatting is the
exporter's deterministic form, nothing sensitive is in them, and a fresh seeded database serves the whole L3R1 demo flow
from the cache with zero heuristic fallbacks.

## Evidence

Checked in a separate git worktree at 079fb86 and a separate database (`t231_review`, migrated with `alembic upgrade
head`). starter_dev, which the live L3R2 run was using, was not touched.

1. **Schema.** Each file parsed and `model_validate`d against its directory's model (`ExtractOutput`, `DraftOutput`,
   `ClaimcheckOutput`). The top-level output keys equal the model fields exactly. The file keys are exactly
   `{input_tokens, output, output_tokens}`, with both token counts positive integers. The file stems are 64-char
   sha256 hex. Result: `{'claimcheck': 15, 'draft': 15, 'extract': 7} bad []`.
2. **Hygiene.**
   - No NUL, raw or escaped as `\u0000`.
   - Every file's bytes equal `json.dumps(sort_keys=True, indent=2, ensure_ascii=False) + "\n"`, the exporter's own
     format. All files are UTF-8 text, and the largest is 17 KB.
   - A grep found no secrets: no API key, bearer, password or Azure endpoint strings.
   - It also found no personal data: no emails, UK phone numbers, postcodes, NI numbers or honorifics with names.
   - The content is the fictional Harrowmere demo firm.
3. **Demo served from fixtures.** `eval.seed` gave `cache_rows: 37`. `eval.run L3R1` (dry) returned
   `planned 18, ran 18, failed 0, skipped 0`. The dry-run output does not report cache use, so I wrapped
   `llm._cache_get`, `ScriptedFakeAI.recorded_answer` and `ScriptedFakeAI.complete` in a probe script (in my
   scratchpad, not committed). The probe counted `extract:cache_hit 7, draft:cache_hit 15, claimcheck:cache_hit 15`,
   with 0 misses, 0 file lookups and 0 heuristic `complete` calls. All 37 recordings are used, and every request is
   answered from them.
4. **Tests that depend on fixtures.** None of the 31 removed keys is referenced anywhere outside `recorded/`. Tests that
   touch the exporter or `load_cache` use `tmp_path` dirs. I ran `test_tender_ai`, `test_tender_extract`,
   `test_tender_draft`, `test_tender_draft_v2`, `test_tender_l3` and `test_tender_eval` on the branch: 449 passed,
   1 failed. The failure is `test_tender_l3.py::test_existing_ledger_rows_sum_into_their_closed_groups`, which asserts
   `recording_l3 == 0`. The committed ledger now holds the L3R1 spend (0.157), so the test fails on main too
   (identical test and ledger rows). It is unrelated to these fixtures (see S1).

## Critical issues

None.

## Suggestions (non-blocking)

- **S1.** `tests/test_tender_l3.py:111` is stale on main since the L3R1 live run. Update the assertion to the
  recorded L3 spend, for example `recording_l3 ≈ 0.157 + the L3R2 spend`, or to `<= cap`. Do this before or with the
  merge so main goes green.
- **S2.** The dry run cannot show whether the demo was served from the cache. Add `cache_hits` / `heuristic_calls`
  counts to the `_run_plan` summary, or a `--assert-cached` flag, so a stale-fixture regression (the T-231 item 2
  failure mode) shows up without a probe script.
- **S3.** One draft fixture has `used_ids` with repeats (`[18, 18, 18, 18, 18, 18]`). It is verbatim model output and
  validates. Confirm the app deduplicates `used_ids` before display or storage. Otherwise consider normalising it in
  `_clean_output`.
- **S4.** The shorten pass shares `spec.name == "draft"`, so its recordings land in `draft/`. That is correct today
  because `recorded_answer` is keyed by spec.name, but the coupling is easy to break. A comment beside `SHORTEN_SPEC`
  would help.
- **Ops.** The L3R2 live phase cleared starter_dev's demo cache. Re-run `python -m eval.seed` after merging, so the
  local demo picks up these 37 rows.
