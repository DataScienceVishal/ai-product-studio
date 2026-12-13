# T-447 review

Branch `p/sme-council-tender-drafting/T-447`, head 4d33145d, diff `main...HEAD` (13 files, +320/-13). Reviewer: `reviewer` (opus).

**Verdict: PASS.** There are no must-fix items. The suggestions below are optional and can go to a follow-up task.

## Summary
- `TRIAL_AI_DAILY_TOKENS` and `TRIAL_AI_MONTHLY_TOKENS` default to exactly 30,000 and 100,000 (`config.py:143-144`). They match `billing.PLANS["trial"]` (`billing.py:53`, unchanged), and `test_defaults_are_the_approved_allowance` pins both.
- The settings are wired into `AppBudget.for_subscription` (`tender/llm.py:87-91`) only for limited subscriptions (trialing, or a provider in LIMITED_PROVIDERS). Real paid plans still get their plan's monthly cap and no daily cap. `GET /api/billing/plans` `ai_allowance` reads the same settings, so the page and the enforcement agree.
- **No budget bypass.** The settings come only from the environment through pydantic-settings, and no endpoint writes Settings, so a tenant cannot change a cap. `reserve()` (`ai.py:703-733`) still enforces the global daily cap and the trial pool on every call, whatever the trial cap is. The $6.10 guard (`aicost.DEFAULT_MONTHLY_BUDGET_USD = 6.10`, `ai_global_daily_tokens = 98_000`, `check_ai_budget` at `config.py:207`) is unchanged, so raising the trial allowance cannot raise spend above the global cap.
- Validation works:
  - The caps must be at least 1, and daily must not exceed monthly.
  - `AI_TRIAL_SHARE` must be in (0, 1]. This is a new check. NaN is refused. Nothing in the repo or the Bicep sets 0.
  - An explicitly set daily figure must not exceed the pool (global daily x share). I confirmed this is enforced when the value comes from the **environment**, not only from kwargs: `TRIAL_AI_DAILY_TOKENS=60000 AI_GLOBAL_DAILY_TOKENS=50000` is refused at start, and `TRIAL_AI_DAILY_TOKENS=nan` is refused.
- S2: the `drafted` flag on `GET /api/packs/{id}/requirements` is tenant-scoped (`Draft.tenant_id == me.tenant.id`). It is one extra query rather than N+1, and it is skipped when there are no rows. Its definition matches the server's 409 `drafting_incomplete` check (`routes/tender.py:647-650`: a confirmed question with no Draft row). The frontend counts only `drafted === false`, so an older payload without the field cannot disable the button. The visible reason is wired to `aria-describedby`.
- S1: the extra `setTimeout(0)` wait in the mid-queue test closes the macrotask gap the T-444 review raised.
- e2e timing: the attest guard goes from 60 to 500. Step 6 now fails with the button's visible reason instead of a 30 s timeout. The header explains the demo-mode env.

## Budget note arithmetic (checked against `eval/ledger.jsonl` and `eval/ledger_q23.jsonl`)
I re-ran `eval/token_budget_t447.py` and recomputed the figures independently from the ledgers.
- extract: n=120, mean 5,344. draft: n=758, mean 3,882. claimcheck: n=1,040, mean 2,582. All match the table. With `ledger.jsonl` alone, claimcheck is n=891, mean 2,828. The note says it reads both files, which is fine.
- The pack total is 2 x 5,344 + 9 x 3,882 + 12.6 x 2,582 = 10,688 + 34,941 + 32,539 = **78,167**, which matches the note's 78.2k.
- Settled-token view:
  - (30,000 - 10,688) / 7,498 gives 2 questions drafted and checked, or 4 drafted only.
  - The 49k pool gives 5 drafted and checked, or 9 drafted only.
- Hold view: at the 30k cap the second draft is refused at used 14,570, because 10,688 + 3,882 = 14,570 and the next hold of 17,338 would take it to 31,908, over 30,000. The hold model matches `estimate_tokens` (system bytes + user bytes + max_output) plus `output_headroom`. The smallest cap that finishes the pack is 89,500.
- Costs: 98,000 x 31 x $2/M = $6.076. Option C's figures are 90k x $2/M = $0.18 a trial, and 10 trials a day comes to $55.80 a month. Both check out.

## Tests run (in a scratch worktree, Postgres 16 on localhost, fresh venv from `requirements-dev.txt` plus `pytest-xdist`)
- Backend, targeted run of 27 files, `pytest -n 3`: **1,152 passed, 0 failed** in 124 s. The files were:
  - `test_aicost`, `test_billing*`, `test_cancel_budget`, `test_tender_ai_gate`, `test_tender_claimcheck`, `test_tender_trial_allowance_t447`;
  - every test file that references `Settings(`, `AppBudget`, `for_subscription`, `ai_allowance`, `trial_pool` or `daily_cap`.
- Frontend: `npx vitest run` gave **379 passed (12 files)**, and `npx tsc --noEmit` was clean.
- I did not re-run the full suite or e2e. The builder reports 13,718 passed / 0 failed and green e2e at 902b60bd.

## Critical issues
None.

## Suggestions (non-blocking)
1. **Stale `drafted` after a very fast draft task** (`frontend/src/pages/tender.tsx` `usePackStatus` / `PackPageView`). The requirements list is reloaded only when status goes from busy to not busy. If a draft task were picked up and finished before the first `/status` fetch after the POST, `busy` would never be seen and the button would stay disabled with a stale "N confirmed questions have no draft yet" until a reload. Before T-447, readiness depended only on status. With the 2 s runner poll this is very unlikely, but the fix is cheap: call `reqs.reload()` in `act()` after a `draft` POST, or whenever the latest draft task's status changes.
2. **The explicit-versus-default asymmetry in the pool check** (`config.py:186-190`). Setting `TRIAL_AI_DAILY_TOKENS=30000` explicitly with a small global cap is refused, but leaving it unset is accepted. It is documented, and it is needed for the cost-guard tests, but consider logging a startup warning when the default exceeds the pool, so an operator who lowers `AI_GLOBAL_DAILY_TOKENS` for a pricier model sees that trials are pool-bound.
3. **`e2e.sh:59` `export $E2E_API_EXTRA_ENV`** exports into the whole script, so the frontend and test processes inherit it too, not only the API. The unquoted expansion also globs. It is fine for an operator-only harness, but `env $E2E_API_EXTRA_ENV` on the API command line only, with `set -f` around it, would match the comment.
4. **Docs.** Add `TRIAL_AI_DAILY_TOKENS` and `TRIAL_AI_MONTHLY_TOKENS` to the README env table, next to `AI_GLOBAL_DAILY_TOKENS` / `AI_TRIAL_SHARE`, with the note that raising them needs Vishal's approval for any non-demo deployment.
5. **Test gaps.** `test_override_is_read_from_the_environment` could also assert that an over-pool value is refused from the environment (I verified this by hand). A plans-endpoint test asserting that `ai_allowance` reflects an override would lock in the wiring.
