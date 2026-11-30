# Review: p/sme-council-tender-drafting/T-250 (security M1: tender AI verification gate and per-minute limiter)

- Branch head: `63ab126b`, diffed with `git diff origin/main...origin/p/sme-council-tender-drafting/T-250` (12 files, +151/-23)
- Reviewer: reviewer agent, 2026-11-30
- **Verdict: CHANGES** (one small blocking fix, finding 1)

## Summary

The route side of M1 is fixed correctly. A new `ai_allowed` dependency (deps.py:81-90) runs the `ai:{tenant}` limiter and then the starter's `email_not_verified` rule. It sits on all four queue routes (extract, draft, redraft, check), so the 403 or 429 is raised before the route body runs. That means no `ai_tasks` row is written and no pack status changes. The rule matches the starter (notes.py:98, 104-105). Paid and mock plans (`status != "trialing"`) are not affected. Members are always verified, because invite acceptance sets `email_verified_at` (team.py:153).

The handler re-checks work for extract and draft. They do not work cleanly for claimcheck. The new `email_not_verified` refusal is raised before the handler's `try/finally: finish_check`, so the pack stays in `checking`. The UI then disables every AI button. The existing `plan_required` refusal on the same line has had this bug since before this branch, and it is the more realistic path. The fix is two lines.

## Evidence

- `tests/test_tender_ai_gate.py`: **6 passed** (3.4 s).
- Targeted suites (ai_gate, claimcheck, draft, extract, ingest, review, t199, export, tenancy): **275 passed** (115 s). Command: `env -u AZURE_OPENAI_ENDPOINT -u AZURE_OPENAI_API_KEY TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/rv250_test pytest -q -o addopts=""`.
- I wrote a probe as a throwaway test file, ran it once in the worktree and deleted it. It took a confirmed, drafted pack, queued `/check` (pack goes to `checking`), changed the state, then ran `runner.run_one`:

```
PROBE failed email_not_verified pack: checking     <- owner unverified at run time (new path)
PROBE failed plan_required pack: checking          <- trial ended between queue and run (pre-existing path)
PROBE draft failed email_not_verified pack: drafting      (fine)
PROBE extract failed email_not_verified pack: uploaded    (fine: extract_handler resets the pack)
```

## Brief checklist

| Item | Result |
|---|---|
| (a) All four routes return 403 before any row or state change; limiter returns 429 | PASS. The dependency runs before the route body. The test asserts 403 on all four and 0 `ai_tasks`. The 429 test checks that the task count is unchanged and that the bucket is shared across routes. |
| (b) Handler re-checks fail tasks cleanly with the right rule | PARTIAL. Extract and draft are clean. Claimcheck wedges the pack (finding 1). The rule's subject differs between route and handler (finding 3). |
| (c) Other AI-spending paths missed | PASS. There are only three `AITask(` sites (routes/tender.py:264, 376, 482), all behind `ai_allowed`. `provider.complete` is called only from `tender/llm.py:229`, which only the three handlers reach. Nothing chains tasks automatically. Evidence ingest is BM25 with no embeddings. Reopen, sign-off and export make no AI calls. |
| (d) Frontend handling of 403 and 429 | Acceptable. `errorText` shows the server message in the pack page's problem alert. There are gaps (finding 4). |
| (e) Test fixtures and test meaning | PASS. Adding `verify_email` to the shared `client` fixtures and to the "other tenant" users is needed. Without it the cross-tenant tests would get 403 and stop proving 404 isolation, so the change keeps them meaningful. The settings fixture is function-scoped, so the `ai_rate_limit_per_minute = 2` mutation does not leak. e2e runs with `REQUIRE_EMAIL_VERIFICATION=false` (scripts/e2e.sh:37), so it is unaffected. |

## Critical issues

### 1. Claimcheck handler refusals leave the pack stuck in `checking`, and the UI locks up (blocking)

