Verdict: CHANGES

# T-267 review (T-260 leftovers S3, S4, S5, S7, slow-test nit)

Branch `p/sme-council-tender-drafting/T-267`, head c4b62cab, diff against origin/main (7 files). Reviewer: opus.

## Summary

The docs (S3, S4, S7), the style cache and the tests are good. The S5 temp-file change has two problems.
First, it raises an uncaught PermissionError (which becomes a 500) when the process has CAP_CHOWN but not CAP_FOWNER.
Second, with the deploy setup the docs describe (root with only CAP_SETUID and CAP_SETGID), the 0644 fallback runs on
every parse, so S5 gives no extra privacy in the one configuration where the uid switch works today. Both fixes are
small. The fallback question is covered in finding 2.

## Evidence

- **Full backend suite** in the worktree at c4b62cab, Python 3.11 venv, local Postgres 16 (`studio` role, `starter_test`
  base DB, per-run DB from conftest), all `AZURE_OPENAI_*`, `OPENAI_API_KEY` and `ANTHROPIC_API_KEY` unset:
  `python -m pytest -o addopts= -q -p no:cacheprovider -rsx tests` gave
  **2551 passed, 1 skipped, 2 xfailed, 0 failed** (536 s). The skip is `test_spa.py:166` (frontend not built). The xfails
  are the two known claimcheck limits (t244 fleet, t246 S13). No new skip or xfail markers.
- **The new tests catch the old code.** In a scratch copy with main's `ingest.py` and `parse_worker.py`, both
  `test_temp_upload_*` tests fail (2 failed). `test_word_and_text_page_count_..._stored_pieces` passes on main, which is
  expected because it pins existing behaviour (S3 is a documentation decision).
- **The speed-up is real.** `test_worker_counts_joined_text_at_the_exact_page_boundary` takes 2.78 s with main's
  `parse_worker.py` and 0.53 s with the branch's (the test generator is the same in both runs, so the gain comes from
  the cache).
- **The cache gives the same results.** A probe document had Title, Heading 1/2 and `add_heading`, Normal, List Bullet,
  a paragraph with a **nonexistent** `w:pStyle` id, and a page break. Main's `parse_docx` and the branch's returned
  identical output (`equal: True`).
- **The real uid path, tested as root on this host** (probe script:
  `PARSE_WORKER_UID=10002 ingest.run_worker("txt", ...)` with a spy on `_run`):
  | capabilities | temp file at worker start | outcome |
  |---|---|---|
  | full root | 0600, owner 10002, dir 0711 | as intended |
  | root, bounding set `setuid,setgid` only (the SECURITY.md deploy) | **0644, owner root**, dir 0711 | fallback taken |
  | root, `setuid,setgid,chown` (no `fowner`) | n/a | **`PermissionError` escapes `run_worker`** |
  (The worker exec itself failed in the probe because the scratch venv is not readable by uid 10002. That comes from the
  host setup, not from the branch.)

## Findings

1. **Medium (bug): `_share_with_worker` can raise, so the upload returns a 500.** `app/backend/app/tender/ingest.py`
   lines 117-125. Once `os.chown(path, uid, gid)` succeeds, the file belongs to the worker uid. A process without
   CAP_FOWNER (for example appuser with CAP_CHOWN, or root with only setuid, setgid and chown) is then refused by
   `os.chmod(path, 0o600)`. The `except` block's `os.chmod(path, 0o644)` is refused for the same reason. Nothing catches
   the error: the call at line 137 sits outside the `try` that maps errors to `parse_failed`, and `parse_upload`
   (line 209) does not catch it either. That breaks the documented contract "never raises for a bad document" / "never
   a 500" (DESIGN 4.1). It is also the setup an operator is most likely to try, because the new docs say the file
   "stays 0600, falling back to 0644 only without CAP_CHOWN", which invites adding CAP_CHOWN.
   **Fix:** drop the `chmod(path, 0o600)` after `chown`. The file was created 0600 with `O_EXCL` and chown does not
   widen it. Also move the `_share_with_worker` call inside the `try` (or catch `OSError` there) so any failure becomes
   `parse_failed`. Add a test in which `chown` succeeds and `chmod` raises `PermissionError`, and assert
   `{"ok": False, "code": "parse_failed"}`.

