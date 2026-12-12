# T-398 slice 2 (T-398b): browser regression tests for F6, F7, T2, U4, U2, U1

Branch `p/sme-council-tender-drafting/T-398b`. No frontend or backend source changed; only tests, `scripts/e2e.sh` and TESTPLAN.

## Added
- `app/tests/e2e/tender_regression.cjs` (new, in the `scripts/e2e.sh` loop), 6 scenarios:
  - F6 offline on submit: Upload (Evidence) and Create pack with `context.setOffline(true)` give the alert "Can't reach the server. Check your connection and try again."; the button is enabled again; the chosen file and typed title are kept; back online the same click works; exactly one "Offline pack" exists afterwards.
  - F7 slow network: every `/api/**` call held 3 s. Packs page shows "Loading…" and no alert, then the pack link, no alert, no Loading left; the pack page also loads without an error.
  - T2 tenant isolation: tenant B (second browser context) opens `/pack`, `/checklist`, `/coverage` with A's pack id: alert "That tender pack doesn't exist.", none of A's title, buyer, filename or company on the page, no action buttons, B's pack list empty; A still sees its pack.
  - U4 expired session: cookies cleared, click Upload -> `/login?reason=session-ended` with "Your session ended, please sign in again."; sign in again, clear cookies, click Create pack -> same redirect and message.
  - U2 double click: `dblclick` on Upload (evidence), Create pack (also the tender upload), Find the requirements, Confirm the checklist, Draft the answers, Check the claims, Sign off this pack: 1 server request each (counted from `page.on("request")`); and Try with sample data: 1 request, 1 pack. Export stays in `tender_export.cjs`.
- `app/tests/e2e/tender_layout.cjs` extended (U1): sample pack, 375px, 11 routes (`/`, `/packs`, `/pack`, `/checklist`, `/draft`, `/coverage`, `/evidence`, `/settings`, `/team`, `/help`, `/welcome`): page loaded (no "Loading…"), heading shown, `scrollWidth <= innerWidth`.
- `app/scripts/e2e.sh`: runs `tender_regression`; the e2e API server now sets `AUTH_RATE_LIMIT_PER_MINUTE=100` and `SIGNUPS_PER_IP_PER_DAY=200`. Reason: the suite signs up about 20 firms from one IP, and the defaults (10 per minute, 20 per day) returned 429 on sign-up mid-suite. Only the throwaway e2e server is affected; production defaults are unchanged.
- `TESTPLAN.md`: T2, F6, F7, U1, U2, U4 now `AUTO`; section 6 lists the rows still HUNT-RUN.

## Results
Full run `NODE_PATH=$(npm root -g) bash scripts/e2e.sh`: 16 `E2E PASS` lines, 0 FAIL, exit 0 (tender_flow, refusal, limits, unicode x2, layout, export x3, regression x6, core_flow). Run twice in a row, both green (16 PASS each).

## GAPs and bugs
None found. All assertions use the expected behaviour from TESTPLAN; nothing weakened. Waits are state-based; the only timers are the simulated 3 s network delay (F7) and a 1.5 s window after a double click in which a second request would have shown up (a negative can only be checked by letting time pass).

## Not done
U5 (second-tab logout), F1, F3, F4 (need killing Postgres or a failing AI), F5, L2, L3.

## Notes for the reviewer
- U4 uses one sign-up on purpose (the sign-in limiter); it signs in again with the same credentials.
- Environment: created `backend/.venv` and ran `npm ci` in frontend (both git-ignored), started Postgres 16 and role `studio`.
