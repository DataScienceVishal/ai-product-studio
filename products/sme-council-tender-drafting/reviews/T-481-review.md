# Review: T-481 slice 1 (B-479-1), branch p/sme-council-tender-drafting/T-481

Reviewer gate. Diff against origin/main. Bug: on a signed pack, edit controls showed briefly before the pack status loaded (T-479-bughunt.md B-479-1).

## Round 1 (head 581835b9): CHANGES

**Summary:** In `app/frontend/src/pages/tender.tsx`, `locked` became `!status || [...]` in ChecklistPageView and DraftPageView. Added `tender.t481.test.tsx` (6 tests).

**Evidence:** vitest 15 files, 500/500 passed. `tsc --noEmit` reported no errors. `vite build` OK.

**Other uses of `locked` with status null:** all are fine. These are the ReqRow `locked` prop, `canFix`, the review and attested cards (both also check `!!status`), Edit/Redraft/Check, AiHint, Confirm and Add a requirement. No effect or auto-action depends on `locked`. SampleBanner and ProgressLine already handled a null status.

**Critical issue:** `usePackStatus` (tender.tsx:241) dropped fetch errors with `.catch(() => undefined)`. If the status request failed, `status` stayed null and `locked` stayed true for good. Every edit control was then hidden, with no message and no retry, until a full page reload. Before this change the controls were visible in that case. Fix: return an error from the hook and show an alert with a Retry button on both pages. Add a test for the 500 case.

**Suggestion:** the signed-pack tests waited a fixed 50ms. They should wait for the status reply instead.

## Re-check 1 (head 4ad3210f): PASS

**What changed:**
- `usePackStatus` now sets `error` when the first fetch fails. A successful fetch clears it. The hook returns `error: error && !status`.
- A new `StatusError` component shows "Could not load the pack status." with a Retry button that calls `refresh`. Both pages render it.
- Two 500-case tests were added (`it.each` over both pages). Each one checks that the alert shows, the controls stay hidden, Retry brings the controls back and the alert goes away.
- The signed-pack tests now wait for the status request and its reply to render (`statusLoaded`).

**Does the error clear after a later success?** Yes. `fetchStatus` calls `setError(false)` on success. Any loaded `status` also hides the error through the `&& !status` guard. So a later refresh, retry or poll clears it, and a later failed poll cannot show the error over a status that has already loaded. The Retry `catch` swallows a second failure and the alert stays visible, which is correct. Alert renders its children inside `role="alert"`, so the Retry button is accessible.

**Evidence:** vitest 15 files, 502/502 passed (+2). `tsc --noEmit` reported no errors. `vite build` OK.

**Round 1 items:** all closed.

**Minor, not blocking:**
- Retry has no busy state, so a double click sends two GETs. That is harmless.
- `error` is not reset when `packId` changes. This matches how `status` already behaves.

**Verdict: PASS**
