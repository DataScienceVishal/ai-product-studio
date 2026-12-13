# T-451b: fix stale e2e assertions

Changed only `app/tests/e2e/tender_flow.cjs`.

- Step 3: both evidence files go in one `setInputFiles` pick (the real T-442 flow). The test then waits, per row of `evidence-results`, for the file name and its own `Added (N passages)` result.
- Step 5: asserts `N supported claims (no action needed)` (T-443 F-9) and the `supported-claims` details element.
- Flag-first page (new): with the fake AI every claim is supported, so `review-card` count is 0 and no `To review:` text shows.

Result: `app/scripts/e2e.sh` exit 0 twice (E2E_DATABASE_URL=.../t451b_e2e), 21 `E2E PASS` lines each (corrected from 20 in T-452), including "tender core flow (7 steps)" and "core flow".
No product code changed.
