# Review: p/sme-council-tender-drafting/T-415 (head ab6f1aa3)

Reviewer: reviewer agent, 2026-12-12. Diff: `git diff main...p/sme-council-tender-drafting/T-415` (2 files, +44 / -4).

## Summary

Fixes T-413 Re-check 1 R2-S1. A shared `endSessionIfSignedOut(status, error, path)` in `app/frontend/src/api.ts` now runs in `api()`, `apiJsonDownload()` (JSON data export) and `apiDownload()` (Word export), so a 401 `not_signed_in` from a download sends the user back to sign-in like every other request. Three vitest cases cover it.

## Correctness checks

- **AUTH_PATHS exemption kept.** The helper's condition is the same as the old inline one in `api()`: status 401, `error === "not_signed_in"`, path not in `AUTH_PATHS`. None of the download paths (`/api/account/export`, `/api/account/me/export`, `/api/packs/{id}/export`) are auth paths, so the exemption only matters for `api()`, where nothing changed.
- **No double dispatch.** Each helper calls it exactly once, on the `!response.ok` branch, before the throw. The outer `catch` rethrows the `ApiError` without dispatching again. The tests assert `toHaveBeenCalledTimes(1)`.
- **Non-JSON 401 bodies.** `apiJsonDownload` leaves `data = {}` when JSON.parse fails, and `apiDownload` uses `.json().catch(() => ({}))`. In both cases `error` is undefined and nothing is dispatched. The user gets a generic `ApiError(401, "error")`. The test covers this for `apiJsonDownload`.
- **Other refusals.** A 401 `wrong_password` and a 403 `forbidden` do not end the session (tested).
- **Backend agrees.** `backend/app/deps.py:33-40` and `errors.py:72` send `not_signed_in` for a missing or expired session, so the frontend sees the code it checks for.
- **App.tsx handling.**
  - The `SESSION_ENDED` listener (App.tsx:67-71) runs synchronously before the throw. It bumps `signedOutAt`, sets `me` to null and navigates to `/login?reason=session-ended`.
  - On the account page (`pages/app.tsx:213`, `:265`), the caller's `catch` then calls `setError` on a component that is about to unmount. React 18 treats this as a harmless no-op.
  - On the tender page (`pages/tender.tsx:969`), the `catch` calls `setProblem` and `cov.reload()`. `reload` only bumps a `useLoad` tick, so once the page unmounts no second request goes out and no second dispatch happens. Even if one did, the handler is idempotent apart from one extra `pushState` entry. `api()` already behaves that way with parallel requests, so this branch adds nothing new.

## Evidence (run in app/frontend)

- `npx vitest run`: 12 files, **349 passed** (`src/api.test.ts` has 50, including the 3 new T-415 cases).
- `npx tsc --noEmit`: exit 0, no errors.
- `npm run build`: built OK (index JS 314.68 kB, gzip 94.56 kB).

## Browser e2e

**Not needed.** This is a 3-call-site client refactor with no change to the UI, routes or backend. The dispatch-to-redirect path through App.tsx is the same one `api()` has always used, and the e2e suite already exercises it. Unit tests pin the new behaviour at the helper boundary.

## Critical issues

None.

## Suggestions (non-blocking)

1. `apiDownload` has no non-JSON 401 test. The parse path differs (`.json().catch`), but the logic is trivially the same.
2. This predates the branch: if a body parses to `null` (`"null"`), `data.error` throws a TypeError. The caller then reports it as a "network" error instead of the HTTP status. A `data ?? {}` guard would fix it. Low risk, because the backend never sends that.

## Verdict

**PASS**
