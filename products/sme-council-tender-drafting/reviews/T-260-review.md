# Review: p/sme-council-tender-drafting/T-260 (c457675b)

Reviewer: reviewer agent, 2026-11-30. Diff: `git diff origin/main...c457675b` (base 815abc2b), 6 files, +155/-14.

**Verdict: CHANGES** (two small items, both under an hour: B1 and B2 below).

## Summary

T-260 handles the three non-blocking notes from the T-251 re-review:

1. **Word and text page counting.** DOCX and text files are now counted as `ceil(chars / 4000)` pages for the 60-page cap and the 300-page daily quota. An explicit page break still counts as one page, and a stretch between breaks that is over 10k characters counts by characters. The stored `page_count` is this figure. Stored pieces are capped at `max_pages * 5`.
2. **Retry-After** on the ingest 503s: `busy` gets 5 s and `tenant_busy` gets 30 s.
3. **Optional parse-worker uid** (`PARSE_WORKER_UID` / `PARSE_WORKER_GID`). It uses `Popen(user=, group=, extra_groups=[])`, the Dockerfile adds uid 10002 `parser`, and SECURITY.md has a note.

The core logic is right. I checked that the caps and quota cannot be bypassed by running the worker directly on hand-made files (results below). The PDF per-page density cap (20k), the file cap (1.5M), the daily character cap (3M) and the tenant evidence caps are unchanged. The daily character cap and the evidence caps are still computed in the app from the returned text, not from figures the worker reports. The transient `q` key never reaches storage or the API. Retry-After is correct and tested.

Two things block the merge:
- **B1:** the invalid-config path does not fail the way the docs say.
- **B2:** the new `docx_break` quota and piece-bound logic, which is the security-relevant part of change 1, has no tests.

## Evidence

### Suite (scratchpad venv, Python 3.11, local Postgres 5432)

`2479 passed, 1 skipped (test_spa.py:166, frontend not built), 2 xfailed, 0 failed`. I counted these from the progress markers, because `addopts = "-q"` plus `-q` hides the summary line. This matches the builder's figures.


### Worker probes

I ran `parse_worker.py` directly with `max_pages=60`, `max_page_chars=20000` and `max_file_chars=1500000`. The text was random words, because repetitive text trips `zip_bomb`.

| Input | Result |
|---|---|
| 61 page breaks, 1 char each | `too_many_pages` |
| DOCX, no breaks, 100 x 2,300 chars (230k) | `docx_block`, quota 58, 100 pieces, OK |
| DOCX, no breaks, 105 x 2,300 chars (~241k) | `too_many_pages` |
| text, 100 x 2,300 chars | `text_block`, quota 58, OK |
| text, 2,000 one-char paragraphs | quota 2, 5 pieces |
| text, 100 x 9,000-char no-space words (900k) | `too_many_pages` |
| 1 break; a 200k stretch of one-letter words, then "x" | `docx_break`, quota 51, **251 pieces** (`n/800` blocks, which is about 5 x q, so the piece bound is just right) |
| 50 tiny break-pages + a 40k stretch | `too_many_pages` (50 + 10 + leftover > 60) |
| **60 break-pages x 9,990 chars (~600k)** | `docx_break`, **quota 60, OK** (see S1) |
| 59 x 9,990 + 1 x 3,990 | quota 60, OK |

In every successful result, `q_leak` was False: no stored page dict carries `q`.

### Fail-closed probes

- **Non-root caller.** `setpriv --reuid 65534 ... Popen(['/bin/true'], user=10002, group=10002, extra_groups=[])` raised `PermissionError [Errno 1]`. That is an `OSError`, so `run_worker` catches it at ingest.py:132 and returns `parse_failed`. Fail-closed is confirmed for the "switch refused" case.
- **Root caller.** As root, `run_worker` with `PARSE_WORKER_UID=10002` really switched uid. The worker could not read the script under my 0700 scratchpad, so it returned `parse_failed`, whereas the same call without the variable succeeded. So the switch takes effect; it is not ignored.
- **Invalid config.** `PARSE_WORKER_UID=nope` makes `run_worker` **raise `ValueError: Group ID cannot be negative, got -1`** (see B1).

## Critical issues

### B1. An invalid `PARSE_WORKER_UID` raises out of `run_worker` and becomes a 500, not `parse_failed`

**Where:** `app/backend/app/tender/ingest.py:113` returns `(-1, -1)`, and `:132` catches only `OSError`.

**What happens:** `subprocess.Popen` checks for a negative uid or gid with `ValueError` before it forks. `run_worker` is documented as "Never raises for a bad document", and `worker_ids`' docstring, the log line ("parses will fail") and SECURITY.md all promise `parse_failed`. In fact every upload becomes an unhandled exception and a 500.

The same thing happens with `PARSE_WORKER_UID=-5`. It is still closed, in that nothing runs as the app user, but it is the wrong error path. The test `test_worker_ids_from_environment` only asserts that `(-1, -1)` is returned. Nothing exercises what `run_worker` does with it.

**Fix:** pick one.
- Catch `(OSError, ValueError)` at ingest.py:132.
- Better: have `worker_ids()` return a sentinel that `run_worker` turns straight into `{"ok": False, "code": "parse_failed"}`.
- Best: also validate the setting at startup in `config.py` (a positive integer and not 0), so a misconfigured deploy fails at boot rather than on the first upload.

Add a test that sets `PARSE_WORKER_UID=nope` and asserts that `run_worker(...) == {"ok": False, "code": "parse_failed"}`.

### B2. No tests for the new `docx_break` quota or the `max_pages * 5` piece bound

