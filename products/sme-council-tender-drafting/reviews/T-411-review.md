# Review: p/sme-council-tender-drafting/T-411 (T-397b lows L1-L5)

Reviewer run, 2026-12-12. Diff: `git diff origin/main...origin/p/sme-council-tender-drafting/T-411` (10 files, +181/-16).

## Verdict: CHANGES (one small fix to L3)

L1, L2, L4 and L5 are correct and their tests fail without the fix. L3 still mislabels one kind of real takeover: the attempts-exhausted reap. The fix is one line plus one test.

## Evidence

- Local Postgres 16, `TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/tender_test`, Python 3.13:
  `pytest tests/test_tender_ai.py tests/test_tender_gate.py tests/test_tender_t397b.py tests/test_tender_caps_t253.py tests/test_tender_extract*.py -rA` gave **219 passed**, including all 8 `t411` tests.
- Frontend: `npx vitest run` gave **354 passed (12 files)**. `npx tsc -b` exited **0**.
- I ran a probe test (a temporary file, deleted afterwards, not committed) for the L3 case below. Output:
  `LOG: ai task final write failed; retrying ai task already finished; an earlier final write landed | ROW: failed attempts_exhausted 2`

## Critical issues

### C1. L3: an attempts-exhausted reap is logged as "already finished" (`app/tender/runner.py`, `_already_finished`, about lines 110-113)

`_already_finished` checks only `status == target and attempts == task.attempts`. A takeover through `claim_next` normally bumps `attempts`, so that case is caught. The exception is a task already at `MAX_ATTEMPTS` (the second attempt). There, `claim_next` reaps it to `status="failed", error_code="attempts_exhausted"` and does **not** bump `attempts`.

The path is:
1. The second attempt's handler fails (AppError, timeout or crash), so the target status is `failed`.
2. The first final write does not land.
3. The lease runs out during the backoff, and another worker's `claim_next` reaps the task.
4. The retry gets rowcount 0, and the re-read finds `failed` with the same `attempts`.

The worker then logs INFO "an earlier final write landed" and returns True. Its own error code and tokens were in fact dropped. The probe above reproduces this.

Impact is small. Only the log is wrong: the row is correct (`attempts_exhausted`) and `run_one` ignores the return value. It is also rare, because L4 keeps the lease longer than the backoff. Still, the brief for L3 was that the re-read must never mislabel a real takeover, and an operator reading the logs would be told the result was kept when it was not.

**Fix:** also compare `error_code`. A landed write from this worker stored its own code, and the reaper always writes `attempts_exhausted`. For example, select `AITask.error_code` as well and, when `status == "failed"`, require `row.error_code == code`. A `done` write is never produced by the reaper, so `done` needs no extra check. Add a test that reaps the task between the failed first try and the retry, using the probe above as the template, and assert that "lease lost" is logged.

## Checks by finding

- **L1 `safe_cut` (gate.py):**
  - Correct. A tag character (U+E0020-E007F) is always glued to the character before it, so a tag flag is kept whole or dropped whole. The test loops over every cut point, which is good.
  - A virama (Mn, combining class 9) followed by a letter is glued. This also catches scripts without InCB linkers, such as Tamil and Thai phinthu. Over-gluing only cuts earlier, so it is harmless.
  - The second assertion in the Devanagari test (`safe_cut(..., 52)` on a 52-character string) is trivially true because `len <= n` returns early. It is not wrong, just weak.
- **L2 retry narrowing:**
  - Correct, and a task is not left worse off than before. A deterministic error ends exactly as before: `return False`, the task stays `running`, and lease takeover with the attempts cap applies. The only change is that it ends about 45 s sooner.
  - `OperationalError` covers psycopg's lost connection, query cancellation and serialization failures, all reasonable to retry.
  - `test_t411_deterministic_errors_fail_at_once` would fail without the fix (calls would be 2).
- **L3 log split:** the landed-write case and the attempts-bump takeover are both tested and correct. See C1 for the gap.
- **L4 lease floor:**
  - The `ge=120` setting and the `Runner.__init__` check (lease > 45 + 30) agree, and the default of 600 passes.
  - The only production construction is in `main.py` and uses settings, so nothing else breaks.
  - The lease is measured from the last heartbeat, so the floor does not fully guarantee no expiry mid-retry. That is acceptable, and it is why C1 can still happen.
- **L5 server clock:**
  - `receivedAt = useMemo(Date.now, [status])` resets on every new status object.
  - `serverNow` adds the local time elapsed since then, with a floor of 0. That handles the stale `now` state before the first tick and a failed poll that leaves `status` unchanged.
  - It falls back to the browser clock when `now` is missing, so older payloads and all three `ProgressLine` call sites are covered.
  - Both new vitest cases fail without the fix: with a fast browser clock the old code shows the message, and with a slow one it hides it.
  - The `now` field adds no tenant data, and the endpoint is still scoped by `get_scoped`.

## Suggestions (not blocking)

- S1. `sqlalchemy.exc.TimeoutError` (pool checkout timeout) and `DisconnectionError` are transient but are no longer retried, because they are `SQLAlchemyError` and not `DBAPIError`. Consider adding them to `_transient`. When the pool is exhausted under load, a retry would settle the task.
- S2. Replace the trivial second assertion in `test_t411_devanagari_conjunct_is_not_cut_after_the_virama` with a cut that lands mid-conjunct when more text follows, for example `"a"*48 + "क्षि" + "b"` at n=52.
- S3. The `useMemo` with a side-effecting `Date.now()` and an eslint-disable works, but a `useRef` updated in an effect on `status` would be more idiomatic. Optional.

## Security / performance

No new endpoints. `now` is the server clock only, with no tenant data. `_already_finished` adds one primary-key read, and only on the rare retry-with-rowcount-0 path. No new queries per request.

## Re-check 1 (tip 8141e6f1): PASS

- **C1 fixed.** `_already_finished` now also reads `error_code`. For target `failed` it requires `row.error_code == code`, and the reaper always writes `attempts_exhausted`.
  - I re-ran the same probe, a temporary file again deleted: the second attempt fails with an AppError, the first write does not land, then a real `claim_next` reap. It now logs `ai task result dropped: lease lost`, and the row is `failed / attempts_exhausted / 2`. Before the fix it said "already finished".
  - The new committed test `test_t411_reaped_between_failed_write_and_retry_logs_lease_lost` covers the same case, and the landed-write test still passes.
- **S1 done.** `DisconnectionError` and the pool `TimeoutError` are now transient, tested by `test_t411_pool_timeout_and_disconnection_are_retried`.
- **S2 done.** The Devanagari test now includes a cut that lands mid-conjunct with text after it (n=50 gives `"a"*48`), and a fits-whole case with trailing text.
- **Tests:** the same targeted backend set against local Postgres 16 gave **221 passed** (the previous 219 plus the 2 new tests), including all 10 t411 tests.
- **Frontend:** unchanged since the first review (this commit touches only `.py` files and the build note), so the earlier result stands: vitest 354 passed, tsc exit 0.
- S3 (`useMemo` vs `useRef`) is left as an optional suggestion.

Verdict: **PASS**. The branch can merge to main.
