# T-411 build note: T-397b review lows L1-L5

Branch `p/sme-council-tender-drafting/T-411` (not merged).

Changed
- L1 `app/tender/gate.py` `safe_cut`: a character in U+E0020-E007F (emoji tag sequence, cancel tag included) is glued to the one before it; a letter after a virama (Mn, combining class 9) is glued, so a Devanagari conjunct is kept whole or dropped whole. Tests: `test_t411_devanagari_conjunct_...`, `test_t411_england_flag_...`.
- L2 `app/tender/runner.py`: `_finish_retrying` retries only `OperationalError`, `InterfaceError` and `DBAPIError` with `connection_invalidated`. Other errors (DataError, IntegrityError, non-DBAPI) log once and return False at once, task left running for lease takeover. Tests: `test_t411_transient_errors_are_retried`, `test_t411_deterministic_errors_fail_at_once`.
- L3: `_finish(..., retried=)`. On a retry with rowcount 0 it re-reads the row; if the row is already in the target status with the same attempts it logs INFO "ai task already finished; an earlier final write landed" and returns True. A real takeover still logs "lease lost". Tests: `test_t411_landed_write_logs_...`, `test_t411_a_real_lease_loss_...`.
- L4: `Settings.ai_task_lease_seconds` floor raised `ge=30` to `ge=120`; `Runner.__init__` raises ValueError unless `lease_seconds > sum(FINAL_WRITE_BACKOFF) + LEASE_MARGIN_SECONDS (30)`. Existing Runner test now uses 120. Test: `test_t411_runner_refuses_a_lease_shorter_than_the_backoff`.
- L5: `GET /api/packs/{id}/status` also returns `now` (server UTC ISO). Frontend `tender.tsx`: `PackStatus.now?`, new `serverNow()` (server time moved on by local elapsed time, falls back to `Date.now()`), `isSlowTask` is judged on that. `SLOW_TASK_MS` (5 min) keeps its value with a comment. Tests: two new vitest cases (browser clock 10 min fast and 10 min slow) and `test_t411_status_payload_carries_the_server_clock`.

Test evidence (local Postgres 16 via TEST_DATABASE_URL, Python 3.13)
- Targeted: `-k t411` gave 8 passed; the 5 backend t411 tests that exercise changed code failed with the fixes stashed.
- Full backend `python -m pytest -q --junitxml`: junit tests=13715, failures=0, errors=0, skipped=97 (907 s).
- Frontend `npx vitest run`: 354 passed (354). `npx tsc -b`: exit 0.
- Not run: e2e script, ruff.

Risk notes
- Deployments setting `AI_TASK_LEASE_SECONDS` below 120 now fail at startup.
- A non-transient error on the final write now leaves the task `running` until lease expiry immediately instead of after about 45 s of retries.

## Follow-up after review (reviews/T-411-review.md, CHANGES)
- C1: `_already_finished` now also takes the error code; for target `failed` it requires `error_code == code`, so an attempts-exhausted reap (attempts not bumped) logs "lease lost". Test `test_t411_reaped_between_failed_write_and_retry_logs_lease_lost`.
- S1: `sqlalchemy.exc.TimeoutError` (pool) and `DisconnectionError` added to the transient set. Test `test_t411_pool_timeout_and_disconnection_are_retried`.
- S2: the Devanagari test now asserts a cut at 50 inside `"a"*48 + "क्षि" + "b"` drops the whole conjunct, and 52 keeps it.
- S3 (useMemo vs useRef) not done, optional.
- Evidence: targeted files (ai, t397b, gate, caps_t253) pass; full backend junit tests=13717, failures=0, errors=0, skipped=97 (919 s); vitest 354 passed; `npx tsc -b` exit 0.
