# Review: T-390 product README and HANDOVER (branch p/sme-council-tender-drafting/T-390, 43ba6bd0)

Reviewer, 2026-12-11. Diff: `git diff main...p/sme-council-tender-drafting/T-390`. It touches 2 files, +341 lines, both docs only: `README.md` (133) and `HANDOVER.md` (208).

**Verdict: CHANGES** (two small, specific fixes; everything else checks out)

## Summary

The pack meets the shape of the `playbooks/definition-of-done.md` section 8 bar. It has an architecture diagram, runbook links by section, a cost sheet, key rotation, limits, a plan to move to the owner's own subscription and a switch-off plan. It is honest throughout: nothing is claimed as deployed or verified, "pending T-388" and "not rehearsed" appear wherever they should, no secret values appear, and no prices or outreach are offered. I checked almost every citation against the code. Two runnable instructions would fail as written, so the verdict is CHANGES.

## What I verified (evidence)

| Claim | Result |
|---|---|
| `main.bicep` never sets `AI_WORKER_THREADS`; `config.py` defaults it to 0 | **Confirmed.** `app/backend/app/config.py:103` `ai_worker_threads: int = Field(default=0, ge=0, le=4)`, comment at `:102` ("the deployment sets 2 once a task kind has a handler"). `grep -rn "AI_WORKER_THREADS\|WORKER_AI_" .github/workflows/ app/infra/` returns no match (exit 1). Only `app/scripts/e2e.sh:37` sets it (=2). `main.py:181-188` starts the runner only if `> 0`. |
| Diagram: FastAPI app plus SPA in one image | `app/backend/app/spa.py`, `app/Dockerfile` exist; `var webName = 'ca-${appName}'` (`main.bicep:129`); cpu 0.5 / 1Gi (`:97-98`), `minReplicas: 0` (`:544`), `maxReplicas` 1 (`:103`). |
| Worker threads in the web app | `tender/runner.py`; `main.py:181-188` (in-process `Runner`). |
| Postgres | `modules/postgres.bicep:47` Standard_B1ms, `:62` 32 GB, `:67` 7-day backups; `shared.bicepparam:12` `psql-studio-znp96r`; `0.0.0.0` rule at `:118-119`. |
| Azure OpenAI outside the resource group | `state/BUDGET.md:29` ("existing deployment ..., outside our resources"). |
| Container Apps jobs | `caj-${appName}-migrate/-purge/-cancels` at `main.bicep:562/607/657`; purge `'17 3 * * *'` (`:92`), cancels `'*/30 * * * *'` (`:95`); purge and cancels use `webIdentity` (the app identity). |
| No Key Vault | `grep -rni keyvault app/infra` returns nothing; ADR 0002 decision 6 "No Key Vault yet" (`products/_starter/ADR/0002-azure-deploy.md:210`). |
| No blob storage | No `Microsoft.Storage` in infra; no `LargeBinary`/bytea in the backend; `DATA.md:20` stores filename, sha256 and size only. |
| Four Container Apps secret names | `main.bicep:377-389`. |
| Log Analytics 30 days, 0.1 GB/day | `shared.bicep:73,79`. |
| `appName = 'starter'` and image `starter:not-set` | `main.bicepparam:9,11`. |
| Costs | Every figure matches `state/BUDGET.md` rows 10-23 and lines 25-26: 5.07, 18.13 (13.87 + 4.26), 0.076/h, cancels about $0.11, 6.10 cap, eval $5.81 and $0.2025. Arithmetic checks: 5.07 + 18.13 = 23.20; + 6.10 = 29.30. `config.py:118` 98,000 tokens. `app/infra/README.md` "Costs" ($73, $25.55) matches. |
| Config line refs | `config.py:132` `billing_enabled: bool = False`; `config.py:165` whsec check. |
| Paths and links | Every file the docs name exists in the worktree (35 checked, none missing). `.github/workflows/` on main has only the `_starter-*`, spend and lint workflows, as stated. The T-382 CI exists on its branch, and its `docker build` line is identical to README section 3. `GET /api/account/export`: prefix `/api/account` (`routes/account.py:20`) + `/export` (`:28`). `POST /api/sample-data` (`routes/tender.py:76`). `demo_seed.py` has `main()` and `__main__` (`:195,:221`), `DEMO_EMAIL` `:42`, `DEMO_OWNER_PASSWORD` `:168`. |
| Runbook section names | All headings cited in `app/infra/README.md` exist (`:47,91,120,167,192,227,241,272,283,297,310,347`). There really are two "Rolling back" sections, as the doc says. The claim that line 3 links the missing `../ADR/0002-azure-deploy.md` is correct. `SETUP.md` section 3 is at `:37`; `playbooks/engineering.md:14` mentions `git subtree split`. |
| Test commands | Identical to `_starter-ci.yml` lines 51, 58, 61 and 102. `pytest tests/test_tender_model.py --co -q` in a fresh 3.12 venv from `requirements-dev.txt` gives "tests/test_tender_model.py: 20" (collection works). `bash infra/test-deploy-role.sh` from `app/` gives "67 passed, 0 failed". |
| Limits figures | `gtm/LIMITS.md:6,7,15,30` (40/40, 18/20, 10/100, 15/130). |
| Board facts | T-382 doing, T-383 done with full suite 13455, T-384/385/387/388/389 todo (`state/BOARD.md:266-273`). |
| Selling lock and secrets | No price, offer or contact. Secret names only; no token-like strings. |

