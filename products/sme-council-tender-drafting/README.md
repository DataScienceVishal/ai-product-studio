# SME council tender drafting assistant

**What it is, in three lines.**
1. A web app for small UK service firms (cleaning, security, grounds) that answer council tenders (`SPEC.md`).
2. It reads a tender pack, lists the questions, finds passages in the firm's own evidence, and drafts cited answers with AI.
3. It checks every claim against that evidence and blocks export until a named owner signs off (`DESIGN.md` 4.5, `ADR/0002-signer-attestation.md`).

Status, 2026-12-11: a **private demo**, not Sellable. G4 is not passed (`DOD.md`). **Nothing is deployed to Azure** (`state/BUDGET.md`). Selling is locked.

Before you read further: `BRIEF.md` explains the product for a non-engineer, `HANDOVER.md` is for the team taking it over, `gtm/LIMITS.md` says what it gets wrong.

## 1. The picture

Read it top to bottom: a browser talks to one container, which talks to one database and one AI model. Three jobs share the same image. Nothing here runs in Azure yet; the Azure names are the ones the templates would create.

```
                         one image, one origin (app/Dockerfile)
 browser ──https──► ca-tender  (Container App, 0.5 vCPU / 1 GiB, scales 0 to 1)       [pending T-388: still "starter"]
 React SPA          │  FastAPI  /api/*  + serves the built React app (app/backend/app/spa.py)
 (app/frontend)     │   ├─ starter: sign-in, tenants, CSRF, rate limits, AI caps, JSON logs, /livez /healthz
                    │   ├─ ingest ──► sandboxed parser subprocess (app/backend/app/tender/parse_worker.py)
                    │   ├─ retrieval: Postgres full-text search over evidence passages
                    │   ├─ AI job runner: threads in the same process, Postgres lease (tender/runner.py)
                    │   │     off unless AI_WORKER_THREADS > 0 (config.py:103)            [pending T-388]
                    │   └─ export gate + .docx export (tender/gate.py, tender/export.py)
                    │
                    ├──► Postgres Flexible Server psql-studio-znp96r (B1ms), database "tender"
                    │      roles tender_app (rows) / tender_migrator (schema); no passwords, Entra tokens
                    │      text only: uploaded files are parsed to text, the files are not kept
                    │
                    └──► AI adapter (app/backend/app/ai.py)
                           ├─ FakeAI / ScriptedFakeAI (default: dev, tests, e2e, sample data)
                           └─ Azure OpenAI, gpt-5-mini (existing resource, outside rg-ai-studio)

 Container Apps jobs, same image, same environment cae-studio:
   caj-tender-migrate   alembic upgrade head, run by the deploy workflow     (identity id-tender-migrate)
   caj-tender-purge     retention purge, daily 03:17 UTC                     (identity id-tender-app)
   caj-tender-cancels   retries failed subscription cancels, every 30 min    (identity id-tender-app; billing is off)

 Identities and secrets (no Key Vault today: ADR 0002 decision 6 in products/_starter/ADR/)
   id-tender-app, id-tender-migrate   Entra sign-in to Postgres, one per role (ADR 0003)
   id-studio-acrpull                  pulls images from acrstudioznp96r (Basic registry)
   id-github-deploy                   GitHub Actions signs in with OIDC, no stored password
   Container Apps secrets             database-url, azure-openai-api-key, billing-webhook-secret, stripe-secret-key
   Logs                               log-studio (Log Analytics, 30 days)
```

Where each box comes from:
- Web app, jobs, identities, secrets: `app/infra/main.bicep` (`ca-${appName}`, `caj-${appName}-migrate/-purge/-cancels`, `id-${appName}-app/-migrate`, the four secret names). `appName` is still `'starter'` in `app/infra/main.bicepparam`; the tender values come with T-388.
- Environment, registry, pull identity, logs, Postgres: `app/infra/shared.bicep`, `app/infra/shared.bicepparam`, `app/infra/modules/postgres.bicep`.
- Job runner and parser: `app/backend/app/tender/runner.py`, `app/backend/app/main.py:181-188`, `DESIGN.md` section 1 and 4.1.
- "Files are not kept": `DESIGN.md` section 1 ("text only, no files"), `app/DATA.md` row `source_documents`.
- No Key Vault: `products/_starter/ADR/0002-azure-deploy.md` decision 6 ("No Key Vault yet"); `grep -i keyvault app/infra` finds nothing.
- Azure OpenAI outside the resource group: `state/BUDGET.md` ("existing deployment ... outside our resources").

The seven steps a user goes through (upload, confirm checklist, see evidence, read drafts, claims table, coverage and sign-off, download) are drawn in `DESIGN.md` section 2 and explained in `BRIEF.md`.

## 2. Folder map

| Path | What is in it |
|---|---|
| `app/` | the product code, copied from `products/_starter`: `backend/` (FastAPI, Alembic migrations, ~150 test files), `frontend/` (React, Vite, vitest), `infra/` (Bicep, deploy scripts, runbook), `scripts/` (`e2e.sh`, `check_built_html.py`), `tests/e2e/` (browser tests), `Dockerfile`, `DATA.md` (data inventory), `SECURITY.md`, `.env.example`. `app/README.md` is still the starter's README, with a tender section on the demo seed |
| `eval/` | the evaluation harness (`run.py`, scorers), sealed test sets, results and the AI spend ledgers (`ledger.jsonl`, `ledger_q23.jsonl`) |
| `demo-data/` | fictional firm Harrowmere's evidence, public tender packs, `SOURCES.md` (licence per pack) |
| `gtm/` | `DEMO-SCRIPT.md`, `LIMITS.md`, `SALES-SHEET.md` (private, no price) |
| `reviews/` | every reviewer, security, QA and checker report, by task id |
| `ADR/` | `0001-demo-architecture.md`, `0002-signer-attestation.md`. Deploy and database ADRs are the starter's: `products/_starter/ADR/0002-azure-deploy.md`, `0003-entra-postgres.md` |
| `SPEC.md` | what it does and won't do, acceptance tests |
| `DESIGN.md` | architecture, data model, AI design, costs, failure modes |
| `EVAL.md` | the evaluation plan and its results |
| `DOD.md` | the Sellable (G4) gap audit |
| `BRIEF.md` | the comprehension brief for Vishal |
| `HANDOVER.md` | for the team taking it over |
| `NEXT-*.md`, `T-*-build.md` | per-task build notes and hand-offs (history; safe to ignore) |

