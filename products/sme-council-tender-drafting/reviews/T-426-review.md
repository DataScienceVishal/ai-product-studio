# Review: T-426, T-402 follow-ups (L1-L5) and the starter port of the soft and hard sign-up caps

- Branch: `p/sme-council-tender-drafting/T-426`, tip `ffd4839b88949b52007fb3c3399f441e32d8416f`
- Diff: `git diff main...ffd4839b` touches 11 files (+203/-15). Code is in `routes/auth.py` (tender and starter), `config.py` (starter), and `tests/test_hardening.py` (both). The rest is docs.
- Reviewer: reviewer agent, 2026-12-12

## Verdict: PASS

All five Lows from `reviews/T-402-review.md` are addressed. The starter port matches the tender product: the two `routes/auth.py`
files are byte-identical (same blob `0748301b`), and the config fields, validator and new tests are the same. Both full suites
are green on the tip. Nothing below blocks the merge.

## Evidence (re-run by the reviewer on the tip, in a separate git worktree, local Postgres, per-run test databases)

| Suite | Command | Result |
|---|---|---|
| Starter backend, full | `/tmp/v-starter/bin/python -m pytest -o addopts="" --junitxml=...` | `894 passed, 1 skipped in 117.95s`; junit tests=895 failures=0 errors=0 skipped=1 |
| Tender backend, full | `/tmp/v-tender/bin/python -m pytest -o addopts="" --junitxml=...` | `13610 passed, 66 skipped, 31 xfailed in 990.59s`; junit tests=13707 failures=0 errors=0 skipped=97 |

These match the build note exactly (`T-426-build.md`), and the README counts (L5) match these runs.

Mutation checks (starter `tests/test_hardening.py -k "soft or cap"`, 12 tests; every mutant reverted afterwards):

| Mutant | Result |
|---|---|
| soft check `>=` changed to `>` | 2 failed |
| hard check `>=` changed to `>` | 2 failed |
| hard >= soft validator disabled | 2 failed (the env test and the constructor test) |
| memo never set (warns on every call) | 4 failed |
| lock removed (L1 reverted) | **0 failed**: see S1 |

## L1-L5 checklist

| Item | Status | Notes |
|---|---|---|
| L1 thread-safe memo | Fixed | A module-level `threading.Lock` guards the check-and-set. `log.warning` is outside the lock, so no I/O happens while it is held. Correct, and the docstring still notes "once per replica". |
| L2 SECURITY.md R19 | Fixed | Tender banner (`app/SECURITY.md:3`) and table row `:1073` say fixed (T-402). The starter equivalents say fixed (T-426). |
| L3 test gaps | Fixed | The next-UTC-day re-warn test sets the memo to yesterday's midnight and asserts exactly one warning and that the memo moves to today. The env test uses `NEW_TRIALS_PER_DAY` / `NEW_TRIALS_HARD_PER_DAY` with `monkeypatch.setenv` + `Settings()`, and also checks that hard < soft from the environment is refused. |
| L4 README kill-switch note | Fixed | The README config row now says hard >= soft, that raising soft above hard fails startup, that 0 is refused, and that `NEW_TRIALS_HARD_PER_DAY=1` all but pauses sign-ups. Same text in the starter README. |
| L5 counts and starter port | Fixed | Counts match the re-run above. The starter now has soft cap 200 (warn) and hard cap 2000 (429), `ge=1` on both, and the validator. |

## Correctness

- **Off-by-one:** the hard cap is checked first, with `created_today >= hard`, then 429. Below that, `created_today >= soft` warns. One count query serves both checks. With soft=1 and hard=3, the test walks counts 0 (silent), 1 (warns), 2 (silent, already warned) and 3 (429), so both boundaries are pinned, and the mutants prove it.
- **Lock semantics:** correct and minimal. The lock is per process, so with several replicas each may log once. That is documented (`maxReplicas` is pinned to 1 anyway).
- **Validator:** `hard < soft` raises a `ValueError` naming `NEW_TRIALS_HARD_PER_DAY`, and `ge=1` refuses 0. Equal values are allowed, and the old cap test relies on that (soft = hard = 2 gives 429 at count 2).
- **Starter parity:** the code is identical, the defaults are identical (200 / 2000), and the new starter tests are textually identical to the tender ones. The old starter cap test was updated to set both caps, so it still proves the 429 path.
- **Pre-existing, not introduced here:** the count-then-insert is not atomic, so up to `HASH_SLOTS` (2) concurrent sign-ups per process can overshoot the hard cap by one or two. That is acceptable for a database-growth backstop.

## Security and privacy

- **No personal data in the alert:** the WARNING's extras are only `signups_today` and `soft_cap`. `test_soft_cap_warning_carries_no_email_or_ip` checks every attribute on the log record for `@`, the email domain, the company name, `testclient` and `127.0.0.1`. Neither key matches the `_SENSITIVE` redaction regex in `app/logs.py`, so the JSON formatter emits them as they are.
- No new endpoint, authorization change, query construction or secret.

## Suggestions (non-blocking)

- **S1 (test quality) The 16-thread barrier test cannot detect a missing lock.** With the lock removed, `test_soft_cap_warning_is_logged_once_across_threads` still passed 3 of 3 runs. A separate probe that ran 300 trials with `sys.setswitchinterval(1e-6)` also never produced a duplicate. Under the GIL, the unlocked check-and-set is only a few bytecodes, so the race is real in principle but not reproducible this way. As written, the test is a smoke test, not a regression test for L1. Cheap fix: hold `auth_routes._soft_cap_lock` in the test, call `_warn_over_soft_cap` from a thread, assert the thread is still blocked after a short `join(timeout=0.2)`, then release the lock and assert exactly one record. That fails if the lock is removed.
- **S2 (docs)** `SECURITY.md:1110` in both products still says "Everything else can ride with the next starter change: R18, R19, ...". R19 is now fixed in both. Strike it there too.
- **S3 (carried over from T-402)** The WARNING only works as an alert if something watches for it. Add a Log Analytics alert rule on `msg == "sign-ups over soft daily cap"` when T-7 sets up the deploy.
- **S4 (minor flake)** The re-arm test computes `midnight` in the test and `today` in the route separately. A run that crosses UTC midnight between the two would fail. The chance is negligible, so leave it.
