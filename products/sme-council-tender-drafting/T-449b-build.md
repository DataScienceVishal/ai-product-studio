# T-449b build: leftovers from the T-447 and T-449 reviews

Branch `p/sme-council-tender-drafting/T-449b`.

## Changed
1. T-447 S2: `app/backend/app/config.py` logs one warning (logger `app.config`, no secrets) when the DEFAULT
   `TRIAL_AI_DAILY_TOKENS` is above the trial pool (AI_GLOBAL_DAILY_TOKENS x AI_TRIAL_SHARE). An explicit over-pool value is still refused.
2. T-447 S5: tests in `tests/test_tender_trial_allowance_t447.py`: over-pool env value refused (two cases), warning logged once /
   not logged when it fits or the value is explicit, `/api/billing/plans` `ai_allowance` reflects an override.
3. T-449 N1/N4: `app/scripts/e2e.sh` checks every `E2E_API_EXTRA_ENV` word against `^[A-Z_][A-Z0-9_]*=`, exits 2 with a message
   otherwise; the empty array is expanded as `${extra_env[@]+"${extra_env[@]}"}` (safe under `set -u` on bash < 4.4).
   Checked with `bash -n` and a dry run of the block: `""` and `A=1 B_2=x` pass; `FOO`, `-i`, `a=1`, `A='x y'` are refused.
4. T-449 N2: frontend test in `tender.test.tsx`: status moves d1:done to d2:done (never busy, no draft POST) and the requirements are
   fetched again; a status refetch with the same key does not reload. Mutation check: removing the reload in the effect makes it fail.

## Results
Frontend vitest: 13 files, 443 tests, all pass. Backend full suite (`pytest tests -n 3 -q`, ~19 min): 13720 passed, 1 failed (the known main failure below), 73 skipped, 31 xfailed (counted from the progress dots; the summary line was not printed in -q mode).

## Known failure on main, not from this change
`tests/test_tender_caps_t253.py::test_every_note_code_has_plain_english_flag_text_in_the_frontend` fails: `pack_moved_on` is in
`runner.NOTE_CODES` but T-446 removed its `FLAG_TEXT` entry from `tender.tsx`. I did not touch `tender.tsx`. Fix: either add a
FLAG_TEXT entry or have the test skip `PACK_MOVED_ON`.

## After merge (run 75cf, 2026-12-13T07:39Z)
Main merged in (T-453 fix): full backend suite 13721 passed / 73 skipped / 31 xfailed / 0 failed; vitest 444/444; tsc clean. Merged to main f4f1c9b5.
