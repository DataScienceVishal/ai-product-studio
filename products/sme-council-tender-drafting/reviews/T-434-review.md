# Review: T-434, requeue a task once after a transient DB error in its handler

Branch `p/sme-council-tender-drafting/T-434` at `69aa0b99`, diffed against `origin/main`. Reviewer: reviewer agent, 2026-12-12.

**Verdict: CHANGES**

## Summary

The runner change itself is small and correct. It sits in `run_one` (`app/backend/app/tender/runner.py:179-189`). The requeue write is fenced by `_owned`. `_already_finished("queued")` is sound because only our own write can leave the row `queued` at our `attempts`. `claim_next` bumps `attempts`, so a requeued task runs at most twice and is then reaped as `attempts_exhausted` with FAILURE_HOOKS. `LeaseLost` is still caught first. Non-transient errors, and errors on attempt 2, still end as `failed/internal`. A DB error wrapped in a non-SQLAlchemy exception, or `raise X from db_err`, also falls through to `failed/internal`, which is the conservative choice. The draft path works. The F3 e2e shows the draft path healing on every run.

The problem is the claim in `T-434-build.md` that "handlers are rerun-safe (a lease takeover reruns them)". That is not true for **extract** and **claimcheck**. A lease takeover happens after a worker *died*, so the handler's cleanup never ran. A T-434 requeue happens after the handler's own `except` / `finally` cleanup has *already run*. That cleanup moves the pack out of its in-progress state, and then the task is put back in the queue. This is a new state combination that main never produces: a task is `queued` or `running` while its pack says the work is finished. I reproduced both problems against the branch.

## Critical issues

### C1. Extract requeue lets a user confirm the checklist, then the rerun silently un-confirms the pack (data integrity)

- `app/backend/app/tender/extract.py:371-372`: `extract_handler`'s `except BaseException` runs `_reset_pack_status`, so the pack goes `extracting` -> `uploaded`/`review`. The runner then requeues the task.
- In that window the pack is in a state where `POST /packs/{id}/confirm` is allowed (`routes/tender.py:455`). The user can add rows by hand and confirm, which sets the pack to `drafting`.
- The rerun's final transaction (`extract.py:~430-479`) does not check the pack status. It inserts new `origin=model, status=proposed` rows into the confirmed pack and sets `status="review"` without any condition (`extract.py:478`). If drafting, checking or sign-off happened in between, that state is overwritten too, because `values(status="review")` has no `where` on status.
- The reset only lands if the database is reachable again by the time the cleanup runs. That happens when a single connection is dropped (failover, gateway reset, `pg_terminate_backend`, idle-in-transaction timeout) or when the outage ends between the two writes. In a long outage the reset fails as well, its OperationalError replaces the original, and the pack correctly stays `extracting`.
- **Reproduced.** I wrote a scratch test (not committed) using the real `extract_handler` and `_extract`, where the first call raises `OperationalError`:
  ```
  after attempt 1: task queued 1 pack uploaded
  add req 201
  confirm 200 drafting
  after rerun: task done 2 pack review rows [('model','proposed') x3, ('user','confirmed')]
  AssertionError: confirmed pack moved to review
  ```
- **Fix.** The handler's cleanup must not run when the runner is going to requeue. Add a helper to `runner`, for example `def will_requeue(error, task) -> bool: return isinstance(error, SQLAlchemyError) and _transient(error) and task.attempts < MAX_ATTEMPTS`, and use it from `run_one` and from the handlers, so the decision is made in one place. In `extract_handler`, re-raise without `_reset_pack_status` when `will_requeue(e, task)`. If the requeue write itself never lands, the lease takeover and the `attempts_exhausted` FAILURE_HOOK still reset the pack, as today. As a second layer of protection, the final write in `_extract` should lock the pack and do nothing (or raise) unless the status is still in `PACK_STATES_BEFORE_CONFIRM`. It should also set `review` only `where status in (...)`, never on a confirmed, signed or exported pack.
- **Test to add.** A handler-level test using the real `extract_handler`: transient error on attempt 1, then the pack is still `extracting` and the task is `queued`. Plus the confirm-in-between case above.

### C2. Claimcheck requeue can leave a fully checked pack stuck in `drafting` (`POST /check` then returns 409)

