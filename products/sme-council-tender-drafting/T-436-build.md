# T-436 build note (follow-ups from T-434 review S1, S2, N2)

## What changed
- S2 (`app/tender/llm.py`, `runner.py`): `llm.TASK_USAGE` is a ContextVar list the runner sets per task. `run_task` adds each
  returned call's tokens to it the moment the call returns (before settle, before the handler can fail). On the transient-DB
  requeue path `run_one` now writes those totals instead of 0, so the queued row carries attempt 1 and the rerun adds attempt 2.
  The var is reset in a `finally`. The success and AppError paths are unchanged (no double count).
- S1 (`llm.py`): `_settle_retrying` retries `budget.settle` once on a SQLAlchemyError (settle overwrites the reservation row, so
  it is idempotent). Covers both the success and AIUnavailable settles. Because usage is noted before settle, the task row
  counts a billed call even if settle fails twice.
  Known remaining undercount: if both settle tries fail (outage longer than one retry), the reservation row stays pending and
  `release_stale_reservations` still abandons it at zero tokens, so the per-tenant budget ledger (not the ai_tasks row) misses
  that call. A full fix would need a durable record of the usage outside the failing DB; not small, left as is.
- N2 (`runner.py`, `extract.py`): new `PACK_MOVED_ON = "pack_moved_on"` in `NOTE_CODES`; `_extract` writes it on the task when
  it drops its result because the pack moved on. The task still ends `done`; `_finish` keeps the note.

## Tests (app/backend, local Postgres)
- New in `tests/test_tender_ai.py`: requeue carries tokens (100/20 -> 200/40 after rerun), usage var reset, settle retried once,
  settle failing twice still notes usage, NOTE_CODES includes pack_moved_on. `tests/test_tender_extract.py`: the
  confirmed-pack rerun test now asserts error_code == pack_moved_on.
- `test_tender_ai.py + test_tender_extract.py`: 160 passed. Adding `test_tender_claimcheck.py` and `test_tender_draft.py`: 222 passed.
