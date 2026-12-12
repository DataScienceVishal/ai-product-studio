# DOD: Sellable (G4) gap audit, sme-council-tender-drafting (T-380)

Audited 2026-12-11 by qa at main `609cd427`, against `playbooks/definition-of-done.md` (8 sections). Q-25 was answered A (private demo pack and G4 prep). This is an audit, not a G4 verdict: **G4 is not passed.** Paths are under `products/sme-council-tender-drafting/` unless they start with `.github/` or `state/`. "app" = `app/`.

**Summary:** 26 rows audited (the checklist's bullets, with two selling-locked rows added): **PASS 10, PARTIAL 11, GAP 3, N-A-until-unlock 2**. What exists is strong in the engine (tenant isolation, auth, caps, claim check, e2e, privacy docs, security reviews). What is missing is everything outside the engine: nothing is deployed, there is no CI for this product, no landing page or tender-specific FAQ, no sample-data start or demo account in the app, no BRIEF.md at the product root, and the handover docs are the starter's, not this product's. Running tests: 691 tests passed on a local Postgres 16 (details in "Tests I ran"). I did not re-run the browser e2e (no `frontend/node_modules`, no Playwright browser set up here), so e2e lines cite earlier QA output and are PARTIAL or marked as not re-run.

Status key: PASS = I checked code and (where possible) ran the test. PARTIAL = built but evidence is weak, shared with the starter, or something material is missing. GAP = not built. N-A-until-unlock = locked by `unlock selling`.

## Tests I ran (this session, local Postgres 16 on port 5433, throwaway cluster, torn down after)

Setup: `python3 -m venv` plus `pip install --require-hashes -r app/backend/requirements-dev.txt` (ok). `TEST_DATABASE_URL=postgresql+psycopg://studio:studio@127.0.0.1:5433/qa_test`, run from `app/backend`.

```
A) pytest tests/test_auth.py tests/test_tenancy.py tests/test_platform.py tests/test_tender_t254.py \
   tests/test_tender_caps_t253.py tests/test_billing.py tests/test_hardening.py tests/test_ai.py \
   tests/test_cost_guard.py tests/test_migrations.py
   -> 504 passed, 1 warning in 72.44s (0:01:12)
B) pytest tests/test_tender_model.py tests/test_tender_ingest.py tests/test_team.py \
   tests/test_cookies_and_limits.py tests/test_ratelimit_redis.py
   -> 187 passed, 1 warning in 40.91s
C) pytest tests/test_auth.py tests/test_tender_model.py tests/test_platform.py -rA
   -> 46 passed, 1 warning in 6.07s   (named results used below, e.g. PASSED test_account_deletion_removes_only_that_tenant)
```
Not run: the other ~140 test files (claim-check suites, eval, frontend vitest), `scripts/e2e.sh` (browser), `infra/test-*.sh`, the 13,000+ whole suite. Nothing was edited or committed other than this file.

## 1. Works for real

| Line | Status | Evidence | Missing |
|---|---|---|---|
| Deployed on Azure at a stable URL; private (noindex, not linked) | **GAP** (noindex part PASS) | No live deploy: `state/BUDGET.md` row "sme-council-tender-drafting ... planned (T-184; nothing created)"; shared Postgres/ACR/CAE are "planned"; `reviews/T-248-security.md` line 3 "Nothing is deployed". Deploy path exists but is the starter's: `app/infra/main.bicep` + `app/infra/*.sh` + `app/infra/README.md` runbook; `app/infra/main.bicepparam` line 9 still `param appName = 'starter'`, image default `acrstudioznp96r.azurecr.io/starter:not-set`. Only workflow is `.github/workflows/_starter-deploy.yml`; `ls .github/workflows` shows no tender workflow. noindex: `app/backend/app/main.py:32` (`x-robots-tag: noindex, nofollow`), `app/frontend/index.html:6`. | Needs Vishal: set `STUDIO_AZURE_APPROVED=yes` and approve shared resources (Q-5 follow-up, DESIGN.md section 12). Then: tender deploy workflow, `appName=tender`, image, migrate/purge/cancels jobs, AI provider `azure` with a gpt-5-mini deployment. |
| Sign-up/sign-in, strong hashing, expiring sessions, password reset | **PASS** | argon2id: `app/backend/app/security.py:19` (`PasswordHasher()`). Sessions expire: `config.py:63` `session_days: int = 7`; `routes/auth.py:84-85`. Tests run: `tests/test_auth.py` all pass (inside run A and C): `test_only_hashes_are_stored`, `test_expired_session_is_rejected`, `test_password_reset_flow`, `test_expired_reset_link_is_refused`, `test_login_is_rate_limited`, `test_writes_without_csrf_header_are_refused`. | Real email is outbox-only (no email adapter approved), so reset and verification mails are not delivered in a demo: see Section 3 row on external calls and "Gaps". |
| New user completes the core job with own data in under 10 minutes | **PARTIAL** | Core flow works end to end on scripted AI: `app/tests/e2e/tender_flow.cjs` ("E2E PASS: tender core flow (7 steps)"), `reviews/T-192-e2e-qa.md` lines 6-8 (two clean runs, not re-run by me). Time bar is open: `reviews/A9-check.md` line 3 "Verdict: PENDING (stopwatch not run). Machine part 186.8 s". Live AI is slow and trial caps allow about one draft-plus-check pair a day (`gtm/DEMO-SCRIPT.md` line 11). Also SPEC acceptance A9 uses 15 minutes of user time, DoD says 10 (bar set to 10, DECISIONS 2026-12-12 run 0bcb). T-385 machine walkthrough (`reviews/T-385-results.md`, reviewer PASS re-check 1): small 2-question job about 8 to 10 min central with realistic answers (borderline); full demo job (9 questions, demo library) estimated 29 to 33 min central, over 10 and 15; review reading and flagged claims dominate, not model wait. Human stopwatch pending (kit: `reviews/T-385-stopwatch-kit.md`). | Stopwatch run with a real user's own pack on the live model; reconcile 10 vs 15 minutes; confirm a first-day trial can finish one pack. |
| Tenant isolation proven by a test | **PASS** | Ran: `tests/test_tender_model.py::test_every_new_object_is_404_for_another_tenant`, `::test_composite_fk_refuses_a_cross_tenant_child`, `::test_account_export_covers_the_new_tables_and_only_own_rows`; `tests/test_tender_ingest.py::test_no_cross_tenant_retrieval`, `::test_delete_other_tenants_document_is_404`, `::test_df_is_per_tenant`; `tests/test_tender_t254.py::test_owner_can_sign_off_and_cross_tenant_is_404`; `tests/test_tender_ai.py::test_the_cache_is_per_tenant` (all green in runs A and B except the `test_tender_ai.py` one, which exists but was not re-run in this audit). DB-level backstop: composite FKs `(tenant_id, parent_id)` (DESIGN.md line 60). `reviews/T-248-security.md` "1. Tenant isolation: PASS". | Nothing for the bar. Two-tenants-side-by-side in the browser is not covered by e2e (only API tests). |
| Demo account with realistic sample data | **PARTIAL** | Sample data exists as files: `demo-data/evidence/*.md` (11 evidence files for fictional Harrowmere), `demo-data/packs/S01..` docx, `demo-data/SOURCES.md`. Demo script says to sign in and have S04 "already extracted, drafted and checked from a recorded run" (`gtm/DEMO-SCRIPT.md` line 11). No seeding script or fixture in `app/scripts/` (only `check_built_html.py`, `e2e.sh`) and no "Harrowmere" string in `app/frontend/src`. | A repeatable seed (script or button) that creates the demo tenant, uploads the evidence, and loads one pack with recorded extract/draft/check results. Currently manual. |

## 2. Payments in test mode

| Line | Status | Evidence | Missing |
|---|---|---|---|
| Plans, free trial and early-customer offer behind a payment adapter | **PARTIAL** | Adapter interface and plans exist: `app/backend/app/billing.py:52-56` (`PLANS`: trial, starter 2900, pro 7900 are starter placeholders, comment line 50 "Placeholder prices"), `:63-64` `OFFERS` (EARLY50), `:102` `BillingProvider` Protocol, `:160` `MockBilling`, `:248` `StripeBilling`. Trial clock runs: `routes/auth.py:165`. But billing is switched off for this product: `config.py:132` `billing_enabled: bool = False` ("Prices off (tender demo, T-185)", routes not mounted). `SPEC.md` line 129 "Nothing is loaded into `app/billing.py`, and no price appears in the demo". Mismatch found: `PLANS` still holds the starter's placeholder prices, not tender prices. | Tender plans/prices (strategist, but pricing is locked until unlock selling); decide whether the demo shows plans and the EARLY50 offer (needs `BILLING_ENABLED=true` plus `MOCK_CHECKOUT_ENABLED`). Frontend billing page test exists: `app/frontend/src/pages/billing.test.tsx`, not run. |
| Mock adapter with contract tests (until Stripe keys exist) | **PASS** | Mock adapter `billing.py:160`. Contract tests parametrized over mock and stripe: `tests/test_billing.py:127-128` `test_contract_checkout_and_completion[name]`, `:139-140` `test_contract_rejects_bad_signatures`, `:153` `test_contract_ignores_unknown_events`, plus `test_webhook_is_signed_and_idempotent`, `test_checkout_then_mock_payment_activates_plan_with_offer`. Ran: `tests/test_billing.py` inside run A, all green (93 tests in file). Inherited from the starter. | Stripe test mode itself needs keys: **needs Vishal** (business owner's Stripe account, network secret). |
| Never live mode before `unlock selling` | **PASS** | App refuses live keys: `app/README.md` lines 105-106 ("`stripe` (test keys only; live keys are refused)"); `billing.py:58-61` `LIMITED_PROVIDERS = {"mock","stripe"}` gives trial-sized AI to every plan; `billing_enabled=False` default. Tests: `tests/test_hardening.py::test_stripe_test_mode_plans_get_trial_limits_until_selling_unlocks` (run A, green). | Nothing for the bar. R17 (`app/SECURITY.md` line 1077) is closed by the cited test (`test_hardening.py:984`); the live-key refusal is in code at `billing.py:255`. |
| (Selling) live payments, public pricing | **N-A-until-unlock** | `state/MODE.json` selling lock; `gtm/SALES-SHEET.md` line 3 "no price". | After `unlock selling`. |

## 3. Reliability

| Line | Status | Evidence | Missing |
|---|---|---|---|
| Every external call (AI, database, payments) has timeout, retries, friendly error | **PARTIAL** | AI: `config.py:96-101` `ai_timeout_seconds=20` per attempt, `ai_deadline_seconds=25`, worker 180 s; one repair retry on bad JSON: `tests/test_tender_ai.py::test_invalid_json_gets_one_repair_retry_then_fails`; refusal before provider on budget: `::test_a_budget_refusal_stops_before_the_provider`. Payments: cancel calls 8 s timeout + one retry (`app/README.md` "Duplicate and replaced subscriptions"). DB: statement timeout and friendly 5xx JSON: `tests/test_platform.py::test_unhandled_errors_return_json_with_request_id`, `::test_health_reports_database_down` (run A/C, green). Entra token fetch timeout: `app/backend/app/ai.py:219-241`. | No tender-specific failure-injection test list: no `TESTPLAN.md` exists. AI timeout and DB-down paths in the tender background worker (`tender/runner.py`) not shown tested by me. Real Azure OpenAI path is only exercised by the eval harness, not the deployed app. |
| Structured logs with request ids, no secrets or personal data | **PASS** | `app/backend/app/logs.py:21` `request_id_var`, `:47` `JsonFormatter`, redaction safety net. Ran: `tests/test_platform.py::test_log_lines_are_json_and_redact_sensitive_fields`, `::test_request_id_and_security_headers`, `::test_unhandled_errors_return_json_with_request_id` (green). Log policy in `app/DATA.md` "Logs hold request ids, tenant ids and user ids, never emails, names, document text". | Log redaction was not re-tested against tender document text paths by me (security reviews T-248 onward cover it). |
| Tests: unit, API and at least one e2e of the core flow, all green in CI | **GAP** (tests PARTIAL) | 150 files in `app/backend/tests/`; 691 of them run by me green (above). Frontend vitest files: `app/frontend/src/*.test.ts(x)`, `pages/tender.test.tsx`, not run. E2E: `app/tests/e2e/tender_flow.cjs`, `tender_limits.cjs`, `tender_refusal.cjs`, `tender_unicode.cjs`, last QA run `reviews/T-192-e2e-qa.md` (2 passes, 2026-11-28, not re-run now). **No CI**: `.github/workflows/` has only `_starter-ci.yml`, `_starter-deploy.yml`, `azure-spend.yml`, `workflow-lint.yml`; `grep -i tender` on them finds nothing. | A `.github/workflows/sme-council-tender-drafting-ci.yml` (backend pytest with Postgres, frontend vitest and build, migrations check, e2e) and a green run. The full 13,000+ suite needs a time budget in CI. |
| Health check, basic rate limiting, per-customer AI usage cap | **PASS** | Health: `app/backend/app/routes/health.py:17` `/livez`, `:24` `/healthz` (503 when DB down); ran `tests/test_platform.py::test_health_ok`, `::test_health_reports_database_down`. Rate limits: ran `tests/test_auth.py::test_login_is_rate_limited`, `tests/test_tender_caps_t253.py::test_heavy_route_rate_limit` and `::test_rate_limits_are_per_route`, `tests/test_ratelimit_redis.py` (run B). AI caps: `tests/test_ai.py::test_monthly_cap_blocks_further_calls`, `tests/test_hardening.py::test_concurrent_reservations_never_cross_the_cap`, `::test_trials_have_a_daily_ai_cap`, `tests/test_tender_ai.py::test_app_budget_writes_ai_usage_and_refuses_over_the_daily_cap` (exists, not re-run in this audit), `tests/test_tender_caps_t253.py::test_ai_task_cap_per_tenant` (the rest green). | Limits are in-memory per replica (Redis not provisioned; fine at one replica). |

## 4. Security and privacy

| Line | Status | Evidence | Missing |
|---|---|---|---|
| Security PASS on every section of the security checklist | **PARTIAL** | Starter: 8 of 8 PASS at re-test 3 (`app/SECURITY.md` line 3, 2026-11-23). Tender code: `reviews/T-248-security.md` verdict **CHANGES** (0 High, 3 Medium, 7 Low; tenant isolation and authorization PASS). `NEXT.md` line 5: "All T-248 security findings are now closed" (T-254 etc.). Later per-change PASS gates: `reviews/T-333-security.md`, `T-338`, `T-344`, `T-316`, `T-317c`, `T-318`, `T-320`, `T-321`, `T-328`, `T-334`, `T-309..312b-security.md` (all claim-check changes). | No single full 8-section security PASS on the current tender product at current main. Also not covered: the deployed configuration (Azure, Entra DB sign-in, ingress), nothing exists to test yet. R17/R18/R19 from the starter re-test not re-confirmed. Security agent should re-run the gate after deploy. |
| Data inventory, retention rules, delete-my-data path | **PASS** | `app/DATA.md` (66 lines): table-by-table, with retention and "Deleted by" columns including all 12 tender tables; subject requests lines 62-65. Code: `routes/account.py:29` export, `:56` `delete_account`, `:81` `export_me`; `maintenance.py:74` `purge`. Ran: `tests/test_platform.py::test_account_deletion_removes_only_that_tenant`, `tests/test_tender_model.py::test_account_export_covers_the_new_tables_and_only_own_rows`, `tests/test_hardening.py::test_purge_removes_only_what_has_expired`, `tests/test_tender_ai.py::test_purge_removes_only_ai_cache_rows_older_than_90_days` (exists, not re-run in this audit; the rest green). | UK GDPR processor list is still "before launch" (DATA.md "Processors"); Azure OpenAI region (non-UK/EU) is an open question. |
| Privacy policy and terms drafts, marked DRAFT, not legal advice | **PASS** | `app/frontend/src/pages/legal.tsx:7` ("DRAFT for review. Not legal advice"), `:14` `Privacy notice (DRAFT)`, `:43` `Terms (DRAFT)`; routes `/privacy`, `/terms` in `app/frontend/src/App.tsx:10,66`. | Privacy notice already covers tender documents, staff names, Azure OpenAI and France Central (`legal.tsx:12-39`, reviewer T-380). Left: thin Terms, a placeholder support address, and the Azure OpenAI deployment type not stated. Legal review is for the business owner. |

## 5. Onboarding

| Line | Status | Evidence | Missing |
|---|---|---|---|
| First-run onboarding: empty states, optional sample-data start, guided first task | **PARTIAL** | Empty state: `app/frontend/src/pages/tender.tsx:205` "No packs yet. Start one below." The 7-step flow is guided by the page and the checklist/coverage views. No sample-data start: `grep -in sample` finds none in `app/frontend/src/pages/*.tsx` or backend routes. No first-run guide. | A "Try with sample data" button (loads Harrowmere evidence and one pack, reusing the Section 1 seed), a first-task prompt (upload a tender, then evidence), and empty states for evidence library, checklist and coverage. Needs a QA pass on mobile width, Hindi, Tamil and Urdu input: not done. |
| Help page or FAQ | **PARTIAL** | `app/frontend/src/pages/app.tsx:323` `Help()`: 3 generic questions (data separation, what the AI sees, delete my data), served at `/help` (`App.tsx:10`). | Tender-specific FAQ: what NEEDS FIRM INPUT means, what "attest" does, why export is blocked, scanned PDFs unsupported, what the tool will not claim (content exists in `gtm/LIMITS.md`). |

## 6. Go-to-market kit

| Line | Status | Evidence | Missing |
|---|---|---|---|
| Landing page: problem, demo visuals, pricing (trial and offer), FAQ, private | **GAP** | None in the product: no `gtm/LANDING*`, no landing route in `app/frontend/src`; `ls gtm/` = `DEMO-SCRIPT.md LIMITS.md SALES-SHEET.md`. | Private landing page (noindex) with problem, screenshots, FAQ. Pricing section blocked: `SPEC.md` line 126-129 says no price set (parity with CleanTender at 99 GBP a month, "price is not a reason to buy"); pricing needs strategist and unlock selling. |
| Five-minute demo script | **PASS** | `gtm/DEMO-SCRIPT.md` (63 lines): timed beats table with button names matched to `tender.tsx`, mandatory known-limits beat. Refreshed 2026-12-11; `reviews/demo-check-20261211.md` exists (not read in depth). | Depends on the seed and a live-model run being repeatable. |
| One-page sales sheet for the business owner | **PASS** | `gtm/SALES-SHEET.md` (59 lines): job, how it works, T-341 blind-test result (18/20 and 0/10, `eval/t341/`), what it won't do, limits, comparison. Marked DRAFT, no price. | Review wording against `gtm/LIMITS.md` before any handover. |
| Competitor table with sources | **PARTIAL** | `gtm/SALES-SHEET.md:40-48` table vs CleanTender (https://cleantender.co.uk/, re-read 2026-11-26); `SPEC.md` lines 106-126 (anchors: BidWriter 49/149/279/799 GBP a month, Thornton & Lowe 2,750 GBP + VAT a year, freelance writer 500 GBP a day), "sources in section 7". Facts are the vendors' own pages "not independently confirmed". | One competitor in the table; BidWriter, Stotles, Thornton & Lowe, freelance bid writers are only price anchors. A fuller table with URL and date per row (gtm agent). Pricing research is public-source only (no contact). |
| Outreach, pitching, live pricing | **N-A-until-unlock** | `state/MODE.json`; sales sheet header "selling locked". | After `unlock selling`. |

## 7. Comprehension brief

| Line | Status | Evidence | Missing |
|---|---|---|---|
| `products/<slug>/BRIEF.md` by the teacher agent, per `comprehension-brief.md` | **PARTIAL** | The brief exists at `app/BRIEF.md` (194 lines, "Refreshed 2026-12-11 after the T-341 blind test", diagram first, file-sourced claims), not at the required root path: `ls BRIEF.md` at the product root = not found. `reviews/brief-check-20261211.md` exists (not read in depth). Its own header says it did not re-run tests. | Move or copy to `products/sme-council-tender-drafting/BRIEF.md` (S, teacher), and have a checker confirm it against `playbooks/comprehension-brief.md`. |

## 8. Handover pack (needed for G5)

| Line | Status | Evidence | Missing |
|---|---|---|---|
| README with architecture diagram, runbook (deploy, roll back, rotate keys), cost sheet, known limitations | **PARTIAL** | `app/README.md` is the starter's README (line 1 "# Product starter", diagram line 7-12, "Making a product from it" line 150); not tender-specific. Runbook exists and is good: `app/infra/README.md` (deploy line 3 "This file is the runbook", rollback line 232 `rollback_to`, rotate: line 243 "There is nothing to rotate: no database password"; AI key via network secret). Cost: `state/BUDGET.md` rows, "Sizing the daily AI cap" in `app/README.md`; per-product cost sheet absent. Known limits: `gtm/LIMITS.md`. Tender flow diagram: `app/BRIEF.md` section 1 and `DESIGN.md`. | Product-root `README.md` for the tender product (what it is, diagram, how to run, link to runbook, cost sheet, limits). Runbook items for AI key rotation and the tender worker, and a tested rollback on a real deploy (none yet). |
| Plan to move hosting to the business's own Azure subscription | **PARTIAL** | `app/infra/README.md:347-359` has an "At handover" section (reviewer T-380). `app/DATA.md` notes France Central and "UK hosting is a handover decision". Bicep is parameterized (`app/infra/main.bicep` params for environment, registry, identities), but it lacks the data move, region choice, DNS and the Students-credit note. | Extend the existing "At handover" section in `app/infra/README.md:347-359` (or a `HANDOVER.md` that links it) with: move steps (new subscription, region UK South, Entra DB identities, ACR, secrets, data export/import via `GET /api/account/export` and `pg_dump`, DNS, cost), plus the note that Students credit ending switches the subscription off. |

## Counts

26 rows. **PASS 10**: sign-in and hashing; tenant isolation; mock adapter contract tests; never live mode; logs; health, rate limit and AI cap; data inventory and delete path; privacy and terms DRAFT; demo script; sales sheet. **PARTIAL 11**: under 10 minutes; demo account; plans, trial and offer; external-call timeouts; security checklist; onboarding; help/FAQ; competitor table; brief location; README and runbook; hosting-move plan. **GAP 3**: Azure deploy, green CI, landing page. **N-A-until-unlock 2**: live payments, outreach.

## Gaps, ranked

Ranked first for a private demo to a business owner, then for handover. Size S/M/L; agent in brackets.

Demo-critical
1. **Repeatable demo seed and "Try with sample data"**: script plus button that creates the Harrowmere tenant, loads `demo-data/evidence`, one pack (S04) and recorded extract/draft/check results, with an owner login. M [builder]. Also fixes the sample-data onboarding line and the demo account line.
2. **Tender CI workflow** `.github/workflows/sme-council-tender-drafting-ci.yml`: backend pytest on Postgres, frontend vitest and build, migrations check, e2e; get one green run. M [builder, reviewer]. (Workflow files may need Vishal's approval to merge to main if the repo's rules require it.)
3. **Tender-specific Help/FAQ and first-run empty states** (evidence library, checklist, coverage, first-task prompt). S [builder, strategist for wording].
4. **Create `TESTPLAN.md`** (critical paths, tenants, failure injection for AI timeout and DB down in the worker, Hindi/Tamil/Urdu uploads, mobile width, double click, expired session) and run the bug hunt not yet done on the product root. M [qa].
5. **Stopwatch run for "core job under 10 minutes"** with a first-time user on the live model, and reconcile 10 min (DoD) with 15 min (SPEC A9). S [qa; needs a live AI run within the approved cap].
6. **Move `app/BRIEF.md` to `products/sme-council-tender-drafting/BRIEF.md`** and check against the brief standard. S [teacher].
7. **Private landing page** (noindex, problem, screenshots, FAQ, no price until unlock). M [gtm, builder].

Before any real deployment or handover
8. **Tender deploy path**: `appName=tender`, image name, deploy workflow (`.github/workflows/sme-council-tender-drafting-deploy.yml`), jobs `caj-tender-migrate/-purge/-cancels`, `id-tender-app`, database `tender`; dry-run the Bicep without creating anything. M [architect, builder]. **Needs Vishal** to approve deploy (see below).
9. **Full security gate on the current tender product** (all 8 checklist sections) at current main, then again against the deployed config. M [security].
10. **Product-root README plus `HANDOVER.md`** (diagram, runbook links, cost sheet, key rotation, limits; for the move to the owner's own Azure subscription, extend the existing "At handover" section in `app/infra/README.md:347-359` rather than starting from scratch). M [architect, builder].
11. **Expand competitor table** (BidWriter, Stotles, Thornton & Lowe, freelancers) with URL and date per row. S [gtm].
12. **Terms and privacy finish**: fuller Terms, real support address in place of the placeholder, state the Azure OpenAI deployment type. S [security, builder]; legal review is the business owner's.
13. **Tender plans and offer** loaded into `billing.py`, shown only after the unlock. S [strategist, builder], blocked by pricing decision.
14. **Email adapter** so reset and verification mail works outside the outbox. M [builder]; paid service, **needs Vishal**.

Needs Vishal (not buildable by the studio alone)
- Approve the Azure deploy: shared Postgres, ACR, Container Apps env, Log Analytics (about $5 a month, Postgres about $0 to $18; `state/BUDGET.md`), set `STUDIO_AZURE_APPROVED=yes`. Also the live AI budget for the deployed app (the `ca-starter` $6.10 line is shared).
- Stripe test keys from the business owner's Stripe account, added as a network secret (until then the mock adapter stands).
- A paid email provider (if wanted for real reset and verification mail).
- `unlock selling` before pricing, pitch, live payments or a public page.
- Decision on UK versus France Central hosting and the Azure OpenAI deployment type (data region).

## Notes on evidence quality

- I did not run `scripts/e2e.sh`, vitest, `infra/test-*.sh`, or any eval/live-model test. PASS lines rest on the 691 backend tests I ran plus file and line reads.
- `app/README.md`, `app/SECURITY.md` and parts of `app/DATA.md` are starter documents and carry starter test counts ("820 passed") that I did not measure for this product.
- No bugs filed: no test failed. Bug hunting (mobile, Indic scripts, slow network, double clicks, expired sessions, two tenants in the browser) is not done by this audit; see gap 4. Existing e2e covers Unicode (`tests/e2e/tender_unicode.cjs`), limits and refusal, not re-run.


Reviewer check: `reviews/T-380-review.md` (CHANGES R1-R4, then re-check 1 R5-R6; applied by run 65bb 2026-12-11).
