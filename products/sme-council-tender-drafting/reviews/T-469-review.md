Verdict: PASS

# Review: p/sme-council-tender-drafting/T-469 (follow-ups from T-468 review)

## Summary
Five files: failure wording in `app/frontend/src/pages/tender.tsx`, vitest cases, `tender_t468` registered in `app/scripts/e2e.sh`, the e2e double-click step split into its own scenario with hard assertions, and bug-hunt notes. All T-468 follow-ups are addressed.

- `ai_budget_reached` is now neutral ("AI service paused ... try again later, or contact support"). It no longer promises "tomorrow", which was wrong for the guard trip and fail-closed paths.
- "Answers already written are kept." is appended only when `kind === "draft"` (tender.tsx:223). Extract and claimcheck no longer claim that work was kept.
- The monthly reset now says "1st (UTC)".
- The e2e silent `if (await card.count())` guard is gone. The scenario now waits for `review-card` and the Remove button (it fails on timeout) and asserts exactly 1 PUT.

Evidence: `npx vitest run src/pages/tender.test.tsx` gives 153/153 passed (re-run by the reviewer). Builder reports the full suite at 475/475, tsc clean, and `E2E_ONLY=tender_t468` 4/4 passing (not re-run here).

## Critical issues
None.

## Residual risk: two Remove clicks in the same JS tick (not blocking)
The frontend sends `base_version` on every save (tender.tsx:1108). The backend `edit_draft` (backend/app/routes/tender.py:601) takes `pg_advisory_xact_lock("draft:<req_id>")` and only then compares `base_version` with the latest version. So two PUTs with the same base version are serialised: the first creates version N+1, and the second gets 409 `stale_version`. No duplicate version is created and data stays intact. The only effect is that the user may briefly see a "changed since you opened it" message after a synthetic same-tick double click, which a real double click (~40ms apart) does not trigger. Severity: low. A `useRef` in-flight guard in `fix()` would close it cheaply; do it in a later polish task.

## Fixture reasoning
The reasoning holds. `client` and `db` are redefined per file with different dependencies (for example `client(new_client, outbox)` in draft, extract, claimcheck, ingest and t397, and `client_login` and `db(app)` in demo_seed). Hoisting them into conftest.py would change the scope or setup for some files. Leaving them local is fine.

## Suggestions
1. Add a ref-based in-flight guard in `fix()` (see above) and a vitest case that fires two clicks synchronously.
2. The comment on the `FAILED_REASON` block (tender.tsx:207) still says "say when it resets and that finished work is kept". Update it to match the new split, where the draft-only suffix is added in `failedTaskText`.
3. The e2e uses `waitForTimeout(1500)` before counting PUTs. That is acceptable for an upper-bound check, but waiting for the first PUT's response before the timeout would make the scenario faster and less timing-dependent.

## Suites (Studio Lead, run 8fe1)
Frontend-only diff; backend source unchanged since T-468 full run (14031 passed, 0 failed). Builder: vitest 475/475, tsc clean, E2E tender_t468 4/4 PASS.
