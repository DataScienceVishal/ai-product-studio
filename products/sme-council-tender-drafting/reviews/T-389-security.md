# T-389 Full security and privacy gate (8 sections): sme-council-tender-drafting

**Verdict: CHANGES.** 0 High, 1 Medium, 4 Low. **Urgent: none.** Nothing is deployed (no live URL, no Azure resources for this product), no live secret was found in the tree, git history or the built bundle, and no cross-tenant read was possible.

- Commit reviewed: `d37d7c9d500ebd7b51e3e34c8ba5d28673f39de5` (main, "board: claim T-389, T-391", 2026-12-11 16:19 UTC).
- Date: 2026-12-11. Reviewer: security agent. Read-only: no product code changed, nothing committed by this agent.
- Scope: whole product at `products/sme-council-tender-drafting/app/` (starter base plus tender code), with depth on `backend/app/routes/tender.py`, `backend/app/tender/` (ingest, parse_worker, llm, claimcheck, cite, service), `routes/account.py`, `tender_export.py`, `frontend/src`, `DATA.md`, `infra/`, `Dockerfile`, `.github/workflows/sme-council-tender-drafting-ci.yml`.

## Results by section

| # | Section | Result | Findings |
|---|---|---|---|
| 1 | Auth and sessions | **PASS** | L4 (starter R19, still open) |
| 2 | Authorization and tenant isolation | **PASS** | none |
| 3 | Input handling (SQLi, XSS, CSRF, uploads, path traversal, SSRF, abuse limits) | **FAIL** | M1, L3 |
| 4 | LLM features | **PASS** | none |
| 5 | Secrets | **PASS** | none |
| 6 | Dependencies | **PASS** | none |
| 7 | Privacy | **PASS** | L1 |
| 8 | Infrastructure (config only; not deployed) | **PASS** | L2 |

## What I ran

**Backend tests** on a throwaway Postgres 16 cluster (port 5433, trust auth, `/var/lib/postgresql/t389`, torn down after), venv with `pip install --require-hashes -r app/backend/requirements-dev.txt`, `TEST_DATABASE_URL=postgresql+psycopg://studio@127.0.0.1:5433/qa_test`, from `app/backend`:

```
pytest tests/test_auth.py tests/test_tenancy.py tests/test_platform.py tests/test_hardening.py tests/test_cookies_and_limits.py
  tests/test_verification.py tests/test_tender_model.py tests/test_tender_ingest.py tests/test_tender_t254.py tests/test_tender_t255.py
  tests/test_tender_caps_t253.py tests/test_tender_ai.py tests/test_tender_ai_gate.py tests/test_tender_export.py tests/test_tender_cite.py
  tests/test_tender_bughunt_t249.py tests/test_tender_t396.py tests/test_t396b_db_outage.py tests/test_tender_demo_seed.py tests/test_team.py
  tests/test_spa.py tests/test_cost_guard.py tests/test_ai.py tests/test_billing.py tests/test_text_input.py
-> 992 passed, 1 skipped, 0 failed (progress output; pyproject addopts "-q" suppresses the summary line)
```
`tests/test_tender_l3.py` and `test_tender_l4.py` fail to collect outside the eval harness path (`ModuleNotFoundError: eval`); they are eval tests, not security tests, and were left out. Not run: the ~120 claim-check suites, frontend vitest, browser e2e, `infra/test-*.sh`.