- **Where:**
  - app/backend/app/tender/claimcheck.py:1395-1398. The new `if unverified: raise` and the existing `if not allowed: raise` come before the `try:` at :1401, whose `finally: finish_check(...)` (:1421-1422) is what moves the pack out of `checking`.
  - The failure hook (`reset_pack_after_exhausted`, :1450-1452) runs only on `attempts_exhausted` (runner.py:54-58), not on an `AppError` from the handler (runner.py:117-119).
- **Why it matters:**
  - `queue_check` sets `pack.status = "checking"` (routes/tender.py:484). After this refusal nothing resets it, and no sweep touches `checking`.
  - In the SPA, `isBusy` is true for any pack in `checking` (frontend/src/pages/tender.tsx:70-71). So "Find the requirements", "Draft the answers", "Check the claims" and "Redraft" are all disabled (tender.tsx:270, 275-276, 615-616). `FailedTask` is hidden (:112), and the progress line says "Checking claims… this page updates by itself" indefinitely.
  - The user cannot recover from the UI, even after verifying or paying. Only a direct `POST /check` would clear it.
  - The `plan_required` path is realistic: a trial that ends while a check is queued wedges the pack, and upgrading does not unwedge it.
  - The new `email_not_verified` path is reachable at deploy time, by check tasks that unverified trial tenants queued before T-250.
  - Probe output is above.
- **Fix:** either move both refusals inside the `try:`, or call `finish_check(sessions, task)` before raising. Then extend `test_handlers_recheck_verification_and_fail_the_task_cleanly` (or add a test) so the claimcheck case starts from a pack in `checking`, queued through the route, and asserts the pack returns to `drafting`. Add the same assertion for `plan_required`.

## Suggestions (non-blocking)

2. **The handler tests do not exercise the pack-state reset.** tests/test_tender_ai_gate.py:72-83 inserts an `AITask` directly against a pack in `uploaded` with no documents or drafts. That is why it missed finding 1. Queue through the real route (with a verified user, then unverify) and assert both `task.error_code` and the pack status. The extract case should assert `uploaded` or `review`, not `extracting`.

3. **The route and the handler check different people for verification.**
   - The route checks the requester (deps.py:87). The handler checks "some owner of the tenant is verified" (deps.py:72-78).
   - Today this is safe: members can only be created by a `verified_owner` invite (team.py:66) and are verified at acceptance (team.py:153), and nothing ever clears `email_verified_at`.
   - The rules diverge in one case: invites sent while `REQUIRE_EMAIL_VERIFICATION=false`, then the flag is turned on. A verified member's tasks then pass the route and fail in the handler, and that member cannot fix it.
   - The two options are to store `created_by` on `AITask` and re-check that user, or to document in the `tenant_ai_unverified` docstring that the owner rule is deliberate and why. Neither is a security hole: the handler rule is at least as strict as the route rule in practice.

4. **Frontend gaps (UX only):**
   - (a) `VerifyBanner` with its "Send it again" button is rendered only on the dashboard (frontend/src/pages/app.tsx:13). On the pack page an unverified trial user can upload the tender and all their evidence, then gets "Confirm your email address to use the AI during your free trial." with no resend link. Show the banner in the pack view, or disable the AI buttons with a hint when `email_verification_required && !email_verified && subscription.status === "trialing"`. The billing page already does the same for the portal (app.tsx:97).
   - (b) After finding 1 is fixed, `FailedTask` (tender.tsx:114) will show "did not finish (email_not_verified). You can run it again." Map `email_not_verified` and `plan_required` to plain words ("Confirm your email, then run it again" / "Choose a plan").
   - (c) No frontend test covers the 403 or 429 on these buttons.

5. **Order of refusals differs from the starter.**
   - The starter returns 402 `plan_required` before 403 (notes.py:102-105).
   - Here an expired, unverified trial user gets 403 "confirm your email" at queue time. Once verified, the task is accepted and then fails with `plan_required` in the handler. The handlers also check `unverified` before `allowed`.
   - This is minor. Checking `ai_access` in `ai_allowed` first (402) would match the starter and save a dead task. That would also close the separate pre-existing gap that the queue routes never check plan access.

