# Review: p/sme-council-tender-drafting/T-251 (0c1b0f31)

Reviewer, 2026-11-30. Scope: fixes for T-248 security findings M2, L2 and L4. Diff `origin/main...0c1b0f31`, 8 files, +311/-31.

**Verdict: CHANGES** (one Major correctness regression; everything else is sound).

## Tests

`env -u AZURE_OPENAI_ENDPOINT -u AZURE_OPENAI_API_KEY pytest -q -o addopts=""` in `app/backend`:
`2356 passed, 1 skipped, 2 xfailed, 1 warning in 333.28s`.

## Summary of what is right

- **The caps come before storage on every path.** The worker refuses `page_too_dense` and `file_too_dense` before it prints any output (parse_worker.py:106 for PDF, :212-214 for DOCX and txt). The daily character quota (routes/tender.py:178-183) and the evidence-library cap (:184-185, :210-220) run under `pg_advisory_xact_lock` (:167) and before any insert. Deleted documents still count towards the daily quota, so deleting and re-uploading does not get round it.
- **Dense-PDF test uses the real worker.** `test_dense_pdf_is_refused_through_the_real_worker` posts a file under 5 KB with 400k characters through the HTTP route. Nothing is monkeypatched, so `Popen` and the worker script really run. The `dense_pdf(10_000)` control shows that a page under the cap is still accepted.
- **Per-tenant slot.** The tenant is added under `_tenant_lock` *before* the `try` (ingest.py:160-164), so a same-tenant `busy` refusal never removes another request's entry. Removal happens in `finally` (:172-175) and covers the `Refused("busy")` from the slot timeout, worker exceptions and timeouts. The global slot has its own nested `try/finally`. No leaks found.
- **Popen path** (ingest.py:116-150):
  - `stderr=DEVNULL` and `stdin=DEVNULL`, and only one pipe is read, so it cannot deadlock.
  - `env={}` is kept, and the test still checks it.
  - On every exit (normal, oversize, exception or timer), `finally` cancels the timer, kills the worker if it is still alive and `wait()`s, so no zombies are left. `Popen.kill` after the process has been reaped is a no-op (it polls first).
  - At the wall-clock limit the timer kills the worker, `read` returns EOF and `TimeoutExpired` is raised. The new tests use real subprocesses (sleeper and flooder).
  - Peak parent memory is about 2 x 40 MB (the chunks plus the join). That is acceptable.
- **check_zip** refuses duplicate names and reads each entry by `ZipInfo` (parse_worker.py:128-135). The test covers a clean copy followed by a DTD copy.
- **Refusals** use the existing `{error, message}` AppError shape with plain-English messages. The 413, 422 and 429 codes are consistent with `too_large`, `page_limit` and the pack-size check.
- **Docs** in DESIGN.md, app/SECURITY.md and app/DATA.md match the code. The separate-uid/no-network sandbox is honestly listed as not done and deferred to the deploy task.

## Critical issues

### C1 (Major): the per-page cap refuses normal DOCX and txt files, because their "pages" are not printed pages
- **Where:** parse_worker.py:212-214 applies `CharBudget.add` (page limit 20,000) to every DOCX and txt "page". In `docx_break` mode a "page" is everything between explicit page breaks (parse_worker.py:171-181, 191-193). In `docx_block` and txt mode, `blocks()` (:52-66) only splits *between* paragraphs, and a txt paragraph is only ended by a blank line (:77).
- **Evidence (real worker, `python -I parse_worker.py <kind> <file> 60 20000 1500000`):**
  - An ITT DOCX with a title, a cover page ending in one page break, then 300 ordinary requirement paragraphs (about 55k characters, roughly 10 printed pages) gives `{"ok": false, "code": "page_too_dense"}`.
  - A 31 KB evidence `.txt` of 300 lines, single newlines, no blank lines, gives `{"ok": false, "code": "page_too_dense"}`.
  - Both were accepted on main. The 12 demo packs still pass, because they have a page break on every page (largest "page" 3,930 characters). Real council ITTs often have a cover break and then no further hard breaks. Text exports with single line breaks are common.
- **Why it matters:**
  - The main path (tender-pack upload) refuses legitimate customer documents with a message that tells the user the file is abnormal.
  - That is a demo-breaking false refusal, not a security trade-off. M2's storage risk is already bounded by the file cap.
- **Fix:**
  - Apply the per-page cap only to `pdf_page` mode, where a page is physical. That is the M2 vector.
  - For DOCX and txt, rely on `file_too_dense` (1.5 M) and split oversized logical pages instead of refusing them. For example, run any `docx_break` page over the cap through `blocks()`, and in `parse_txt` fall back to splitting on single newlines, or on sentence or word boundaries, when one paragraph exceeds BLOCK_WORDS.
  - Change `test_text_file_with_a_huge_paragraph_is_page_too_dense` to expect a 201 with more than one page. Add regression tests for the two files above: a cover break plus 300 paragraphs, and 300 single-newline lines.

## Suggestions (non-blocking)

1. **S1:** `_check_evidence_library`'s byte check could also run before the parse (routes/tender.py:155, next to `_check_pack_size`), so that a full library does not spend a parse slot. Keep the recheck under the lock.
2. **S2:** the per-page cap is checked after `page.extract_text()` returns, so a single dense page still costs up to `RLIMIT_CPU` (15 s) of CPU. That is acceptable, but note it in SECURITY.md: the cap bounds storage, while CPU time is bounded by RLIMIT_CPU.
3. **S3:** `_tenants_parsing` and `_slots` are per process. If the container ever runs more than one uvicorn worker, "one parse per tenant" becomes one per tenant per process. Add a one-line note next to `parse_workers` in config.py.
4. **S4:** the evidence-character query (routes/tender.py:215-219) sums `document_pages` for the tenant on every evidence upload. That is fine at the 10M cap. If uploads grow, store `char_count` on `source_documents` instead.
5. **S5:** a same-tenant `busy` refusal says "Another file is being read right now". That is accurate, but "One of your files is still being read" would be clearer.
