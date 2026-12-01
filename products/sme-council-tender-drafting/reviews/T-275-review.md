# Review: p/sme-council-tender-drafting/T-275

Reviewer run, 2026-12-01. Diff: `git diff main...p/sme-council-tender-drafting/T-275` (3 commits, branch 0 behind main).

**Verdict: PASS**

## Summary

T-274's review suggestions, all done:

1. **Draft endpoint label tests.** `test_tender_export.py` now checks `GET /api/requirements/{id}/draft` -> `requirement.source_page_label == "page"` while sources are PDF. Before, it was only checked in the Word state. There is also a new test, `test_mixed_pdf_and_word_sources_are_each_labelled_by_their_own_kind`. It sets the tender document and the evidence documents to different `page_mode`s, in both orders. It then checks that requirements, the draft endpoint, `/api/evidence/passages` and requirement evidence search each use the label of their own document.
2. **Frontend fallback.** Both ternaries in `tender.tsx` (lines 387 and 673) are now `=== "page" ? "page" : "section"`. A missing or unknown label now shows "section". This matches the backend rule in `app/tender/labels.py` ("pdf_page is a page, anything else is a section"). No other label ternaries are left in `src/` (grep for `page_label` outside tests).
3. **Ingest test is location-independent.** The `startswith("/tmp")` check is gone. The test now asserts `cmd[2] == ingest.WORKER`, that no argv element contains `tender-parse`, and that no argument after the script is an absolute path. The exact-argv assert that was already there (`cmd[3:] == ["pdf","60","20000","1500000"]`) still pins the shape. The guarantee is the same ("no upload path in argv") and it holds wherever the repo is checked out.

The one fixture change (the default passage fixture now carries `page_label: "page"`) is needed because the fallback flipped. Without it, the existing PDF-style default fixture would render as "section". The change is correct.

## Evidence

- Backend, scratchpad venv built from `requirements-dev.txt`: `pytest tests/test_tender_export.py tests/test_tender_ingest.py` gave **120 passed** in 55s.
- Frontend: `npm ci && npx vitest run` gave **7 files, 268 passed**. `npx tsc --noEmit` exited 0.
- Backend changes are test-only, so I did not re-run the full 3525-test suite. Nothing else can regress.

### Mutation checks: do the tests guard the behaviour?

Each check was applied by hand, the test was run, then the file was restored. The worktree ends clean.

| Mutation | Result |
|---|---|
| `routes/tender.py:533` draft endpoint calls `req_out(req)` with no `source_modes`, so the label is always "section" | `..._carry_the_label` FAILED (new PDF-only assert) and `test_mixed_...` FAILED. Before this branch, this bug would have passed. |
| `tender.tsx:387` reverted to the old `=== "section" ? ... : "page"` | 1 failed: "quotes a requirement source as a section when source_page_label is missing (T-275)" |
| `tender.tsx:673` reverted to the old fallback | 1 failed: "falls back to section, not page, when page_label is missing (T-275)" |

The mixed test also asserts `want_req != want_ev` on each pass. If the swap ever stopped meaning anything, the test would fail instead of passing quietly.

## Critical issues

None.

## Suggestions (non-blocking)

- `tender.test.tsx` checklist test: `req({ source_page_label: undefined })` is the same as the default `req()` (the fixture has no label). That is fine and documents intent. If `req()` ever gains a default label, the explicit `undefined` keeps the test honest. Keep it.
- `test_tender_ingest.py`: the `"tender-parse" not in str(a)` check now covers `cmd[0]` (the interpreter path) and `cmd[2]` (the worker path). That is harmless unless a checkout or venv path ever contains "tender-parse". It could be limited to `cmd[3:]` to be fully location-independent, but this is very minor.
- The mixed test changes `page_mode` on every `SourceDocument` in the DB. That is safe here because the fixture DB is per-test. Just note it if fixtures are ever shared.

## Security / performance

No new endpoints or queries. The UI change only alters a display string (it is not rendered as HTML). Nothing to flag.
