# T-419 build: T-418 review suggestions S1 and S2 (tests only)

File changed: `app/tests/e2e/tender_regression.cjs`. No product code changed.

- S1 (U4): the "Draft the answers" click is now `Promise.all([page.waitForResponse(r => r.url().endsWith("/draft") && r.status() === 401), draft.click()])`, so the test itself proves the 401 came from the click.
- S2 (T2): `waitForLoadState("networkidle")` replaced by `waitForResponse` waits, registered before `goto`, for each GET the page loads: pack (`""`, `/documents`, `/requirements`, `/status`), checklist (`/requirements`, `/status`), coverage (`/coverage`, `/status`). Matched on exact pathname `/api/packs/{id}{suffix}`.

## Run
`scripts/e2e.sh` runs the whole suite and has no way to pick one spec, so I ran a temporary copy (not committed) with the scenario loop limited to `tender_regression` (plus core_flow), same server setup:

    cd app && npm ci --prefix frontend
    PYTHON=/usr/bin/python3 E2E_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/starter_e2e_t419 <temp copy of scripts/e2e.sh>

Result, run twice: both runs, every `tender_regression` scenario printed `E2E PASS` (including T2 and U4, plus F7, U2 x2) and `core_flow` passed; no FAIL. The full 8-spec suite was not re-run (only this spec changed).
