# T-434: a handler's transient database error requeues the task once

Branch `p/sme-council-tender-drafting/T-434`. Follows the T-398d finding (model answered, the handler's own DB write hit a short outage, task ended `failed (internal)`).

## What changed
- `app/backend/app/tender/runner.py` `run_one`: new `except SQLAlchemyError` branch before `except Exception`. If `_transient(error)` and `task.attempts < MAX_ATTEMPTS`, it logs a warning (task id and kind only, no document text) and writes `queued` through `_finish_retrying` (code None, tokens 0, lease_until None). The next poll reruns the handler. Otherwise (non-transient, or attempt 2) it is the old path: `failed` / `internal`.
- `app/backend/tests/test_tender_ai.py`: 6 tests (t434): transient on attempt 1 -> queued, then done on rerun (attempts 2, tokens counted once); transient on attempt 2 -> failed internal and never claimed again; IntegrityError and DataError -> failed internal; requeue write failing transiently twice then landing; requeue write that landed but looked failed is kept ("already finished"); the warning carries task and kind.
- `app/tests/e2e/tender_outage.cjs` F3: the draft task must now end `done` with no error code (settle timeout 100 s -> 150 s); the old done/failed branches are gone. The "worker alive" step now checks every question has a draft, `POST /draft` is 409 and a redraft runs to done.

## Why it is safe
- A requeue happens at most once: `claim_next` bumps `attempts`, and the branch needs `attempts < MAX_ATTEMPTS (2)`. A possibly billed task still runs at most twice. At attempt 2 the task fails as today. `claim_next` also reaps `attempts >= 2` as `attempts_exhausted` and runs FAILURE_HOOKS (unchanged, untouched by this change).
- `_finish` with `queued`: the `status == "done"` note-code logic is skipped; `error_code=None` and `lease_until=None` are set. It is fenced by `_owned` (same attempts, status running), so a worker that lost its lease cannot requeue. `_already_finished` for `queued` returns true when the row is `queued` at our attempts (only our write can produce that), so a lost acknowledgement is kept. If another worker claimed it in between, it logs "lease lost", which is harmless.
- If the requeue write never lands, the task stays `running` and lease takeover applies as before.
- Tokens: the exception carries none, so 0 are added; model usage is still recorded by the AI call ledger.

## Handler rerun idempotency (verified by reading the code)
- `draft` (draft.py): `draftable()` skips questions that already have a draft, and each draft is committed on its own, so a rerun continues where it stopped. Edge: a targeted redraft (`target_id`) always drafts the target, so if its commit landed but the acknowledgement was lost, the rerun adds one more version (version cap applies, no corruption).
- `extract` (extract.py): deletes only untouched model proposals, dedupes against surviving rows, all in one transaction, so a rerun is safe.
- `claimcheck` (claimcheck.py): `to_check` picks drafts whose check hash differs from the text hash; stored per draft; `finish_check` in `finally` moves the pack out of `checking`. If that write also fails, the pack can sit in `checking` until the rerun, which finishes it, or the failure hook.
All three are already rerun by lease takeover (DESIGN 4.6).

## Evidence
- Backend full (`cd app/backend && .venv/bin/python -m pytest -q --junitxml=...`, exit 0): 13756 tests, 0 failures, 0 errors, 103 skipped (includes xfail). 6 new t434 tests pass.
- E2E full (`cd app && NODE_PATH=$(npm root -g) bash scripts/e2e.sh`, exit 0): 21 `E2E PASS`, 0 FAIL.
- Targeted run `E2E_ONLY=tender_outage bash scripts/e2e.sh`: exit 0; the API log shows "transient database error; requeued" then the final-write retries and done.
