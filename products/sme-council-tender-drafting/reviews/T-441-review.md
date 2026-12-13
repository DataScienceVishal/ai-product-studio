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

## Re-check 1 (head 456f476c)

### Verdict: CHANGES (one gap left in C-1, a few lines to fix)

### What was fixed, and checked
- **C-1 option 1:** `_check_daily_caps_before_parse` (`routes/tender.py:198-210`) refuses with `page_limit` / `char_limit` before any parse once a tenant is at or over its cap. The test shows the parser is not called. OK.
- **C-1 option 2:** the `upload-failed:{tenant}` bucket is checked with `peek=True` before the parse and charged on every `ingest.Refused` except `busy` / `tenant_busy`.
  - Charging can't be skipped by timeouts or worker errors. `run_worker` turns `TimeoutExpired`, `TimeoutError`, `OSError`, `ValueError`, bad JSON and oversize output into `{"ok": False, "code": "parse_failed"}` (`ingest.py:183-204`). `parse_upload` turns that into `Refused`, and the route charges it.
  - The broker's own `busy` reply is not charged, which is right because no parse ran.
- **Peek:**
  - In memory: the same sliding-window answer, and nothing is appended.
  - In Redis: the Lua script returns 0 before `ZADD` when `ARGV[4] == '1'`. The script SHA changes, so no stale cached script is used. During a rolling deploy, old replicas send 3 arguments, `ARGV[4]` is nil, and they record as before.
  - The test covers both modes.
- **Peek-then-charge race:** this doesn't matter. Each tenant gets one parse at a time per process (`_tenants_parsing`), so a tenant can overshoot by at most one in-flight parse per worker. When a charge lands on a full bucket, `hit()` records nothing and the bucket just stays full.
- **S-1 to S-5:** all done. The seed docstring and EVAL.md agree, the evidence-bucket message is asserted, the singular noun is handled, imports are sorted, and the method is renamed `check_upload_hourly`.
- **Tests:** I reran `test_tender_ingest`, `test_tender_caps_t253`, `test_ratelimit_redis` and `test_tender_demo_seed`: 219 passed, 0 failed.

### C-1b (Medium, still blocking): refusals that happen after the parse are neither charged nor stopped by the pre-check
`routes/tender.py`, the post-parse checks after `parse_upload` returns. These are the tender `image_only` check, the re-check of `duplicate_document` and `pack_too_large` under the lock, `page_limit` / `char_limit` when the new file would go over the cap (the pre-check only refuses when the tenant is already at or over it), and `evidence_library_full` on chars.

Every one of these runs a full parse, then raises an `AppError` that is not charged to `upload-failed`.

**Reproduced:** I used a throwaway probe test, deleted afterwards, nothing committed. Settings were `upload_failures_per_hour=2` and `upload_pages_per_day=2`, with 1 page already stored. I sent six uploads of a 3-page text file. All six were parsed and all six were refused with `page_limit`. `upload-failed` was never charged.

**Why it matters:** an attacker fills to just under the daily page cap (or the library char cap), then keeps sending large, slow, valid PDFs. Each one holds the process-wide parse slot for up to 45 s and is refused after the parse. That runs at the full 60 an hour, which is the amplification C-1 was about.

**Fix:** charge `upload-failed:{tenant}` for any `AppError` raised after the parse ran. For example, wrap the section from the parse to the commit in `try: ... except AppError as e: charge unless e.code in ("busy", "tenant_busy"); raise`, keeping the existing `ingest.Refused` handling. Add a test like the probe: with `upload_failures_per_hour=2`, the third upload that would go over the cap gets `upload_rate_limited` and the parser is not called.

### Suggestions (non-blocking)
- **S-7:** when the parse broker is down, every upload fails as `parse_failed` and is charged. Ten real users' uploads during an outage would lock that firm out of uploading for an hour after the broker recovers. Consider not charging when the parse failed for an infrastructure reason. That would need a separate refusal code such as `parse_unavailable`, or a flag on `Refused`.
- **S-8:** `test_ratelimit_redis.py::test_peek_records_nothing_in_redis_and_in_memory` uses `_limiter(server) if "_limiter" in globals() else ...`. `_limiter` does not exist in that module, so build the fakeredis limiter directly.
- **S-9:** the run-85ed entry in `state/DECISIONS.md` still says abuse is covered by the daily caps. Append a correction on main (DESIGN.md already has the corrected reasoning).

## Re-check 2 (head c7b2c0fc)

### Verdict: PASS

### What changed, and checked
- **C-1b:** everything after `parse_upload` returns now sits in `try: ... except AppError: charge upload-failed; raise` (`routes/tender.py`).
  - Every refusal after the parse is now charged: tender `image_only`, the `duplicate_document` and `pack_too_large` checks under the lock, `page_limit` and `char_limit` when the file would go over the cap, `evidence_library_full`, and the `IntegrityError` backstop.
  - None of `busy`, `tenant_busy` or `parse_unavailable` can come from that block, so no exclusion is needed there.
  - The new test reproduces my Re-check 1 probe: two "would go over the cap" refusals, then `upload_rate_limited` without a parse. It passes.
- **S-7, the new `parse_unavailable` 503:**
  - `run_worker` returns it only on our-side failures, and the route doesn't charge them. The cases are: the worker can't start (`OSError` or `ValueError` from Popen or a bad uid/gid), the input file can't be created, the broker is unreachable or not set up, the socket is served by the wrong uid, and the broker closes early (`OSError` in `_recv_exact`).
  - **Could an uploader force the uncharged path?** I traced the broker (`parse_broker.py` `handle` and `run_worker`). The document only reaches the worker through the fd. A worker crash, timeout, oversize output or seccomp kill makes the broker reply `FAILED` (charged `parse_failed`). It doesn't close the socket. A broker reply that is late past the app's deadline raises `TimeoutError`, which is caught first and charged. A broker connect timeout is also caught first and charged; that's a deliberate choice and acceptable.
  - So a document can't land in the uncharged code, and the C-1 bypass is closed.
- **Changed tests in `test_tender_ingest.py` and `test_tender_parse_broker.py`:** the expectations match the code.
  - The worker failing to start, a bad uid, the input file failing to create, the broker being down, the wrong broker uid and an unset broker uid all give `parse_unavailable`.
  - In `test_bad_broker_replies_are_parse_failed`, a reply under 4 bytes or a truncated body (closed early, an `OSError`) gives `parse_unavailable`. Oversize, bad JSON and non-dict replies still give `parse_failed`.
  - Each test still asserts that the system fails closed: no fallback to an in-process worker, and no descriptor sent to the wrong uid.
- **Frontend:** the upload paths show the server's message for any status (`errorText` calls `apiErrorMessage`, which falls back to `err.message`), and nothing special-cases 503. So the user sees "We can't read files right now. Please try again in a few minutes." That's sensible; no change is needed.
- **S-8:** the peek test now builds the fakeredis limiter directly.
- **Tests:** I reran `test_tender_ingest`, `test_tender_parse_broker`, `test_ratelimit_redis` and `test_tender_caps_t253`: 281 passed, 0 failed. I didn't rerun vitest because there's no `node_modules` here; the builder reports 357 passed.

### Nits (non-blocking, fine to merge without)
- In `routes/tender.py` the `except AppError as err:` binding is unused; `except AppError:` is enough.
- The trailing comment on `ingest.RETRY_AFTER` mentions only the 5 and 30 values. Add that `parse_unavailable` is 60.
- QA should still run the 32-file browser e2e (`tender_first_user_timing`, demo mode, default limits) after the merge to confirm F-2 is closed end to end.
