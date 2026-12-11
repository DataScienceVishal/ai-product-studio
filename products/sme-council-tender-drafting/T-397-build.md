# T-397 slice 1: low bug-hunt fixes (B-3, B-6, B-7, B-9, B-10, B-11, B-12)

Branch `p/sme-council-tender-drafting/T-397`. All seven items done; none skipped. Paths are under `app/`.

| Bug | Fix | Files |
|---|---|---|
| B-3 raw "(internal)" in failed-task banner | Codes `internal`, `timeout`, `ai_unavailable` read "the AI service took too long to answer"; any other code shows no code. Codes stay in the API and logs. | `frontend/src/pages/tender.tsx` |
| B-6 over-long pack title/buyer | Backend names the field and limit ("Pack title is too long (at most 200 characters)."); frontend shows field problems instead of "Some fields need fixing."; inputs get `maxLength` 200. | `backend/app/errors.py`, `frontend/src/api.ts` (`apiErrorMessage`), `frontend/src/ui.tsx` (Field `maxLength`), `frontend/src/pages/tender.tsx` |
| B-7 actions shown when pack failed to load | PackPage renders only the error and the "All packs" back link when the pack did not load. | `frontend/src/pages/tender.tsx` |
| B-9 company name >120 chars, raw message twice | One friendly message; duplicates removed (backend and frontend); `maxLength` 120 on the field. | `errors.py`, `api.ts`, `auth.tsx`, `ui.tsx` |
| B-10 double POST on Confirm | `confirming` guard in `confirmAll` plus `busy` prop on the button. | `tender.tsx` |
| B-11 blank sign-in after session ends | The 401 handler goes to `/login?reason=session-ended`; SignIn shows "Your session ended, please sign in again." only with that param. | `App.tsx`, `auth.tsx` |
| B-12 upload messages | New refusals `no_text` (422, "That file has no readable text...") for whitespace-only or too-short text files, and `not_a_pdf` (422, "That file isn't a valid PDF...") for non-PDF bytes uploaded with a `.pdf` name. Image-only stays for real PDFs. | `backend/app/tender/ingest.py`, `backend/app/routes/tender.py` (passes filename) |

## Tests added
- Backend `backend/tests/test_tender_t397.py` (5 tests): B-6, B-9, B-12 x3.
- Frontend: `tender.test.tsx` (4 new: B-3, B-6, B-7, B-10; 2 existing assertions updated for the new B-3 wording), `auth.test.tsx` (2 new: B-9, B-11), `App.test.tsx` (B-11 assertion added to the expired-session test).
- Note: B-10 test passes with or without the guard because the busy prop also disables the button after the first click; the guard is belt and braces for the same-tick double click.

## Test commands and results (final tree)
- Backend: `cd backend && .venv/bin/python -m pytest -q` -> 13575 collected; 13484 passed, 60 skipped, 31 xfailed, 0 failed (progress lines only; no summary line is printed by the project's pytest config).
- Frontend: `cd frontend && npx vitest run` -> 10 files, 322 passed (was 203/7 files per README; counts there are stale).
- `npx tsc -b` -> clean; `npm run build` -> built OK.
- Setup used: local Postgres 16, role `studio`, database `starter_test`.

## For the reviewer
- `/login?reason=session-ended` is the only new URL contract; `safeNext()` is untouched.
- `parse_upload` gained an optional `filename` kwarg; the demo seed does not pass it.
- A docx/other non-PDF file named `.pdf` now also reports "isn't a valid PDF" (the tender path with plain text still reports the existing "tender files must be PDF or Word" message).