- `app/backend/app/tender/claimcheck.py:5313-5314`: the `finally: finish_check(...)` runs before the runner requeues. When the DB is reachable, `finish_check` moves the pack from `checking` to `drafting` (or to `ready`). The task is then `queued` while the pack is no longer `checking`.
- On the rerun, the checks are stored, but the closing `finish_check` does nothing because `if status == "checking"` (`claimcheck.py:5323`) is false. A pack whose drafts are all now checked clean therefore stays `drafting`, and never becomes `ready`.
- The user cannot recover by checking again. `POST /packs/{id}/check` sees `to_check` empty and returns `409 nothing_to_check`. I reproduced this: the task ended `done` (attempts 2), the pack stayed `drafting`, and the second check returned `409 nothing_to_check`. With the scripted fake my draft came out `blocked`, so the control run also ends in `drafting`. That means the "should have been `ready`" half is shown by reading the code at `claimcheck.py:5318-5326`, not by the test output. The only ways out are an attestation (`_refresh_pack_status`) or editing an answer and re-checking.
- Sign-off and export are not corrupted: the gate and the `ready` requirement still protect them. So this is a stuck workflow, not lost data. It is still a correctness bug that T-434 introduces, and the build note's "the rerun ... finishes it" is wrong.
- **Fix.** Same pattern as C1. Replace the `finally` with `except BaseException: if not runner.will_requeue(e, task): finish_check(...); raise`, and call `finish_check` on success. Alternatively, have the rerun put the pack back to `checking` when it starts, if the pack is in `("drafting", "ready")`. The first option is simpler and keeps the invariant "a live claimcheck task means the pack is `checking`".
- **Test to add.** A real `claimcheck_handler` with a clean draft (or `ATTESTATION_ENABLED` with an attested claim): transient error on attempt 1, rerun, pack ends `ready`.

## Suggestions (not blocking on their own)

- **S1. Build note accuracy on cost.** "Model usage is still recorded by the AI call ledger" does not hold when the failing write is `budget.settle` itself (`llm.py` run_task step 7). In that case the reservation stays `pending` and `release_stale_reservations` turns it into a zero-token `abandoned` row after 15 minutes, so the billed call is never counted. Now the rerun bills a second call. This is still bounded by MAX_ATTEMPTS=2, and the `ai_cache` means that when `settle` and `_cache_put` did land, the rerun does not call the model again, which is good. Please correct the note and log it in HURDLES as a known undercount. It was already possible on main via a takeover; T-434 makes it more frequent.
- **S2. `ai_tasks` token totals drop attempt-1 usage.** The requeue writes 0, so the drafts committed on attempt 1 are never counted on the task. The test name says "tokens counted once", but really they are not counted at all for attempt 1. This is reporting only, and it matches the old `failed/internal` path. Either carry `error.task_tokens`-style totals on the exception, or document it.
- **S3. Immediate rerun.** A requeued row keeps its `created_at`, and `Runner._loop` does not wait after a busy iteration. So attempt 2 usually starts within milliseconds, while a flapping DB may still be unstable, and attempt 2 is the last one. Consider a short not-before delay (for example, set `lease_until` to now + a few seconds and have `claim_next` skip `queued` rows whose `lease_until` is in the future), or document why it is not needed.
- **S4. Misleading log.** When another worker claims the requeued row before our retry confirms the write, `_finish` logs "ai task result dropped: lease lost" even though our requeue did land. This is harmless. A clearer message for `status == "queued"` would help whoever is on call.
- **S5. Draft targeted redraft.** Agreed with the builder: if the save committed but the acknowledgement was lost, the rerun adds one more version. The version cap still applies. Acceptable.
- **S6. F3 e2e** now requires `done` and checks for the requeue only indirectly. It would be stronger to assert `attempts == 2` on the draft task (it is in `task_out`), so the test proves the requeue path ran and not just a commit that landed before the outage.

## Verified

- Fencing: `_owned` (tenant, id, attempts, status=running) guards the requeue. A worker that lost its lease gets rowcount 0. `_already_finished("queued")` returns True only for the row at our attempts. Covered by `test_t434_requeue_write_that_landed_but_looked_failed_is_kept`.
- At most two runs: attempt 2 with a transient error goes to `failed/internal`, and `claim_next` reaps `attempts >= 2` with FAILURE_HOOKS. Covered by `test_t434_transient_handler_error_on_attempt_2_...`.
- Heartbeat (`extend_lease`) OperationalError: now requeued, which is fine because it happens before the hold or the model call.
- Tenant isolation: no change. No logging of document text: the warning carries only the task and kind.

## Test evidence (run by the reviewer at `69aa0b99`)

- `.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_tender_ai.py`: **54 passed** (all 6 `t434` tests PASSED).
- `tests/test_tender_extract.py tests/test_tender_draft.py tests/test_tender_caps_t253.py tests/test_tender_claimcheck.py`: **209 passed**.
- `E2E_ONLY=tender_outage NODE_PATH=$(npm root -g) bash scripts/e2e.sh`, run twice: both exit 0, with `E2E PASS: tender database down under a running task (F3)` and `(F4)`. The log shows "transient database error; requeued" in both runs. I saw no flakiness in 2 runs.
- Reviewer repro for C1 (scratch file, not committed): fails as shown above. Repro for C2: the task ends `done` (2 attempts), the pack stays `drafting`, and the re-check returns `409 nothing_to_check`.

## What would make this PASS

1. Fix C1 and C2: skip the handler cleanup when a requeue will follow, using a single runner helper. Also guard `_extract`'s final status write.
2. Add handler-level tests for extract and claimcheck under a transient error on attempt 1.
3. Correct the build note (S1, and the idempotency section for extract and claimcheck).

## Re-check 1 (head `9ca22639`, reviewer, 2026-12-12)

**Verdict: PASS**