## 3. Run it locally

Needs Python 3.12, Node 22 and Postgres 16 (`app/README.md`). The commands are `app/README.md`'s, with the path changed from `products/_starter` to this product.

```bash
cd products/sme-council-tender-drafting/app/backend
uv venv -p 3.12 .venv && uv pip install -p .venv/bin/python -r requirements-dev.txt
createdb tender_dev   # or use any Postgres URL in DATABASE_URL
DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/tender_dev .venv/bin/alembic upgrade head
COOKIE_SECURE=false .venv/bin/uvicorn app.main:app --reload
```

```bash
cd products/sme-council-tender-drafting/app/frontend && npm ci && npm run dev   # http://localhost:5173, proxies /api to :8000
```

Settings are environment variables only; the names are in `app/.env.example` and the table in `app/README.md` "Configuration". By default the AI is fake (`AI_PROVIDER=fake`), so nothing is spent. To run AI tasks in the background locally, also set `AI_WORKER_THREADS=2` (the e2e script does, `app/scripts/e2e.sh`).

Build the production image (from `.github/workflows/sme-council-tender-drafting-ci.yml` on branch `p/sme-council-tender-drafting/T-382`):

```bash
docker build -t tender:ci -f products/sme-council-tender-drafting/app/Dockerfile products/sme-council-tender-drafting/app
```

## 4. Run the tests

Backend tests need a real Postgres. Each run makes and drops its own database (`app/README.md` "Tests").

| What | Command (from `app/backend` unless stated) |
|---|---|
| Backend unit and API tests | `TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/tender_test .venv/bin/python -m pytest -q` |
| Migrations match the models | `alembic upgrade head && alembic check && alembic downgrade base` |
| Database role setup (needs Postgres) | `bash ../infra/test-db-setup.sh` |
| Dependency audit | `pipx run pip-audit==2.10.1 --require-hashes -r requirements.txt` |
| Frontend unit tests | `cd ../frontend && npm ci && npm test` (`vitest run`) |
| Frontend type check and build, CSP check | `npm run build && python3 ../scripts/check_built_html.py dist/index.html` |
| Browser end-to-end (core flow, refusal, limits, Unicode) | `cd ../frontend && npm ci`, `cd ../tests/e2e && npm ci && npx playwright install --with-deps chromium`, then from the repo root: `E2E_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/tender_e2e PYTHON=python products/sme-council-tender-drafting/app/scripts/e2e.sh` (the database name must contain `e2e`; the script drops it) |
| Infra checks, no Azure | `bash infra/test-deploy-role.sh`, and on compiled templates `bash infra/cost-guard.sh <shared.json> <main.json>`, `bash infra/test-bicep-identities.sh <shared.json> <main.json>` (from `app/`). The deploy-workflow text check is the starter's: from the repo root run `bash products/_starter/infra/test-deploy-workflow.sh` (the product copy's path is one level short and is left out of tender CI on purpose) |

Notes:
- The full backend suite is large: 13,455 passed at the T-383 merge (`state/BOARD.md`, T-383 row). It takes a while; the QA audit ran subsets (`DOD.md` "Tests I ran").
- Run full suites in a whole-repo git worktree, not a product-only copy (`state/BOARD.md`, priority note of run 2f52).
- **CI:** the tender workflow `.github/workflows/sme-council-tender-drafting-ci.yml` exists only on branch `p/sme-council-tender-drafting/T-382` and is not merged (T-382 is `doing` on `state/BOARD.md`). On `main` today the only CI is the starter's `.github/workflows/_starter-ci.yml`, which does not test this product.

## 5. Demo in five minutes

1. Start it locally (section 3), sign up, and sign in as the account owner.
2. Open **Evidence** (`/evidence`) and click **Try with sample data**. It loads the fictional firm Harrowmere's 32 evidence files and one pack (S04) with recorded results. No AI is called (`app/README.md` "Demo seed"; `POST /api/sample-data` in `app/backend/app/routes/tender.py`).
3. Or seed a ready-made demo login from `app/backend`: `DEMO_OWNER_PASSWORD='choose-a-long-passphrase' python -m app.tender.demo_seed` (owner `demo.owner@harrowmere.example`; leave the variable unset and a random password is printed once).
4. Follow `gtm/DEMO-SCRIPT.md` beat by beat. The known-limits beat is mandatory: read `gtm/LIMITS.md`.

## 6. Where to go next

- `BRIEF.md`: what it does and how, diagram first, for a non-engineer.
- `DOD.md`: what is missing before it is Sellable.
- `HANDOVER.md`: runbook links, cost sheet, key rotation, known limits, moving to your own Azure subscription.
- `app/infra/README.md`: the deploy runbook (deploy, roll back, logs, troubleshooting).
- `app/DATA.md` and `app/SECURITY.md`: what data is kept and the security findings.
