# Review: p/sme-council-tender-drafting/T-481-s2 (head 556712d9)

Reviewer: reviewer agent, 2026-12-14. Diff: `git diff origin/main...556712d9`.

## Verdict: CHANGES (one small accessibility fix; everything else is good)

## Summary

The slice is frontend only, as intended. It changes `app/frontend/src/pages/tender.tsx`, `app/frontend/src/ui.tsx` and adds the test file `app/frontend/src/pages/tender.t481s2.test.tsx`, plus the build note `T-481s2-build.md`. No backend files are touched: `git diff --name-only` lists nothing under `app/backend`.

- The live word count, the over-limit warning (151 of 150 is over, 150 is not), the view-mode `over-limit-hint` and the busy Retry button all work, and tests cover each of them.
- Saving stays allowed over the limit, and the backend export gate is unchanged, which matches the decision.

Evidence, run in the worktree's `app/frontend` with node_modules symlinked from the main checkout:
- `npx vitest run`: 16 files, **508 passed / 508**. Of these, 7 tests are new in this slice.
- `npx tsc --noEmit`: exit 0.
- `npm run build`: built OK (JS 336.34 kB, 101.44 kB gzip).

### Count parity with the backend

The backend's `gate.count_words` and `draft.count_words` are the same function: `cite.strip_cites(text).split()`, keeping tokens where `any(c.isalnum())`.

- The frontend `CITE_RE` is a character-for-character copy of `cite.CITE`.
- `\p{L}\p{N}` matches Python's `isalnum` for every case I tried.

I compared the real Python function against the JS function on 25 inputs:
- citation forms: `[E-1]`, `[E-2, E-3]`, `[ E-1 ; 2 ]`, malformed `[E-]` and `[E-1,]`, and citations glued to words like `x[E-1]y`;
- punctuation-only tokens;
- NBSP, EM SPACE and IDEOGRAPHIC SPACE;
- ZWSP;
- combining marks;
- superscripts, Roman numerals, CJK and Arabic-Indic digits;
- emoji and `[NEEDS FIRM INPUT: x]`.

22 of 25 match. The three that differ are exotic separators (see S1).

## Critical issues

### C1. The live region announces on every word typed (tender.tsx:265)

`EditCount` puts `role="status"` on the whole `<p id="draft-text-count">`. That makes the running count ("12 words of 150") a polite live region.

- Its text changes at every word boundary, so screen readers (NVDA, JAWS, VoiceOver) queue an announcement each time the user types a space. That is exactly the "role=status spamming" the brief asked us to avoid.
- The same element is also the textarea's `aria-describedby`, so the count is read on focus as well. Being a live region adds noise without adding any information.

**Fix (about 5 lines):**
- Remove `role="status"` from the count `<p>`, so it stays the `aria-describedby` target and is read on focus.
- Add a separate container that is **always mounted**, for example `<div role="status" data-testid="over-limit-status">`. Render the over-limit sentence inside it only when `over` is true.
  - This way assistive tech announces only when the answer crosses the limit or comes back within it.
  - The container must exist before the text appears, or some screen readers will not announce the change.
- Optional: put the warning's id in `aria-describedby` too (`"draft-text-count draft-text-over"`), so the reason is read on focus.

**Tests to update:**
- tender.t481s2.test.tsx:64 currently asserts `getByRole("status")` contains "151 words".
- Change it to assert that the status region is empty at 150 words and contains "Over the 150-word limit by 1" at 151.
- Add an assertion that the count element has no `role`.

## Suggestions (non-blocking)

**S1. Separator parity.** Python `str.split()` treats U+001C to U+001F and U+0085 as whitespace, but JS `\s` does not. JS `\s` treats U+FEFF (BOM / ZWNBSP) as whitespace, but Python does not. So the live count can be off by one from the server count in those cases. They are rare, but U+FEFF can arrive through a paste.
- Option: split on an explicit class that matches Python, `/[\s\u001c-\u001f\u0085]+/` with U+FEFF excluded, written as `/[^\S﻿]|[\u001c-\u001f\u0085]/`.
- Otherwise, record the gap in a comment.
- In either case, add one test that pins the behaviour.

The server stays authoritative because export is gated on the backend, so this is cosmetic.

**S2. Test strength for the double click.** In the Retry test the second `fireEvent.click` lands on an already disabled button, because React flushes between the clicks. So the `inFlight` ref guard is never exercised on its own path. The behaviour (one request) is still proven, so this is fine. A comment, or calling the handler directly before the re-render, would document why the ref exists.

**S3. Shared regex.** `CITE_RE` duplicates `cite.CITE`. Add a pointer comment in `backend/app/tender/cite.py` in a future backend slice, so a change to the citation grammar also updates the frontend. Alternatively, add a parity fixture shared by pytest and vitest.

**S4. Minor.** `countWords` runs on every render of `EditCount`. That is cheap at tender-answer sizes, so no action is needed.

## Checked and fine

- **150 / 151 boundary:** `over = limit != null && n > limit`, the same as the server gate's `>`. With a null limit there is no warning and no "of L".
- **View-mode hint:**
  - It shows only when `overLimit && !editing`, and `overLimit` guarantees a non-null `word_limit`.
  - Its text matches the test exactly.
  - It is absent at 150 words.
- **Retry:**
  - It is disabled while busy, and the `busy` prop renders "Working…" and sets `disabled`.
  - It ignores re-entry.
  - It does not call `setState` after unmount.
  - A failure leaves the alert in place, because `error` stays true and the catch swallows the rejection.
  - Both `StatusError` call sites (lines 642 and 1181) get the change.
- **`Field.describedBy`:** an optional prop, used only by the textarea branch. No other callers change.
- **Security:** no new endpoints, no `dangerouslySetInnerHTML`, and the user text is rendered as React text.

## Re-check 1 (head b510e630)

**Verdict: PASS**

**C1 is fixed** (`app/frontend/src/pages/tender.tsx`, `EditCount`, lines 261 to 276):
- The running count `<p id="draft-text-count">` no longer has `role="status"`. It stays the textarea's `aria-describedby` target, so the count is read when the field gets focus and is not announced on every keystroke.
- A separate `<p role="status">` is always mounted and holds only the over-limit warning. The live region exists before its content appears, so the first crossing is announced reliably. When the answer is within the limit, the region is empty and takes no visual space.
- The test now asserts three things: the count is in `edit-count`; `edit-count` has no `role`; and the `status` role holds the "Over the 150-word limit by 1" text.

**Evidence** (scratch worktree at b510e630, node_modules symlinked):
- `npx vitest run`: 16 files, 508 tests passed.
- `npx tsc --noEmit`: clean.
- `npm run build`: built OK (JS 336.44 kB, gzip 101.46 kB).
- `git diff --stat origin/main...HEAD`: only `app/frontend/src` (tender.tsx, ui.tsx, tender.t481s2.test.tsx) plus the build note and this review. No backend, migration or config changes.

**No new issues.**

One non-blocking note (S5): while the answer is over the limit, each added or removed word changes "by N", so the status region re-announces once per word. That is much less noise than before, and it only happens in the error state. If users find it chatty, a later slice could limit the region to "Over the limit" and keep the margin in the visible count.
