# T-458 build note (T-452 review suggestions)

Branch `p/sme-council-tender-drafting/T-458`.

## Changes
1. `backend/app/tender/draft.py`: new `_confirmed_question_filters(tenant_id, pack_id)`; `confirmed_questions` and `count_undrafted` both use it, so count and draftable cannot drift. Existing t445 agreement tests unchanged and pass.
2. `frontend/src/pages/tender.tsx`: `key={id}` on `PackPageView`, `ChecklistPageView`, `CoveragePageView` (as DraftPageView). No vitest added (rendering these pages needs heavy API mocking; not cheap).
3. Fake AI (`backend/app/tender/scripted_ai.py` only; real `claimcheck.py` untouched): new `_claim_sentences` moves a citation that follows the full stop onto the previous sentence (same rule as `cite.LEAD`); figures have trailing `.`/`,` stripped, so "ISO 9001." no longer fails against "ISO 9001 certification". New test `backend/tests/test_scripted_claimcheck_t458.py` (3 tests). The Rewrite e2e was not extended to multi-sentence answers.

## Tests
- Backend (`/usr/bin/python3 -m pytest -n 3`, DB starter_test): 13741 passed, 73 skipped, 31 xfailed, 0 failed.
- Frontend: `npx vitest run` 13 files, 449 passed; `npx tsc --noEmit` clean.
- E2E full: `PYTHON=/usr/bin/python3 bash scripts/e2e.sh` exit 0, 22 `E2E PASS`, 0 FAIL.
