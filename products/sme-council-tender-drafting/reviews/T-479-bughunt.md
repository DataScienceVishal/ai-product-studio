# T-479 bug hunt on main (01c0b028)

## Environment
- Fresh sandbox: Postgres 16 was installed but DOWN (pg_lsclusters: 16 main down) and had no `studio` role; backend had no venv; frontend had no node_modules.
- Done to get going: `pg_ctlcluster 16 main start`; created role studio (superuser, password studio) via psql as postgres; python venv in the scratchpad with backend/requirements-dev.txt; `npm ci` in app/frontend; NODE_PATH set to the global node_modules so require('playwright') works (Chromium pre-installed, no playwright install). No product code changed, nothing committed (node_modules/venv are outside tracked files).
- Finding (info, B-479-0): app/scripts/e2e.sh assumes all of the above and gives no hint when Postgres or the venv is missing; a fresh run needs a setup step documented in the TESTPLAN HUNT line.

## Commands
- `PYTHON=<venv>/bin/python E2E_LOG_DIR=<scratch>/logs bash app/scripts/e2e.sh` (AI_PROVIDER=fake, full suite, about 6 min).
- Ad hoc probes: a copy of e2e.sh (scratchpad/stack.sh) that starts the same stack and runs scratchpad/hunt.cjs (2 versions, Playwright using tests/e2e/helpers.cjs).

## E2E result
26 of 26 scenarios PASS, 0 FAIL (core flow, refusal, limits, unicode, larger pack, layout 375px, export Indic + double click, Urdu dir, C10 sample pack, F6, F7, T2, U4, U2 x2, F5, U5, F1, F3, F4, flag-first review, T-468 x3, core_flow). The F-9 review UI, T-445/T-455, T-467 and T-298 merges show no regression in e2e. Output: /tmp/claude-0/-home-user-ai-product-studio/1737e0b0-1302-5009-9329-c5fba75ce06e/scratchpad/e2e.out

## Findings
None high or medium. Two low items, one of them unconfirmed.

- B-479-1 (low, unconfirmed timing): On a signed-off pack, the answer page may show the Edit, Redraft and Check buttons before the pack status has loaded. Code: tender.tsx line 1221 gates them with `!locked`, and `locked` is false while `status` is still undefined. Repro: sign off a pack, open pack, Open answer, look at the buttons straight after "Draft (version" appears. My probe counted 1 Edit button at that moment (first run); the 3 s later re-count did not run because the second probe stopped early. Expected: no edit buttons until status says the pack is open. Actual: Edit visible, at least briefly. Saving is still refused by the server (PUT draft after sign-off gives 409 pack_locked "This pack is already signed off.", verified), so no data risk. Screenshot: /tmp/claude-0/-home-user-ai-product-studio/1737e0b0-1302-5009-9329-c5fba75ce06e/scratchpad/shots/signed-answer.png
- B-479-2 (low, design question): A draft over its word limit (400 words against a 150 limit) is saved with 201 and the page shows "400 words of 150" with an Over the limit badge. Export is blocked later by the over_limit gate rule (gate.py line 226). Not a bug if intended; no inline warning appears on the Save button itself. Screenshot: /tmp/claude-0/-home-user-ai-product-studio/1737e0b0-1302-5009-9329-c5fba75ce06e/scratchpad/shots/long-answer.png

## Passed (probes)
- 150, 151 and 400 word answers via PUT: saved, count and badge correct, 150 not flagged as over (boundary OK in the badge).
- Sign-off by double click: one sign-off, export button appears. Browser Back after sign-off lands on the pack page and shows "Signed off"; Forward returns fine.
- Edit after sign-off: 409 pack_locked. After Reopen for edits the PUT works and the sign-off button is disabled with no Export button (pack not exportable until re-check and re-sign).
- F-5 drafting_running: with the AI held and a redraft running, the pack page disables Check with the hint "Step 1 is still running. Wait for it to finish." and the API answers 409 drafting_running with "Drafting has not finished: wait for it to end, then check the claims." (screenshot /tmp/claude-0/-home-user-ai-product-studio/1737e0b0-1302-5009-9329-c5fba75ce06e/scratchpad/shots/409-pack.png). Answer-page Check button is disabled in the same state.
- Whole-pack Draft with every question drafted: 409 nothing_to_draft with a plain message.

## Not verified (ran out of time or probe error)
- drafting_incomplete in the UI: my probe added a checklist item but left it "proposed" (not confirmed), so it was not counted as undrafted and Check was correctly accepted (202). Needs a confirmed new item; covered by unit test tender.test.tsx line 1208 only.
- Export after reopen plus edit, and the export download itself: my first probe used POST on a GET route (my error, 405). The export path is covered by tender_export.cjs (PASS).
- Flag-first accept/fix with empty or very long rewrite text, double click Draft/Check: covered by T-468 and U2 scenarios (PASS); no extra probing.
