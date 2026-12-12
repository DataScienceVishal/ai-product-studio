# T-434: a handler's transient database error requeues the task once

Branch `p/sme-council-tender-drafting/T-434`. Follows the T-398d finding (model answered, the handler's own DB write hit a short outage, task ended `failed (internal)`).

## What changed
- `app/backend/app/tender/runner.py` `run_one`: new `except SQLAlchemyError` branch before `except Exception`. If `_transient(error)` and `task.attempts < MAX_ATTEMPTS`, it logs a warning (task id and kind only, no document text) and writes `queued` through `_finish_retrying` (code None, tokens 0, lease_until = not-before time). The next poll reruns the handler. Otherwise (non-transient, or attempt 2) it is the old path: `failed` / `internal`.
- `app/backend/tests/test_tender_ai.py`: 6 tests (t434): transient on attempt 1 -> queued, then done on rerun (attempts 2, tokens counted once); transient on attempt 2 -> failed internal and never claimed again; IntegrityError and DataError -> failed internal; requeue write failing transiently twice then landing; requeue write that landed but looked failed is kept ("already finished"); the warning carries task and kind.
- `app/tests/e2e/tender_outage.cjs` F3: the draft task must now end `done` with no error code (settle timeout 100 s -> 150 s); the old done/failed branches are gone. The "worker alive" step now checks every question has a draft, `POST /draft` is 409 and a redraft runs to done.

## Why it is safe
- A requeue happens at most once: `claim_next` bumps `attempts`, and `runner.will_requeue(error, task)` needs `attempts < MAX_ATTEMPTS (2)`. A possibly billed task still runs at most twice. At attempt 2 the task fails as today. `claim_next` also reaps `attempts >= 2` as `attempts_exhausted` and runs FAILURE_HOOKS (unchanged).
- One rule: `runner.will_requeue` (transient SQLAlchemyError and attempts < MAX_ATTEMPTS) is used by `run_one` and by the extract and claimcheck handlers, so the decision is made in one place.
- `_finish` with `queued`: error_code None, lease_until = now + `REQUEUE_DELAY` (3 s). It is fenced by `_owned`, so a worker that lost its lease cannot requeue. `_already_finished("queued")` is true only for the row at our attempts, so a lost acknowledgement is kept. If the requeue landed and a later write of ours finds the row `queued`, the log now says "already requeued; nothing to settle" instead of "lease lost" (S4).
- Not-before delay (S3): a queued row's `lease_until` is its not-before time. `claim_next` skips queued rows whose `lease_until` is in the future. Nothing else reads `lease_until` of queued rows: the reaper branch only matches `status = running`, `extend_lease` is fenced on running, and the only other use is the (status, lease_until) index. Tests: a future row is skipped, then claimable after the delay.
- If the requeue write never lands, the task stays `running` and lease takeover applies as before.

## Known limits (S1, S2)
- S1, cost: if the failing write is `budget.settle` itself (`llm.py` run_task step 7), the reservation stays `pending`, `release_stale_reservations` turns it into a zero-token `abandoned` row after 15 minutes, and the billed call is never counted. The rerun then bills a second call. Bounded by MAX_ATTEMPTS=2. When `settle` and `_cache_put` landed, `ai_cache` stops the rerun calling the model again. Possible on main already via a lease takeover; T-434 makes it more frequent. A follow-up task is logged for it.
- S2, reporting: the requeue writes 0 tokens, so what attempt 1 used (drafts it already committed) is not added to the task's `input_tokens`/`output_tokens`; only attempt 2 is counted. The old `failed/internal` path did the same. The AI call ledger still records the calls that settled.

## Handler rerun idempotency
A lease takeover happens after a worker died, so no cleanup ran. A T-434 requeue happens after the handler's own cleanup could have run, which is a state main never produced. So rerun-safety was not enough; the handlers now do not clean up when a requeue follows.
- `draft` (draft.py): `draftable()` skips questions that already have a draft and each draft is committed on its own, so a rerun continues where it stopped. Edge: a targeted redraft (`target_id`) always drafts the target, so if its commit landed but the acknowledgement was lost, the rerun adds one more version (version cap applies, no corruption).
- `extract` (extract.py), review C1: `extract_handler` skips `_reset_pack_status` when `will_requeue` is true, so the pack stays `extracting` (not confirmable) until the rerun. As a second layer, the final write of `_extract` locks the pack and does nothing (logs a warning, adds no proposed rows, changes no status) unless the status is in `PACK_STATES_BEFORE_CONFIRM`, and sets `review` only `where status in` those states. It deletes only untouched model proposals and dedupes against surviving rows, in one transaction.
- `claimcheck` (claimcheck.py), review C2: the `finally: finish_check` is replaced. On success it calls `finish_check`; on an exception it calls it only if `will_requeue` is false, then re-raises. So a live claimcheck task keeps the pack in `checking`, and the rerun's `finish_check` sets `ready` or `drafting`. `to_check` picks drafts whose check hash differs from the text hash, so a rerun only does the unfinished work.
- Handler-level tests (real handlers, transient error on attempt 1): extract keeps `extracting` and task `queued`, confirm is 409 meanwhile, rerun after the delay ends `review`; a pack confirmed in between is not moved back to review and gets no model rows; claimcheck keeps `checking`, rerun ends `ready`; on the last attempt claimcheck still leaves `checking`.

## Evidence
- Backend full (`cd app/backend && .venv/bin/python -m pytest -q --junitxml=...`, exit 0): 13756 tests, 0 failures, 0 errors, 103 skipped (includes xfail). 6 new t434 tests pass.
- E2E full (`cd app && NODE_PATH=$(npm root -g) bash scripts/e2e.sh`, exit 0): 21 `E2E PASS`, 0 FAIL.
- Targeted run `E2E_ONLY=tender_outage bash scripts/e2e.sh`: exit 0; the API log shows "transient database error; requeued" then the final-write retries and done.