**Where:** `app/backend/app/tender/parse_worker.py:217-223` and `:244-258`.

**What is missing:** the three new tests cover DOCX with no breaks, the 60-page cap in character terms, and the stored `page_count` for text. Nothing tests:
- (a) that a page-break DOCX counts one page per break-piece;
- (b) that a stretch over 10k between breaks counts `ceil(n/4000)` on its first block only;
- (c) the `len(pages) > max_pages * MAX_PIECES_FACTOR` refusal, which is the only thing bounding `document_pages` rows for the "many short-word blocks" case (probe: 251 pieces at quota 51);
- (d) that `q` is removed before output.

The engineering playbook says tests come with the code, and these are security bounds.

**Fix:** add worker-level tests, which are fast and need no HTTP:
- 61 tiny break-pages gives `too_many_pages`.
- 1 break plus a stretch of about 24k chars gives quota `1 + 6`, with no `q` in any returned page.
- A file whose pieces exceed `max_pages * 5` while its quota is within the cap gives `too_many_pages`. For example, use `max_pages=2` and a 6k stretch of one-letter words.
- A mixed page-break and stretch file through the upload route stores `page_count == quota`.

## Suggestions (non-blocking)

**S1. Page breaks are 2.5x more lenient than the character count.**
- A break-piece of up to 10k characters counts as 1 page, so 60 breaks can carry about 600k characters (probe above). The same text without breaks is refused at about 240k.
- No cap is bypassed. The 1.5M file cap and the 3M/day character cap still apply, and a PDF already allows 20k per page. It was also the same on main.
- But it is inconsistent with "Word and text count by characters". Consider `q = max(1, ceil(n / CHARS_PER_PAGE))` for every break-piece, which makes a dense break-page count as 2 or 3. Then update the SECURITY.md wording.

**S2. Clamp the worker-reported quota in the app (defence in depth).**
- `_quota` (ingest.py:216) trusts `quota_pages` from the worker, which is the process that parses hostile input.
- A worker that has been compromised could report 1 and dodge the page quota. The character caps still hold, and forging `len(pages)` was already possible on main, so this is not a regression.
- Cheap fix: for non-PDF files, use `max(reported, ceil(chars / SPLIT_CHARS))`, which is a lower bound that always holds. Also re-check `quota <= max_pages` and `len(pages) <= max_pages * 5` in `parse_upload`.

**S3. `page_count` and cited "page N" now disagree for Word and text.**
- The document list shows "18 pages" (`page_count`, tender.tsx:289/541).
- Evidence citations show "page 30" (`page_from` is the piece number, tender.tsx:673, export.py:152) for the same DOCX, because a `docx_block` piece is about 400 words.
- Before T-260 these agreed, although neither matched printed pages.
- Options: label DOCX and text references as "section N", or show page counts only for PDFs. Either way, note it in the next frontend task. SECURITY.md's "the same number the user sees" is only half true.

**S4. Deploy advice for the uid switch.**
- The Dockerfile comment and SECURITY.md say to "start the container as root with only CAP_SETUID and CAP_SETGID". The app process then runs as uid 0, which owns the root-owned `/app` code and system files even without `CAP_DAC_OVERRIDE`. An app compromise could rewrite code, and `CAP_SETUID` lets it become any uid. That is a weaker posture than today's appuser.
- When the deploy task enables this, prefer keeping `USER appuser` and granting only the two capabilities through a tiny launcher (for example `setpriv`, or file capabilities on a dedicated helper that only execs the worker), or use a separate worker container.
- Please reword the SECURITY.md note so it does not read as the recommended setup.

**S5. Permissions on the temp file.**
- `os.chmod(tmp, 0o755)` and `os.chmod(path, 0o644)` (ingest.py:125-126) make the upload readable by every uid in the container for the parse window, not just `parser`.
- That is acceptable inside a single-purpose container. A group-based alternative (group `parser`, mode 0o750 and 0o640, `chgrp` to it) needs no extra capability, because the app user can `chgrp` to a group it belongs to. That would require adding appuser to the `parser` group.

**S6. The fail-closed test is skipped as root.**
- `test_worker_runs_under_the_configured_uid_and_fails_closed` skips its fail-closed assertion when `geteuid() == 0`, which is the case in this sandbox, so locally it proved nothing. It does run in non-root CI.
- Make it deterministic: monkeypatch `Popen` to raise `PermissionError` and assert `parse_failed`.

**S7. Character counts are not quite consistent.**
- The stretch `n` (parse_worker.py:217) counts paragraph characters without the `"\n\n"` joins.
- The `docx_block`/text path counts `len(p["text"])`, which includes them.
- The difference is a fraction of a page at most. It is worth one comment, or use the same measure in both places.

## What is right

- PDF counting is unchanged: the physical page count, the early refusal in `parse_pdf`, and the per-page 20k check with `check_page=True`.
- The file cap still runs over every DOCX and text piece, after the quota check.
- `q` is carried only on page-break pieces and the first block of a long stretch, so `sum(p.get("q", 0))` is correct. The pop happens before serialisation.
- `blocks(page)` cannot return an empty list for a non-empty page. Even if it did, the resulting `IndexError` would be caught as `parse_failed`.
- The daily quota sums `page_count` across all documents created in the last day, deleted or not, so deleting a document does not reset the quota.
- Retry-After uses `AppError(headers=)`, and the existing tests assert `"5"` and `"30"`.
- `extra_groups=[]` drops supplementary groups, and `env={}` stays.
- The Dockerfile `parser` user has no home directory and a nologin shell.
