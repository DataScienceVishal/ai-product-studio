# Handover: SME council tender drafting assistant

For the business owner's team taking the product over. Written 2026-12-11 (T-390). Read `README.md` first for the architecture diagram and how to run it.

**Honest status.** A private demo. G4 (Sellable) is not passed (`DOD.md`). **Nothing is deployed:** every Azure resource below is "planned" in `state/BUDGET.md`, and the only resource that exists in `rg-ai-studio` is the deploy identity `id-github-deploy` (`state/BUDGET.md`, spend report inventory). **The tender deploy path is built but has not run (board task T-388).** Anything below that names a deployed resource exists only after Vishal approves the first deploy.

Every fact here names the file it comes from. Paths are under `products/sme-council-tender-drafting/` unless they start with `state/`, `playbooks/`, `products/_starter/`, `.github/` or `SETUP.md`. This file holds names of secrets, never values.

## 1. The move in one picture

```
  TODAY (studio)                                        AFTER HANDOVER (owner)
  Azure for Students subscription                       owner's own subscription (pay as you go)
  rg-ai-studio, resources in francecentral              new resource group, region of the owner's choice
  ┌───────────────────────────────────────┐             ┌───────────────────────────────────────┐
  │ shared.bicep: cae-studio, acr..., log, │  redeploy   │ shared.bicep (Owner, GRANT_PULL_ROLE) │
  │   id-studio-acrpull, psql-studio-...   │ ──────────► │ main.bicep (appName tender)           │
  │ main.bicep:  ca-tender, 3 jobs,        │             │ new identities, new role assignments  │
  │   id-tender-app, id-tender-migrate     │             │                                       │
  │ database "tender" ─────────────────────┼─ pg_dump ──►│ database "tender" (pg_restore)        │
  │ Azure OpenAI (outside the group)       │             │ owner's own Azure OpenAI + gpt-5-mini │
  └───────────────────────────────────────┘             └───────────────────────────────────────┘
  repo: this monorepo, GitHub OIDC on main  ── git subtree split ──►  owner's repo, own OIDC credential
  then: switch the studio's copies off (section 7). Students credit ending switches that subscription off.
```

Steps in order: section 6 (move), then section 7 (switch-off). Sections 2 to 5 are what you need to run it day to day.

## 2. Runbooks (what already exists)

The main runbook is `app/infra/README.md`. Do not duplicate it; use these sections:

| You want to | Read |
|---|---|
| First deploy (provider registration, approval variable, AcrPull grant) | `app/infra/README.md` "Before the first deploy" |
| Release a new version | `app/infra/README.md` "Releasing" (workflow `_starter-deploy`; the tender copy is `sme-council-tender-drafting-deploy`, T-388) |
| Roll back | `app/infra/README.md` "Rolling back" (second section of that name: automatic rollback and `rollback_to`). The first "Rolling back" section is about the deploy role, not releases |
| Database sign-in, cutting off a role | `app/infra/README.md` "Database sign-in (Entra, ADR 0003)" |
| Read logs | `app/infra/README.md` "Reading the logs" |
| Fix a failed deploy | `app/infra/README.md` "When something goes wrong" (table of messages and fixes) |
| Retention purge and cancels jobs | `app/infra/README.md` "The cancels job (T-176)"; `app/README.md` "Run the retention purge daily" |
| Least-privilege deploy role (written, not applied) | `app/infra/README.md` "Least-privilege deploy role (T-65)" |
| Why the infra looks like this | `products/_starter/ADR/0002-azure-deploy.md`, `products/_starter/ADR/0003-entra-postgres.md`. Note: `app/infra/README.md` line 3 links `../ADR/0002-azure-deploy.md`, which does not exist under `app/`; the file is in `products/_starter/ADR/` |
| GitHub and Azure sign-in setup | `SETUP.md` section 3 |
| What data is kept, and how it is deleted | `app/DATA.md` |
| Security findings | `app/SECURITY.md` (starter) and `reviews/*-security.md` (tender) |

Not written yet: a tested rollback on a real deploy (none has happened), and a runbook for the AI job runner in production (`DOD.md` section 8).

## 3. Cost sheet

Monthly estimates in US dollars, from `state/BUDGET.md` and `products/_starter/ADR/0002-azure-deploy.md` "Monthly cost" (prices read for uksouth, checked against francecentral, 2026-11-23). Names are the studio's; in your subscription they change (section 6).

