# T-442 build note: multi-file evidence upload and .md evidence (findings F-3, F-1 of T-385)

## Changes
- `app/frontend/src/pages/tender.tsx` (EvidencePage): file input is `multiple`, accept `.pdf,.docx,.txt,.md`; the card is a drag-and-drop zone (`data-testid="evidence-dropzone"`). Chosen or dropped files are listed as a count; Upload sends them one at a time to the unchanged `POST /api/evidence/documents` with the chosen category. Each file gets a result line (Waiting, Uploading, Added (n passages), or the server message from `errorText(err)`).
- A refusal of one file (duplicate 409, too large 413, unsupported 415, ...) does not stop the others. A 429 stops the queue: the remaining files are marked "Not uploaded" and the alert shows the server message plus how many files were not uploaded. Files whose extension is not pdf/docx/txt/md are refused in the browser without a request.
- Concurrency is 1 on purpose: the server allows one parse per tenant at a time (`tenant_busy`), so 2 at once would cause refusals.
- Single-file behaviour is unchanged (same "Added: n passages..." notice, same alert on refusal).
- Help text (`app.tsx` FAQ) and the empty-library text mention Markdown and many files.
- Backend: NO code change needed for F-1. `ingest.sniff` types by bytes (never by extension), so UTF-8 Markdown already passed as `txt` through the same size, page and char caps and the same parse broker/worker; only the browser `accept` list blocked it. Stored mime stays `text/plain`. Added a regression test.
- Docs: BRIEF.md, SPEC.md, DESIGN.md (4.1 sniffing, R5), TESTPLAN.md C2, gtm/DEMO-SCRIPT.md, reviews/T-385-stopwatch-kit.md. (app/BRIEF.md has no list of types.) `app/tests/e2e/tender_first_user_timing.cjs` no longer copies .md to .txt and now picks all files in one go with one Upload click.

## Decisions
- Tender (RFP) uploads stay PDF and Word only. Evidence-only text (.txt) was already asymmetric by design (R5), and .md follows .txt, so tenders accept neither; `tender.md` is refused with `unsupported_tender_type` (tested).
- Limits (evidence_uploads_per_hour 60, failure bucket, daily caps) untouched.

## Tests
See the end of this file for the counts from the final tree.

## Results on the final tree
- Backend full suite, `pytest tests -n 3` (Postgres 16 local): exit 0; 13,699 passed, 72 skipped, 31 xfailed, 0 failed (counted from the progress dots; the config prints no summary line). New: `test_markdown_accepted_for_evidence_like_txt_and_not_for_tenders`.
- Frontend: vitest 362 passed in 12 files (5 new in "many files at once (T-442)"); `tsc --noEmit` clean; `vite build` ok.
- Not run: the Playwright e2e (`tender_first_user_timing.cjs` was edited but not executed; no browser stack started).
