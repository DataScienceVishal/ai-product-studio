# Review: p/sme-council-tender-drafting/T-436 (head bdc114da)

Reviewer: reviewer agent, 2026-12-12. Scope: `git diff main...p/sme-council-tender-drafting/T-436` (llm.py, runner.py,
extract.py, two test files, T-436-build.md). Task is defined by reviews/T-434-review.md S1, S2 and Re-check 1 N2.

## Verdict: PASS

## Evidence

- `.venv/bin/python -m pytest -p no:cacheprovider -o addopts="" -q tests/test_tender_ai.py tests/test_tender_extract.py`
  gives **160 passed, 1 warning in 27.24s** (Python 3.13, local Postgres). I did not run the full suite; the lead is running it.
- Mutation reasoning: the main-branch requeue wrote `0, 0`, so `test_t436_requeue_carries_attempt_1_tokens...` (expects
  100/20 then 200/40) fails without the change. Without `_settle_retrying` the first `_db_down()` would leave `run_task`,
  so `test_t436_a_settle_lost...` fails. Without `TASK_USAGE.reset` the var would still hold the list after `run_one`, so
  `test_t436_usage_note_is_reset_between_tasks` fails. These tests check real behaviour.

## Questions the lead asked

1. **Is `llm.TASK_USAGE` safe with concurrent tasks and threads?** Yes. It is a `ContextVar` (llm.py:203), not a plain global.
   `run_one` creates a fresh `[0, 0]` list per claimed task and sets it (runner.py:200-201). Each `Runner` worker is a
   `threading.Thread`, and every thread has its own context. On 3.13 a new thread starts with an empty context, and the set
   happens inside the worker anyway, so no two workers ever share the list. The `finally: TASK_USAGE.reset(token)` runs on
   every path out of the handler (success, AppError, LeaseLost, timeout, crash). The `no_handler` early return happens before
   the set. No handler starts threads or executors that call `run_task` (I grepped app/tender: the only threads are in
   parse_broker, which does not call the model). So nothing leaks across tenants or into another task's row. Callers outside
   the runner (request routes) see the default `None`, and `_note_usage` does nothing for them.
2. **Double counting.** Normal path: `done` still writes the handler's own `tin, tout`, and `usage` is ignored, so nothing
   changes. Requeue path: the fenced `_finish` adds `usage` once. A repeated `_finish_retrying` is a rowcount-0 no-op
   because of the `(attempts, status=running)` fence. The rerun then adds only its own calls. Cache hits return before any
   provider call and note nothing. Result: attempt1 + attempt2, both billed, each counted once. Correct.
3. **Settle retry idempotency.** `ai.settle` (app/ai.py:743) does `db.get` on the reservation row and overwrites
   feature/model/tokens. Suppose the first try commits but its acknowledgement is lost. The retry writes the same values to
   the same row, so the tenant is not charged twice. `release_stale_reservations` only touches rows still `pending`, and a
   committed settle is no longer pending, so the sweep cannot interfere between tries. Safe.
4. **N2 note code.** `PACK_MOVED_ON` is in `NOTE_CODES`. `_finish`'s `case(...)` keeps it on `done`, and `claim_next` clears
   `error_code` on claim, so a stale note does not carry over to a rerun. The write in extract.py:440 is fenced by
   `runner._owned(task)`. The extract test now asserts the code end to end.

## Critical issues

None.

## Suggestions (non-blocking; good follow-up material)

- **S1. Other crash paths still drop known usage (runner.py:209-226).** `TimeoutError`, a non-transient `SQLAlchemyError`,
  a transient error on the *last* attempt, and the generic `Exception` path all still write `0, 0`. This matters most for
  the case T-434 created: attempt 2 of a requeued task hits another transient error. It ends `failed/internal` and loses
  attempt 2's billed tokens from the row. This is the same class of undercount as S2, and the fix is one line each: pass
  `usage[0], usage[1]` in those three `_finish_retrying` calls. There is no double-count risk, because those paths count
  nothing else. Keep `AppError` on `error.task_tokens` (same numbers, already correct), and leave `LeaseLost` as it is.
  Add a test where the rerun also raises `_db_down()` and assert the row shows 200/40 and `failed`.
- **S2. The note write can turn a correct "dropped" into a failure (extract.py:440-441).** If this best-effort UPDATE hits a
  transient error, `_extract` raises. On attempt 1 that requeues and reruns extraction (the chunks are cached, so it costs
  nothing). On the last attempt the task ends `failed/internal`, even though the result was correctly dropped. Wrap it:
  `try: ...; db.commit() except SQLAlchemyError: db.rollback(); log.warning("pack_moved_on note not written", ...)`, then
  `return tin, tout`.
- **S3. The settle retry has no pause (llm.py:213-220).** An immediate second try often lands in the same blip, so the
  retry mostly catches lost acknowledgements, not short outages. Consider a short sleep (for example 0.5 to 1 s; the worker
  is a sync thread and this fits well inside the lease margin). Also consider retrying only on transient errors. The rule
  lives in `runner._transient`, so it may need moving to a shared module to avoid an import cycle. The overwrite is
  idempotent, so retrying on any `SQLAlchemyError` is harmless, just slightly wasteful.
- **S4. Test gaps.** (a) `FlakyBudget` subclasses `MemBudget`, which appends, so the idempotency claim is never tested
  against the real `AppBudget`. Add one test where `AppBudget.settle` commits and then raises once, and assert a single
  `ai_usage` row with the actual tokens. (b) The reset test only covers the success path. Also run a handler that raises
  and assert `TASK_USAGE.get() is None`. (c) `test_t436_pack_moved_on_is_a_kept_note_code` in test_tender_ai mostly
  re-tests the existing NOTE_CODES mechanism. It is fine as a guard, but the extract test is the one that proves N2.
- **S5. Documented residual (build note).** If both settle tries fail, the ledger in `ai_usage` still misses the call: the
  reservation is abandoned at zero. The build note says so and the `ai_tasks` row now holds the true figure. I accept that
  for this task. If it matters later, a reconciliation job could compare `ai_tasks` totals with `ai_usage` per tenant.
