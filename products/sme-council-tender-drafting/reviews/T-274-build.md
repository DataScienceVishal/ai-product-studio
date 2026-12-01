# T-274 build (T-272 review follow-ups)

Branch `p/sme-council-tender-drafting/T-274`, from main. Not merged. Offline, no model calls.

Tested tree: code commit `cf915c331b15e1d0d7a450f570885b082e46447b` (the note commit after it adds only this file).

## What changed

1. **One label rule, one helper.** New `app/tender/labels.py: page_label(page_mode)` returns "page" for `pdf_page` and "section" for
   anything else, None and unknown modes included (S3). `export.location_label` and `GET /api/evidence/passages` both call it.
2. **`page_label` on search results.** `/api/evidence/search` and `/api/requirements/{id}/evidence` results carry `page_label`
   (additive). `Hit` has a defaulted `page_mode` filled from the existing `source_documents` join in the candidate query (no extra query).
3. **Requirement source quote.** `req_out` adds `source_page_label` ("page" or "section"), from the requirement's source document page_mode
   (`source_modes`: one query per list, so no N+1). The checklist quote now reads "(page N)" or "(section N)". A requirement with no
   source document gets "section" (the one rule); extraction always sets a document.
   No screen renders the search results, so no frontend change was needed for them; the `Passage` type already had `page_label`.
4. **S4.** `test_worker_process_sees_no_upload_path` now asserts the readable fd set is exactly {0,1,2}, plus at most the listdir fd.
   The real-uid setpriv probe in the T-272 build note (section "Real-uid probe") is the evidence for the uid switch;
   `test_worker_uid_needs_no_chown` strips user/group/extra_groups before the real Popen, so it never runs the switch.
5. **S5.** SECURITY.md: the `/proc`-missing fallback is "read-write in that fallback".
6. **Dumpable probe test.** Asserts `ctypes.CDLL(None).prctl(3,0,0,0,0) == 0` inside the worker; unused `dump`, `ppid_mem`, `self_mem` lines removed.
   Proof it bites: in a scratch worktree with `make_undumpable()` returning at once, run as root, the test fails
   (`assert (True and 1 == 0)`); the worktree was removed.

## New tests

`test_one_none_rule_for_the_label_helper_and_location_label`, `test_search_and_requirement_evidence_and_source_quote_carry_the_label`
(text, pdf and docx modes; list and draft endpoints), vitest "quotes a PDF requirement source as a page and a Word or text one as a section".

## Suites (on cf915c33)

- Backend, model keys unset, local Postgres 16 (role studio, db created by conftest), Python 3.11 venv:
  `python -m pytest -o addopts= -q -p no:cacheprovider -rsx tests` = **3524 passed, 1 skipped, 8 xfailed, 0 failed** (568 s).
  Baseline 3522; +2 new tests.
- Frontend: `npx tsc -b` clean; `npx vitest run` **266 passed (266)** (baseline 265, +1).
