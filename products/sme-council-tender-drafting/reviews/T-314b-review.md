# Review: p/sme-council-tender-drafting/T-314b (head 19ecaeb0)

Reviewer: reviewer agent, 2026-12-14. Scope: T-314 slice 2, frontend only (`app/frontend`). Diff: `git diff main...19ecaeb0`, 5 files, +149/-16.

## Summary

R-S1 (card-level error for 404/409 on attest and withdraw) is correct. The privacy DRAFT wording is correct. Tests are meaningful. The S7 prompt is half wrong, though. **Redraft** really does stop that answer's attestations counting, and its count is right. **Check the claims** never voids an attestation in the current backend, so its prompt (`N attestations will need redoing after this re-check`) is false every time it shows. The pack page's **Draft the answers** does not void attestations either, so it correctly has no prompt.

## Test evidence

Run in a scratch worktree at 19ecaeb0, `app/frontend`, after `npm ci`:

- `npx vitest run`: **14 files, 467 tests passed, 0 failed.**
- `npx tsc -b`: clean (exit 0).
- Mutation check: I put main's `tender.tsx` and `legal.tsx` back (plus a stub export of `ATTEST_DRAFT_CHANGED` so the test file imports) and kept the new tests. Result: **6 failed, 461 passed.** The failures were the privacy regexes, S7 Check, S7 Redraft, R-S1 409 `draft_changed`, R-S1 409 `draft_not_latest`, and R-S1 404 on an empty card. This matches the build note. The bdi tests and the PREVIOUSLY_ATTESTED test only add coverage and pass on old code, as the note says.

## Backend facts checked (what voids an attestation)

An attestation only counts while `export.effective_attestations` (export.py:93-125) finds its claim row on the **latest** draft of a confirmed question, with the same span, a hash match, and verdict `unsupported`.

| Action | Backend | Voids existing attestations? |
|---|---|---|
| Redraft (one answer) | `routes/tender.py:552` queues a draft task with `target_id`. `draftable(..., target)` returns that requirement, so a new version is saved. | **Yes**, for that answer only. Count `attestations.filter(requirement_id === id)` is correct. |
| Check the claims (draft page and pack page) | `routes/tender.py:628` queues a pack-wide claimcheck with no target. `claimcheck.to_check` (claimcheck.py:5397-5409) picks only latest drafts where `check_sha256 != text_sha256`. `store_check` is the only production code that writes `check_sha256`, and it sets it equal to `text_sha256`. Draft text is never changed in place: edits, fixes and redrafts all save new versions. | **No.** A draft that carries an effective attestation has already been checked on its current text, so a re-check never touches it. The only test that voids by re-check (`test_tender_t312.py:532`) has to set `check_sha256` stale by hand to do it. |
| Draft the answers (pack page step 1) | `routes/tender.py:540` uses `draftable(..., None)`, which returns only questions **without** a draft (`undrafted_clause`). | **No.** No prompt is needed. The "Not done" item in the build note can be closed. |
| Save a hand edit / one-click fix (draft page) | `edit_draft` (routes/tender.py:602) saves a new version. | **Yes**, for that answer. No prompt here (see S1). |

The T-312 review's S7 premise ("a re-check on unchanged text invalidates every attestation") only holds when the check is forced stale. The normal UI cannot reach that state.

## Critical issues (must fix)

1. **C1: the "Check the claims" prompt is false.** `app/frontend/src/pages/tender.tsx:429` (pack page) and `:1061` (draft page) call `confirmRedo(<all pack attestations>, "re-check")`. As shown above, the pack-wide check only checks unchecked latest drafts, and those can never carry an effective attestation. So the warning fires on a normal path (one answer was redrafted or edited, and another answer has attestations) and says those attestations "will need redoing" when none will. Afterwards the attestations are all still there, so the user learns to ignore the prompt. That undermines the one prompt that is true (Redraft). Fix: remove `confirmRedo` from both Check buttons. Keep it on Redraft. Replace the test at `tender.test.tsx:1314` ("Check the claims asks first with the pack-wide count") with one that asserts Check does **not** prompt even when attestations exist. Keep the Redraft test. If the studio wants re-checks to void attestations by design, that is a backend change (and a DECISIONS entry), not a frontend prompt.
2. **C2: the same false claim appears in shared copy.** `ATTEST_WARNING` (tender.tsx:1284) ends "Editing the answer or running the check again cancels the attestation." The "running the check again" part is untrue for the same reason. This text predates the branch, but this slice is the one fixing S7 copy, and leaving it contradicts the C1 fix. Change it to "Editing or redrafting the answer cancels the attestation." and update any test that pins the old wording (`tender.test.tsx`, the `ATTEST_WARNING` regex test only checks `account email`, so it should still pass).

