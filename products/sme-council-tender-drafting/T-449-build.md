# T-449 slice 1 build (T-447 review suggestions 1, 3, 4)

Branch `p/sme-council-tender-drafting/T-449`. No backend Python touched (items 2 and 5 are a later slice).

## Changes
1. `app/frontend/src/pages/tender.tsx` (PackPageView): the requirements are reloaded after a successful draft POST, and whenever the latest task's id or status changes (not only on busy to idle), so a draft that finishes between polls cannot leave "Check the claims" disabled with a stale "N confirmed questions have no draft yet".
   Test: `tender.test.tsx` "T-449: a draft task that is never seen busy still refreshes the drafted flags after the draft POST". Status never shows a busy task; it fails with the POST reload removed (seen) and passes with it.
3. `app/scripts/e2e.sh`: `E2E_API_EXTRA_ENV` is split into an array with globbing off and applied as `env "${extra_env[@]}" ENV=dev ...` on the API command only; it is no longer exported. Only user: the demo timing run in `tests/e2e/tender_first_user_timing.cjs` (same syntax). `bash -n` OK; dry check: `A=1 B=*` reaches the child (no glob expansion), nothing leaks to the parent, empty value works.
4. `app/README.md`: env table row for `TRIAL_AI_DAILY_TOKENS` / `TRIAL_AI_MONTHLY_TOKENS` (defaults 30,000 / 100,000; start refused when daily > monthly, or when an explicitly set daily > AI_GLOBAL_DAILY_TOKENS x AI_TRIAL_SHARE), raising for non-demo needs Vishal's approval.

## Results (app/frontend)
- `npm test`: 426 passed (426), was 425 plus the 1 new test.
- `npx tsc --noEmit`: clean.
- `npm run build`: OK.
- The e2e harness itself was not run end to end (needs Postgres); only `bash -n` and the dry check above.
