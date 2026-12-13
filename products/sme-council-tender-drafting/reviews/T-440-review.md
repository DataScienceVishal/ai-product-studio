# T-440 review: AppError keeps all billed tokens (N1), no settle pause in tests (N4)

Branch `p/sme-council-tender-drafting/T-440` at d6f4bc67, diffed against `origin/main`. Reviewer: code review gate.

## Verdict: PASS

## Summary

- `runner.py:207-209`: on `AppError` the task row now gets `max(error.task_tokens[i], usage[i])` per element, where `usage`
  is the per-attempt `TASK_USAGE` list. A failure on chunk N of an extract now keeps the tokens billed for chunks 1..N-1.
- `conftest.py`: an autouse fixture sets `llm.SETTLE_RETRY_PAUSE = 0`. The three per-test overrides it replaces are removed.
  `test_t439_settle_retry_pauses_before_the_second_try` still sets its own value and still passes.
- New test `test_t440_a_failed_second_chunk_keeps_the_first_chunks_tokens_on_the_task`.
- `test_tender_t199.py::test_tokens_used_before_a_failure_are_kept_on_the_task`: the expected tokens were changed.

## Evidence

- Targeted suites (`test_tender_ai.py`, `test_tender_extract.py`, `test_tender_t199.py`, `-n 4`): **185 passed in 17.11s**.
  The caller reports the full suite green: 13699 passed, 73 skipped, 31 xfailed.
- Mutation check: I put back `tin, tout = error.task_tokens` in `runner.py` and the new T-440 test **fails** on the token-sum
  assert. So the test checks the fix and does not just pass by accident. I reverted the change and committed none of it.

## Over-billing and double counting: checked, none found

- **All model calls go through `_note_usage`.** I grepped the app for `.complete(` and `run_task(`. The only provider call is
  in `llm.run_task` (`llm.py:263`). `_note_usage` runs for both the success path and the `AIUnavailable` path before anything
  can raise. Every handler (draft, shorten, claimcheck, extract) calls `run_task`. That makes `usage` a superset of any
  `task_tokens` a handler builds from real results, so in production the `max` always equals `usage`. The `max` is
  defensive only. It is not a sum, so it cannot add the same call twice.
- **Cache hits and recorded answers** return `(0, 0)` and do not note usage. Both sides agree, so cached tokens are not
  counted again.
- **Requeue and retry.** `usage` is a fresh `[0, 0]` for each `run_one` call (each attempt). The requeue path writes attempt
  1's `usage` and attempt 2 starts from zero. `_finish` adds to the row, fenced on attempts and status, so a repeated final
  write is a no-op (rowcount 0). Nothing is carried across attempts.
- **Settle failures.** `_note_usage` runs before `_settle_retrying`. A settle that still fails raises `SQLAlchemyError`, which
  does not reach the `AppError` branch. It goes to the SQLAlchemy path, which already writes `usage`. No overlap.
- **The budget ledger is not touched.** This change only affects the `ai_tasks` reporting columns. Settles are unchanged.

## The t199 test change is a fixture inconsistency, not a hidden over-count

The old stub let the real `draft_answer` run, and that call billed the fake provider's real tokens through `_note_usage`.
The stub then **overwrote** the returned `out.input_tokens/output_tokens` with 100/50. Those numbers were never billed. The
handler added the fake 100/50 into `error.task_tokens`, while `usage` held what was really billed. Under an elementwise max
the row would get `(max(100, real_in), max(50, real_out))`, a mix of the two. The new version records what the real call
returned and asserts the row equals it, with `first[0][0] > 0` so a cache hit cannot pass it trivially. If anything were
counted twice (for example claimcheck or shorten tokens noted but missing from `d.input_tokens`), the row would exceed
`first[0]` and the equality would fail. It passes. So the change makes the fixture honest and does not hide an over-count.

## Critical issues

None.

## Suggestions (non-blocking)

- S1. The elementwise `max` can in theory pair the input figure from one source with the output figure from the other.
  Today that cannot happen, because `usage` is never below `task_tokens`. If you want a single source of truth, use `usage`
  alone and log a warning when `task_tokens` is higher, instead of silently mixing the two. That would also make
  `error.task_tokens` close to dead for the runner, and the handler-side bookkeeping in `draft.py:447,560,567,586` could be
  simplified in a later task.
- S2. The comment at `runner.py:207` says `task_tokens` covers "the failing run_task call only". For the draft handler it
  also includes earlier drafts (`draft.py:567`). The code is correct; only the comment is slightly off.
- S3. The new extract test's last line, `task.input_tokens > 14`, depends on the scripted provider's first-chunk token count
  being above 0. The sum-equality assert above it already covers the behaviour, so that line is redundant but harmless.