### C1 (extract un-confirm): fixed
- `runner.will_requeue(error, task)` (runner.py:116) is the single rule: transient SQLAlchemyError and `attempts < MAX_ATTEMPTS`. `run_one` uses it (runner.py:206), and so do both handlers.
- `extract_handler` (extract.py:372-376) re-raises without `_reset_pack_status` when a requeue follows. So the pack stays `extracting`, and `POST /confirm` is 409 until the rerun. The original race can no longer start.
- Second layer: `_extract`'s final transaction locks the pack row with `FOR UPDATE` as its first statement, reads the status, and returns early (rollback and a warning with no document text) unless the status is in `PACK_STATES_BEFORE_CONFIRM` = {uploaded, extracting, review} (gate.py:48). The `UPDATE ... status='review'` is also filtered on those states. A deleted pack (`None`) also takes the early return.

### C2 (claimcheck stuck pack): fixed
- `finally: finish_check` is replaced (claimcheck.py:5313-5319). `finish_check` runs on success, and on an exception only when `not will_requeue`, then the exception is re-raised. `LeaseLost`, `AppError` and the last attempt all still release `checking`, as before. If the requeue write itself is lost, the task stays `running` and a lease takeover reruns it with the pack still `checking`, so the outcome is consistent.

### The new tests reproduce the original scenarios
I put `extract.py` and `claimcheck.py` back to their pre-fix versions (`f9dea5f4~1`), kept the new tests, and ran `-k t434` on both files. Three of the four handler-level tests FAIL on the old code:
- `test_t434_transient_error_on_attempt_1_keeps_the_pack_extracting_and_requeues`
- `test_t434_a_rerun_does_not_move_a_confirmed_pack_back_to_review`
- `test_t434_transient_error_on_attempt_1_keeps_the_pack_checking_and_the_rerun_makes_it_ready`

The fourth, `test_t434_a_non_requeued_failure_still_leaves_checking`, is a regression guard, so it passes either way, as it should. I then restored the files, and the worktree is clean. These are real handlers with an injected transient `OperationalError`, not runner stubs.

The confirmed-pack test reaches its state by a direct DB update ("released then confirmed"), because the real path to that state is now closed (the first test proves confirm returns 409). That is fair: it exercises the guard in `_extract` itself.

### S3 (not-before delay): no side effects found
- `lease_until` is read only in `runner.py`: by `claim_next`, by `extend_lease`/`_owned` (both fenced on `status='running'`), and by the reaper branch (`status='running' & lease_until < now`). Routes and the frontend never read it. Every route check on a live task uses `status IN ('queued','running')`, so a delayed requeued row still counts as live. That is the intended invariant: no second extract, draft or check can be queued meanwhile.
- `claim_next` skips the delayed row and takes the next-oldest claimable row (`ORDER BY created_at LIMIT 1` with the filter applied), so the delay does not block the queue. The `ix_ai_tasks_queue (status, lease_until)` index still covers the predicate.
- A claim clears the not-before time (it sets `lease_until = now + lease`). A requeued row has `attempts=1 < MAX`, so the `attempts_exhausted` branch is not affected.
- `not_before` is computed from the app clock once, before `_finish_retrying`. If the retries take longer than 3 s, the delay has already passed by the time the row lands. That is harmless.

### S4 and S6: done
- S4: `_already_queued` matches only our own attempts and a `queued` status, and only for a non-`queued` write. `test_t434_requeue_that_landed_is_logged_as_requeued_not_lease_lost` covers it.
- S6: F3 now asserts `draft.attempts === 2`, and the e2e run below passed with it.

### No new correctness bugs found
- The draft handler has no pack-status cleanup on exception, so nothing else needs the `will_requeue` guard. ingest and parse_worker do not run through `run_one`.
- In claimcheck, if `finish_check` itself raises on the last attempt, the error chains over the original. That matches the old `finally` behaviour.

### Non-blocking notes
- N1. T-434-build.md:18 says "A follow-up task is logged" for S1, but I found no such task on `state/BOARD.md` (branch or `origin/main`) and no HURDLES entry. The Studio Lead should add the board task (settle-write-lost undercount) when merging.
- N2. When `_extract` drops a result because the pack moved on, the task ends `done` with no note code, and the tokens are billed silently. That is acceptable because the state can only be reached via takeover or manual DB edits now. A NOTE_CODE could be added later if it shows up in logs.

### Evidence (run by the reviewer at `9ca22639`, local Postgres)
- `pytest tests/test_tender_ai.py tests/test_tender_extract.py tests/test_tender_claimcheck.py tests/test_tender_draft.py`: **213 passed** in 34.8 s.
- Every test file that touches the runner (adds `test_tender_ai_gate.py` and `test_tender_caps_t253.py`): **280 passed** in 50.5 s.
- Pre-fix handlers with the new tests, `-k t434`: **3 FAILED** (the expected reproductions listed above).
- `E2E_ONLY=tender_outage NODE_PATH=$(npm root -g) bash scripts/e2e.sh`: rc 0, **E2E PASS F3** (attempts == 2 asserted) and **E2E PASS F4**.
- Full backend suite (13660 pass, 72 skip, 31 xfail) and full e2e (21 PASS) are as the builder reported. I did not re-run them in this re-check.
