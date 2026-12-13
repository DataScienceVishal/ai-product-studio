# T-441 build note (finding F-2, reviews/T-385-results.md)

Branch `p/sme-council-tender-drafting/T-441`, from main.

## Changes
- config.py: new `evidence_uploads_per_hour` (default 60, ge=1; env `EVIDENCE_UPLOADS_PER_HOUR` through the same pydantic settings as `UPLOADS_PER_HOUR`). `uploads_per_hour` (10) now applies to tender uploads only.
- ratelimit.py: new `RateLimiter.check_upload_hourly(key, limit, noun, peek=False)` raising 429 `upload_rate_limited` with "You've reached the limit of N <noun> an hour. Try again in about M minute(s)." (M = ceil(wait/60), min 1) and the `Retry-After` header. `check()` is unchanged.
- routes/tender.py `_ingest`: evidence uses key `upload-evidence:{tenant}`, tender keeps `upload:{tenant}`. Page, char and library caps untouched.
- Frontend: no code change needed. Both upload paths (evidence page, create-pack upload and pack-page upload) already render `errorText(err)`, which is the server message; the generic AI text is only used by `aiErrorText` for queue routes and `FAILED_REASON.rate_limited` for failed tasks. Tests added to prove it.
- Docs: BRIEF.md, DESIGN.md, EVAL.md, eval/seed.py docstring, e2e tender_first_user_timing.cjs comment (no `UPLOADS_PER_HOUR=1000` needed any more for the 32-file library). No infra/bicep/README/SECURITY/DATA entries list the limit; the stopwatch kit does not mention it.

## Tests
- Backend: test_tender_ingest.py adapted (`upload_rate_limited`, message), plus separate-bucket test, limit+1 test (429, code, Retry-After, minutes text), generic `check()` unchanged test. conftest sets `evidence_uploads_per_hour=1000`.
- Frontend: tender.test.tsx, 429 on evidence upload and on create-pack tender upload show the server message.

## Review round 1 (reviews/T-441-review.md, C-1 and suggestions)
- C-1 option 1: `_check_daily_caps_before_parse` refuses with `page_limit` / `char_limit` (429) before any parse when the tenant's pages or chars today are already at the cap.
- C-1 option 2: new setting `upload_failures_per_hour` (10, env `UPLOAD_FAILURES_PER_HOUR`), key `upload-failed:{tenant}`. Charged on every `ingest.Refused` except `busy` / `tenant_busy` (covers parse refusals and timeouts); checked before parsing without recording (new `peek` on `RateLimiter.hit`, also in the Redis Lua script via an optional 4th arg), refusal is `upload_rate_limited` "limit of 10 failed uploads an hour".
- DESIGN.md abuse row carries the corrected reasoning. S-1 (seed.py, EVAL.md), S-2 (evidence message asserted), S-3 (singular noun), S-4 (import order), S-5 (renamed `check_upload_hourly`) done.
- New tests: failed parses charged and refused before parsing (parse call count unchanged), successes do not charge, over-daily-cap refused before parsing (pages and chars), singular text, peek in memory and fakeredis.
- The 32-file browser e2e was not rerun (QA to pick up).

## Review round 2 (re-check 1: C-1b, S-7, S-8)
- C-1b: the whole post-parse section of `_ingest` (image_only, duplicate and pack size under the lock, page_limit / char_limit going over the cap, evidence library full, commit) is wrapped; any `AppError` there charges `upload-failed:{tenant}` before re-raising. Test: `upload_failures_per_hour=2`, `upload_pages_per_day=2`, one page stored, two 3-page uploads refused `page_limit` (parsed), the third refused `upload_rate_limited` with the parser not called.
- S-7: infrastructure failures (broker unreachable, broker closed early or wrong uid, worker cannot start, private input file cannot be created) now return code `parse_unavailable` (503, Retry-After 60) from `run_worker`, listed in `UNCHARGED_REFUSALS` with `busy` / `tenant_busy`, so an outage cannot lock a firm out. Timeouts, bad broker JSON, oversize output and bad files stay `parse_failed` and are charged. A connect timeout to the broker is a `TimeoutError`, so it is treated as a timeout (charged). Existing tests that asserted `parse_failed` for these infrastructure cases were updated. Test: parse service down gives 503 three times with `upload_failures_per_hour=1`.
- S-8: the peek test builds the fakeredis limiter directly.
- S-9 (DECISIONS.md correction on main) not done here: it is a main-branch state file.

## Results (final tree)
- Backend full suite `-n 3`: 13698 passed, 72 skipped, 31 xfailed, 0 failed (counted from progress dots).
- Frontend: vitest 357 passed, tsc clean, build OK.
- The 32-file browser e2e was not rerun (QA to pick up).
