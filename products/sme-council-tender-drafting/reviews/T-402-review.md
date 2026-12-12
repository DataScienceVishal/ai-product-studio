# Review: T-402 soft and hard sign-up caps (starter R19 / T-389 L4)

- Branch: `p/sme-council-tender-drafting/T-402`
- SHA reviewed: `98e9ea113b39ee41235138856aef3bc7fc54740b` (diff `main...branch`, 6 files, +86/-4)
- Reviewer: reviewer agent, 2026-12-12
- **Verdict: PASS** (no Critical, High or Medium findings; five Lows and suggestions below, none blocking)

## Summary

`NEW_TRIALS_PER_DAY` (200) is now a soft cap that logs one WARNING per UTC day per process and lets the sign-up
through. The new `NEW_TRIALS_HARD_PER_DAY` (2000) keeps `429 signups_paused`. One count query serves both checks.
Startup refuses hard < soft. The change matches the T-402 entry in `state/DECISIONS.md` and the R19 option 1 fix
(plus a backstop). The tests exercise the behaviour and would fail if it broke. The log line carries only the count
and the cap.

## Evidence

Changed tests (branch tip):
```
.venv/bin/python -m pytest tests/test_hardening.py -k "signup or soft_cap or hard_cap" -rA
PASSED test_signups_are_capped_per_ip_per_day_and_studio_wide
PASSED test_signups_past_the_soft_cap_succeed_and_warn_once_a_day
PASSED test_soft_cap_warning_carries_no_email_or_ip
PASSED test_hard_cap_must_not_be_below_soft_cap
4 passed, 69 deselected
```
Captured production-format log line (JsonFormatter):
`{"level": "WARNING", "logger": "app.auth", "msg": "sign-ups over soft daily cap", "request_id": "...", "tenant_id": "-", "signups_today": 1, "soft_cap": 1}`.
There is no email, IP or company name in it. `signups_today` and `soft_cap` do not match the `_SENSITIVE` redaction regex, so they reach the logs as numbers.

Full backend suite, branch tip, local Postgres 16, `pytest --junitxml`:
- junit `<testsuite>`: **tests=13704, failures=0, errors=0, skipped=97** (the 97 are 66 skips and 31 xfails)
- console: `13607 passed, 66 skipped, 31 xfailed, 1 warning in 925.04s`

This confirms the build note's "13,704 collected, all passed". The note took that from the progress dots because the summary line was hidden; the junit file now gives the exact counts.

Settings checks (run by hand):
- With `NEW_TRIALS_PER_DAY=50` and `NEW_TRIALS_HARD_PER_DAY=60` set in the environment, Settings loads 50 and 60. The env names match the field names, the same convention as `SIGNUPS_PER_IP_PER_DAY`.
- `new_trials_per_day=0` is refused (`ge`).
- `new_trials_per_day=2500` with the default hard cap is refused (`value_error`).
- soft=hard=5 is accepted.

## Correctness checks

- **Caps and off-by-one:** `created_today` counts tenants created before this request.
  - Hard cap: `>= hard` gives 429, so at most `hard` tenants a day, the same semantics as the old cap.
  - Soft cap: `>= soft` warns, so the first warning comes on the (soft+1)th sign-up, which is the first one past the cap.
  - The test pins both: soft=1 and hard=3 give 201, 201, 201, then 429, with one warning at count 1.
- **Order:** the hard check runs before the warning, so a 429 never warns or uses up the memo. The test asserts the warning count stays at 1 after the 429.
- **Midnight:** the memo stores the UTC midnight `datetime`, and `today` is recomputed per request. On a new day `today != memo`, so it warns again. This is correct, but no test covers it (L3).
- **Concurrency:** see L1. The worst case is a duplicate log line; no data is affected.
- **Pre-existing, unchanged:** count-then-insert is not atomic, so concurrent sign-ups can overshoot the hard cap by a few (at most HASH_SLOTS=2 per process in flight). That is acceptable for a DB-growth backstop.

## Findings (ranked)

### L1 (Low) The once-a-day memo is not thread-safe
`backend/app/routes/auth.py:150-159`. `signup` is a sync route, so it runs in the threadpool (up to `HASH_SLOTS = 2` per
process at once, `app/security.py:18`). Two threads can both read `_soft_cap_warned_on != day` before either writes it,
and both log. The only effect is a second WARNING that day. Fix (optional): guard the check-and-set with a
module-level `threading.Lock()`. Alternatively, keep it as is and change the docstring to say "about once". The build note and SECURITY.md already say "may log once per replica".

### L2 (Low) SECURITY.md still lists R19 as open in two places
`app/SECURITY.md:3` (the "Latest" banner says "Only Lows remain: R17 ..., R18 and R19") and the R19 row in the table
at `:1073` are unchanged. Only the R19 body gained a "Fixed by T-402" bullet. Fix: mark R19 fixed (T-402) in the banner and the table
row so a reader skimming the top doesn't think it is open. `reviews/T-389-security.md` L4 is a historical record and can stay
as is.

### L3 (Low) Test gaps: midnight rollover and env names
- No test proves the memo re-arms on the next UTC day. Fix: monkeypatch `auth_routes._soft_cap_warned_on` to yesterday's midnight,
  post one over-soft sign-up, and assert one warning.
- No test reads the caps from the environment. Fix: use `monkeypatch.setenv("NEW_TRIALS_HARD_PER_DAY", ...)`, then `Settings()`.

Both are cheap. Neither blocks, because the code path is trivial and pydantic-settings' naming is verified above by hand.

### L4 (Low) The soft cap no longer works as a kill switch, and raising it alone now fails startup
- `ge=1` on both fields means `NEW_TRIALS_PER_DAY=0` no longer pauses sign-ups as it did before. It now fails startup. No config in the repo uses 0, but the
  operator lever is gone (`NEW_TRIALS_HARD_PER_DAY=1` comes close).
- An operator who raises only `NEW_TRIALS_PER_DAY` above 2000 also gets a startup error.
- Fix (docs only): in the README config row, add "hard must be >= soft; set `NEW_TRIALS_HARD_PER_DAY=1` to all but pause sign-ups". SECURITY.md already states the >= rule.

### L5 (Low) The README test counts are stale, and the starter is not ported
- `app/README.md:58` still says "13561 passed, 65 skipped, 31 xfailed". The tip is 13607 / 66 / 31.
- R19 is a starter finding, and `products/_starter` still has the hard 200 cap (`_starter/backend/app/routes/auth.py:154`).
  The build note says this on purpose. Fix: queue a board task to port T-402 to `_starter`, so the next product does not
  inherit R19.

## Suggestions (non-blocking)

- WARNING logs are the alert only if something watches them. When T-7 sets up the deploy, add a Log Analytics alert rule on
  `msg == "sign-ups over soft daily cap"` (and on `signups_paused` 429s). Otherwise the "alert" is never seen.
- `_over_soft` and `_soft_records` are clear helpers. Using a `lambda` for `post` is fine in tests.

## Security and privacy

- **Personal data:** the WARNING carries only integers. The test checks every attribute of the LogRecord for `@`, the domain, the company name, the
  `testclient` host and `127.0.0.1`. The test is not vacuous: it asserts exactly one record first, and the app fixture is
  function-scoped, so settings changes don't leak between tests. `monkeypatch` restores the module memo.
- **Authorization and tenant isolation:** unchanged. This is a public sign-up route with the existing per-IP limits.
- **Residual abuse:** reaching the hard cap takes about 100 addresses at 20 per IP. That is accepted in the decision log and stated correctly in SECURITY.md.
- **Performance:** one count query per sign-up, the same as before. No new I/O.
