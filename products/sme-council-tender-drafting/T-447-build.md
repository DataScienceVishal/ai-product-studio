# T-447 build note

Branch `p/sme-council-tender-drafting/T-447`. Code and suites ran at commit 902b60bd (only this note and the budget note are later).

## Changes
1. `reviews/T-447-token-budget.md` and `eval/token_budget_t447.py`: measurements and options (defaults untouched).
2. `config.py`: `TRIAL_AI_DAILY_TOKENS` (default 30,000) and `TRIAL_AI_MONTHLY_TOKENS` (default 100,000), validated (>=1, daily <= monthly, trial share in (0,1], an explicitly set daily figure <= global daily x trial share). Wired into `tender/llm.py` `AppBudget.for_subscription` and `GET /api/billing/plans` `ai_allowance`. `reserve()` still enforces the global cap and trial pool. `scripts/e2e.sh` takes `E2E_API_EXTRA_ENV="K=V ..."` for the API process.
3. `tender_first_user_timing.cjs`: header documents the demo-mode launch; the attest loop now attests every claim (guard 500, was 60, which stopped short with 129 to 137 claims); step 6 reports the disabled button's visible reason instead of a timeout.
4. S2: `GET /api/packs/{id}/requirements` rows carry `drafted`; the pack page disables "Check the claims" with a visible reason ("N confirmed questions have no draft yet. Run step 1 again to draft them.") (`undraftedCount`, `checkWaitReason`).
5. S1: final `setTimeout(0)` wait with a comment in the "stops sending when the page is left mid-queue" test.

## Commands and results
Postgres 16 local, venv with `requirements-dev.txt` plus `pytest-xdist` (the hashed requirements file cannot take it, install separately).
- `cd app/backend && TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/starter_test pytest tests -n 3 -q`: exit 0; 13,718 passed, 72 skipped, 31 xfailed, 0 failed (dots counted; includes 15 new tests: 13 in `test_tender_trial_allowance_t447.py` with parametrised cases, 1 in `test_tender_claimcheck.py`). An intermediate run caught that validating the default against a tiny global cap broke 2 `test_aicost` tests, so the pool check applies only to an explicitly set daily figure.
- `cd app/frontend && npx vitest run`: 379 passed (12 files; +3 new). `npx tsc --noEmit` clean. `npx vite build` ok.
- `E2E_ONLY="tender_regression tender_inputs" bash scripts/e2e.sh`: exit 0, 9 PASS lines.
- Demo timing: `E2E_API_EXTRA_ENV="TRIAL_AI_DAILY_TOKENS=400000 TRIAL_AI_MONTHLY_TOKENS=1000000 AI_GLOBAL_DAILY_TOKENS=1000000" E2E_ONLY=tender_first_user_timing bash scripts/e2e.sh`: exit 0, status=PASS, items=15 answers=15 attested=137, export reached, machine total 80.3 s. Without the extra env it fails at step 6 with "Check the claims is disabled: 4 confirmed questions have no draft yet..." (the real cap failure, shown honestly).

## Step timings, machine seconds (demo, raised allowance)
1 Sign up 0.4; 2 Create pack and upload 0.5; 3 Find requirements and confirm 3.5; 4 Evidence (32 files) 2.6; 5 Draft 1.1; 6 Check 2.9; 7 Review 2.3; 8 Coverage, attest, sign-off 66.8 (277 clicks, 137 attests); 9 Export 0.2.

## For the reviewer
- The demo user-time estimate (about 96 to 285 min) is inflated by the fake AI's 15 junk items and about 137 unsupported claims to attest; do not quote it as a product number. Clean mode remains the realistic UI-path timing.
- The 4 bytes per token user-prompt estimate in the budget note is approximate; the conclusion (holds bind before settled tokens) does not depend on it within 30 percent.
- `drafted` is a new field on the requirements list only (not on `req_out` used elsewhere).
