# T-272 build (T-267 follow-ups)

Branch `p/sme-council-tender-drafting/T-272`, from origin/main. Not merged.

## What changed

1. **No path to the upload (T-267 review finding 2(c) and finding 3).** `ingest.run_worker` now writes the bytes to an anonymous
   file (`tempfile.TemporaryFile`: O_TMPFILE on Linux, 0600, no name in /tmp), reopens it read-only via `/proc/self/fd/N`
   (falls back to the same descriptor if /proc is missing), and passes it as the worker's stdin. The worker
   (`parse_worker.py`) reads `sys.stdin.buffer`; argv is now `kind max_pages max_page_chars max_file_chars` (no path); cwd is `/`.
   `parse_pdf`, `parse_docx`, `check_zip` and `parse_txt` take file objects. `_share_with_worker`, the temp directory, chown and
   chmod are gone. The uid switch is still `Popen(user=, group=, extra_groups=[])`, so only CAP_SETUID and CAP_SETGID are needed.
   The failure log line names CAP_SETUID and CAP_SETGID, not CAP_CHOWN. Creating the file failing (OSError) is `parse_failed`.
   Unchanged: env `{}`, timeouts, output cap, page and char limits, rlimits, every failure maps to `parse_failed`.
2. **Docs.** SECURITY.md (Worker uid L4 paragraph), DESIGN.md 4.1 (upload input bullet), Dockerfile comment, `worker_ids`
   docstring and the worker module docstring.
3. **"section N" label.** `GET /api/evidence/passages` returns `page_label` ("page" for `pdf_page`, otherwise "section");
   the draft screen shows "quality.txt, section 2-3" or "policy.pdf, page 2"; the Word export appendix uses
   `export.location_label` ("3" for a PDF, "section 3" for Word and text) and the column header is now "Page or section".
   `Rows` gained a defaulted `page_modes` field.

## Tests

- Full backend suite (Python 3.11 venv, local Postgres 16, AZURE_OPENAI_*, OPENAI_API_KEY, ANTHROPIC_API_KEY unset):
  `python -m pytest -o addopts= -q -p no:cacheprovider -rsx tests` = **3520 passed, 1 skipped, 8 xfailed, 0 failed** (518.8 s).
  Baseline was about 3513/1/8/0. The three old temp-upload tests were replaced.
- New or replaced backend tests: `test_upload_has_no_path_while_the_worker_runs` (descriptor is 0600, nlink 0, read-only,
  offset 0, nothing new in the temp dir, no chown or chmod, no path in argv),
  `test_worker_process_sees_no_upload_path` (a stand-in worker reports its own argv, cwd and open fds), parse works for
  pdf, docx and txt (parametrized), `test_worker_uid_needs_no_chown`, `test_uid_switch_refused_names_setuid_not_chown`,
  `test_input_file_creation_failure_is_parse_failed`, `test_location_label_...`, `test_export_and_passages_label_a_pdf_source_as_a_page`;
  the export test now expects "section 1" for the text-file evidence.
- Frontend: `npx tsc -b` clean; `npx vitest run` **265 passed (265)**, including two new tests (section and page labels).
  `vite build` not run, so the one skipped backend test (`test_spa.py`, frontend not built) is unchanged.

## Real-uid probe (root, setpriv, PARSE_WORKER_UID=10002)

- Full caps: txt, pdf and docx parse ok.
- `setpriv --bounding-set=-all,+setuid,+setgid` (CapEff 0xc0): txt, pdf, docx all parse ok. A stand-in worker printed uid 10002,
  gid 10002, no supplementary groups, stdin 123 bytes, cwd `/`, and `access(W_OK)` on its stdin false (read-only).
- Only CAP_SETGID (no CAP_SETUID): `Popen` raises PermissionError, the parse returns `parse_failed` (fails closed, no app-uid run).

## Left out

- The requirement source quote on the pack page ("(page N)", `tender.tsx` ~387, from `source_page` on tender documents) still says
  page: `req_out` has no document and the tender document's page_mode would need a join. Tender documents are mostly PDF.
- `GET /evidence/search` and `/requirements/{id}/evidence` results still carry only `page_from/page_to` (no `page_label`); no
  screen renders them as "page" text today.
- `SourceDocument.page_mode` comment lists `docx_block` but txt stores `text_block`; the label rule is "not pdf_page", so it holds.
- Not tested on Azure or with a container launcher (deploy task).

## Fix round 1 (review C1, S1, S2)

- `parse_worker.make_undumpable()` (ctypes prctl PR_SET_DUMPABLE 0) runs first in the worker's try block, before stdin is read.
  On Linux a refusal raises, so the parse is `parse_failed`; on a platform without prctl (not Linux) it is skipped.
- SECURITY.md L4 paragraph now says what is and is not closed (with no uid switch the worker still shares the app's uid and can read
  the app's own /proc files; the read-only reopen is read-write when /proc is missing). SECURITY.md:1163 and DESIGN.md:85-86 now say
  "section N" and list `text_block`.
- Two-concurrent-parse probe (a holder worker reading the upload; a sibling worker scanning it, same uid 10002):
  uid switch, no dumpable fix: /proc/<pid>/mem READ-SECRET, fd/0 EACCES. With the fix: mem EACCES, fd/0 EACCES.
  No uid switch (both as 10002): without the fix mem READ-SECRET and fd/0 OPEN; with the fix both EACCES.
- New tests: `test_worker_is_not_dumpable_while_it_reads_the_upload`, `test_worker_main_calls_make_undumpable_first_and_fails_closed`.
- Full backend suite on head 8c5d32b8: 3522 passed, 1 skipped, 8 xfailed, 0 failed (504 s).
- Not done: S3 to S5 suggestions beyond the doc wording (location_label None rule, exact fd-set assert).
