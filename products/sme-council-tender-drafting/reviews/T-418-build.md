# T-418 build note (S1-S3 from T-398b-review)

Changes (tests only, no product code):
- S1 `tender_layout.cjs` U1 loop: replaced the strict `getByText("Loading…").waitFor({state:"detached"})` with
  `page.waitForFunction(() => !document.body.innerText.includes("Loading…"))` (30 s). Tolerates several placeholders; the
  overflow check still runs after it.
- S2 `tender_regression.cjs` T2 loop: `waitForLoadState("networkidle")` after the alert and before reading `innerText`.
  A first attempt also waited for "Loading…" to vanish; it timed out because some lists on a missing pack keep their placeholder
  by design, so that wait was dropped (noted in a code comment).
- S3 `tender_regression.cjs` U4: third cycle: sign in, build a confirmed pack, clear cookies, click "Draft the answers",
  expect the `/login?reason=session-ended` redirect and message. TESTPLAN U4 row updated.

E2E (own DB `starter_e2e_t418`, ports 8418/4418), full `scripts/e2e.sh`: run 1 and run 2 both exit 0 with 16 "E2E PASS" lines
and 0 FAIL lines.

S1 mutation: appended a 2000px-wide div before `wide()` in the U1 loop. Result: `E2E FAIL (tender layout at 375px): route /: page
is 2000px wide in a 375px window`. Mutation reverted (git checkout); the committed file has no mutation.