**Probes** (scratchpad, outside the repo; loaded the repo's `tests/conftest.py` as a plugin):
- `test_cross_tenant_spot`: tenant B against tenant A's pack and requirement on 13 routes. All **404** (extract and check gave **403** `email_not_verified` first, because `ai_allowed` runs before the lookup; no existence leak). A still saw its pack (200).
- `test_draft_versions_unbounded`: see M1.
- `m3.py`: T-248 M3 re-test on `apply_rules` (see section 4).

**Tooling:** `pip-audit` on both requirement files, `npm audit` on the frontend lockfile, `vite build` of the frontend in a scratch copy and a grep of `dist/`, `git grep` on HEAD and `git log --all -p -G` over history.

## Evidence per section

### 1. Auth and sessions: PASS
- argon2id hashing (`security.py:19`), sessions 7 days (`config.py:63`) stored as token hashes (`deps.py:34`, `token_hash`), expiry checked on every request (`deps.py:35`). `__Host-session` cookie when secure (`deps.py:17-21`); prod refuses `COOKIE_SECURE=false` (`config.py:183`).
- Tests green in the run above: `test_auth.py` (`test_only_hashes_are_stored`, `test_expired_session_is_rejected`, `test_password_reset_flow`, `test_expired_reset_link_is_refused`, `test_login_is_rate_limited`), `test_verification.py`, `test_cookies_and_limits.py`.
- Starter re-confirmation: **R17 closed**: `billing.py:61` `LIMITED_PROVIDERS = {"mock", "stripe"}`, and the tender budget uses it (`tender/llm.py` `AppBudget.for_subscription`: `limited = sub.status == "trialing" or sub.provider in LIMITED_PROVIDERS`). **R18 closed**: `DATA.md:9-10` lists "last sign-in time" and the restated purge rule. **R19 still open**: see L4.

### 2. Authorization and tenant isolation: PASS
- Every tender route depends on `current`, `owner` or `ai_allowed` (`routes/tender.py`, all 30 handlers read); every row lookup goes through `get_scoped`/`scoped` with `me.tenant.id`, and raw SQL binds `:t` (`delete_document`, `tender.py:150-160`). Owner-only: sign-off (`tender.py:754`), attest and withdraw (`:793`, `:859`, `:867`), reopen (`:901`), sample data (`:77`), deletion of audited packs by members refused (`:110-127`).
- Probe above: 13 cross-tenant calls, all 404/403. Tests green: `test_tender_model.py::test_every_new_object_is_404_for_another_tenant`, `::test_composite_fk_refuses_a_cross_tenant_child`, `test_tender_ingest.py::test_no_cross_tenant_retrieval`, `test_tender_t254.py`, `test_tenancy.py`.
- The `/api/evidence/passages` lookup by display number is filtered on `EvidenceItem.tenant_id` (`tender.py:674`).

### 3. Input handling: FAIL (M1)
- SQL: ORM or bound parameters throughout; no string-built SQL with user input in `routes/tender.py` or `tender/evidence.py`.
- XSS: no `dangerouslySetInnerHTML`, `innerHTML`, `eval` or `new Function` in `frontend/src` (grep empty). The only dynamic `href` is `Link` (`ui.tsx:39`); every call site builds a same-origin path (`tender.tsx:113,223,319,326,338,853,963,982`). `safeNext` refuses off-origin and `//` targets (`auth.tsx:9-20`). SPA CSP `script-src 'self'` with no inline (`spa.py:17`); API CSP `default-src 'none'` in prod (`main.py:36`).
- CSRF: global `CsrfGuard` on all unsafe `/api/` methods (`main.py:43-62`), only the billing webhook exempt; the export GET that writes checks `X-Requested-With` itself (`tender.py:880-881`).
- Uploads: 15 MB body limit per upload route (`main.py:38,236`), per-page 20k chars, per-file 1.5M, per-day 3M chars and 300 pages, per-tenant evidence library 200 MB / 10M chars (`config.py:42-52`, `tender.py:198-268` (`_ingest`: page, char and library checks at 233-245), `:270-290`). Parser in a subprocess with `env={}`, rlimits (AS, CPU, FSIZE=0, NPROC=0, NOFILE), `PR_SET_DUMPABLE=0`, chunked stdout read with a 40 MB cap, duplicate zip names refused (`ingest.py:168-182`, `parse_worker.py:44-62,181-188`). One parse per tenant (`ingest.py:93,209-215`).
- Path traversal: the upload is never written under a client-chosen name (anonymous temp file, `ingest.py:120-130`); the stored filename passes `clean_filename`. Export filename is `safe_filename` (`tender.py:896`).
- SSRF: no route fetches a user-supplied URL.
- **Abuse limits: M1** (unbounded draft versions) and **L3** (one heavy read route without the per-tenant limit).

### 4. LLM features: PASS
- Prompt injection: every input value wrapped in per-call nonce blocks (`tender/llm.py:132-140`) plus the system rule (`llm.py:31`). The model has no tools and no network. Output is rendered as React text, and the DOCX is text-only (T-248 evidence unchanged).
- Claim-check gate fails closed. Re-ran the T-248 M3 probe: draft "Our staff are trained to BICSc standards [E-1]. We guarantee an emergency response within one hour, every day of the year, at no extra cost." with only the first claim from the model now returns the second sentence as `unchecked` and `blocking: True`; a trigger-free commitment ("We will always provide a replacement cleaner at no extra cost to the council.") is also `unchecked`, `blocking: True`.
- Cost: `ai_allowed` (`deps.py:76-95`) applies the `ai:{tenant}` per-minute limit, plan access and the unverified-trial refusal on extract, draft, redraft and check (`tender.py:345,503,515,586`); at most 3 live AI tasks per tenant (`tender.py:65-75`, `config.py:58`); redraft 5 per question per day (`tender.py:524-531`); per-tenant monthly, daily, trial-pool and global daily caps via `reserve()`; app refuses to start if the global cap times price exceeds $6.10 a month (`config.py:118-123,169-174`). Tests green: `test_tender_ai_gate.py`, `test_tender_caps_t253.py`, `test_cost_guard.py`, `test_ai.py`, `test_hardening.py`.
- Citation ids bounded to int32 (`cite.py:24,35`), so T-248 L1 cannot recur.
- Not covered: live prompt-injection runs against the real model (scripted AI only; no spend).

### 5. Secrets: PASS
- `git grep -IE` on HEAD (whole repo) for OpenAI `sk-`, `AKIA`, private-key headers, `whsec_`, Stripe `sk_/rk_ live|test`, Slack `xox`, GitHub `ghp_`/`github_pat_`, `AccountKey=`, `SharedAccessSignature`, Google `AIza`, Telegram bot tokens and JWTs: 3 files hit, all false positives (the pattern list in `reviews/T-248-security.md:43`, a news URL in `state/ideas/fmcg-distributor-claim-reconciler.md:112`, prose in `state/ideas/killed/pepr-packaging-data-pipeline.md:180`).
- `git log --all -p -G<patterns>` over `products/sme-council-tender-drafting`, `products/_starter`, `.github`, `scripts` (4,251 commits in the repo): no added lines matched.
- Tracked env files: only `app/.env.example` and the starter's; key values are placeholders (`AZURE_OPENAI_API_KEY=proxy-injected`).
- Built bundle (`vite build` of the current frontend; `dist/assets/index-DpPQx1-C.js`, `index-COMAlrqO.css`): no key or token patterns, no source maps, only library URLs (w3.org, react.dev, tailwindcss.com).
- Infra passes secrets as Container Apps `secretRef` (`main.bicep:266,349,356,360`); logs carry ids and error types only (grep of `log.*(` with email/filename/text found none).

### 6. Dependencies: PASS
- `pip-audit -r app/backend/requirements.txt --require-hashes --disable-pip`: "No known vulnerabilities found". Same for `requirements-dev.txt`.
- `npm audit` on `app/frontend/package-lock.json`: "found 0 vulnerabilities".
- CI actions pinned by SHA with `permissions: contents: read` (`.github/workflows/sme-council-tender-drafting-ci.yml:16-17,45...`).

### 7. Privacy: PASS (one Low)
- Inventory: `app/DATA.md` covers every table incl. the tender tables, with retention and deletion path; processors line names Azure OpenAI and that tender and evidence documents (may name staff) are sent to it (`DATA.md:54`).
- Deletion and export: `DELETE /api/account` (owner, `account.py:55`), `DELETE /api/account/me` (`:99`), exports (`:28`, `:80`); `tender_export.py` exports all 10 customer-content tender tables. Pack and tender-document deletion clears the tenant's `ai_cache` (`tender/service.py:35-49`, T-248 L7 closed). Tests green: `test_platform.py::test_account_deletion_removes_only_that_tenant`, `test_tender_model.py::test_account_export_covers_the_new_tables_and_only_own_rows`, `test_hardening.py::test_purge_removes_only_what_has_expired`.
- Logs: `safe_exception` hides DB values, reduces pydantic errors to type and location, and hides long or quoted messages (`logs.py:75-93`, T-248 L6 closed).
- Legal drafts marked: `legal.tsx:7` "DRAFT for review. Not legal advice", `:14` "Privacy notice (DRAFT)", `:43` "Terms (DRAFT)".
- UK GDPR / DPDP basics: inventory, purpose, retention, subject access (export) and erasure exist; processor list and international transfer wording (Azure OpenAI region) remain "before launch" items for the business owner, as DOD.md already records. **L1** below.

### 8. Infrastructure: PASS (config review only, one Low)
- Ingress HTTPS only: `allowInsecure: false` (`main.bicep:489`); HSTS when secure (`main.py:35,240`); `ENV=prod` forced (`main.bicep:249-250`), and prod refuses insecure cookies, non-https base URL and untrusted proxy headers (`config.py:179-186`).
- CORS: exactly the app's own URL (`main.bicep:296-297`); `*` refused at startup (`config.py:177-178`); credentials on, methods GET/POST/PUT/DELETE.
- Headers: nosniff, `X-Frame-Options: DENY`, referrer policy, `noindex`, `no-store` (`main.py:28-34`), CSPs above.
- Identities: separate pull identity, app identity and migrate identity, database identity only on main containers (`main.bicep:155-217`); ACR admin user and anonymous pull off (`shared.bicep:130-131`); custom deploy role without role-assignment write (`deploy-role.bicep:10`). Container runs as `appuser` (uid 10001) (`Dockerfile:25,35`). No blob storage; original files are never stored.
- Accepted as before: ACR Basic has public network access (Entra required for pull/push, `shared.bicep:132`); rate limits in memory with `maxReplicas = 1` (`main.bicep:103`).
- Not security, but blocks a meaningful deployed-config review: `main.bicepparam:9` still `appName = 'starter'`, and `main.bicep` sets no `AI_WORKER_THREADS` (default 0, `config.py:103`), so a deploy from this template would never run tender AI tasks. Re-run this section against the real tender deploy config once it exists. **L2** below.

## Findings

### M1 (Medium) User draft edits are unbounded: no rate limit and no version cap
- **Where:** `routes/tender.py:563-583` (`PUT /api/requirements/{id}/draft`, no `_rate`), `tender/draft.py:461-470` (`save_version` appends a new row every time, no count or size budget per requirement or tenant). `DraftIn.text` allows 30,000 characters (`tender.py:471`).
- **Repro (probe `test_draft_versions_unbounded`):** one owner, one hand-written confirmed question, then 300 `PUT`s of a 29,990-character text in a loop: **300 × 201 in 3.0 s**, 300 versions listed; `GET /api/account/export` then returned **9,159,525 bytes**. At that pace one tenant writes roughly 3 MB a second, about 10 GB an hour, of `drafts` rows into the shared Postgres. Uploads got per-day and per-library character caps for exactly this risk (T-248 M2); drafts are a second channel without them. Every edit also reopens the pack and loads all versions' metadata on `GET .../draft`.
- **Impact:** storage exhaustion of the shared Postgres Flexible Server (every tenant and every studio product on it), slower coverage and gate loads for the tenant, and a large in-memory account export (L1). No AI spend.
- **Fix:** apply a per-tenant per-minute limit on the draft PUT (for example `_rate(request, me, "draft_edit")` at 30 a minute); cap stored versions per requirement (for example 50, pruning the oldest `author="user"` versions not referenced by a claim, sign-off digest or attestation) or add a per-tenant daily character budget for drafts like `upload_chars_per_day`. Add a test that the 31st edit in a minute gets 429 and that versions stay bounded.

### L1 (Low) Account export is built whole in memory, with no rate limit
- **Where:** `routes/account.py:28-39`, `tender_export.py:31-35` (every row of 10 tables, including all `document_pages` text and every draft version, into one dict, then one JSON response).
- **Repro:** after M1's probe, one call returned 9.16 MB. Without M1, a tenant can still accumulate tender pack pages at 3M characters a day with no total cap on pack text (only evidence has a library cap), so after some weeks the export holds hundreds of MB of text. Python objects multiply that several times in a 1 GiB container; repeated calls by the owner can push the single replica into OOM for every tenant.
- **Fix:** rate-limit the export per tenant (for example 2 an hour), stream it (NDJSON or a zip written row by row with `yield_per`), or run it as a background job; also consider a per-tenant total character cap for tender pack documents.

### L2 (Low) Parse worker still runs as the app user in the deploy config (T-248 L4 residual)
- **Where:** `Dockerfile:25-35` (`USER appuser`, uid switch "off by default"), `ingest.py:100-115` (`PARSE_WORKER_UID` optional), `main.bicep` (no `PARSE_WORKER_UID`, no capabilities).
- **Detail:** the worker is hardened (empty env, rlimits, non-dumpable, chunked output) but shares the app's uid and has network access, so a code-execution bug in pypdf or python-docx could read `/proc/<app pid>/environ` (the `AZURE_OPENAI_API_KEY` secret, and on Container Apps the managed-identity `IDENTITY_ENDPOINT`/`IDENTITY_HEADER`) and connect out. Likelihood is low (pure-Python parsers), impact is credential theft.
- **Fix before go-live:** wire the separate `parser` uid (setpriv launcher with only CAP_SETUID/CAP_SETGID, as the Dockerfile comment proposes) or a separate worker container with no secrets and no egress; set `PARSE_WORKER_UID=10002` in `main.bicep`; add a deploy smoke check that a parse runs as uid 10002.

### L3 (Low) `GET /api/requirements/{id}/evidence` skips the heavy-read limit
- **Where:** `routes/tender.py:535-546`. It calls `search_evidence` (the same four statements as `/api/evidence/search`), but has no `_rate(...)`, unlike search, coverage, export-check and export (`tender.py:58-61`; calls at 175, 613, 687, 882).
- **Repro:** read-only; the route has no limiter call, so a tenant can loop it to get around the 60-a-minute search limit from T-253 L3.
- **Fix:** add `_rate(request, me, "search")` (shared bucket with evidence search) and a test.

### L4 (Low) Starter R19 still open: the studio-wide sign-up cap is a lever against real prospects
- **Where:** `routes/auth.py:154-155` (`new_trials_per_day`, default 200, `config.py:85`), unchanged since the starter re-test 3 (`app/SECURITY.md:1095-1103`).
- **Repro:** as recorded in starter T23: about 10 addresses × 20 sign-ups fill the day's cap, and real prospects get `429 signups_paused` until midnight UTC. More relevant for a private demo that a prospect may try on the day.
- **Fix:** one of the three options in `app/SECURITY.md` R19 (alert only; admit past the cap without trial AI; count only verified sign-ups once real email exists).

## T-248 findings: closure re-confirmed at this commit

| T-248 | Status | Evidence |
|---|---|---|
| M1 AI routes skip verification and per-minute limit | Closed | `deps.py:76-95` `ai_allowed` on `tender.py:345,503,515,586`; `tenant_ai_unverified` for handlers (`deps.py:63-73`); `test_tender_ai_gate.py` green |
| M2 dense PDF stores MBs as one page | Closed | `config.py:46-50`; `tender.py:233-245,270-290`; `test_tender_caps_t253.py` green |
| M3 uncovered sentence passes the gate | Closed | probe above: `unchecked`, `blocking: True` |
| L1 oversized citation 500 | Closed | `cite.py:24,35`; `/evidence/passages` filters `<= MAX_ID` (`tender.py:669`) |
| L2 one tenant holds the parse slot | Closed | `ingest.py:93,209-215` |
| L3 no per-tenant caps / heavy-read limits | Closed, except one route (new L3) | `config.py:54-59`; `tender.py:63-75,91-101,396-415` |
| L4 parser sandbox | Partly closed | chunked read, dup zip names, non-dumpable done; uid separation not deployed (new L2) |
| L5 sign-off authority, audit deletion | Closed | owner-only sign-off, reopen and audited delete (`tender.py:110-127,754,901`); `test_tender_t254.py` green |
| L6 logs quote document text | Closed | `logs.py:75-93` |
| L7 cache after delete, notices | Closed | `tender/service.py:35-49`; `DATA.md:54`; `legal.tsx` |

Starter lows: R17 closed, R18 closed, R19 open (L4).

## Board tasks to open (one per FAIL, plus Lows)

1. **M1 (section 3, FAIL):** rate limit and bound draft versions on `PUT /api/requirements/{id}/draft`, with tests.
2. **L1 + L3:** rate-limit or stream the account export; add `_rate` to `GET /api/requirements/{id}/evidence`.
3. **L2:** run the parse worker as uid 10002 in the deployed container (before go-live), and fix the tender deploy params (`appName`, `AI_WORKER_THREADS`) so section 8 can be re-run against real config.
4. **L4:** starter R19 sign-up cap choice.

## Method and gaps
- Static review of the files listed in Scope, plus the probes and runs above. AI was the scripted fake; no model spend, no Azure calls.
- Not covered: deployed behaviour (nothing deployed), live-model injection runs, browser e2e, frontend vitest, the claim-check suites. After deploy, re-run sections 1, 7 and 8 against the live configuration.
