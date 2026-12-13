# T-393b build: review follow-ups (frontend labels, owner-only button, notice, test import)

Branch `p/sme-council-tender-drafting/T-393b`. Fixes review findings 1-3 and nit 5 of reviews/T-393-review.md.

## Changes
- `draftModelLabel`: `scripted*` gives "Recorded sample draft: written by an offline scripted stand-in, not by live AI."; `fake` gives "Offline stand-in draft: not written by live AI."; live models unchanged.
- `SampleDataAction` returns null unless `me` is a known owner (`!me || role !== "owner"`).
- `SampleDataAction` has a new `onStart` callback; the Evidence page passes it to clear `notice`.
- `tests/test_tender_demo_seed.py`: plain `import app.routes.tender as rt`.
- vitest: updated the `draftModelLabel` test (exact strings); added "hides the sample button until the user is known to be an owner" and "clears the upload notice when sample data is loaded". With the tender.tsx change stashed, the three tests fail; with it they pass.

## Commands and results
- `cd app/frontend && npx tsc --noEmit`: clean.
- `cd app/frontend && npx vitest run`: 14 files, 459 passed (was 457).
- `cd app/backend && TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/tender_test .venv/bin/python -m pytest tests/test_tender_demo_seed.py`: 15 passed.
- Full backend suite not run: only one backend test file changed (an import line).