6. **The limiter counts idempotent and refused calls.** A repeated POST that returns the live task, and 404 or 409 responses, all use up a slot. This is the same as the starter (the limiter runs before `_get`), and 20 a minute is generous, so it is acceptable. It is worth one line in the dependency's docstring.

## Security notes

- No injection, authz or tenant-isolation regressions. `ai_allowed` builds on `current` and uses the same request-scoped session (FastAPI caches the dependency).
- A 403 before the 404 for another tenant's ids leaks nothing, because the 403 does not depend on the id.
- `db.rollback()` before raising is harmless.

---

## Re-review at 092446db (2026-11-30)

**Verdict: PASS**

### What changed since 63ab126b
- **Finding 1 (blocking): fixed.** The claimcheck refusals now sit inside the `try` (claimcheck.py:1398-1402), so `finish_check` always runs and moves the pack out of `checking`.
  - Probe rerun (temporary test file, deleted afterwards): `PROBE failed email_not_verified pack: drafting` and `PROBE failed plan_required pack: drafting`. Before the fix both ended in `checking`.
- **Finding 2: fixed.** `test_handlers_recheck_and_fail_the_task_cleanly_and_free_the_pack` now queues through the real route with a verified owner, then breaks verification or plan access. It runs 3 kinds × 2 causes and asserts both the task's `error_code` and the pack status afterwards.
  - I checked that this test now catches finding 1. With claimcheck.py restored to the merge commit's version (`d6f3037b`, before the fix), the `claimcheck-email_not_verified` and `claimcheck-plan_required` cases **fail** and the other 8 pass. File restored afterwards; worktree clean.
- **Finding 3: documented.** The `tenant_ai_unverified` docstring explains the owner rule and why it matches the route rule in practice. Acceptable.
- **Finding 4:**
  - (b) done: `failedTaskText` maps `email_not_verified`, `plan_required` and `rate_limited` to plain words and keeps the generic text for other codes, with 2 vitest cases.
  - (a) not done: there is still no VerifyBanner or resend link on the pack page. This is UX, not security. It goes on the backlog, not a blocker.
- **Finding 5: fixed.** `ai_allowed` now checks in the starter's order: limiter (429), then `ai_access` (402), then verification (403). `ai_access` honours `billing_enabled`, so demo and billing-off deployments are not locked out. `test_a_tenant_with_no_plan_access_is_refused_402_at_queue_time` covers all four routes and asserts 0 `ai_tasks`. The local import of `billing` avoids an import cycle.
- **Finding 6: documented** in the `ai_allowed` docstring.

### Merge with main (T-256)
- `git diff origin/main...092446db --stat` shows only the T-250 files: deps.py, routes/tender.py, claimcheck.py, draft.py, extract.py, the 7 test files, tender.tsx, tender.test.tsx and this review.
- `git diff 29756cba d6f3037b` (main side to merge result) is exactly the original T-250 diff (12 files, +151/-23). Its only removed lines are the old `Depends(current)` signatures and the old `deps` imports.
- T-256's cite.py, evidence.py and test_tender_bughunt_t249.py changes arrived unchanged. Nothing was dropped.

### Tests (my runs)
- Targeted backend suites: **455 passed** in 135 s, 0 failed. The suites were test_tender_ai_gate (10), claimcheck, draft, extract, ingest, review, t199, export, tenancy, test_tender_bughunt_t249, test_tender_cite and test_billing.
- I did not run vitest or tsc because the worktree has no `node_modules`. The builder reports vitest 235 and tsc clean. The frontend change is a pure function plus its call site.

### Remaining (non-blocking, backlog)
- 4a: show VerifyBanner (with "Send it again") on the pack and evidence pages, or disable the AI buttons with a hint for unverified trial users.
- `FAILED_REASON.rate_limited` never shows for a task, because the per-minute limiter refuses at queue time and never fails a task. Handler budget refusals use other codes. This is harmless.
