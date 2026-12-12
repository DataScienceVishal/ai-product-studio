# NEXT: T-413 (export slot lease, wall-time cap, keyset indexes)

Branch `p/sme-council-tender-drafting/T-413`: build at 75e922e8 (full backend suite 13,571 passed, 0 failed), reviewer CHANGES at 207ab067 (`reviews/T-413-review.md`).

## To do (round 2)
1. **C1 (blocking):** at the export deadline `_export_stream` (`app/backend/app/routes/account.py:56`, `:67`) just returns, so the response ends as a clean 200. The frontend (`frontend/src/api.ts:89`) turns the failed JSON parse into `{}` and `pages/app.tsx:211-217` saves `my-data.json` = `{}` with no error. Fix: end the response with an error (raise inside the generator so the connection aborts, not a clean finish), make the frontend refuse to save a body that does not parse, and test both (backend + vitest).
2. Non-blocking, do in the same round: inject the clock in the test at line ~313 instead of patching `time.monotonic` process-wide; config check that `account_export_max_seconds` < `account_export_slot_max_age_seconds`; SECURITY.md note that holding both global slots now needs about 4 owner sign-ups, not 2.
3. Re-run the full backend suite and vitest on the exact head, then reviewer re-check, then merge to main.
