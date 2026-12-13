# T-440 build (backend only): T-439 review N1 and N4

Branch `p/sme-council-tender-drafting/T-440`, from origin/main. No frontend files touched.

## Changes
- **N1** `app/backend/app/tender/runner.py` (AppError path): the failed task now records
  `max(error.task_tokens, usage)` per element, instead of `error.task_tokens` alone. `usage` is the per-attempt list that
  `llm._note_usage` fills after every billed call, so it is never below `error.task_tokens` (which is the failing `run_task`
  call's own total). The max keeps a handler's own figure if it were ever higher. Effect: on a multi-chunk extract where chunk N
  fails (TaskFailed or budget refusal), chunks 1..N-1 are no longer lost.
- **N4** `tests/conftest.py`: autouse fixture `_no_settle_retry_pause` sets `llm.SETTLE_RETRY_PAUSE = 0`. Removed the three
  redundant per-test `monkeypatch.setattr(llm_mod, "SETTLE_RETRY_PAUSE", 0)` lines in `tests/test_tender_ai.py`. Kept
  `test_t439_settle_retry_pauses_before_the_second_try`, which sets 0.25 and asserts the pause.
- **Test adjusted** `tests/test_tender_t199.py::test_tokens_used_before_a_failure_are_kept_on_the_task`: it stubbed `draft_answer`
  and overwrote the returned tokens with (100, 50) while the real provider call had billed other numbers (102 in). The old code
  reported the stub's figure; the fix reports what the model really billed. The test now asserts the task equals the first
  call's real tokens. This is a test-fixture lie, not a product change (in production handler figure == usage).

## New test
`tests/test_tender_extract.py::test_t440_a_failed_second_chunk_keeps_the_first_chunks_tokens_on_the_task`: two chunks (make_chunks
patched to size 2); chunk 1 answers normally, chunk 2 and its repair try return invalid JSON (7 in / 3 out each) so the task
fails `ai_invalid_output`. Asserts the task row equals the sum over all 3 billed calls.

## Mutation check
Reverted the runner line to `tin, tout = error.task_tokens`: the new test FAILED (`assert (14, 6) == (34, 69)`). Restored: passes.

## Results
- Full backend suite on the final tree, `python -m pytest -n 3`: **13699 passed, 73 skipped, 31 xfailed** in 628 s
  (previous 13688 / 72 / 31; +1 new test, the rest is environment drift in parametrised/skipped counts, no failures).
  First full run caught the t199 failure above; fixed, then rerun green.
- Lint: the project has no ruff config or dependency; ruff with defaults reports 46 findings on the four touched files both before
  and after this change (no new ones). Not gated.
- Env note: this session needed `pip install -r requirements-dev.txt pytest-xdist` and a local Postgres with role/db `studio`/`starter_test`.
  `pytest-xdist` is not in requirements-dev.txt.

## Final commit
See the branch head (sha reported in the hand-back).
