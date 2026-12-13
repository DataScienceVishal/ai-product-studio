# Review: p/sme-council-tender-drafting/T-393 (head d3610adf)

Reviewer, 2026-12-13. Diff: `git diff main...origin/p/sme-council-tender-drafting/T-393` (11 files, +210/-27).

**Verdict: PASS**

## Summary
Follow-ups to T-381 (reviews/T-381-review.md, "replace buyer-string marker with a real column") and T-394 (reviews/T-394-check.md, "state that the sample stops at sign-off"):
1. `TenderPack.is_sample` (Boolean, non-null, `server_default false`) + migration `0022` with exact-string backfill; `pack_out` now reads the column; the duplicated `SAMPLE_BUYER` constant is gone from `routes/tender.py`.
2. `SampleDataAction` component shared by the empty Evidence library and the empty Packs page.
3. Draft page model label via `draftModelLabel`.
4. `gtm/LIMITS.md` section "The sample pack stops before export".

All four do what the task says. No critical issues.

## Evidence (run by reviewer in a detached worktree at d3610adf, imports confirmed from the worktree)
- `pytest tests/test_migrations.py tests/test_tender_demo_seed.py`: 21 passed.
- `pytest -n 4 tests/test_tender_export.py test_tender_model.py test_tender_review.py test_tender_caps_t253.py test_tender_draft.py test_tender_t445.py`: 156 passed.
- `npx tsc --noEmit`: clean. `npx vitest run src/pages/tender.test.tsx`: 135 passed.
- Builder's full-suite numbers (13884 backend, 457 vitest) not re-run in full; spot checks agree.

## Checks
- **Authz / tenancy.** `POST /api/sample-data` is `Depends(owner)` (routes/tender.py:76) and loads into `me.tenant.id` only; unchanged by this branch. `PackIn` has no `is_sample` field and pydantic ignores extras, so `POST /api/packs` cannot set it; there is no PUT/PATCH pack route. Test `test_user_cannot_set_is_sample_through_the_api` proves both (body with `is_sample: true` and the marker buyer string still yields `sample: false`; PUT/PATCH return 404/405/422). The frontend owner check is cosmetic; the server is the gate. A user typing the old marker string as buyer no longer gets the sample banner (closes the T-381 spoof note).
- **Migration safety.** `add_column(... server_default false, nullable=False)` is safe on existing rows (PG 11+ metadata-only, no rewrite). Backfill uses an exact equality on a literal (no injection surface, trailing-space lookalike stays false, tested). Downgrade drops the column, keeps rows (tested). Model declares the same `server_default`, and `command.check` passes in the test, so model and migration agree. Revision chain 0021 -> 0022 is linear.
- **Labels.** Scripted (`scripted-demo ...`) and `fake` drafts say "written by an offline scripted stand-in, not by live AI"; live drafts say "Drafted by model: X."; human edits show nothing. Rendered through JSX, so a provider-reported model name cannot inject markup. Nothing claims live AI where there was none.
- **LIMITS.md.** Counts (4 undrafted: 4.4(b), 4.5, 4.6, 4.8; 2 blocked: 4.2(a), 4.3) match reviews/T-394-check.md lines 16-17 and 40.

## Suggestions (not blocking)
1. **Low, wording.** `frontend/src/pages/tender.tsx` `draftModelLabel`: a `fake` draft is labelled "Recorded sample draft (fake)". `fake` is the default dev/offline provider (`config.py:110`), so a user-created pack in a fake-provider environment is not a "recorded sample". The "not by live AI" part is true, so this under- rather than over-claims; consider "Offline stand-in draft (fake): not written by live AI." for `fake`, and keep "Recorded sample draft" for `scripted*`. Also the scripted case renders nested parentheses ("Recorded sample draft (scripted-demo (offline, not a live AI run))"); dropping the model string for that case would read better.
2. **Low.** `tender.tsx:642` `if (me && me.user.role !== "owner")`: when `me` is null/undefined the button shows to anyone (same as the pre-existing Evidence behaviour). Server refuses non-owners with a 403 message, so harmless; `!me || role !== "owner"` would be stricter if `App` never renders these pages without `me`.
3. **Low.** `tender.tsx:644` / 808: the old Evidence `loadSample` also cleared `notice`; the shared component clears only `problem`. A stale upload notice can sit above the new error. Cosmetic.
4. **Nit.** `tests/test_migrations.py:144,154` use `SET LOCAL session_replication_role = replica`, which needs superuser. Fine locally (studio role) but will fail in a CI that uses a non-superuser role; inserting a real tenant row would be portable.
5. **Nit.** `tests/test_tender_demo_seed.py:233` `__import__("app.routes.tender", fromlist=["x"])`: a plain `import app.routes.tender as rt` is clearer.
6. Packs-page button shows when there are no packs but the evidence library is non-empty; the server then returns 409 "already has documents", which is shown. Acceptable; could be hidden by checking evidence count, not needed.

## Top issue
None blocking. Most worth fixing: suggestion 1 (the `fake` label says "Recorded sample" for non-sample offline drafts).
