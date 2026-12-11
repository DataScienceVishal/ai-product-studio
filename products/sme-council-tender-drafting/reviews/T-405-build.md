# T-405 build note: T-397 review suggestions S-1 to S-4

Branch `p/sme-council-tender-drafting/T-405` (from main). Not merged.

## What changed
- S-1: `frontend/src/pages/tender.tsx` `failedTaskText`: "took too long" wording now only for `timeout` and `ai_unavailable`; `internal` says "something went wrong on our side. Please try again; if it keeps happening, contact support." `backend/app/tender/runner.py` `run_one`: a `TimeoutError` (same class as asyncio's on 3.11+) is stored as `timeout`; other crashes stay `internal`.
- S-2: `confirmAll` uses a `useRef` in-flight flag, reset in `finally`. The `confirming` state only drives the button's busy look.
- S-3/S-4: `frontend/src/api.ts` `apiErrorMessage` prefixes the field label to raw validator text ("Search: Field required"); finished server sentences pass through; with no label it says "Some fields need fixing." `backend/app/errors.py` gains `field_label()` (humanizes unknown paths, "items.0.text" -> "Item text") and the label `q` -> "Search".
- README test counts updated (`app/README.md`).

## Tests added
- vitest: B-3 split (timeout/ai_unavailable vs internal), same-tick double click (fails without the ref; verified by reverting), guard resets after a failed confirm, 4 `apiErrorMessage` cases in `api.test.ts`.
- pytest: runner TimeoutError -> `timeout`, other crash -> `internal` (`test_tender_ai.py`); `field_label` and the evidence-search 422 naming "Search" (`test_tender_t397.py`).

## Results on the final tree
- Frontend: `cd app/frontend && npx vitest run` -> 12 files, 341 passed. `npm run build` OK, `npx tsc --noEmit` clean.
- Backend (local Postgres 16): `cd app/backend && .venv/bin/python -m pytest` -> 13561 passed, 65 skipped, 31 xfailed in 14m18s, exit 0.
