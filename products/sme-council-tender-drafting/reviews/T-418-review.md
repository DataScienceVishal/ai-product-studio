# T-418 review: S1-S3 from T-398b-review (tests only)

Branch `p/sme-council-tender-drafting/T-418` at 88a6fb04, diff against `origin/main`.
Files: `app/tests/e2e/tender_layout.cjs`, `app/tests/e2e/tender_regression.cjs`, `TESTPLAN.md`, `reviews/T-418-build.md`. No product code changed.

## Verdict: PASS

## Evidence
- Full `scripts/e2e.sh` in a clean worktree. DB `starter_e2e_r418`, ports 8419/4419, `AI_PROVIDER=fake`. Result: exit 0, 16 `E2E PASS` lines, 0 `E2E FAIL` lines.
- `api.log` from that run has exactly one `POST /api/packs/<id>/draft` with `"status": 401` (tenant `-`). This shows that the U4 Draft click reaches the server unauthenticated, and that the redirect follows from that 401.
- The builder's note records two more green runs (DB `starter_e2e_t418`) and an S1 mutation: a 2000px div injected before `wide()` produced `E2E FAIL ... route /: page is 2000px wide in a 375px window`.

## Checks
- **S1 (`tender_layout.cjs:63-65`): robust and not vacuous.**
  - Robust: `waitForFunction(() => !document.body.innerText.includes("Loading…"))` has no strict-mode issue when several placeholders show at once.
  - Not vacuous: `innerText` only contains rendered text, so the wait holds while any visible placeholder is on screen. If a placeholder never clears, the step times out after 30 s and the test fails; it does not pass silently.
  - `wide()` still runs afterwards on the settled page, and the mutation result above confirms it catches overflow.
- **S2 (`tender_regression.cjs:100-103`): meaningful.**
  - `networkidle` follows the "doesn't exist" alert, so the status and requirements loaders finish before `innerText` is read.
  - A late response carrying tenant A's data would therefore still be on the page when the leak assertions run.
  - Polling cannot keep the network busy and stall the wait. `usePackStatus` polls only while work is in progress, and the only interval on these pages (`tender.tsx:151`, `setNow`) makes no request.
  - The comment explains why "Loading…" is not awaited here (some lists on a missing pack keep their placeholder).
- **S3 (`tender_regression.cjs:154-166`): hits the 401 path and asserts the redirect.**
  - Sequence: sign in, build a confirmed pack, wait for the Draft button, clear cookies, click Draft.
  - The click goes through `act("draft")`, which calls `api()`. The 401 `not_signed_in` dispatches SESSION_ENDED, and `App.tsx:67` then navigates to `/login?reason=session-ended`. The test asserts both the URL and the message.
  - A confirmed pack has no in-progress polling, so no background request can cause the redirect before the click. If one did, the click would fail on a detached button rather than pass.
  - The TESTPLAN U4 row is updated to match.

## Critical issues
None.

## Suggestions (optional, non-blocking)
- **S1:** In U4, wrap the Draft click in `page.waitForResponse(r => r.url().endsWith("/draft") && r.status() === 401)`. The test itself would then prove the redirect came from the click; today that proof is in the server log.
- **S2:** Playwright discourages `networkidle` in general. It is fine here because the pages have no background polling. If polling is ever added to pack pages, switch to waiting for each `/api/packs/{id}/*` response.
