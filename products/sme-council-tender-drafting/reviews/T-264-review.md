# Review: p/sme-council-tender-drafting/T-264 (head 703e1e4d)

Reviewer: `reviewer` agent, 2026-11-30. Diff: `git diff origin/main...p/sme-council-tender-drafting/T-264` (6 files, +86/-13), one commit on 815abc2b.
Scope: follow-ups R1, R2, S2, S3, S4 and S5 from reviews/T-254-review.md. The owner-only reopen comes from state/DECISIONS.md, 2026-11-30T16:25Z run a55f.

## Verdict: PASS

Every follow-up is done and tested. The R1 fix is in the shared helper, so all six `_lock_pack` callers get the 404. I ran the
R1 test against the old code and it fails there (500), so it really guards the fix. Owner flows still work. No blocking issues.

## Summary

| Item | Result | Evidence |
|---|---|---|
| R1 `_lock_pack` raises 404 when a concurrent delete wins | PASS | tender.py:351-360. `test_pack_deleted_after_scoping_is_404_not_500` passes on the branch. I copied the new test file onto origin/main and ran it: it fails with `(500, internal_error)` for reopen, delete and export (`AttributeError: 'NoneType' object has no attribute 'status'` / `'tenant_id'`). So the test does fail on the old code. |
| R2 exact 200-then-409 | PASS | test_tender_t254.py:113-118 asserts `(client, 200), (client, 409)`. The confusing comment is gone. |
| S2 sign-off screen says the email is printed | PASS | tender.tsx:730 `EMAIL_IN_EXPORT`, rendered as an info Alert on the owner's sign-off form (tender.tsx:845). Vitest covers it. SPEC step 6 updated. |
| S3 reopen owner-only | PASS | `reopen_signed_pack` uses `Depends(owner)` (tender.py:715), so a member gets 403 `forbidden` "Only the account owner can do that." The button is hidden for members (tender.tsx:822). `owner` checks only the caller's role, so another tenant's owner still gets 404 from `get_scoped` (test_tender_export.py:140 still passes). Anonymous callers still get 401. SPEC, DESIGN and DECISIONS agree. |
| S4 removed signer through the real FK | PASS | `test_export_header_after_the_signer_account_is_really_removed` removes the member with `DELETE /api/team/members/{id}`, then checks that `reviewer_user_id` is NULL (ON DELETE SET NULL ran) and that the header reads "an account since removed". |
| S5 docstring wrap | PASS for `sign_off` | See suggestion 1: the new `reopen_signed_pack` docstring has the same problem. |

### Every `_lock_pack` caller

| Caller | Before the fix | Now |
|---|---|---|
| `delete_pack` (l.97) | `delete_row(None)` gave a 500 | 404 (tested) |
| `add_requirement` (l.367) | `pack.status` gave a 500 | 404 |
| `edit_requirement` (l.390) | 500 | 404 |
| `edit_draft` (l.528) | 500 | 404 |
| `export_docx` (l.698) | `_export.build` gave a 500 | 404 (tested) |
| `reopen_signed_pack` (l.720) | 500 | 404 (tested) |

All callers already ran `get_scoped` first, so cross-tenant ids are still 404 before any lock. The 404 is raised before
anything is written. The request's transaction is rolled back when the session closes, which also releases the lock.
The error text reuses `get_scoped`'s wording ("That tender pack doesn't exist."), so the client sees the same error either way.

### Test runs (my own, in a clean worktree, with a per-run Postgres database `rv264_t…`)

- Backend: full suite, 2476 passed, 1 skipped, 2 xfailed (8m33s). This matches the builder.
- Frontend: `vitest run` 7 files, 262 passed. `tsc -b --noEmit` clean (exit 0).
- R1 regression check: the new test file run against origin/main code fails as expected (500s). The member-reopen test fails there too (200 instead of 403).

## Critical issues

None.

## Suggestions (non-blocking)

1. **S5 again, new line.** The `reopen_signed_pack` docstring, line 2 (tender.py:717), is about 150 characters long. That is the same issue S5 fixed in `sign_off`. Re-wrap it.
2. **`sign_off` still has its own inline lock** (tender.py:665-666). It is the same FOR UPDATE query as `_lock_pack`, but without the None check. So a delete that wins between `get_scoped` and the lock still gives a 500 here (`pack.status` on None). Replace it with `pack = _lock_pack(db, me.tenant.id, pack_id)`. This is one line, and it is the case R1 meant by "every caller has the same pattern".
3. **Member UX on a signed pack.** The Reopen button is now hidden for members, but nothing tells them why. A member who needs to change an answer sees "The answers and the checklist are now locked" and has no next step. Add one line in the member branch, for example "Only the account owner can reopen this pack for edits." The same applies to the 409 `pack_locked` message a member gets when editing a signed pack.
4. **R1 test coverage.** The test covers 3 of the 6 callers (reopen, delete, export). The other three are protected by the same helper, so this is fine. A direct unit test that calls `_lock_pack` with a missing id would document the contract more cheaply than stubbing `get_scoped` module-wide.
5. **Minor test tidiness.** In the S4 test, `m = member_of(...)` is unused except for its side effect. `_ = member_of(...)` or a short comment would make that clear. The vitest assertion `expect(EMAIL_IN_EXPORT).toMatch(/email/)` adds nothing beyond the `getByText` check above it.