| Resource | Defined in | Size | $ a month | Source |
|---|---|---|---|---|
| `cae-studio` Container Apps environment | `shared.bicep` | Consumption profile only, no own network | 0 | BUDGET.md; ADR 0002 decision 1 |
| `acrstudioznp96r` Container Registry | `shared.bicep` | Basic, 10 GiB included | 5.07 | BUDGET.md ($0.1666 a day) |
| `psql-studio-znp96r` Postgres Flexible Server | `shared.bicep`, `modules/postgres.bicep` | Burstable B1ms, 32 GB, 7-day backups | 0 under the Students 12-month allowance; **18.13** without it ($13.87 compute + $4.26 storage) | BUDGET.md |
| `log-studio` Log Analytics | `shared.bicep` | 30 days, 0.1 GB a day cap | 0 (first 5 GB a month free) | BUDGET.md |
| `id-studio-acrpull`, `id-tender-app`, `id-tender-migrate`, `id-github-deploy` | `shared.bicep`, `main.bicep`, `SETUP.md` | managed identities | 0 | BUDGET.md |
| `ca-tender` web app | `main.bicep` (appName `tender` since T-388) | 0.5 vCPU, 1 GiB, 0 to 1 replicas | 0 inside the free grant (about 100 active hours a month, shared with `ca-starter`); about 0.076 per active hour above it | BUDGET.md tender row; DESIGN.md section 6 |
| `caj-tender-migrate`, `caj-tender-purge`, `caj-tender-cancels` | `main.bicep` | small jobs | 0 (inside the grant; the cancels job is about $0.11 a month even with no grant) | BUDGET.md `caj-starter-cancels` row |
| Database `tender` on the shared server | `db-setup.sql` | one database | 0 extra | DESIGN.md section 6 |
| Azure OpenAI tokens, app | existing resource, outside the group | gpt-5-mini, 98,000-token daily cap | 0 with `AI_PROVIDER=fake`; at most 6.10 with `azure` | BUDGET.md; `app/backend/app/config.py:118` |
| Data out | – | – | 0 (first 100 GB free) | ADR 0002 "Monthly cost" |

**Total:** about **$5.07 a month** with the Students Postgres allowance, **$23.20** without it, plus at most **$6.10** if live AI is on (`state/BUDGET.md`; ADR 0002). In your own subscription assume no Students allowance, so plan on about **$29.30 a month** with live AI, and re-check prices for your region at move time. One-off eval spend so far is in `state/BUDGET.md` (tender eval ledger $5.81; Q-23/Q-24 ledger $0.2025); it does not recur.

Rules that keep the bill this low (`app/infra/README.md` "Costs"): no Dedicated profile, private endpoint or maintenance window on the environment (about $73 a month each), no custom network (about $25.55 a month), Postgres stays B1ms with 32 GB, the app scales to zero. `app/infra/cost-guard.sh` refuses templates that break these.

The AI cap is set in tokens, not money: `AI_GLOBAL_DAILY_TOKENS x price x 31` must stay under `AI_MONTHLY_BUDGET_USD` (default 6.10) or the app refuses to start (`app/README.md` "Sizing the daily AI cap", "Configuration").

## 4. Secrets and how to rotate them

