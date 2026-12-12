# T-441 build note (finding F-2, reviews/T-385-results.md)

Branch `p/sme-council-tender-drafting/T-441`, from main.

## Changes
- config.py: new `evidence_uploads_per_hour` (default 60, ge=1; env `EVIDENCE_UPLOADS_PER_HOUR` through the same pydantic settings as `UPLOADS_PER_HOUR`). `uploads_per_hour` (10) now applies to tender uploads only.
- ratelimit.py: new `Limiter.check_hourly(key, limit, noun)` raising 429 `upload_rate_limited` with "You've reached the limit of N <noun> an hour. Try again in about M minute(s)." (M = ceil(wait/60), min 1) and the `Retry-After` header. `check()` is unchanged.
- routes/tender.py `_ingest`: evidence uses key `upload-evidence:{tenant}`, tender keeps `upload:{tenant}`. Page, char and library caps untouched.
- Frontend: no code change needed. Both upload paths (evidence page, create-pack upload and pack-page upload) already render `errorText(err)`, which is the server message; the generic AI text is only used by `aiErrorText` for queue routes and `FAILED_REASON.rate_limited` for failed tasks. Tests added to prove it.
- Docs: BRIEF.md, DESIGN.md, EVAL.md, eval/seed.py docstring, e2e tender_first_user_timing.cjs comment (no `UPLOADS_PER_HOUR=1000` needed any more for the 32-file library). No infra/bicep/README/SECURITY/DATA entries list the limit; the stopwatch kit does not mention it.

## Tests
- Backend: test_tender_ingest.py adapted (`upload_rate_limited`, message), plus separate-bucket test, limit+1 test (429, code, Retry-After, minutes text), generic `check()` unchanged test. conftest sets `evidence_uploads_per_hour=1000`.
- Frontend: tender.test.tsx, 429 on evidence upload and on create-pack tender upload show the server message.

## Results (final tree)
- Backend full suite `python -m pytest -q -n 3` (venv from requirements-dev.txt plus pytest-xdist, local Postgres 16): 13691 passed, 72 skipped, 31 xfailed, 0 failed (counted from the progress dots; the quiet config prints no summary line).
- Frontend: vitest 357 passed (12 files), tsc clean, `npm run build` OK.
- Not run: browser e2e (`scripts/e2e.sh`).
