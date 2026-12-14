Verdict: PASS

# Review: p/sme-council-tender-drafting/T-468 (QA bug hunt fixes F-1, F-2)

Reviewer: reviewer agent, 2026-12-14. Diff: `git diff main...p/sme-council-tender-drafting/T-468` (6 files, +314, product code +13 lines).

## Summary

Both fixes are small, correct and safe to merge.

- **F-1** (`app/backend/app/tender/export.py:198-203`): adds a fixed header line and a bold first body paragraph only when `rows.pack.is_sample` is true. Real packs take the same code path as before, so their output stays byte-identical: the new branch adds nothing when the flag is false, and render is deterministic (fixed core properties and zip timestamps). `is_sample` is loaded reliably on the export path. `load_rows` selects the whole `TenderPack` entity, and `is_sample` is a plain non-deferred column (`tender_models.py:37`, NOT NULL, server default false). Both strings are constants, so pack titles and names cannot be injected into the header, and nothing new leaks.
- **F-2** (`app/frontend/src/pages/tender.tsx:207-223`): four allowance codes now get their own message, prefixed "stopped early". I checked the reset wording against the backend. `ai_daily_cap_reached` and `ai_trial_pool_reached` use `_today()`, which is UTC midnight (`ai.py:655`), so "midnight (UTC)" is right. `ai_cap_reached` uses `month_start()`, the 1st of the month in UTC (`ai.py:637`), so "the 1st" is right. For `ai_budget_reached`, "resting until tomorrow" matches the backend's own message at `ai.py:735`. The `AI_LIMIT_CODES` check comes before the generic `FAILED_REASON` branch, so these codes never get the "did not run" prefix.

## Tests run (detached worktree at the branch head, 06cc9c98)

- `npx vitest run src/pages/tender.test.tsx`: 149 passed, 0 failed.
- `pytest tests/test_tender_bughunt_t468.py tests/test_tender_export.py` (local Postgres): 28 passed, 0 failed.
- E2E `tender_t468.cjs`: not run by me. QA reports `E2E PASS`.

## Critical issues

None.

## Suggestions (non-blocking)

1. **`ai_budget_reached` has three sources, and only one of them means "tomorrow".** `ai.py:119` uses it when the guard trips and the provider is disabled. That needs an operator fix, not the next day. `ai.py:405` uses it fail-closed when the trip table cannot be read, and the backend says "unavailable right now" there. In both cases the UI text "The AI is resting until tomorrow" is not accurate. Suggestion: say "The AI is paused for now. Answers already written are kept. Everything else still works." Or give those two paths a separate code.
2. **The F-2 text says "Answers already written are kept" even for `extract`** ("Finding requirements"), where no answers are written. Either make the sentence depend on the task kind or use neutral wording ("Work already finished is kept").
3. **`ai_cap_reached` says "resets on the 1st" without "(UTC)"**, unlike the daily messages. It only matters for a few hours a month in non-UK timezones, but it should be consistent.
4. **`tests/test_tender_bughunt_t468.py` imports fixtures from other test modules** (`owner_client`, `client`, `db`) through module-level imports, two of them in the middle of the file (`# noqa: E402`). Re-exporting fixtures is fragile, because pytest can register them twice and they break silently if the source module is renamed. Move the shared fixtures to `conftest.py`. In the same file, `if blank.status_code == 201: pytest.fail(...)` after `assert in (422, 201)` amounts to `assert == 422`; write it that way.
5. **The F-1 test sets `is_sample` on a normal signed pack** because the real sample cannot reach export on the fake AI (TESTPLAN C10). That is acceptable and documented. It would be stronger to also assert that the bold paragraph is the first paragraph after the title.
6. **E2E registration: yes, add `tender_t468` to the default scenario list in `app/scripts/e2e.sh:92`.** It is the only automated browser coverage for the stale-flag second tab, the expired session on Remove and Rewrite, and the 375px review card, which TESTPLAN otherwise marks as HUNT-only. While doing it, change the double-click step's `if (await card.count())` guard into an assertion. Right now that step is silently skipped if the review card is gone after the first fix, so it can pass while checking nothing.

## Verdict

PASS. The fixes do what the bug-hunt report says, real packs export unchanged, the reset times match the backend's UTC boundaries, there is no injection or leak surface, and the targeted tests are green. Suggestions 1, 2 and 6 are worth a follow-up task.

## Full suite (Studio Lead, run 8fe1)
Backend full suite on 06cc9c98, `-n 4`: 14031 passed, 72 skipped, 37 xfailed, 0 failed (exit 0). Frontend vitest (qa): 471 passed, 0 failed; tsc clean.
