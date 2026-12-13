# T-459 build note (T-458 review suggestions 1-4)

Branch `p/sme-council-tender-drafting/T-459`. No production behaviour change: only the fake AI (`scripted_ai.py`), tests and an e2e.

## Changes
1. `app/tests/e2e/tender_flagfirst.cjs`: answer 2 now keeps its drafted sentence and gets the flagged one added in front, so Rewrite runs on a multi-sentence answer. The rewrite ends `... apprenticeships. [E-2]` (cite after the full stop). Asserts only the added sentence is flagged, and the saved answer is the rewrite plus the untouched drafted sentence. Re-check and sign-off follow as before.
2. `app/backend/app/tender/scripted_ai.py` `_sentences`: no longer splits after abbreviations. New `_joins_abbrev` reuses the real path's rules (`planclaims._joins` from T-373 C1, `draft._EXAMPLE`/`draft._ABBREV`; lazy import to avoid a cycle). `Ltd.`/`Plc.` etc. join only when the next piece starts lower-case (as `draft.split_sentences`), so "We trade as Foo Ltd. We employ ..." still splits.
3. Test pins `A [E-1]. [E-2] B.` gives A both ids (`cite.LEAD` rule).
4. `app/frontend/src/pages/tender.t459.test.tsx` (3 tests): PackPage, ChecklistPage, CoveragePage rendered with `?id=A` then `?id=B`; asserts a fetch for B and that A's data is gone while B loads. Mutation-checked: with `key={id}` removed all 3 fail.
5. `app/backend/tests/test_scripted_claimcheck_t458.py` rewritten (7 tests) to drive `ScriptedFakeAI().complete()` with a ClaimcheckOutput schema and DATA blocks; no private helper imports.

## Environment (fresh session)
`service postgresql start`; as postgres: `create role studio superuser login password 'studio'; create database tender_test; create database tender_e2e`. `cd app/backend && python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt pytest-xdist` (Python 3.13 here). `cd app/frontend && npm ci`; `cd app/tests/e2e && npm ci && npx playwright install --with-deps chromium`.

## Tests
- Backend full: `cd app/backend && TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/tender_test .venv/bin/python -m pytest -q -p no:cacheprovider -n 3`: 13746 passed, 72 skipped, 31 xfailed, 0 failed/error (counted from progress dots; -q prints no summary).
- `tests/test_scripted_claimcheck_t458.py`: 7 passed.
- Frontend: `npx tsc --noEmit` clean; `npx vitest run` 14 files, 452 passed; `npm run build` ok.
- E2E: `E2E_ONLY=tender_flagfirst E2E_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/tender_e2e bash scripts/e2e.sh` -> `E2E PASS: tender flag-first review: remove, rewrite, re-check, sign-off`.
