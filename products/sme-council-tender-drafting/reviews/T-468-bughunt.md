# T-468 bug hunt (QA, 2026-12-14)

Scope: code changed since the T-384 hunt (2026-12-11, de7e4968): flag-first review (T-443 F-9), sample pack and honest labels (T-393, migration 0022 `is_sample`), T-446/T-449 changes, T-447/T-448 allowance and caps, `routes/tender.py`, `tender/export.py`, `tender.tsx`, `app.tsx`.
Setup: branch `p/sme-council-tender-drafting/T-468`, local Postgres 16, `AI_PROVIDER=fake` (ScriptedFakeAI) through `scripts/e2e.sh`, Chromium from `/opt/pw-browsers`. No live model, no Azure, no spend.

Result: 2 findings (0 high, 1 medium, 1 low), both fixed on the branch with regression tests. Nothing found in IDOR, sample/real isolation, double click, stale flag, expired session or 375px review layout.

## Findings

**F-1 (medium, fixed) Exported sample pack carries no "sample data" marking.**
Repro: sign in, Try with sample data; the pack has `is_sample = true`. Bring it to sign-off and export (the sample is blocked by 4 undrafted questions and unsupported claims, but after redraft and owner attestation it can be exported; the regression test uses a normal signed pack with `is_sample` set, because the sample cannot reach export on the fake AI, see TESTPLAN C10).
Expected: the Word file says it is fictional sample data written offline, not live AI, so it cannot be mistaken for a real draft.
Actual: `tender/export.py::render` never read `is_sample`. The header says "Draft prepared with AI assistance; reviewed by ...", the body has no marker (only the buyer line "Fictional council (sample data)"). The in-app banner (T-393) disappears once the file is downloaded.
Fix: header line "SAMPLE DATA: fictional firm and recorded offline drafts" and a bold first paragraph "SAMPLE DATA: ... not live AI. Do not submit it." only when `pack.is_sample`; real packs unchanged (the test asserts no "sample" word in a real pack's file).
Evidence: `tests/test_tender_bughunt_t468.py::test_f1_export_of_a_sample_pack_says_it_is_fictional_sample_data` failed before the change (`assert 'SAMPLE DATA' in ...`), passes after. `tests/test_tender_export.py`, `test_tender_t312.py`, `test_tender_t313b.py` still pass (145 passed with the new tests).

**F-2 (low, fixed) A failed AI job that hit the token allowance says "You can run it again."**
Repro: trial tenant at the daily allowance (or any of `ai_daily_cap_reached`, `ai_cap_reached`, `ai_trial_pool_reached`, `ai_budget_reached`), start Draft the answers or Check the claims; the task fails part-way with that code (stored as `error_code`; existing tests `test_tender_ai.py:340-373`, `test_tender_t199.py:185` pin the backend side and that finished drafts are kept).
Expected: the page says the allowance is used, when it resets, and that finished answers are kept.
Actual: `failedTaskText` knew only 4 codes, so these codes fell through to "The last step (Drafting) did not finish. You can run it again." The retry fails again until midnight UTC (or the 1st), and the user is not told the written answers were kept.
Fix: four plain messages in `frontend/src/pages/tender.tsx` (`FAILED_REASON`, `AI_LIMIT_CODES`), prefixed "stopped early".
Evidence: vitest `failedTaskText AI allowance codes (T-468 F-2)` (4 cases) added in `tender.test.tsx`.

## Checked, nothing found

| Area | Check | Result |
|---|---|---|
| IDOR | Every route with an id in its path (from the OpenAPI list, >= 25 operations: pack, requirement, claim, document, attestation ids) called by tenant B with tenant A's sample-pack ids, all methods | only 404/405/422, no "Harrowmere" text in any response, A's data unchanged. `test_every_id_route_refuses_another_tenants_ids`. Limit: a 422 from an empty JSON body could hide a missing tenant check on a POST/PUT; the per-route 404 tests in `test_tenancy.py` and `test_tender_export.py` cover those with valid bodies |
| IDOR | `/api/evidence/passages?ids=1,2,3` as tenant B | no passages, no text |
| Sample pack twice | second POST 409; after deleting all evidence still 409; two parallel loads make one pack | already covered in `test_tender_demo_seed.py`, re-run green |
| Sample vs real pack | real pack created next to the sample: no requirements, export-check not allowed, extract 409 without its own tender file, deleting it leaves the sample intact, `sample` flag only on the sample | `test_a_real_pack_next_to_the_sample_pack_stays_separate` passes |
| Sample export gate | export and sign-off on the sample pack refused, no ExportRecord row | `test_sample_pack_export_is_refused_and_leaves_no_record` passes |
| Flag no longer exists | two tabs show the same flag; tab 2 removes the sentence; tab 1 clicks Remove | server 409 `stale_version`, plain message with "changed/reload", no raw code, no extra version (API `test_flag_fix_on_a_stale_or_missing_version_is_refused_cleanly` and browser scenario) |
| Blank/empty fix text | PUT draft with "" -> 422; "   \n  " -> not saved; `base_version` 3 on a never-drafted question -> 409 | pass |
| Double click | dblclick on Remove this sentence | at most one PUT |
| Expired session | cookies cleared, then Remove, and then Rewrite + Save, on the review page | lands on Sign in with a session message, no raw error text. The typed rewrite is not kept (same as T-384 B-11 for forms, not re-filed) |
| Mobile | draft page with the review card at 375px | no sideways page scroll |
| Existing e2e re-run | `tender_flagfirst`, `tender_regression` (F6, F7, T2, U4, U2, sample dblclick) | all `E2E PASS` |

## Not done / limits

- Token cap reached mid-job: checked at the code level (runner records the code, drafts are committed one by one, `test_tender_ai.py` covers cap codes and kept tokens); no live trial-cap run in the browser, since the allowance is a config setting and the AI is fake. The message fix is covered by vitest only.
- Hindi/Tamil/Urdu and DB-outage paths were not repeated (unchanged since T-384/T-398c, covered by existing e2e).
- The full backend suite (13,610 tests) takes about 5 hours on this 4-core box (4% after 12 minutes), so it was not run to completion.

## Suite counts on the exact tree

- Frontend: `npx vitest run` 14 files, 471 passed, 0 failed; `npx tsc --noEmit` clean.
- Backend, changed-area subset only (3 parallel shards, 599 tests, 0 failed, 0 errors): `test_tender_demo_seed`, `test_tender_ingest`, `test_tender_gate`, `test_tender_review`; `test_tender_export`, `test_tender_t312/t313/t313b/t396/t397/t397b/t445`, `test_tender_trial_allowance_t447`, `test_tender_bughunt_t468`; `test_tenancy`, `test_tender_model`, `test_tender_draft`, `test_tender_extract`, `test_tender_ai`. Shard logs show only dots (no F/E). The remaining ~13,000 backend tests were not re-run; the only backend source change is the `is_sample` branch in `tender/export.py`.
- E2E: `tender_flagfirst`, `tender_regression`, `tender_t468` all `E2E PASS`.
- Firefox/Safari not run.

## Tests added

- `app/backend/tests/test_tender_bughunt_t468.py` (5 tests)
- `app/frontend/src/pages/tender.test.tsx` (4 cases)
- `app/tests/e2e/tender_t468.cjs` (3 browser scenarios: stale flag, double click, expired session Remove and Rewrite, 375px). Not yet added to the scenario list in `scripts/e2e.sh`; run with `E2E_ONLY=tender_t468 ./scripts/e2e.sh`.

## T-469
- Failure wording (tender.tsx): `ai_budget_reached` is now neutral (AI service paused, try later or contact support; it is also raised by the guard trip and fail-closed path). "Answers already written are kept" is added only for a `draft` task, not extract or claimcheck. Monthly cap says "1st (UTC)". Vitest cases added for all three.
- Fixtures: `client`/`db` are defined differently in several test files (draft, extract, claimcheck, demo_seed), so moving them into conftest.py would clash; left as imports.
- e2e: `tender_t468` registered in scripts/e2e.sh. The silent `if (card.count())` guard was hiding that the step never ran (the first flag is already removed by then, and the other flagged sample answers have no Remove button). The double click is now its own scenario with hard assertions (exactly 1 PUT).
- Risk: two clicks in the same JS tick (no render between) send 2 saves, because the busy state is not set yet. A real double click (~40ms apart) sends 1. Consider a ref-based guard in `fix()` if this matters.
- Results: vitest 475/475, tsc clean, e2e tender_t468 4/4 pass.
