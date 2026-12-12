# T-419 review: e2e waits on specific responses (T-418 S1/S2)

Branch `p/sme-council-tender-drafting/T-419` @ 3e882ae5. Reviewer: reviewer agent, 2026-12-12.

**Verdict: PASS**

## Summary
The diff only touches `app/tests/e2e/tender_regression.cjs` (+10/-5) and adds `reviews/T-419-build.md`. No product code changed (`git diff origin/main...HEAD --stat -- app` shows that one test file only).

- **S1 (U4):** `Promise.all([page.waitForResponse(url endsWith "/draft" && status 401), draft.click()])`. The wait is created in the array before `click()` runs, so it can't miss the response.
- **S2 (T2):** `networkidle` is replaced by one `waitForResponse` for each GET loader. All of them are registered before `b.goto(...)`. Each predicate checks `method === "GET"` and the exact `pathname === /api/packs/{id}{suffix}`, so the `""` root only matches `GET /api/packs/{id}` and can't be satisfied by a subpath.

## Loader lists checked against the frontend (`frontend/src/pages/tender.tsx`)
| Page | GETs the page makes on open | Test list |
|---|---|---|
| pack (l.292-296) | `/api/packs/{id}`, `/documents`, `/requirements`, `usePackStatus` -> `/status` | `"", /documents, /requirements, /status` (matches) |
| checklist (l.472-473) | `/requirements`, `/status` | matches |
| coverage (l.942-943) | `/coverage`, `/status` | matches |

`usePackStatus` only fetches when `UUID.test(packId)`. The test uses a real UUID, so `/status` always fires. Timeouts come from `b.setDefaultTimeout(30_000)` and the default page timeout (30 s), which is sensible.

## Evidence (my own run)
I used the build note's method: a temporary copy of `scripts/e2e.sh` with the scenario loop limited to the spec and tender_flow/core_flow stubbed out. Settings: `PYTHON=/usr/bin/python3`, DB `starter_e2e_t419r`, ports 8019/4119. Nothing from this run was committed.

- Real `tender_regression.cjs`: F6, F7, **T2, U4**, U2 x2 all printed `E2E PASS`.
- Mutant (temporary `_mut_regression.cjs`, deleted afterwards). U4 expected `403`, and the coverage loader expected `/statusX`. The result:
  - `E2E FAIL (tender tenant isolation in the browser (T2)): page.waitForResponse: Timeout 30000ms exceeded`
  - `E2E FAIL (tender expired session on action (U4)): page.waitForResponse: Timeout 30000ms exceeded`
  - The other scenarios in the mutant still passed.

So both waits actually gate: a wrong status or a wrong path makes the test fail instead of passing silently.

## Critical issues
None.

## Suggestions (non-blocking)
1. **U4 predicate is a little loose** (`tender_regression.cjs:169`). `url().endsWith("/draft")` would also match `PUT /api/requirements/{id}/draft` (the answer editor's save). That request can't fire on the pack page today, but the T2 predicates are stricter. For consistency, use `r.request().method() === "POST" && new URL(r.url()).pathname === \`/api/packs/${packId}/draft\``.
2. **T2 waits for the first response per path.** If a page ever fetched the same path twice (for example a remount or a retry), a late second response could arrive after `innerText()`. That isn't the case today: each loader fires once on a 404 pack and polling stops when nothing is busy. The comment about polling already flags this; no action needed now.
