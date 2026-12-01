# T-274 review (T-272 leftovers: S3-S6, re-review suggestions)

Verdict: PASS

Branch `p/sme-council-tender-drafting/T-274`, head `8d20c9ba2053c37fc08e25b5908c44b66dd923cd` (code commit `cf915c33`; the head commit adds only the build note).
Scope: `git diff main...8d20c9ba` (10 files, +125/-26). Reviewed in separate git worktrees, not the main checkout.

## Summary

All four T-272 leftovers and both re-review suggestions are done, and the change is small and contained.

- **S3 (one None rule).** `app/tender/labels.py: page_label()` returns "page" only for `pdf_page`, and "section" for everything else, including None and unknown modes. `export.location_label` (Word export) and `GET /api/evidence/passages` both call it. Before this, `location_label(None, ...)` gave the bare "page" style; now it gives "section N", the same as the passages route.
- **S6 (every surface).** `/api/evidence/search` and `/api/requirements/{id}/evidence` results now carry `page_label`. `req_out` carries `source_page_label` on list, add, edit and draft. The checklist quote renders "(page N)" or "(section N)". I checked every surface by grep: passages, search, requirement evidence, requirement source quote, Word export and the frontend (ReqRow and the passage panel). All of them now take the label from the same helper or from a field the helper fills. No other backend route serialises `source_page`.
- **S4.** The fd test now asserts the readable fd set is exactly {0,1,2}. The build note says the real-uid setpriv probe is the evidence for the uid switch.
- **S5.** SECURITY.md now says the fallback is read-write.
- **Re-review suggestions.** The dumpable probe asserts `PR_GET_DUMPABLE == 0`, and the dead probe lines are removed.

## Evidence

**Backend suite** on `8d20c9ba`, with the model keys unset (`AZURE_OPENAI_*` removed from the environment), local Postgres 16 already running, and the command from the build note (`python -m pytest -o addopts= -q -p no:cacheprovider -rsx tests`):
- Worktree under `/tmp/...`: **3523 passed, 1 failed, 1 skipped (`test_spa.py:166`), 8 xfailed** in 559 s.
- The one failure, `test_tender_ingest.py:165 test_worker_gets_empty_environment_and_no_path_to_the_upload`, comes from my environment, not from the branch. The test asserts that no worker argv starts with `/tmp`, and in a checkout under `/tmp` the worker script path itself starts with `/tmp`. The line is unchanged from main. Re-run from a worktree at `/home/user/t274-review-wt`, same SHA: that test **passes**, and `tests/test_tender_ingest.py tests/test_tender_export.py` = **119 passed**. Net: **3524 passed, 1 skipped, 8 xfailed, 0 failed**, which matches the builder.

**Frontend** (same SHA): `npx tsc -b` is clean, and `npx vitest run` gives **266 passed (266)**, 7 files.

**Do the new tests fail without the fixes?** I mutated a worktree of `8d20c9ba` once per row and reverted after each run:

| Mutation | Test | Result |
|---|---|---|
| `/evidence/search` `page_label` hard-coded "section" | `test_search_and_requirement_evidence_and_source_quote_carry_the_label` | fails |
| `/requirements/{id}/evidence` `page_label` hard-coded "section" | same | fails |
| `req_out` `source_page_label` hard-coded "page" | same | fails |
| `location_label` back to `page_mode in (None, "pdf_page")` | `test_one_none_rule_for_the_label_helper_and_location_label` | fails (`'4' == 'section 4'`) |
| `Popen(..., pass_fds=(open /dev/null,))` | `test_worker_process_sees_no_upload_path` | fails (`{'0','1','13','2'}`) |
| `make_undumpable()` returns at once, run as root | `test_worker_is_not_dumpable_while_it_reads_the_upload` | fails (this closes the root-blind gap from the T-272 re-review) |
| ReqRow back to a fixed "(page N)" | vitest "quotes a PDF requirement source as a page..." | fails |
| `get_draft` calls `req_out(req)` without modes | backend label test | **passes** (see S1) |

**Security.** `ingest.py` and `parse_worker.py` are unchanged on this branch. Only tests and one SECURITY.md sentence touch the sandbox, so there is no regression in the worker sandbox (env={}, close_fds, stdin-only input, uid switch, undumpable). `source_modes` filters by `tenant_id` and `id IN (...)`, so it cannot read another tenant's document mode, even for a `source_document_id` from another tenant. The new fields are fixed strings ("page"/"section"), so they add no XSS surface.

**Query cost.** Search adds `d.page_mode` to a join the query already had, so there is no extra query. `source_modes` adds one primary-key `IN` query per list, add, edit or draft response, and none when no requirement has a source document. There is no N+1, and there are no AI calls.

## Critical issues

None.

## Suggestions (not blocking)

- **S1. One label assertion is weak.** `tests/test_tender_export.py:211-212` asserts the draft endpoint's `source_page_label` only in the "section" state. "section" is also the fallback when no modes are passed, so `get_draft` without `source_modes` still passes (mutation above). Assert the draft endpoint in the `pdf_page` state too. The add and PATCH responses are not asserted at all. Every document in the test is also set to the same mode, so a `source_modes` keyed on the wrong document (for example an evidence document) would not be caught. Add a mixed case: tender document `pdf_page`, evidence document `docx_block`.
- **S2. The frontend fallback is the opposite of the rule.** `frontend/src/pages/tender.tsx:387` and `:673` render "page" when the label is missing (`=== "section" ? "section" : "page"`). The backend rule is "only pdf_page is a page". The backend always sends the field, so this cannot happen today. Still, write `=== "page" ? "page" : "section"`, or make the field required in the `Req` and `Passage` types, so the two sides cannot disagree.
- **S3. One test depends on where the checkout lives.** `tests/test_tender_ingest.py:165`, `not str(a).startswith("/tmp")`, fails whenever the repo sits under `/tmp`. This is older than the branch. Assert `seen["cmd"][2] == ingest.WORKER` and no `tender-parse` in argv instead.
- **S4. Cosmetic.** `req_out` puts `source_page_label` first in the dict, and the line runs past the file's usual width. Put it next to `source_page`.