## Critical issues (must fix)

1. **`README.md:113`: `bash infra/test-deploy-workflow.sh` fails as written.** Run from `app/`, it prints `no workflow at .../products/sme-council-tender-drafting/app/infra/../../../.github/workflows/_starter-deploy.yml`. The script resolves `$here/../../../.github` (`test-deploy-workflow.sh:11,38`), which only works from `products/_starter/infra`. The product copy is one level deeper. The T-382 CI leaves this script out on purpose (its line 6 comment). **Fix:** remove it from the "Infra checks" row, or add a note that it checks the starter's workflow and must be run as `bash products/_starter/infra/test-deploy-workflow.sh` from the repo root.

2. **`HANDOVER.md:293-303` (6.5 data move): the dump step cannot work as written.**
   - (a) The tables are owned by `tender_migrator`. `db-setup.sql:100` grants the admin `tender_migrator ... WITH INHERIT FALSE, SET TRUE`, so the admin has no read rights on those tables without `SET ROLE`. The `pg_dump` command needs `--role=tender_migrator`, the same as the restore line already has.
   - (b) "the old server's Entra admin" is the deploy service principal `id-github-deploy` (`db-setup.sql:2`). A person cannot get a token for it with `az account get-access-token`. `db-setup.sql:79-88` also refuses to run if any other Entra admin exists, so you cannot simply add a human admin.
   - (c) The same single-admin check means that on the new side, if the Owner *user* is the Entra admin, as `app/infra/README.md` "At handover" says, the release's `db-setup.sql` run fails or is not run as admin.
   - **Fix:** add `--role=tender_migrator` to `pg_dump`. Say the dump has to run as the deploy identity (for example a one-off workflow step), or the admin has to be switched temporarily. Add (c) to the "corrections to that section" paragraph at `HANDOVER.md:255` as an open item for T-388 or the move rehearsal, instead of implying the release "creates database tender, the two roles" without trouble.

## Suggestions (non-blocking)

- `README.md:33` and `HANDOVER.md:197`: the existing resource's app deployment is gpt-5.4-pro. `state/BUDGET.md:21` says that with it the cost guard allows only about 1,093 tokens a day, and gpt-5-mini is the eval's `AZURE_OPENAI_DEPLOYMENT_MINI`. Add a "pending T-388" bullet to HANDOVER section 8: set `AZURE_OPENAI_DEPLOYMENT` to the mini deployment (`DESIGN.md:244`). Otherwise the $6.10 line describes a configuration that does not exist yet.
- HANDOVER 6.5 restore: a data-only restore cannot disable FK triggers without superuser (which Azure does not give). Note that table order must satisfy the composite FKs, and that this is checked in the rehearsal.
- `README.md:123`: "32 evidence files" matches `app/README.md:34`. `demo-data/evidence/` holds 33 entries, so it is probably 32 plus a README. Fine as is.
- HANDOVER section 2: add one line saying `app/infra/README.md` is written for `_starter` paths (workflow names, `products/_starter/...` in commands), so readers expect to substitute.

## Tests run

- `pytest tests/test_tender_model.py --co -q` (venv from `requirements-dev.txt`, Python 3.12): 20 collected.
- `bash infra/test-deploy-role.sh`: 67 passed, 0 failed.
- `bash infra/test-deploy-workflow.sh` (from `app/`): **fails** (issue 1).
- No Postgres or Azure commands were run: none exists in this environment, and the docs mark them unrehearsed.

## Re-check 1 (commit 445c94a5, `git diff 43ba6bd0 445c94a5`)

**Verdict: PASS**

| Finding | Fix in 445c94a5 | Result |
|---|---|---|
| 1. `README.md` infra row: `test-deploy-workflow.sh` failed from `app/` | Removed from the product-copy list. The row now says to run `bash products/_starter/infra/test-deploy-workflow.sh` from the repo root, and explains why it is not in tender CI | **Fixed.** I ran it from the repo root: `passed: 137  failed: 0` (actionlint skipped, not installed). |
| 2a. `pg_dump` lacks `--role` | `--data-only --role=tender_migrator -Fc` added; the text cites `db-setup.sql` line 100 (INHERIT FALSE) | **Fixed.** Matches the restore line. |
| 2b. Admin is `id-github-deploy`; a person cannot sign in as it | Step 3 names the deploy service principal (`db-setup.sql` line 2) and gives two options: run the dump from a workflow step as that identity, or swap a person in as the only admin. It cites the single-admin check (lines 79-88) and says "not rehearsed" | **Fixed.** |
| 2c. Owner-as-admin clashes with the single-admin check | The corrections paragraph (`HANDOVER.md` "Moving to your own Azure subscription") now says the person must replace the deploy identity as admin, not join it | **Fixed.** |
| Suggestion: `AZURE_OPENAI_DEPLOYMENT` | New pending T-388 bullet, citing `state/BUDGET.md` line 21 | **Done.** |

No new claims, secrets, prices or broken links were added. The diff touches only the two docs plus the committed review file. Remaining non-blocking suggestions from the first pass (FK order on data-only restore, `_starter` paths in the infra README) still stand.
