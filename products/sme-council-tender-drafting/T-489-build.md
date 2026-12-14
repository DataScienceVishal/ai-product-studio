# T-489 build: B-488-1 and B-488-2

## B-488-1 word count parity
- Backend: `gate.count_words` and `draft.count_words` are identical (both `strip_cites(...).split()` plus an alphanumeric filter). No backend change.
- Frontend `countWords` (`app/frontend/src/pages/tender.tsx`) now splits on Python's `str.split()` whitespace set (\t \n \v \f \r, U+001C-U+001F, space, U+0085, U+00A0, U+1680, U+2000-U+200A, U+2028, U+2029, U+202F, U+205F, U+3000) instead of JS `\s`. U+FEFF is no longer a separator; U+0085 and U+001C-U+001F are. U+180E, U+200B and U+2060 are not whitespace in either.
- Shared fixture `app/test-shared/word_count_cases.json` (38 strings, one per each of the 29 Python whitespace code points plus U+FEFF, U+180E, U+200B, U+2060 and marker cases with expected counts, generated from `gate.count_words`). Used by vitest (`tender.t489.test.tsx`) and by backend `tests/test_tender_word_count_parity.py` (checks both counters).

## B-488-2 Save after sign-off elsewhere
- On a 409 `pack_locked` from Save, the draft page closes the editor, shows "This pack was signed off elsewhere.", keeps the typed text in a read-only, select-on-focus box ("Your unsaved text"), and refreshes status, draft, claims and coverage so Edit, Redraft and Check disappear. Other 409s behave as before.
- Vitest case in `tender.t489.test.tsx`.

## Tests
- Frontend vitest: 535 passed (17 files). `tsc -b` clean. `npm run build` ok.
- Backend: parity test plus test_tender_t199, _draft, _eval, _cite, _draft_v2: 403 passed.
- Not run: full backend suite, Playwright E2E (two-tab case still worth adding to the E2E plan).

## Review round 1 (C-1, S-1 to S-4)
- `act(fn, unsaved?)` now takes the text the caller tried to store: Save passes `text`, one-click fix/Rewrite passes `newText`. The error message is set once; `lostText` is cleared on Edit and on a successful save or fix. The banner says "signed off elsewhere" once.
- New vitest case: Remove-this-sentence gets 409 pack_locked and the box shows the fix text.
- Re-run: vitest 549 passed (17 files), tsc -b clean, build ok, parity test 38 passed.
