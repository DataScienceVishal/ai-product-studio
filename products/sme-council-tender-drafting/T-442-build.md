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

## Review round 1 fixes (reviews/T-442-review.md, CHANGES)
- Critical 1: `tender_regression.cjs` (3 places) and `tender_inputs.cjs` (2) now use `getByLabel(/^Files/)`.
- Medium 2: a `cancelled` ref (set on unmount) is checked before each file and after each await, so leaving the page stops the queue. A 401 stops the queue like a 429 and lists the files not uploaded.
- Medium 3: a 503 `busy` (waits 5 s) or `tenant_busy` (30 s, capped at 10 s) waits and retries that file once; if still busy the queue stops and lists the rest. (The wait is by error code, since ApiError does not carry the Retry-After header; `uploadWait.scale` lets tests skip it.) A client timeout or network error is not retried: only a refusal on that file, the queue goes on.
- Low 4: the green notice now ends "m files were not added (see below)". Low 5: `dragover` and `drop` are prevented at window level only while EvidencePage is mounted (tested). Low 6 and 7 done: drag-enter/leave counter, and the native input is cleared after a drop. Low 9: the timing script now throws if any file was not added.
- Not done: low 8 (aria-describedby and a live "n files chosen" line).

## Results on the final tree
- Backend full suite, `pytest tests -n 3` (Postgres 16 local): exit 0; 13,699 passed, 72 skipped, 31 xfailed, 0 failed (dots counted; the config prints no summary line).
- Frontend: vitest 368 passed in 12 files (11 new T-442 tests); `tsc --noEmit` clean; `vite build` ok. One full run under load showed 1 failing test I did not capture; 3 reruns were 368/368. Possible timing flake in a new test (default 1 s findBy under load).
- Playwright e2e (Chromium from /opt/pw-browsers, fake AI): `E2E_ONLY="tender_regression tender_inputs" bash scripts/e2e.sh` exit 0, all scenarios PASS (F6, U4, U2 x2, F5 x2, U5, F1 and the rest of those two files).
- `tender_first_user_timing` demo mode, DEFAULT limits: step 4 passed: all 32 .md files picked at once, one Upload click, 32 uploaded in 2.0 s machine time, no 429 (this covers the T-444 first item for the upload side). The scenario then FAILED at step 8 (sign-off) with `locator.fill` timeout waiting for `getByLabel(/Source note/i)` in the attestation form (script line 181). That is outside the uploader (the page only shows "Source note:" as plain text, not a labelled field); not changed by T-442, left for T-444.
