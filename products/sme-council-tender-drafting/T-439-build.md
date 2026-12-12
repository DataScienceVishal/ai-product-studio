# T-439 build note (follow-ups from reviews/T-436-review.md)

Branch `p/sme-council-tender-drafting/T-439`, from origin/main.

## Changes
- runner.py: the timeout, non-requeued SQLAlchemyError and generic crash paths now pass `usage[0], usage[1]` to `_finish_retrying` (was 0, 0). `AppError` (uses `error.task_tokens`), `LeaseLost` and `no_handler` are unchanged. (S1)
- extract.py: the best-effort `pack_moved_on` note write is wrapped in `try/except SQLAlchemyError` (rollback, log warning, still `return tin, tout`). (S2)
- llm.py: `SETTLE_RETRY_PAUSE = 0.5` s sleep before the settle retry; tests set it to 0 or patch `llm.time.sleep`. Retry is still on any SQLAlchemyError (the overwrite is idempotent). (S3)
- Frontend (R1): checklist info Alert for `pack_moved_on`; FLAG_TEXT now says "still in progress".

## Tests added
- test_tender_ai.py: rerun also fails -> failed/internal with 200/40; timeout and generic crash keep 100/20; settle pause called once; retry against the real `AppBudget` (commit then lost ack) -> one `ai_usage` row 100/20; TASK_USAGE reset when handler raises.
- test_tender_extract.py: lost note write (forced DataError) leaves the task `done`, pack untouched.
- tender.test.tsx: pack_moved_on notice on a drafting pack.
- Mutation check: reverting the runner and extract changes makes 4 of the new tests fail.

## Results (final tree)
- Backend full suite, `-n 3`: 13688 passed, 72 skipped, 31 xfailed.
- Frontend: vitest 355 passed, tsc clean, build OK.

## Review notes
- The R1 notice renders on the checklist page for a drafting pack (test uses status drafting); no check against the live UI.
- Settle retry adds up to 0.5 s to a failing settle inside the handler, well inside the lease margin.
