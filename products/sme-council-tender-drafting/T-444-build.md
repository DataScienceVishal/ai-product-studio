# T-444 build note

Branch `p/sme-council-tender-drafting/T-444`. Code tested at commit b7230fe8 (this note is the only later commit).

## Changes
1. `app/tests/e2e/tender_first_user_timing.cjs`: attest field selector is now `getByLabel(/Where does this fact come from/i)` (UI not relabelled). Step 6 now throws the server's refusal (status and body) when "Check the claims" is not accepted, instead of a 30 s timeout.
2. `routes/tender.py`: removed unused `err` in `except AppError`. `ingest.py` RETRY_AFTER comment now names parse_unavailable 60 s.
3. T-442 low 8: evidence file input has `aria-describedby="evidence-file-hint"`; the "n files chosen." line is now an always-present polite live region (`role=status`, empty when nothing is chosen). New vitest test covers both.
4. Vitest "stops sending when the page is left mid-queue": the 30 ms timer is replaced by waiting for the first upload handler to finish, then 50 microtask turns.

## Results (commit b7230fe8)
- Backend `pytest tests -n 3` (Postgres 16): exit 0; 13,703 passed, 72 skipped, 31 xfailed, 0 failed (dots counted). Needed `pip install pytest-xdist` in a fresh venv.
- Frontend vitest: 376 passed in 12 files; `tsc --noEmit` clean; `vite build` ok.
- `E2E_ONLY="tender_regression tender_inputs"`: exit 0, 9 E2E PASS lines (F6, F7, T2, U4, U2 x2, F5, U5, F1).
- `tender_first_user_timing`, demo mode, default limits: FAIL at step 6 (see below).
- `E2E_TIMING_MODE=clean tender_first_user_timing`: PASS through sign-off and export, items=2 answers=2, machine total 8.8 s.

## Demo mode failure (not fixed, precise cause)
Steps 1 to 5 pass (32 .md files in one pick, 2.5 s). Drafting then ends with 4 of 15 questions undrafted: the draft task fails with `ai_daily_cap_reached`, the trial plan's 30,000 tokens a day (`billing.py` trial `ai_daily_tokens`). The fake AI extracts 15 junk items from S04 (known, see script header), so drafting costs more than the cap; a real model extracts about 9 questions. "Check the claims" then correctly returns 409 `drafting_incomplete`. Not a selector problem. Sign-off in demo mode was therefore never reached, so the new attest selector was not exercised end to end (clean mode attests 0 claims). Selector matches the `Field` label and the vitest attest tests cover the form. Options: run demo mode against a paid plan via mock checkout, or keep clean mode as the sign-off/export check.
Observation for the reviewer: the user sees the cap message on the draft task; the pack still offers "Check the claims" while drafting is incomplete.

## Step timings, machine seconds (demo run | clean run)
1 Sign up 0.4 | 0.4; 2 Create pack and upload tender 0.4 | 0.4; 3 Find requirements and confirm checklist 3.5 | 3.5; 4 Upload evidence (32 files vs 2) 2.5 | 0.3; 5 Draft 1.1 | 0.8; 6 Check claims fail | 2.8; 7 Review - | 0.3; 8 Coverage and sign-off - | 0.2; 9 Export - | 0.1. Estimate minutes low/central/high: demo 10.1/13.8/21.1, clean 4.5/6.5/9.9.
