# T-441 review: separate evidence upload bucket and hourly 429 text (finding F-2)

Branch `p/sme-council-tender-drafting/T-441`, head 9468a2d4, reviewed against `main` (`git diff main...HEAD`).
Reviewer run, 2026-12-12.

## Verdict: CHANGES

One medium security issue (parse-slot amplification), small to fix. The rest of the change is correct and well tested.

## Summary

- `config.py`: new `evidence_uploads_per_hour` (60, ge=1); `uploads_per_hour` (10) now tender only. Correct.
- `ratelimit.py`: new `RateLimiter.check_hourly()` built on the existing `hit()`, so the Redis path, the
  in-memory fallback, the breaker and `off_loop` behave exactly as for `check()`. Redis returns ms and `hit()`
  converts to seconds, so the minutes text is right in both modes. `check()` is unchanged (also tested).
  Multi-worker: same as before (per-replica counts without `RATE_LIMIT_REDIS_URL`, documented in the module and DOD).
- `routes/tender.py::_ingest`: evidence uses `upload-evidence:{tenant}`, tender keeps `upload:{tenant}`. Keys are
  tenant-scoped; the advisory-lock key `upload:{tenant}` (line 232) is a different namespace (Postgres lock, not the
  limiter) and still serialises both kinds, which is right.
- Frontend: no code change; the two new vitest cases show the server message on 429 for evidence and create-pack
  uploads. I confirmed `aiErrorText` / `FAILED_REASON.rate_limited` are not on the upload paths.
- Docs: BRIEF, DESIGN, EVAL, seed docstring, e2e comment updated. The 32-file demo library (plus the tender doc) now
  fits under the defaults, which is what F-2 asked for.

## Tests run by the reviewer

- `pytest -q tests/test_tender_ingest.py tests/test_tender_caps_t253.py tests/test_ratelimit_redis.py tests/test_tender_demo_seed.py`
  against local Postgres: all passed (about 214 tests, 0 failures).
- Frontend vitest not rerun (no `node_modules` in the worktree); relying on the builder's 357 passed. The two new
  frontend tests were read and do assert the server text, and that the per-minute AI text is absent.

## Critical issues

### C-1 (Medium, security/availability): the 6x larger bucket buys 6x more parse-slot time, and the daily caps do not stop it

`app/backend/app/routes/tender.py:202-206` together with `:217-221` and `:234-245`; `app/backend/app/tender/ingest.py:98, 291-311`.

The decision (`state/DECISIONS.md`, run 85ed) says "Abuse stays capped by the existing pages/day, chars/day and
evidence-library caps". That is true for stored data, but not for parse cost:

- The pages/day and chars/day caps are checked only after the file has been parsed (lines 234-245). Once a tenant is
  over its daily cap, every further upload still runs a full parse and is then refused.
- A file the parser refuses (`parse_failed`, `too_many_pages`, `page_too_dense`, a 45 s wall-clock timeout, ...) adds
  no pages or chars, so it never counts towards any daily cap. Only the hourly bucket limits it.
- The library pre-check (line 216) only looks at bytes, and refused files never add bytes.
- The parse slot is process-wide and defaults to one (`parse_workers` 1, `ingest._slots`). Per-tenant rule: one parse
  at a time, so a single tenant can hold the global slot back to back.

So one tenant (one trial sign-up is enough) can now hold the only parse slot for up to 60 x 45 s = 45 minutes an
hour with slow or crafted files, while other tenants get `503 busy`. Before T-441 the same tenant was held to 10
uploads, about 7.5 minutes an hour. That is the abuse path the larger bucket opens and the existing caps do not cover.

Fix (either is enough; both are cheap):
1. Before parsing, refuse with the existing `page_limit` / `char_limit` 429 when `pages_today >= upload_pages_per_day`
   or `chars_today >= upload_chars_per_day` (two indexed sums already computed later; move or duplicate them before
   `db.rollback()`). This stops post-cap parsing.
2. Charge refused or timed-out parses to a tight bucket: for example, on `ingest.Refused` other than `busy` /
   `tenant_busy`, `limiter.hit(f"upload-failed:{tenant}", s.uploads_per_hour, 3600)`, and check that bucket before
   parsing. Successful evidence uploads keep the 60 allowance; junk is held to 10 an hour as before.
   Add a test: with `evidence_uploads_per_hour=60`, the 11th unreadable evidence file in an hour gets 429 before parse.

Record the corrected abuse reasoning in DESIGN.md's abuse row and DECISIONS.

## Suggestions (non-blocking)

- S-1 `eval/seed.py:5`: "The raised upload limits are needed: the default rate limit rejects the evidence library
  upload." is now wrong; only `UPLOAD_PAGES_PER_DAY` is still needed. Reword. `EVAL.md:18` still tells you to seed
  with `UPLOADS_PER_HOUR=1000`, which no longer matches the seed docstring; drop it there too (seed uploads 3 packs
  via `manifest.json`, under the 10 tender bucket).
- S-2 `tests/test_tender_ingest.py` separate-bucket test, last assertion: only checks 429. Also assert
  `"evidence uploads"` (and `"limit of 3"`) in the message, so it proves the evidence bucket refused, not the tender one.
- S-3 `ratelimit.py:253-255`: with a limit of 1 the text reads "1 evidence uploads an hour". Only reachable by config;
  pluralise the noun or accept it.
- S-4 `ratelimit.py:23`: `import math` sits between `hashlib` and `logging`; keep imports sorted.
- S-5 `check_hourly` hard-codes the error code `upload_rate_limited`, so the name is upload-specific while the method
  name is generic. Either name it `check_upload_hourly` or pass the code in. Cosmetic.
- S-6 T-385 F-2 also noted the 429 hit on the 9th evidence upload in the earlier run; worth one line in
  T-441-build.md confirming the 32-file e2e was not rerun (it says browser e2e not run, fine) so QA picks it up.

## Checklist

| Area | Result |
|---|---|
| Does what T-441 / F-2 asks | Yes: separate buckets, `upload_rate_limited`, hourly text with minutes, Retry-After kept, `check()` unchanged, frontend shows server text |
| Authorization / tenant isolation | Unchanged; limiter keys are tenant-scoped |
| Redis / multi-worker | Handled through `hit()`; no new path |
| Abuse | C-1 above |
| Tests | Meaningful, behaviour-level; targeted backend suites pass |
| Docs | Consistent except S-1 |
