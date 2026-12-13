# Review: p/sme-council-tender-drafting/T-393b (head 81f7a39a)

Reviewer, 2026-12-13. Diff: `git diff main...81f7a39a` (4 files, +48/-8). Fixes findings 1-3 and nit 5 of reviews/T-393-review.md.

**Verdict: PASS**

## Summary
1. `draftModelLabel` (frontend/src/pages/tender.tsx:80-85): `scripted*` -> "Recorded sample draft: written by an offline scripted stand-in, not by live AI."; `fake` -> "Offline stand-in draft: not written by live AI."; live -> "Drafted by model: X."; human edits / null model -> nothing. Nested parentheses gone.
2. `SampleDataAction` (tender.tsx:643) now hides unless `me` is a known owner (`!me || role !== "owner"`).
3. New `onStart` callback; the Evidence page passes `() => setNotice(null)` (tender.tsx:809), so a stale upload notice no longer sits above the sample-data error.
4. `tests/test_tender_demo_seed.py`: plain `import app.routes.tender as rt`.

## Evidence (reviewer, detached worktree at 81f7a39a; backend imports confirmed from the worktree)
- `npx tsc --noEmit`: clean.
- `npx vitest run`: 14 files, **459 passed** (builder said 459; was 457).
- `pytest -q tests/test_tender_demo_seed.py` (TEST_DATABASE_URL per README section 4): **15 passed**.
- Mutation checks: removing `onStart={() => setNotice(null)}` fails "clears the upload notice ... (T-393b)"; reverting to `me && role !== "owner"` fails "hides the sample button until the user is known to be an owner (T-393b)". Both new tests guard their fix.

## Checks
- **No signed-in owner loses the button.** App.tsx:15 holds `me` as `undefined` while loading and renders "Loading..." (App.tsx:91); `if (!me) return null` (App.tsx:102) runs before the page switch, and `/packs` and `/evidence` render `<PacksPage me={me} />` / `<EvidencePage me={me} />` (App.tsx:127, 130) with a non-null `me`. So in the app the pages only ever mount with a loaded `me`; there is no loading flash where an owner sees no button and then sees it. During an outage with a previous session `me` is kept (App.tsx:32), so the button stays. The only callers with `me` absent are unit tests.
- **Label honesty.** The sample seed stores `MODEL_LABEL = "scripted-demo (offline, not a live AI run)"` (tender/demo_seed.py:51; all 5 recorded drafts in sample/recorded_s04.json use it), which hits the `^scripted` branch, so seeded drafts say "Recorded sample draft". `fake` is what both `FakeAI` (ai.py:170) and the recorder's `ScriptedAI.complete` (scripted_ai.py:158-160) report for non-sample offline runs, which now say "Offline stand-in draft", not "Recorded sample". No case claims live AI where there was none. Rendered as JSX text, so no markup injection from a model string.
- **Authz unchanged.** The server remains the gate (`POST /api/sample-data` is owner-only); hiding the button is cosmetic.
- **Packs page member hint.** Members on an empty Packs page still see the "The account owner can load ..." text (tender.tsx:285) without a button, which reads correctly.

## Critical issues
None.

## Suggestions (not blocking)
1. **Low, test hygiene.** `frontend/src/pages/tender.test.tsx:541` sets `uploadWait.scale = 0` and never resets it, so the value leaks into every later test in the file (the `busy server` block at :459-460 resets in an `afterEach`, this one does not). The upload in this test returns 201, so no wait happens and the line is unnecessary; drop it or add the reset. Harmless today (suite green) but could hide a later test that relies on the real wait.
2. **Nit.** The first new test also asserts the `me` undefined case; worth one line for the member case on the Packs page too, though the existing T-393 test at :1494 already covers that.

## Top issue
None blocking. Most worth fixing: suggestion 1 (leaked `uploadWait.scale = 0` in the new notice test).
