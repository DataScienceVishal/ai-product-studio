# T-393 slice 1: build note

Branch `p/sme-council-tender-drafting/T-393`. Follow-ups to T-381 (reviews/T-381-review.md, reviews/T-394-check.md).

## What changed
1. `TenderPack.is_sample` (Boolean, non-null, default false). Migration `0022` (`app/backend/migrations/versions/20261213_0022_pack_is_sample.py`) adds it and backfills true where `buyer = 'Fictional council (sample data)'`; downgrade drops it. `demo_seed.py` sets `is_sample=True`; `routes/tender.py` reports `"sample": p.is_sample` and the duplicated `SAMPLE_BUYER` constant is removed there (demo_seed keeps it as a display string). `PackIn` has no such field and there is no pack update route, so the API cannot set it.
2. `SampleDataAction` component (frontend `src/pages/tender.tsx`) is shared by the Evidence library and the empty Packs page (`PacksPage` now takes an optional `me`; `App.tsx` passes it). Hidden from non-owners.
3. Draft page shows a small label from `draftModelLabel` (API already returned `model`). Scripted/`fake` drafts read "Recorded sample draft (...): written by an offline scripted stand-in, not by live AI."; live ones "Drafted by model: X."; human edits show nothing.
4. `gtm/LIMITS.md`: new section "The sample pack stops before export".

## Tests added
- `tests/test_migrations.py`: up/down/backfill (old marker true, real and lookalike buyers false, default false for new rows, `alembic check`).
- `tests/test_tender_demo_seed.py`: flag comes from the column; API create/update cannot set it.
- `src/pages/tender.test.tsx`: empty Packs sample button (success, refusal, hidden for non-owner or non-empty), `draftModelLabel`, label rendered on Draft page.

## Commands and results (final tree, no uncommitted changes besides this note)
- Backend full: `cd app/backend && .venv/bin/python -m pytest -q -x -p no:cacheprovider -n 4` (pytest-xdist installed in the venv): exit 0, 13884 passed, 73 skipped, 31 xfailed (counted from progress dots; -q printed no summary line).
- Frontend: `cd app/frontend && npx tsc --noEmit` clean; `npx vitest run`: 457 passed (all files).
- Postgres 16 local, role studio/studio.

## Not done
Real-model recording and recorder page lookup (out of scope). State files untouched.
