# T-267 build note (T-260 review leftovers S3, S4, S5, S7, nit)

Branch `p/sme-council-tender-drafting/T-267`. Code head: 86d3db57 (the note commit follows it; the final head SHA is in the hand-off report).

## What changed
- **S5 (private temp upload).** `ingest.run_worker` creates the input with `os.open(..., O_EXCL, 0o600)` (umask-proof) in the 0700 temp dir. With `PARSE_WORKER_UID`, `_share_with_worker` sets the dir to 0711, chowns the file to the worker uid and keeps 0600; only if chown is refused (no CAP_CHOWN) it falls back to 0644. Tests: `test_temp_upload_is_private_while_the_worker_runs` (fails when the open mode is 0644, checked) and `test_temp_upload_with_worker_uid_is_owned_by_it_or_falls_back`.
- **S4 (deploy advice).** SECURITY.md and the Dockerfile comment now recommend keeping `USER appuser` and granting CAP_SETUID/CAP_SETGID via a launcher (`setpriv`, or file caps on a helper) or a separate worker container; root plus two caps is described as the weaker fallback. Docs only, no code change.
- **S3 (page scales).** Kept the two scales on purpose and documented them (DESIGN 4.1, SECURITY.md). Test `test_word_and_text_page_count_is_the_quota_while_citations_use_stored_pieces` pins `page_count == ceil(chars/4000)`, citations numbered by piece 1..N, and N > page_count. Not done: a frontend/export label "section N" for non-PDF citations (frontend task).
- **S7 (char counts).** Already closed in T-260 (worker measures the joined text; test `test_worker_counts_joined_text_at_the_exact_page_boundary`); noted in DESIGN 4.1.
- **Nit (slow boundary test).** The cause was the `p.style` lookup per paragraph in `parse_docx` (about 1 ms each, 2 x 1,200 paragraphs). `parse_worker.parse_docx` now caches the heading decision per `w:pStyle` id. Results are the same, and real DOCX parsing is faster too. The test generator also uses `random.choices`. The boundary test went from 2.8 s to under 1 s with the same 1,200 paragraphs and assertions.

## Risks
- The style cache assumes a paragraph's style depends only on its `w:pStyle` value (true in python-docx; no pStyle means the default style). All 89 ingest tests, including the heading tests, pass.
- The chown path is not tested against a real uid switch (no root-with-caps harness here); the fallback and the call arguments are tested with mocks.

## Suite
Run from the backend dir with the product venv, local Postgres 5432, `AZURE_OPENAI_*` unset, `pytest -o addopts= -q -rsx tests`:
**2551 passed, 1 skipped (test_spa.py:166, frontend not built), 2 xfailed, 0 failed** (584 s).

## Fix round 1 (reviewer CHANGES, review of c4b62cab)
- **Item 1.** `_share_with_worker` no longer chmods after the chown (the file is already 0600); any OSError/ValueError/OverflowError from chmod of the dir or chown is caught, so nothing escapes as a 500.
- **Item 2.** Fail closed: if the chown to `PARSE_WORKER_UID` is refused, `run_worker` returns `parse_failed` (worker never started), logs an operator message naming CAP_CHOWN, and never widens to 0644. SECURITY.md, DESIGN.md, the Dockerfile comment and the `worker_ids` docstring now list CAP_CHOWN as required alongside CAP_SETUID and CAP_SETGID.
- **Tests.** The old fallback test is replaced by `test_temp_upload_fails_closed_when_chown_or_chmod_is_refused` (chown PermissionError gives parse_failed, no 0644 chmod, worker not run, log names CAP_CHOWN; chmod 0o600 PermissionError after chown is not hit). It fails on the old ingest.py (checked).
- **Suite** (final tree, Postgres 16, AZURE_OPENAI_*, OPENAI and ANTHROPIC keys unset, `pytest -o addopts= -q -rsx tests`): **2552 passed, 1 skipped (test_spa.py:166), 2 xfailed, 0 failed** (524 s).
- Head SHA: reported in the hand-off (this note is part of that commit).
