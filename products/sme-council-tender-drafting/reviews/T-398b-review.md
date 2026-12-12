# Review: p/sme-council-tender-drafting/T-398b (head eb16c5a2)

Reviewer: reviewer agent, 2026-12-12. Diff: `git diff origin/main...origin/p/sme-council-tender-drafting/T-398b` (5 files, +297/-7).

## Verdict: PASS

No blocking issues. The tests assert the TESTPLAN expected behaviour, and a mutation run showed they fail when the behaviour regresses. No product source changed. The rate-limit change only affects the throwaway e2e server.

## Evidence

1. **Full suite on eb16c5a2:** `NODE_PATH=$(npm root -g) bash scripts/e2e.sh` gave exit 0 and 16 `E2E PASS` lines, including all six new scenarios (F6, F7, T2, U4, U2 actions, U2 sample) and the extended `tender layout at 375px`. Wall time was 1m44s.
2. **Mutation run** in a scratch worktree, never committed. I made two changes to product code:
   - `pages/app.tsx`: added a 600px-wide div to the Help card. Result: `E2E FAIL (tender layout at 375px): route /help: page is 641px wide in a 375px window`. The U1 sweep catches overflow because no `overflow-x: hidden` is set on html or body.
   - `pages/tender.tsx`: made the evidence upload send a second fire-and-forget POST. Result: `E2E FAIL (tender double click on actions (U2)): Upload: double click sent 2 requests, expected 1`. The request counter sees the real endpoint. F6 and tender_flow also failed, as expected.
3. **Endpoint patterns** checked against `frontend/src/pages/tender.tsx`:
   - `act()` posts to `/api/packs/{id}/{extract|draft|check}`.
   - Confirm posts to `/api/packs/{id}/confirm`.
   - Sign-off posts to `/api/packs/{id}/signoff`.
   - Sample data posts to `/api/sample-data`.
   - Evidence upload posts to `/api/evidence/documents`.
   - The tender upload posts to `/api/packs/{id}/documents`.

   Every counter in `countRequests` matches exactly one of these, filtered to POST. GET and PUT calls on `/api/requirements/{id}/draft` are not counted.
4. **Config isolation:**
   - `AUTH_RATE_LIMIT_PER_MINUTE=100` and `SIGNUPS_PER_IP_PER_DAY=200` are set only on the `setsid uvicorn e2e_app:app` command line in `app/scripts/e2e.sh:38`.
   - The defaults in `backend/app/config.py:85-86` (10 per minute, 20 per day) are unchanged.
   - `e2e.sh` is called only by the CI e2e job (`.github/workflows/sme-council-tender-drafting-ci.yml:160`), not by any deploy path.
   - No e2e scenario tests the auth limiter; the API tests (`test_auth.py`, `test_hardening.py`, `test_hash_capacity_slots.py`) set their own limits, so their coverage is not weakened.
5. **No product code changed:** the diff touches only tests, `e2e.sh`, `TESTPLAN.md` and the build note.

## Per-row assessment

| Row | Asserts expected behaviour? | Notes |
|---|---|---|
| F6 | Yes | Checks the exact offline message, that the button is enabled again, that the title is kept and the file is kept (the retry click succeeds), and that exactly one pack exists afterwards. |
| F7 | Yes | The 3 s route delay is confirmed (`/api/packs` appears in `delayed`). Loading is shown, then the content, with no alert at any point. |
| T2 | Yes | B gets "That tender pack doesn't exist." on /pack, /checklist and /coverage. A's title, buyer, filename and company name are absent from B's page text. No action buttons are shown, B's pack list is empty, and A still sees its pack. |
| U4 | Yes, with a variance | Clicking Upload and Create pack after clearing cookies redirects to `/login?reason=session-ended` with the message. The TESTPLAN step says "click Draft". Upload and Create pack go through the same `api()` 401 path, so this is fine, but see S3. |
| U2 | Yes | Covers 7 action buttons plus sample data, with one request each. The second request of a real double click is sent within milliseconds, so the 1.5 s window has a large margin. An assertion of `0` would also fail, so the test cannot pass vacuously. |
| U1 | Yes | Covers 11 routes at 375px with the sample pack, measured after "Loading…" has gone. The mutation run proved the check fails on overflow. |

## Critical issues

None.

## Suggestions (non-blocking)

- **S1: flake risk in `tender_layout.cjs` (new U1 loop).**
  - Problem: `page.getByText("Loading…").waitFor({ state: "detached" })` is a strict locator. Pages with several loaders, such as `/draft` (draft, claims and passages loaders), can show more than one "Loading…" at once. Playwright then throws a strict-mode violation instead of waiting.
  - Fix: use `expect(page.getByText("Loading…")).toHaveCount(0)`, or poll `count() === 0`.
- **S2: T2 reads page text as soon as the alert appears (`tender_regression.cjs`, T2 loop).**
  - Problem: on `/checklist` and `/coverage`, the alert comes from one request, while `usePackStatus` and other loaders may still be in flight. A future leak in the status endpoint could render A's data after the text has been read. API test T1 covers that endpoint today.
  - Fix: before reading `innerText`, wait for the network to go idle or for every `/api/packs/{id}/*` response.
- **S3: U4 does not click Draft, though the TESTPLAN step names it.** Add a Draft click (a third clear-cookies cycle on a pack with a confirmed checklist), or note in TESTPLAN that Upload and Create pack stand in for it.
- **S4: F7's first "Loading…" may be the app-level placeholder (`App.tsx:90`, while `/api/auth/me` is delayed), not the packs list placeholder.** Both satisfy "Loading state", but asserting the packs list's own placeholder would pin it more precisely.
- **S5: the U2 sample-data heading regex `/Harrowmere|pack/i` is loose.** The count assertions after it carry the test, so this is cosmetic.

## Maintainability

The tests are readable, step-labelled, and use shared helpers. Fixed waits are limited to the two justified places (the simulated delay and the negative-observation window), and the reason is written in a comment. The TESTPLAN status changes match what the tests cover.
