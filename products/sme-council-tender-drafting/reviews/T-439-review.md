# Review: p/sme-council-tender-drafting/T-439 (head a3bec99f)

Scope: the follow-ups from reviews/T-436-review.md (S1, S2, S3, S4, R1). Diff against origin/main: runner.py, extract.py,
llm.py, test_tender_ai.py, test_tender_extract.py, tender.tsx, tender.test.tsx, T-439-build.md.

## Verdict: PASS

## Evidence
- Backend, touched files only (`pytest -q tests/test_tender_ai.py tests/test_tender_extract.py`, real Postgres 16): all passed, 0 failed.
- Mutation check (I ran it): I restored runner.py and extract.py to origin/main and removed the `time.sleep` in llm.py, then ran `-k t439`.
  5 of the 6 new tests failed as they should:
  - rerun-also-fails: got `('failed','internal',100,20)`, expected 200/40
  - timeout: got `0, 0`, expected 100/20
  - generic crash: got `0, 0`, expected 100/20
  - settle pause: no pause was recorded
  - lost note: got `('failed', 2)`, expected `('done', 2)`

  `test_t439_retry_against_the_real_app_budget...` and `test_t439_usage_note_is_reset...` are regression guards for behaviour
  that was already correct (S4), so it is right that they still pass.
- Frontend: `vitest run src/pages/tender.test.tsx` 98 passed; `tsc --noEmit` clean. The new case depends on the new Alert's
  text, so removing the Alert fails it.

## Correctness
- **S1 (runner.py:211, 222, 225).** `usage` belongs to the current attempt only, because `TASK_USAGE` is set again for each `run_one`. `_finish` adds
  with `input_tokens = input_tokens + tin`. So the counts are right on every crash path:
  - Attempt 1 requeues with its own tokens.
  - If attempt 2 fails it adds its own tokens, giving 200/40. Nothing is counted twice.
  - The fenced UPDATE plus `retried`/`_already_finished` keep `_finish_retrying` from adding tokens twice when it retries.
  - `LeaseLost` still writes nothing, which is correct because the attempt that took over owns the row.
- **S2 (extract.py:441-446).** The `FOR UPDATE` lock was already released by the `db.rollback()` before the note write. If the note write fails:
  - the `except` rolls back the local session and returns `tin, tout`;
  - the session is not used again (the `with` block closes it);
  - `_finish` opens a new session, so the task ends `done` with no code. The test shows this with a real `DataError`.

  If the error is a disconnect, `rollback()` on an invalidated connection does not raise in SQLAlchemy 2. If it did, the error would
  go through `extract_handler`, which would requeue on a transient error. The rerun would drop the result again, so no harm.
- **S3 (llm.py:224).** The 0.5 s sleep runs on a worker thread:
  - It holds no DB session. `AppBudget.settle` opens and closes its own session, and the provider call has already returned.
  - No `async def` endpoint calls `run_task`. The only async code is ASGI middleware.
  - It sits between `before_call` heartbeats, so it uses up to 0.5 s of lease once per failing settle. That is small against
    `LEASE_MARGIN_SECONDS` and the startup check on the lease length.
- **S4 (AppBudget idempotency).** The real `AppBudget` is tested with "commit then lost ack". The result is one `ai_usage` row at
  100/20, so the retry overwrites the row and does not double-charge.
- **R1 (tender.tsx:527).** The notice shows only when the latest extract task is `done` with `pack_moved_on`, the same way as the
  cap and backstop notices. The text is static (no XSS surface) and the wording is clear.

## Security
No new endpoints, queries or inputs. Logs carry only ids (pack_id), with no document text. Nothing to flag.

## Critical issues
None.

## Suggestions (non-blocking)
- **N1. The AppError path can still undercount for multi-chunk extract (runner.py:207, pre-existing).** `run_task` sets
  `error.task_tokens` to that call's own totals only (llm.py:296). `extract_handler` does not add the earlier chunks. So a
  `TaskFailed`/budget refusal on chunk N records only chunk N's tokens, while `usage` holds all of them. This is the same kind of undercount
  as S1. One-line fix: `tin, tout = max(error.task_tokens[0], usage[0]), max(error.task_tokens[1], usage[1])`, or simply `usage`.
  `usage` is always at least `task_tokens` because every billed call goes through `_note_usage`. Add a test: extract with two
  chunks where the second one fails.
- **N2.** The `FLAG_TEXT["pack_moved_on"]` row flag can never appear. A dropped run adds no rows, so no row carries the flag. Its
  wording now also differs from the new Alert. Either drop the entry or keep it only as the `flagText` fallback, and say which in a
  comment.
- **N3.** The pack_moved_on notice stays on the checklist page for as long as that task is the latest extract. That matches
  cap/backstop, but for a drafting pack the user may see it long after it matters. Consider hiding it once drafting has
  produced answers. This is a product call, not a bug.
- **N4.** `SETTLE_RETRY_PAUSE` is a module constant patched per test. If more tests hit the retry path, a conftest autouse
  fixture that sets it to 0 would stop the suite getting slower.