Names only. Values never go in the repo (`app/infra/README.md` "Files": the `.bicepparam` files read them from the workflow's environment).

**Where secrets live**

| Name | Kind | What it is | Source |
|---|---|---|---|
| `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` | GitHub Actions secrets | OIDC sign-in ids (not secret in themselves; the trust is the federated credential) | `SETUP.md` section 3 |
| `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT` | GitHub Actions secrets | Azure OpenAI connection | `SETUP.md` section 3; `.github/workflows/_starter-deploy.yml` |
| `STARTER_BILLING_WEBHOOK_SECRET`, `STARTER_STRIPE_SECRET_KEY` | GitHub Actions secrets | Stripe test mode (unused: billing is off, `config.py:132`). The tender workflow renames them to `TENDER_*` (T-388) | `app/infra/README.md` "Releasing", "Making a product from the starter" step 3 |
| `AZURE_SPEND_CLIENT_ID`, `AZURE_COST_CREDENTIALS` | GitHub Actions secrets | studio spend report only; do not carry over | `SETUP.md` section 3 |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | GitHub Actions secrets | studio alerts only; do not carry over | `SETUP.md` section 3 |
| `STUDIO_AZURE_APPROVED`, `AI_PRICE_PER_MILLION_TOKENS` | GitHub Actions variables (not secrets) | deploy approval switch; AI price | `app/infra/README.md` step 3; `_starter-deploy.yml` |
| `database-url`, `azure-openai-api-key`, `billing-webhook-secret`, `stripe-secret-key` | Container Apps secrets on the app and jobs | filled from the above at each release; unused ones hold a placeholder | `app/infra/main.bicep`; ADR 0002 decision 6 |
| `DEMO_OWNER_PASSWORD` | environment variable, seed script only | the demo owner's password; never stored in plain text | `app/backend/app/tender/demo_seed.py` |
| `RATE_LIMIT_REDIS_URL` | environment variable, optional | holds a password if Redis is used (not provisioned) | `app/README.md` "Configuration" |

There is **no Key Vault**. Secrets are Container Apps secrets filled from GitHub; Key Vault "becomes worth it when secrets must rotate without a redeploy (handover)" (ADR 0002 decision 6). Recommended at handover, not built.

**Rotation steps**

1. **Database: nothing to rotate.** No database password exists; the app and migrator sign in with Entra tokens for their managed identities (`app/infra/README.md` "Database sign-in"). To cut a role off: as the Entra admin, `ALTER ROLE tender_app NOLOGIN`. To replace an identity: `NOLOGIN` first (tokens live up to 24 hours), delete the identity, release (it recreates and re-maps it). Same section.
2. **GitHub to Azure deploy sign-in: nothing to rotate.** OIDC, no stored password (`SETUP.md` section 3). To revoke: delete the federated credential on the deploy identity.
3. **Azure OpenAI key** (only while `AI_PROVIDER=azure`). Azure OpenAI resources have two keys. Regenerate the one not in use, put it in the `AZURE_OPENAI_API_KEY` Actions secret, run a release (it rewrites the `azure-openai-api-key` Container Apps secret), check `/healthz` and one AI task, then regenerate the old key. Better: drop the key. Managed-identity sign-in to Azure OpenAI is built (`AZURE_OPENAI_AUTH=managed_identity`, T-17) but not switched on; the steps are in ADR 0002 decision 7 (give the app identity "Cognitive Services OpenAI User" on the OpenAI resource only).
4. **Stripe keys** (only after `unlock selling` and with billing switched on). Roll the key or webhook signing secret in Stripe, update the Actions secret, release. The app refuses a webhook secret that is not `whsec_...` with Stripe, and refuses live keys (`config.py:165`; `app/README.md` "Billing"). Before deleting a provider's secret, read ADR 0002 decision 6: a release then writes the placeholder, and rolling back to a revision that used the real value fails.
5. **After any rotation**, release once more so the previous revision (kept at 0% traffic) no longer holds the old value (`app/infra/README.md` "Rolling back", last bullet).

## 5. Known limits

What the product gets wrong (read it to every user): `gtm/LIMITS.md`. In short:
- It catches planted wrong facts well (40 of 40) and added sentences fairly well (18 of 20), but misses some widened scope and added absolutes. The drafter added unsupported content in 10 of 100 sampled claims (`gtm/LIMITS.md`, `EVAL.md`).
- It fails closed: honest sentences can be blocked (false-flag rate 15 of 130 genuine claims in L4).
- No OCR of scanned PDFs, no portal log-in, no "compliant" claims, the firm submits the bid itself (`SPEC.md` "Won't").

Gaps before it is Sellable (`DOD.md`, ranked list):
- Not deployed; the tender deploy path exists (T-388) but has not run.
- Tender CI not on `main` (T-382 in progress on its branch).
- No landing page (T-387); no TESTPLAN or bug hunt yet (T-384); the "under 10 minutes" stopwatch run is pending (T-385; SPEC A9 says 15).
- No full security gate on the current tender code (T-389). Billing is off and plans hold the starter's placeholder prices.
- Email is outbox-only: reset and verification mails are not delivered (`DOD.md` section 1).
- Trial AI caps allow about one draft-plus-check pair per tenant per day (`gtm/DEMO-SCRIPT.md`).
- Rate limits are in memory, per replica (fine at one replica; `DOD.md` section 3).
- Azure OpenAI deployment type is not recorded, so prompts may be processed outside the UK and EU (`app/DATA.md` "Processors").

## 6. Moving to your own Azure subscription

This **extends** `app/infra/README.md` "At handover" (read it first: Owner deploys `shared.bicep` with `GRANT_PULL_ROLE=true`, then `main.bicep`; set `postgresEntraAdminType=User` or `Group` and `postgresEntraAdminName` to the Owner's UPN or group). Below are the parts it does not cover. None of this has been rehearsed: do a dry run on a scratch subscription first.

Two corrections to that section: passwordless Postgres sign-in (T-18) is **already in force** (same README, "Before the first deploy" step 7), so only private networking remains open; and Key Vault is still a recommendation (section 4 above). Also, its "make a person the Entra admin" step clashes with the single-admin check in `db-setup.sql` (lines 79-88): the person must replace the deploy identity as admin, not join it.

### 6.1 Repository

- Split the product into its own repo with its history: `git subtree split` (`playbooks/engineering.md` line 14). Bring `.github/workflows/` with it: the tender CI (branch T-382) and the tender deploy workflow (`sme-council-tender-drafting-deploy.yml`, T-388). The workflows hard-code paths under `products/sme-council-tender-drafting/`, so fix them after the split.
- The shared deploy templates and scripts are already copied into `app/infra/`.

### 6.2 Region

- The studio is limited to `francecentral`, `swedencentral`, `spaincentral`, `polandcentral`, `italynorth` by Azure for Students (`SETUP.md` section 3). Your subscription is not.
- To move region, change `location` in **both** `app/infra/main.bicepparam` and `app/infra/shared.bicepparam`, nothing else (ADR 0002 "Region (T-61)"). For UK data residency choose `uksouth`; `app/DATA.md` "Processors" says UK hosting is a handover decision. Check that Container Apps Consumption, Postgres Flexible Server Burstable and ACR Basic are offered there before you deploy (not checked by the studio).
- Azure OpenAI: create your own resource and a `gpt-5-mini` deployment. Pick the deployment type with data residency in mind (Global Standard can process prompts in any region, `app/DATA.md`). Update the privacy notice, which today names France Central (`app/frontend/src/pages/legal.tsx`, per `DOD.md` section 4).

### 6.3 Names that must change

Registry and Postgres server names are global. Change the suffix `znp96r` in `app/infra/shared.bicepparam`, the `registryName` default in `app/infra/main.bicep`, and the deploy workflow's env block (`app/infra/README.md` "When something goes wrong", row "A name is already in use"). Rename `cae-studio`, `log-studio`, `id-studio-acrpull` too if you want (parameters in `shared.bicep` and `main.bicep`).

### 6.4 Identities and role assignments to recreate

| Identity | What it needs | How | Source |
|---|---|---|---|
| Deploy identity (today `id-github-deploy`) | user-assigned identity, a federated credential for **your** repo's `main` branch, Contributor on your resource group (or the custom "Studio Deployer" role in `deploy-role.bicep`) | `SETUP.md` section 3 commands, with your repo in `--subject`; `app/infra/README.md` "Least-privilege deploy role" | `SETUP.md`; `deploy-role.bicep` |
| Postgres Entra admin | whoever deploys `shared.bicep`; for a person set type `User` and their UPN | `app/infra/README.md` "At handover" | `shared.bicep` params |
| `id-studio-acrpull` | AcrPull on the registry | `GRANT_PULL_ROLE=true` when an Owner deploys `shared.bicep` | `shared.bicepparam` |
| `id-tender-app`, `id-tender-migrate` | mapped to Postgres roles `tender_app`, `tender_migrator` | created by `main.bicep`, mapped by `db-setup.sql` on every release; nothing by hand | `app/infra/README.md` "Database sign-in" |
| App identity to Azure OpenAI (optional, removes the key) | "Cognitive Services OpenAI User" on the OpenAI resource only | ADR 0002 decision 7, three manual steps | ADR 0002 |
| Spend reader (optional) | Reader and Cost Management Reader | `SETUP.md` section 3 (`id-github-spend`); the spend workflow is studio tooling, so only if you want it | `SETUP.md` |

Then register the resource providers and set the approval variable (`app/infra/README.md` "Before the first deploy", steps 2 and 3). Add the Actions secrets in section 4 to your repo.

### 6.5 Data move (database `tender`)

What there is to move: only the Postgres database. Uploaded files are parsed into text and the files themselves are not kept (`DESIGN.md` section 1, "text only, no files"; `app/DATA.md` row `source_documents`). There is no blob storage in the templates. Exports keep only a file hash (`app/DATA.md` row `export_records`).

Steps (written from Microsoft's docs and our scripts, **not rehearsed**):

1. **Deploy the new side first.** `shared.bicep`, then one release of `main.bicep` with the **same image** as the old side. The release creates database `tender`, the two roles and the schema at the same Alembic revision (`app/infra/README.md` steps 4 to 6).
2. **Stop writes on the old side.** Tell users, then turn off ingress on the old web app (`az containerapp ingress disable`). The purge and cancels jobs can keep running; they only delete expired rows.
3. **Dump** as the old server's Entra admin. Today that admin is the deploy service principal `id-github-deploy` (`app/infra/db-setup.sql` line 2), which a person cannot sign in as interactively, so run the dump from a workflow step signed in as that identity, or first make a person the only Entra admin (`db-setup.sql` lines 79-88 refuse to run while any other admin exists, so swap the admin, do not add a second one). The admin holds `tender_migrator` with `INHERIT FALSE` (`db-setup.sql` line 100), so it can read the tables only through `--role=tender_migrator`. Not rehearsed yet. The token is the password and goes in `PGPASSWORD`, fetched just before use ([Microsoft Learn: Entra sign-in for Postgres](https://learn.microsoft.com/azure/postgresql/flexible-server/how-to-configure-sign-in-azure-ad-authentication)):
   ```bash
   export PGPASSWORD=$(az account get-access-token --resource-type oss-rdbms --query accessToken -o tsv)
   pg_dump "host=<old-server>.postgres.database.azure.com dbname=tender user=<entra admin> sslmode=require" \
     --data-only --role=tender_migrator -Fc -f tender.dump
   ```
   Roles are not in a dump and do not need to be: `db-setup.sql` recreates them in the new server ([Microsoft Learn: pg_dump and pg_restore best practices](https://learn.microsoft.com/en-us/azure/postgresql/troubleshoot/how-to-pgdump-restore)).
4. **Restore** into the new database as the migrator role (it owns the tables, `db-setup.sql` header), after emptying the version table the migration wrote:
   ```bash
   psql "<new> dbname=tender ..." -c "SET ROLE tender_migrator; TRUNCATE alembic_version;"
   pg_restore -d "<new> dbname=tender ..." --data-only --role=tender_migrator --single-transaction tender.dump
   ```
5. **Check:** row counts per table match on both sides; `/healthz` says `"db":"ok"`; sign in as a known user and open a pack; run one release so `db-grants.sql` re-applies grants (`app/infra/README.md` step 6 and "Database sign-in").
6. **Protect the dump.** It holds customer content (`app/DATA.md`). Keep it encrypted, out of the repo, and delete it once the move is confirmed.

Per-customer alternative for a handful of accounts: each owner can download their own data with the account export (`GET /api/account/export`, `app/backend/app/routes/account.py`), but there is no import endpoint, so this is a copy for the customer, not a migration path.

### 6.6 DNS and custom domain

Today the app would only have its generated address (`main.bicep` output `appFqdn`); no custom domain is in the templates. To add one ([Microsoft Learn: custom domains and free managed certificates](https://learn.microsoft.com/en-us/azure/container-apps/custom-domains-managed-certificates)):
- Subdomain (for example `app.yourfirm.co.uk`): a `CNAME` to the app's generated domain, plus a `TXT` record `asuid.<sub>` with the verification code.
- Apex domain: an `A` record to the environment's IP, plus `TXT` `asuid`.
- The managed certificate is free and renews itself, but the app must be reachable and running when the certificate is issued and renewed. The app scales to zero (`main.bicep` `minReplicas: 0`); whether renewal wakes it reliably is **not checked**. If renewal fails, consider `minReplicas: 1`, which leaves the free grant (about $0.076 per active hour above it, section 3).
- Then set `APP_BASE_URL` and `CORS_ORIGINS` to the new address (`app/README.md` "Configuration"). Production refuses a non-https or localhost `APP_BASE_URL`.

### 6.7 Before real customer data

From `app/infra/README.md` "At handover" and ADR 0002 decision 5: Postgres has a public endpoint with the "Azure addresses" firewall rule (`modules/postgres.bicep`, `0.0.0.0` rule), which admits any Azure address, not only yours. Private networking costs about $25.55 a month (custom network, `app/infra/README.md` "Costs"). Also: a real email provider, Stripe keys from your account, the full security gate (T-389), legal review of the DRAFT privacy notice and terms (`DOD.md` sections 3 and 4).

## 7. Switching off the studio's copies

Required: "Azure for Students credit ending switches the subscription off, so no paying customer may depend on it" (`playbooks/definition-of-done.md` section 8).

After the move is checked and users are on the new address:
1. In `rg-ai-studio`: delete `ca-tender`, `caj-tender-migrate`, `caj-tender-purge`, `caj-tender-cancels`, `id-tender-app`, `id-tender-migrate` (these names exist only once the T-388 path is deployed).
2. Drop database `tender` on `psql-studio-znp96r`. **This deletes data: Vishal must approve it first** (`CLAUDE.md` section 6).
3. Delete the shared resources (`cae-studio`, `acrstudioznp96r`, `psql-studio-znp96r`, `log-studio`, `id-studio-acrpull`) only if no other studio product uses them. Same approval.
4. Remove this product's rows from `state/BUDGET.md`, and its images from the registry.
5. In the old repo: the deploy workflow for this product can be deleted; the federated credential stays for the studio's other products.
6. Confirm in the spend report (`state/BUDGET.md` "Spend report") that no tender resources remain.

## 8. The tender deploy path (T-388: built, not deployed)

Built on branch T-388 and checked without Azure (`app/infra/test-tender-deploy.sh` compiles the Bicep locally and asserts on the ARM JSON; actionlint passes on the workflow). **Still open, and only Vishal can do it:** set the repository variable `STUDIO_AZURE_APPROVED=yes`, run `_starter-deploy` once with `deploy_shared` if the shared resources do not exist, then run `sme-council-tender-drafting-deploy` from `main`. Nothing here has run on Azure.
- `app/infra/main.bicepparam`: `appName = 'tender'`, image default `acrstudioznp96r.azurecr.io/tender:not-set` (the workflow passes the real digest). Names: `ca-tender`, `caj-tender-migrate/-purge/-cancels`, `id-tender-app`, `id-tender-migrate`, database `tender`.
- `.github/workflows/sme-council-tender-drafting-deploy.yml`: manual only, same approval gate and OIDC sign-in as `_starter-deploy.yml`; no `deploy_shared` input; Stripe secrets are `TENDER_BILLING_WEBHOOK_SECRET` and `TENDER_STRIPE_SECRET_KEY`.
- `main.bicep` now sets `AI_WORKER_THREADS=2` (parameter `aiWorkerThreads`, 1 to 4), `WORKER_AI_TIMEOUT_SECONDS=180`, `WORKER_AI_DEADLINE_SECONDS=180` and `PARSE_WORKER_UID=10002` on the web app. The jobs get none of them.
- Parse broker (T-403, closes gate L1): `app/launch.sh` is the container entrypoint. It starts as root only to set up: it starts a parse broker (`app/tender/parse_broker.py`) as its own uid 10003 `parsebroker` (a different uid from the workers) with a minimal environment, no_new_privs and only CAP_SETUID and CAP_SETGID, then execs the app as `appuser` (10001) with **no capabilities**, an empty bounding set and no_new_privs, so code execution in the app can no longer become root. The app sends each upload to the broker as a read-only file descriptor over the unix socket `/run/tender-parse/parse.sock` (directory owned 10003:10001, mode 2750; `PARSE_BROKER_SOCKET` and `PARSE_BROKER_UID`, exported by `launch.sh`); the app checks the server is uid 10003 before it sends anything, the broker serves only uid 10001, and it starts one worker per request as uid 10002. The broker never parses a document and is undumpable. If the broker is unreachable, parses fail closed with `parse_failed` (a busy broker gives `busy`, 503); never in the app's uid. Verified locally with `setpriv` and real uids; **not verified inside Azure Container Apps** (needs the default capability set for root at start-up; if setpriv fails, the container does not start). **Network isolation of the worker is not done** (needs CAP_SYS_ADMIN, which Container Apps does not give).
- **First-deploy smoke step (T-388 gate L3):** after the first release, upload a small text file to the demo and read the app log (`az containerapp logs show --name ca-tender ...`). It must contain one line `parse_worker_uid=10002 cap_eff_before=0000000000000000 cap_eff_after=0000000000000000 configured_uid=10002` (since T-406 the broker clears its ambient capabilities, so the worker starts with none). `cap_eff_before=00000000000000c0` means the ambient clear did not take effect: stop the release. A different uid refuses the parse. If the revision never becomes healthy, `launch.sh` could not drop privileges or start the parse broker (container not started as root with the default capabilities): the release stops before traffic moves. The three jobs run through `setpriv` as uid 10001 with no capabilities; check `az containerapp job show` shows `command: setpriv`.
- `state/BUDGET.md` is unchanged: the resources are the ones already approved (Q-5 A).
- Set `AZURE_OPENAI_DEPLOYMENT` to the gpt-5-mini deployment: the existing deployment is a much pricier model, so the daily token cap would buy far fewer tokens (`state/BUDGET.md` line 21).
