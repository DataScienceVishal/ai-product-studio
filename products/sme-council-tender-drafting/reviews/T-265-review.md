PASS

# Review: p/sme-council-tender-drafting/T-265 (head 11711a83) vs origin/main

Reviewer run, 2026-11-30. I checked out a clean worktree at the branch head, plus a second worktree at origin/main (and a
patched copy) to show the new tests fail on the old code.

## Summary

This is a small, focused cleanup of the leftovers from the T-264 review (T-265) and the T-255 and T-259 reviews (T-263). 14 files, +185/-30.
Every item asked for is done, and each code fix has a regression test. I confirmed the sign-off, S1, S3 and S6 tests fail
on the old code. Tenant isolation is unchanged. Log redaction is stricter than before.

## Item-by-item

| Item | Verdict | Evidence |
|---|---|---|
| T-265: `sign_off` uses `_lock_pack`, so it returns 404 on a concurrent delete | PASS | routes/tender.py:662. `get_scoped` still runs first (l.661), so another tenant's pack gets 404 before any lock. Test test_tender_t254.py:151. On origin/main the same test gets `(500, internal_error)` with `AttributeError: 'NoneType' object has no attribute 'status'` at tender.py:666. |
| T-265: docstring wrap (`reopen_signed_pack`) | PASS | tender.py:715-718. All lines are now 120 characters or fewer. |
| T-265: tell members that only the owner can reopen | PASS | tender.tsx:731 `OWNER_ONLY_REOPEN`, rendered at l.825 for members only, inside the signed/exported branch. tender.test.tsx asserts it on the member view, and the owner view still has the button. |
| T-265: direct `_lock_pack` unit test | PASS | test_tender_t254.py:161. It covers three cases: a real pack is returned, a missing id gives 404, and the right pack id with another tenant id gives 404. That last case is a useful tenant-isolation assertion. |
| T-265: test tidy-ups | PASS | The unused `m =` is gone, with a comment saying why the call stays. The redundant `EMAIL_IN_EXPORT` regex assertion and its import are gone. |
| T-263 S1: `safe_loc` reused for log `loc` | PASS | The rule moved to textsafe.py:18. logs.py:88 uses it, and llm.py keeps `_safe_loc = safe_loc` as an alias, so the prompt-repair behaviour is unchanged. Test test_tender_t265.py:26 uses a dict-key `ValidationError` holding confidential text. On origin/main it fails at l.33 because the key text appears in the log line. |
| T-263 S3: no `ai_cache` write after the pack is deleted | PASS (see suggestion 1) | llm.py:190-194. `pack_id` is passed through every in-app `run_task` call site: extract.py:417, draft.py:398/406/481, claimcheck.py:1418/1486. The eval harness passes none, so its behaviour is unchanged. The test (test_tender_t265.py:50) deletes the pack during the provider call, then checks that the caller still gets its answer, that no row is written, and that the no-`pack_id` path still writes. **Behavioural check:** I applied the branch's code with only the 3-line guard removed. The test fails with `assert 2 == 1`. On plain origin/main it fails with a signature TypeError. |
| T-263 S5: privacy notice mentions the 7-day backup window | PASS | legal.tsx:27 now says "Backups hold deleted data for up to 7 days before they expire." This matches DATA.md:49 (7-day PITR). Asserted in App.test.tsx. |
| T-263 S6: maintenance `main()` calls `setup_logging` | PASS (see suggestion 2) | maintenance.py:141. Test test_tender_t265.py:73 checks that it is called and that a `JsonFormatter` handler is installed. It restores the root handlers afterwards. On origin/main it fails (`module has no attribute setup_logging`). |
| T-259 review: a 401 on the focus `/me` refetch goes to /login | PASS | App.test.tsx:248. The app is signed in, then a 401 on focus leads to path `/login` and the "Sign in" heading. |

## Test runs (mine, clean worktree, Postgres database `rv265_full`)

- Backend full suite (`pytest -q -x`), exit 0: **2481 passed, 1 skipped, 2 xfailed**. That is the previous 2476 plus the 5 new tests.
- Frontend `vitest run`: 7 files, **263 passed**. `tsc -b --noEmit` exit 0.
- Old-code check: with the new t254 and t265 test files copied onto origin/main, these 4 tests fail: `test_s1_…`, `test_s3_…`, `test_s6_…` and `test_signoff_on_a_pack_deleted_after_scoping_is_404_not_500`. The S3 failure is also shown on behaviour alone (guard removed, `assert 2 == 1`).

## Security

- **Tenant isolation:** unchanged or better. `_lock_pack` is scoped by tenant, and there is now a direct test that another tenant's id gives 404. The `_cache_put` existence check filters on `tenant_id` and `pack_id`.
- **Log redaction:** S1 makes validation-error logs stricter (dict keys become `?`). S6 sends the CLI's `log.error(..., exc_info=True)` (maintenance.py:126) through the redacting formatter.
- No new endpoints, no new input surfaces, no new secrets.

## Critical issues

None.

## Suggestions (non-blocking)

1. **S3 leaves a small race and only covers pack deletes.**
   - *Race:* `_cache_put` reads the pack, then inserts, under READ COMMITTED. A `delete_pack` can commit between the read and the insert and leave one orphan cache row. Fix: take the pack with `.with_for_update(key_share=True)` (FOR KEY SHARE) in the existence check.
     - If the delete has already removed the row, the lock waits for its commit and then sees None.
     - If the put locks first, the delete's `DELETE tender_packs` waits. Its `clear_ai_cache` runs after that, through autoflush ordering in `delete_row`, so it also removes the new row.
   - *Scope:* the original S3 also named tender-document deletes (`DELETE /api/documents/{id}`, tender.py:149). An extraction that is waiting on the model when one of the pack's tender documents is deleted still writes its cache row, because the pack still exists. The task asked only for the pack case, so this can be a follow-up. Options: pass `document_id` for extract tasks, or key cache rows by pack.
2. **S6 only covers logged exceptions.** An uncaught exception from `maintenance.main()` still goes through Python's default `sys.excepthook`, which prints the raw message. The S6 test itself raises `RuntimeError(SECRET*3)` and only asserts that the formatter is installed, not that the crash output is redacted. Fix: wrap the body in `try/except Exception: log.exception("maintenance failed"); sys.exit(1)`, and assert that the secret is not in the captured output.
3. The `_safe_loc = safe_loc` alias in llm.py is kept only for existing imports and tests. Consider importing `safe_loc` directly at call sites later.
4. The S3 test also covers the extract, draft and claimcheck plumbing only indirectly. A one-line test that a handler forwards `task.pack_id` (for example, monkeypatching `run_task` in `draft_handler`) would catch a future call site that forgets it.

## Verdict

**PASS.** Mergeable once green on main. Suggestions 1 and 2 are worth a small follow-up task.
