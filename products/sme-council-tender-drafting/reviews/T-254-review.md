# Review: p/sme-council-tender-drafting/T-254 (head d84afe0d)

Reviewer: `reviewer` agent, 2026-11-30. Diff: `git diff main...p/sme-council-tender-drafting/T-254` (11 files, +165/-21).
Scope: fix for security finding L5 (reviews/T-248-security.md). Intended behaviour: state/DECISIONS.md 2026-11-30T15:25Z.

## Verdict: CHANGES

Sign-off is now owner-only and the export header names the signing account. Both work and are tested. The third part of
L5, "a member cannot erase the sign-off and export audit rows", **is not achieved**. A member can reopen the pack and then
delete it, and that wipes every sign-off and export row. I reproduced this against Postgres.

## Summary

| Requirement (DECISIONS 15:25Z) | Result |
|---|---|
| Sign-off owner-only, member 403, no row written | PASS (`Depends(owner)`, test_member_cannot_sign_off_and_no_row_is_written) |
| Cross-tenant sign-off and delete still 404 for an owner | PASS (`owner` checks only the caller's role; `get_scoped` then gives 404; tested) |
| Header prints the typed name plus the signer's email, or "an account since removed" | PASS (export.py:163 is tenant-scoped; both cases tested) |
| Signed or exported pack: owner-only delete, member 403, rows kept | **Bypassable** (C1, C2) |
| Members still delete other packs | PASS (tested) |
| SPEC / DESIGN / DATA agree | Mostly. Two stale lines remain (S1) |
| Frontend hides the sign-off form for members and surfaces 403s | PASS (3 new vitest cases) |

Tests run:
- `pytest -q tests/test_tender_t254.py tests/test_tender_export.py`: 23 passed, 0 failed.
- `npx vitest run src/pages/tender.test.tsx`: 54 passed.
- `npx tsc --noEmit`: clean.
- I did not run the full backend suite. The caller is running it in the background.

## Critical issues

### C1. A member can reopen and then delete, which wipes all sign-off and export audit rows
- **Where:**
  - routes/tender.py:702-718 (`reopen_signed_pack` uses `Depends(current)`, so any member can call it);
  - routes/tender.py:98 (the delete guard checks only the *current* `pack.status`);
  - frontend tender.tsx:821 (the "Reopen for edits" button is still shown to members).
- **Why it matters:** reopen moves a `signed` or `exported` pack to `ready` or `drafting`. It keeps the sign-off row (it is only voided) and the `export_records` rows. The pack is now no longer in a guarded status, so the member's `DELETE /api/packs/{id}` succeeds. `fk_signoffs_pack` and `fk_exports_pack` are `ON DELETE CASCADE` (migration 0012:84,159), so the record of who signed and what was exported is gone. This is exactly the L5 exploit ("a member deletes an exported pack, and the record ... disappears"), with one extra click.
- **Evidence:** I ran a probe outside the repo (scratchpad `probe/test_t254_probe.py`, run with `-p tests.conftest` against the real Postgres fixtures). The owner signs off and exports. The member gets 403 on delete. Then:
  ```
  reopen by member: 200 ready
  delete by member after reopen: 204
  signoffs left: 0 exports left: 0 pack left: False
  ```
- **Fix:** guard on the audit rows, not on the status. In `delete_pack`, refuse a non-owner if
  `EXISTS(signoffs WHERE tenant_id=:t AND pack_id=:p)` (voided or not) `OR EXISTS(export_records WHERE ...)`. Without that, even an owner-only reopen would not be enough: the owner reopens, then a member deletes. Optionally also make reopen owner-only, because voiding the owner's sign-off is an owner-level act once sign-off is owner-only. Decide this and record it either way.
- **Tests to add:**
  - member reopen then delete gives 403, and the signoff and export rows are still there;
  - the same test with the owner doing the reopen;
  - owner delete after reopen still gives 204.
- **Docs:** reword DESIGN:210 and SPEC step 6 from "a signed or exported pack" to "a pack that has ever been signed off or exported".

### C2. Race: status check and delete are not atomic (TOCTOU with a concurrent sign-off)
- **Where:** routes/tender.py:97-101. `get_scoped` is a plain SELECT with no row lock. The status is read, then `delete_row` issues the DELETE.
- **Why it matters:** sequence of events:
  1. A member's delete reads `status='ready'`.
  2. The owner's sign-off holds `FOR UPDATE` on the pack, inserts the signoff and commits.
  3. The member's DELETE was waiting on that row lock. It re-evaluates `id = :p` under READ COMMITTED, still matches, and cascades away the brand-new sign-off.

  The window is small, but every other mutating pack route in this file closes the same window with `_lock_pack` (see its docstring at :345-348, and edit_draft :517). With C1's EXISTS check the same race applies: the EXISTS reads a snapshot taken before the sign-off commits.
- **Fix:** `pack = _lock_pack(db, me.tenant.id, pack_id)` after `get_scoped`, then run the status/EXISTS check. `sign_off`, `export_docx` and `reopen` all take the same lock, so they serialise against the delete.

## Suggestions

- **S1 (docs).** Two stale lines remain:
  - app/DATA.md:19 (`tender_packs` row) still says "owner or member deleting the pack" with no exception. It should say "owner or member; owner only once the pack has been signed off or exported".
  - SPEC.md:26 (step 7) still quotes the header as "reviewed by [name]". Point it at step 6 or DESIGN 4.5 for the full form.
- **S2 (privacy and UX).** The owner's login email now lands in a Word file that may go to a council. DATA.md records this. The sign-off screen should also say so ("your account email will be printed in the export header") so the owner is not surprised.
- **S3 (frontend).**
  - Members still see "Reopen for edits". If reopen becomes owner-only (C1), hide it the same way.
  - The UI has no pack-delete control, so the delete 403 is API-only. That is fine, but worth one line in the PR note.
- **S4 (tests).**
  - `test_export_header_for_a_removed_signer` sets `reviewer_user_id = None` by hand. A stronger test removes the account through the real path, so that the `ON DELETE SET NULL` FK is exercised. That probably cannot happen for the owner, but a pre-T-254 member signer can.
  - `test_member_cannot_delete_signed_or_exported_pack` asserts the signoff row survives, but not the `export_records` row. Add that, since that row is the audit L5 cares about.
- **S5 (style).** The `sign_off` docstring's first line now runs to about 170 characters. Re-wrap it.
- **S6 (style).** `isMember = !!me && role !== "owner"` shows the form while `me` is loading or absent. That is acceptable because the server enforces the rule and the 403 is surfaced (tested), so no change is needed.

## What is good

- `owner` is applied as a dependency, so the 403 comes before any DB read and no row can be written. The test asserts both the missing row and the unchanged status.
- The signer lookup in export.py:163 filters on `User.tenant_id`, so a stale or foreign user id can never print another tenant's email. The header text goes through `clean()`.
- The frontend copy explains the rule instead of silently hiding the form. The 403 path is tested.

---

## Re-review (3d6d7031)

**Verdict: PASS**

Branch head is `3d6d7031`. Fix commit is `3d6d7031`. The header-wording change is in `d84afe0d`.

### C1: member reopen-then-delete wiped the audit rows. Resolved.
- routes/tender.py:92-109 (def at :93). For a non-owner, `delete_pack` now refuses with 403 `forbidden` when any of these hold:
  - the status is `signed` or `exported`;
  - any `Signoff` row exists for the pack;
  - any `ExportRecord` row exists for the pack.

  Both counts filter on `tenant_id` and `pack_id`. Voided sign-offs count too, so a reopen no longer clears the way.
- The owner path is unchanged. `test_member_cannot_delete_signed_or_exported_pack` still asserts that the owner gets 204 (test_tender_t254.py:76).
- The original probe (`scratchpad/probe/test_t254_probe.py`, run from app/backend with `-p tests.conftest`) now fails at its final `assert r.status_code == 204`. That is the expected result, and its output shows the bypass is closed:
  ```
  reopen by member: 200 ready
  delete by member after reopen: 403
  signoffs left: 1 exports left: 1 pack left: True
  ```
- New regression test `test_reopen_does_not_let_a_member_delete_the_audit` covers the same path and asserts that both the Signoff row and the ExportRecord row survive. It also partly closes S4's export-record point.

### C2: delete status check was not locked. Resolved.
- `get_scoped` still runs first, so another tenant's pack is still 404. `test_member_can_delete_unsigned_pack_and_cross_tenant_is_404` covers this.
- `_lock_pack` (SELECT ... FOR UPDATE with populate_existing) then runs before the status and EXISTS checks. This matches `sign_off`, `reopen` and `export`, so a sign-off committing at the same time either is seen by the check or waits behind the delete.
- The tests run on SQLite, so the lock itself is not exercised. That is the same for every other `_lock_pack` route, so it is not a new gap.

### Docs (S1). Resolved.
- DATA.md:19 now states the member/owner split, including the reopen case.
- SPEC step 6 says "even after it is reopened". SPEC step 7 quotes the full header with `[signer email]`.
- DESIGN's API table and threat row match the code.

### d84afe0d header wording
- The header now reads "(signed off in-app by the account {email})". When the signer is gone it reads "(signed off in-app by an account since removed)".
- This is more accurate than "the account owner", because a pre-T-254 pack may have been signed by a member.
- test_tender_export.py and test_tender_t254.py assert the exact strings.

### Evidence
- `pytest -q tests/test_tender_t254.py tests/test_tender_export.py tests/test_tender_review.py`: **44 passed**, 0 failed.
- Per the lead's instruction, the full suite was not re-run here. Merge still requires the background full backend and frontend run to be green.

### Remaining suggestions (non-blocking, for a follow-up task)
- **R1.** If the pack is deleted between `get_scoped` and `_lock_pack` (two deletes at the same moment), `_lock_pack` returns None and `pack.status` / `delete_row(None)` raises a 500 instead of a 404. Every other `_lock_pack` caller has the same pattern, so the clean fix is for `_lock_pack` to raise a 404 itself.
- **R2.** The new test's loop comment ("signed again is not needed") is confusing. On the second pass the owner's reopen of a `ready` pack returns 409, and `status_code in (200, 409)` hides which one happened. Assert 200 for the first pass and 409 for the second.
- S2 (sign-off screen should say the owner's email goes in the file), S3 (members still see Reopen), S4 (removed-signer test through the real FK path) and S5 (docstring wrap) all still stand as suggestions.