## Checked and fine

- **R-S1 survives the reload.** `useLoad.reload` (tender.tsx:65-76) keeps `data` while it refetches, and `AttestationsCard` is rendered at :1488 with no `key`, so the card stays mounted and `cardMsg` state persists. The early `return null` now also checks `!cardMsg`, so the message shows even when the reload leaves an empty card (the 404 test proves this). All hooks run before the early return, so hook order is safe. `cardMsg` is cleared on the next attest or withdraw. 403 and 422 still show on the claim row.
- **Error mapping vs backend codes** (routes/tender.py:843-950): `draft_changed` and `draft_not_latest` get the fixed sentence. `claim_not_attestable`, `already_attested`, `already_withdrawn`, `pack_locked`, `attestation_disabled` and 404 `not_found` get the server message plus "The list below is up to date.", which reads correctly for each.
- **No XSS.** `cardMsg` is a string rendered as a React child inside `<Alert>`. There is no `dangerouslySetInnerHTML` in `tender.tsx` or `legal.tsx`. The confirm text is built only from a number and a fixed word.
- **Privacy wording vs `backend/app/tender/export.py`.** The attestation header prints `email or "an account since removed"` (export.py:165-170), which matches "(or says the account has since been removed)". The appendix table (export.py:191-212) has Claim, Evidence, Document (file names), Page or section, and Supporting quote, which matches "lists the names of the evidence files and the passages quoted to support each claim, which may name your staff". Accurate.
- The 409 test case changed to `claim_not_attestable`, which keeps the row-level 409 path covered for codes that are not draft changes. Now that `draft_changed` shows on the card, that is correct.

## Suggestions (not blocking)

- **S1:** Save a hand edit and the one-click fix on the draft page also void that answer's attestations (both save a new version). They are better targets for the S7 prompt than Check. Consider `confirmRedo(<this answer's count>, "edit")` on Save and on the fix, using the same count as Redraft.
- **S2:** Privacy: the sign-off sentence ("shows the signing account's email address") has the same removed-account fallback in export.py:162. For consistency, add "(or says the account has since been removed)" there too, or put one qualifier after both.
- **S3:** If the draft changed because of a hand edit, the new version has no claims until it is re-checked. In that case "attest again if needed" points at an empty list. Consider "...; check the claims again, then attest if needed."
- **S4:** The pack-page Check button has no test of its own. This becomes moot if C1 removes the prompt, but add a no-prompt assertion on the pack page as well.
- **S5:** The main checkout was found on this branch rather than on `main` at the start of the review. I switched it back to `main` (the tree was clean).

## Must-fix list

1. C1: remove the attestation prompt from both "Check the claims" buttons (tender.tsx:429, :1061). Replace the Check prompt test with a "no prompt on Check" test.
2. C2: correct `ATTEST_WARNING` (tender.tsx:1284) so it does not say re-running the check cancels an attestation.

Verdict: CHANGES

## Re-check 1 (head e48837ca, 2026-12-14)

The fix commit e48837ca changes `tender.tsx`, `tender.test.tsx` and `pages/app.tsx`.

- **C1 fixed.** Both "Check the claims" buttons call `act("check")` / `aiAct(...)` directly again (tender.tsx:429, :1061). The Redraft prompt and its per-answer count are unchanged. The test at tender.test.tsx:1314 now serves two attestations, clicks Check, and asserts the POST goes out with `confirm` never called. On f1b35db2 this test fails, because the prompt returns false and no POST is sent.
- **C2 fixed.** `ATTEST_WARNING` (tender.tsx:1284) now ends "Editing or redrafting the answer cancels the attestation." The test asserts `/redrafting the answer cancels/` and that `/running the check/` does not appear.
- **Help answer (pages/app.tsx:329), "Editing or redrafting the answer cancels it": confirmed against the backend.** A hand edit (`edit_draft`, routes/tender.py:620) and a redraft (`draft_handler`, draft.py:608) both call `save_version`, which always adds version max+1 (draft.py:461-467). `effective_attestations` (export.py:118-121) counts an attestation only while its claim is on the **latest** draft, so either action stops it counting. The old row stays as history, which "cancels" describes well enough for users. Neither the frontend nor the backend has any other copy that says a re-check cancels an attestation. The "Why is my export blocked?" answer is unchanged and still correct.
- **Results:** `npx vitest run`: 14 files, **467 passed**, 0 failed. `npx tsc -b`: clean.
- Suggestions S1 to S4 stay open. None of them blocks.

Verdict: PASS
