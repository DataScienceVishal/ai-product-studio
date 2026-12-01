# T-275 build (T-274 review suggestions S1, S2, S3)

Branch `p/sme-council-tender-drafting/T-275`, from main. Not merged. Offline, no model calls. Code commit `bde28704af97165c63d2d4567e63ce0573756b50`
(the note commit after it adds only this file). Did not touch the claim-check/verifier code (T-273).

## What changed

1. **S1, backend label assertions** (`app/backend/tests/test_tender_export.py`). The existing label test now also asserts
   `GET /api/requirements/{id}/draft` -> `requirement.source_page_label == "page"` in the PDF-only state. New test
   `test_mixed_pdf_and_word_sources_are_each_labelled_by_their_own_kind`: tender documents `pdf_page` with evidence documents `docx_block`,
   then the reverse. Expected values come from `labels.page_label()`; asserts the requirements list, the draft endpoint, `/api/evidence/passages`
   and `/api/requirements/{id}/evidence` each carry the label of their own source kind.
2. **S2, frontend fallback** (`app/frontend/src/pages/tender.tsx`, two places): `=== "page" ? "page" : "section"`, so a missing label reads "section".
   Two new vitests in `tender.test.tsx`: checklist quote with `source_page_label` undefined -> "(section 2)"; draft passage with no `page_label` ->
   "section 2". The shared default passage fixture in the file now sets `page_label: "page"` (it relied on the old "page" fallback).
3. **S3, location independence** (`app/backend/tests/test_tender_ingest.py`). Replaced the `startswith("/tmp")` check with
   `cmd[2] == ingest.WORKER`, no `tender-parse` in any argv item, and no absolute path in `cmd[3:]`. No test input is a path prefix of the checkout now.

## Fail-without-fix evidence

- Backend, draft endpoint: changed `get_draft` to `req_out(req, {})`. `test_search_and_requirement_evidence_and_source_quote_carry_the_label`
  (PDF-only draft assertion) and the mixed test both fail. Restored.
- Backend, wrong source: changed `/api/evidence/passages` to `page_label("pdf_page")` regardless of document. The mixed test fails
  (the old tests pass, so this is the gap S1 described). Restored.
- Frontend: reverted only the two `tender.tsx` expressions to the old form. Both new vitests fail; restored.
- S3: copied `app/backend` to `/tmp/t275copy/backend`. The new test passes there. The old version of the test (from `HEAD~1`) fails there. Copy removed.

## Suites on the final tree

- Backend (venv with requirements-dev, local Postgres 16, model keys unset), from `app/backend`:
  `python -m pytest -o addopts= -q -p no:cacheprovider -rsx tests` = **3525 passed, 1 skipped, 8 xfailed, 0 failed** (571 s). Baseline 3524; +1 new test.
  This ran on the tree before the last commit, which changed only `tender.test.tsx` (no backend file).
- Frontend: `npx tsc -b` clean; `npx vitest run` **268 passed (268)**, 7 files. Baseline 266; +2.

## Risk

Low. One production change, two string expressions in `tender.tsx`; the backend always sends the label, so no behaviour change today.
