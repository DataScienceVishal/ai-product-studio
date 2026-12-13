# Review: p/sme-council-tender-drafting/T-449b (head 5e9321b6)

Reviewer run, 2026-12-13. Scope: the rest of board task T-449, meaning T-447 review S2 and S5, and T-449 review N1, N2 and N4.
Diff: `git diff origin/main...origin/p/sme-council-tender-drafting/T-449b` (5 files, +83/-2).

## Verdict: PASS

There are no critical issues. Every in-scope item is done, and each new test fails when the behaviour it covers is removed (checked by mutation).

## Evidence

- Backend: `pytest tests/test_tender_trial_allowance_t447.py`: 18 passed in 3.30 s (all 4 new tests are included).
- Backend mutations (run on a scratch copy of the product, not the worktree):
  - M1: the `log.warning` call replaced with a no-op. `test_default_above_the_pool_logs_one_warning_but_is_accepted` FAILS.
  - M2: `elif self.trial_ai_daily_tokens > trial_pool` changed to `elif True` (the warning fires on every start). `test_no_warning_when_the_default_fits_or_the_value_is_explicit` FAILS.
  - M3: the explicit over-pool refusal removed. `test_an_over_pool_override_from_the_environment_is_refused` FAILS.
- Frontend: `vitest run src/pages/tender.test.tsx`: 127/127, run twice, stable. The caller's evidence for the whole suite is 444/444 and tsc clean.
- Frontend mutations (scratch copy of `tender.tsx`, with node_modules symlinked):
  - The effect's `reqs.reload()` removed. The N2 test FAILS.
  - Reload on every status refetch (the `!== taskKey` check dropped). The N2 test FAILS, so the "same key does not reload" half is real.
  - `taskKey` built without the task id. The N2 test FAILS, so the d1 to d2 id change is what the test exercises.
- e2e.sh: the block from lines 60-63 was extracted (diffed equal to the script, apart from a comment) and run under `set -euo pipefail` on bash 5.2.21, with a file named `A=zzz` in the working directory to catch globbing:

  | input | result |
  |---|---|
  | unset, `""` | ok, no extra env |
  | `A=1 B_2=x`, `A=1   B=2`, `A=1<TAB>B=2`, `_X=1`, `A=`, `A=b=c`, `A=\x` | ok, passed through verbatim |
  | `A=*` | ok, stays literal `A=*` (not globbed) |
  | `FOO`, `-i`, `a=1`, `=x`, `1A=2`, `A=1 --` | exit 2 with a message |
  | `A='x y'`, `A=$(id -u)` | exit 2 (the second word is refused; no evaluation happens) |

  The regex is unquoted on the right of `=~`, so it is treated as a regex, and it is anchored at `^` with a required `=`. That closes the env(1) option and command injection that N1 was about. `${extra_env[@]+"${extra_env[@]}"}` is the standard idiom for an empty array under `set -u` on bash < 4.4 (N4). I could not run a 4.3 binary here, so that part rests on the known idiom.

## Correctness checks

- **Config warning (S2)** (`app/backend/app/config.py:195-198`):
  - The `elif` fires only when `trial_ai_daily_tokens` is not in `model_fields_set`, that is, when the default is in use. An explicit over-pool value still raises (`:192`), so an explicit value can never warn: it either fits or is refused.
  - The message holds only two integers and the names of the settings. No secrets.
  - Settings is built once per process (`create_app`, `maintenance`, `demo_seed`), so "once" holds in production.
  - With production defaults (30,000 against a pool of 49,000) it stays silent.
- **Tests (S5)**:
  - The env-override refusal tests both a raised allowance and a lowered global cap.
  - The plans endpoint test swaps `app.state.settings` on a function-scoped `app` fixture, so nothing leaks into other tests.
- **N2**: the test covers both directions (reload on a new key, no reload on the same key) and avoids a draft POST, so the reload in `act()` can't mask the effect.

## Suggestions (non-blocking)

1. **`config.py:197`: the warning goes out before `setup_logging()`** (`main.py:176-177` builds Settings first). It therefore goes through Python's `lastResort` stderr handler as a plain line, not the JSON or redacting formatter. It is still visible, and it carries no secrets. If the log pipeline parses JSON only, either emit the warning after `setup_logging` (for example from `create_app`) or call `setup_logging` before validation.
2. **`e2e.sh:60`: a newline in `E2E_API_EXTRA_ENV` silently drops the later lines.** `read -r -a` reads one line, so `$'A=1\nB=2'` yields only `A=1` with exit 0. Either refuse values that contain a newline (`[[ $E2E_API_EXTRA_ENV == *$'\n'* ]] && exit 2`) or use `read -r -d '' -a ... || true`.
3. **`e2e.sh:62`: the refusal message echoes the bad word.** A malformed `SOME_KEY= secretvalue` would print `secretvalue` to CI logs. The risk is low because e2e runs with `AI_PROVIDER=fake`. Consider printing only the word's position, or its first few characters.
4. **The test name `test_no_warning_when_the_default_fits_or_the_value_is_explicit` overstates the explicit case.** 40,000 is under the 49,000 pool, so the case passes whether or not the code checks `model_fields_set`. An explicit over-pool value raises instead, so the "explicit" half is true by construction. Renaming the test, or adding a comment saying so, is enough.
5. **The build notes are stale.** `T-449b-build.md` reports 443 vitest tests and the main-wide `pack_moved_on` failure, both from before main was merged in. Refresh them after the full suite run on 5e9321b6.

## Not in this review

- I did not run the full backend suite, as instructed; it is running elsewhere. Merge only once that run is green on 5e9321b6.