2. **Medium (security/docs): the 0644 fallback always runs in the documented deploy, and the docs claim otherwise.**
   SECURITY.md (T-260 Worker uid paragraph) and Dockerfile line 30 still say the only way to use `PARSE_WORKER_UID` as
   written is to run the app as root with **only** CAP_SETUID and CAP_SETGID. Without CAP_CHOWN, `chown` always fails,
   so every parse gets the 0644 file (owned by root, in a 0711 dir whose `tender-parse-*` name can be seen by listing
   /tmp, with the predictable name `input.<kind>`). The behaviour is no worse than main (0755/0644), so this is not a
   regression. But S5 adds nothing in that setup, and DESIGN 4.1 / SECURITY.md describe 0600 as the normal case.
   **On the fallback question:** I do not recommend failing closed as the code stands, because that would turn
   `PARSE_WORKER_UID` off in the documented configuration. Re-widening to 0644 only for the parse window, inside a
   container whose only other uids are appuser and parser, is low risk. It must be **stated honestly** though. Pick one:
   (a) Document CAP_CHOWN as part of the uid-switch capability set (together with fix 1), and fail closed when `chown`
       fails while `PARSE_WORKER_UID` is set. The file is then never world-readable, and a misconfiguration shows up as
       `parse_failed` plus a log line instead of a silent widening. This is my recommendation, and it is small.
   (b) Keep the fallback, but log a one-time warning when it runs, and change the docs to "with the documented two
       capabilities the file is 0644 for the parse window; add CAP_CHOWN to keep it 0600".
   (c) Longer term (deploy task): stop sharing by path. Open the file in the parent and give the worker the open
       descriptor (`stdin=fh` or `pass_fds`), and have the worker read from fd 0 or the passed fd (pypdf and
       python-docx both accept seekable file objects). That needs no chown, no chmod and no CAP_CHOWN.
   Either way, the docs must match the behaviour. Right now they do not.

3. **Low (pre-existing, note only): same-uid workers can read each other's input.** In both branches of the code, every
   in-flight input belongs to (or can be read by) uid 10002. With `parse_workers=2`, or several uvicorn workers, a parser
   that a hostile file has compromised could read another tenant's in-flight upload. It only has to list /tmp and open
   `input.pdf`. The 0711 dir does not stop this, because the dir name is visible in /tmp. Option 2(c) fixes this as
   well. Add it to the deploy-task list next to `unshare -n`.

4. **Low (test quality).** `test_temp_upload_with_worker_uid_is_owned_by_it_or_falls_back` mocks `os.chown` to succeed
   and does not model ownership, so it cannot catch finding 1. It also does not check that the dir is 0711 on the
   fallback path. The test in finding 1 covers the first gap.

5. **Nit (cache, no change needed).** Keying by the raw `w:pStyle/@w:val` (None means the default style) matches how
   python-docx resolves `p.style` (`part.get_style(id, PARAGRAPH)` falls back to the default for unknown ids), and the
   dict is local to one `parse_docx` call, so there is no cross-document leakage. An optional comment saying an unknown
   id maps to the default paragraph style would help the next reader.

6. **Nit (docs).** The S3 and S7 notes in DESIGN 4.1 and the S4 launcher advice are clear and correct. The S3 pin test
   is fine as a guard that someone reads the docs before changing either scale.

## Required before PASS

Findings 1 and 2: remove the post-chown chmod, keep `_share_with_worker` failures inside the `parse_failed` path, and
either fail closed with CAP_CHOWN documented (2a) or log the fallback and fix the docs (2b). Add one test for
finding 1.
