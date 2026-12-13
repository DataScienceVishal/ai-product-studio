# Review: p/sme-council-tender-drafting/T-446b (46e21a6c), T-446 backend + T-454

Reviewer run, 2026-12-13. Diff: `git diff origin/main...origin/p/sme-council-tender-drafting/T-446b` (9 files, +98/-16).

## Verdict: PASS

No critical issues. Every item in scope matches what the build notes and reviews T-440 S1-S3 / T-449b lows asked for.

## Evidence

- Targeted tests on the 46e21a6c worktree (Postgres up), `-p no:cacheprovider -o addopts=""`:
  - `tests/test_tender_ai.py tests/test_tender_extract.py tests/test_tender_trial_allowance_t447.py`: **189 passed**
  - `tests/test_tender_draft*.py tests/test_cost_guard.py`: **359 passed**
  - I did not run the full suite, as instructed. It is running elsewhere on this tree.
- I ran the e2e.sh validation block on its own under `set -euo pipefail` with these inputs: unset, `""`, `"A=1 B=2"`, a value with a newline, `"A=1 secret"`, a value with a tab and a glob, and a trailing CR. Results: the newline was refused with rc 2 and the value was not echoed. `secret` was refused as "word 2" without echoing the word. Empty and unset gave 0 words. The tab split correctly and the glob was not expanded.

## Checks requested

### 1. Can a real path now record fewer tokens than were billed? No.
- There is only one billed call site: `provider.complete` at `app/tender/llm.py:266`, inside `run_task`. A grep for `.complete(` and `.embed(` across `app/` finds no other. Both outcomes call `_note_usage` before anything else can fail:
  - an answer: `llm.py:281`, before the settle;
  - `AIUnavailable`, including truncation and the harness double-cap retry: `llm.py:268`.
  - The schema-repair retry loops back through the same call, so it is noted too.
- Cache hits and recorded fixtures return `TaskResult(..., 0, 0, ...)` (`llm.py:182`, `llm.py:250`). So a handler's tally never includes tokens that are missing from `usage`.
- `error.task_tokens` comes from the `total_in/total_out` of the same calls (`llm.py:298-299`). The draft paths add up subsets of the same noted calls:
  - `draft.py:447`: shorten failure, the AppError/AIUnavailable `task_tokens` of that `run_task`;
  - `draft.py:560`, `draft.py:586`: `(tin, tout)` = completed drafts;
  - `draft.py:567`: earlier drafts plus the failing `run_task`.
  - Extract (`extract.py:423`) is sequential, and so is claimcheck. So `error.task_tokens <= usage` always holds, and recording `usage` alone is correct.
- The ContextVar is safe. No handler runs `run_task` in a thread pool or another context; the grep finds no `ThreadPoolExecutor`, `to_thread` or `copy_context` in `app/tender`. Each `Runner` thread sets its own `TASK_USAGE` in `run_one`.
- `_finish_retrying` adds to the row (`input_tokens = AITask.input_tokens + tin`), and requeue keeps attempt 1's `usage`. Behaviour across attempts is unchanged.

### 2. Is `log_startup_warnings` called on every real start path? Yes for the API, which is the only path where it matters.
- Production starts with `uvicorn app.main:app` (Dockerfile:48, via launch.sh). It goes through `main.__getattr__` to `create_app()`, then `setup_logging`, then `log_startup_warnings`. e2e (`tests/e2e/e2e_app.py:35`) also calls `create_app`. The AI worker threads (`Runner`) run inside the API process, so no separate worker `main` exists.
- `app/maintenance.py:141` and `app/tender/demo_seed.py:198` build `Settings()` and call `setup_logging` but not `log_startup_warnings`. Before this change, they printed the warning to plain stderr as a side effect of the validator. Now they print nothing. That is fine: neither grants trial AI, and the warning is for whoever operates the API. See S2.
- `parse_broker.py`, `parse_worker.py` and `aicost.py` do not build `Settings`.

### 3. Do the log `extra` keys collide with anything? No.
- `runner.py:212-213` uses `task`, `kind`, `usage` and `error_tokens`. None of these is a `LogRecord` attribute (`taskName` is the 3.12+ one, not `task`), so `makeRecord` will not raise a KeyError. `kind` and `task` are already used on other runner lines.
- `_SENSITIVE.fullmatch` (`logs.py:42`) does not match `error_tokens`. `token` must be the whole word after the prefix, so `tokens` passes. The counts are therefore logged, not shown as `[redacted]`. Both values are plain int lists and JSON-serialise.
- The config warning uses only `%d` arguments, with no `extra`.

### 4. Is e2e.sh correct under `set -euo pipefail`? Yes.
- `i=$((i + 1))` is an assignment, so it never trips `-e`, unlike a bare `((i++))` at 0. `${extra_env[@]+...}` keeps `-u` safe for an empty array. `[[ ... == *$'\n'* ]]` is a correct newline test. Neither refusal echoes the value. The `trap cleanup EXIT` (line 49) is set before the proxy starts, so `exit 2` still cleans up.

## Critical issues

None.

## Suggestions (non-blocking)

- **S1:** `tests/test_tender_trial_allowance_t447.py:112-117`. `test_t454_create_app_logs_startup_warnings_after_setup_logging` checks the source text with `inspect.getsource` and `str.index`. A comment that contains `log_startup_warnings(settings)`, or a refactor that keeps the order but renames the call, would mislead it. A behaviour test would be stronger:
  - build `create_app(Settings(**BASE, ai_global_daily_tokens=50_000))`;
  - check that the warning came out through `JsonFormatter`, either from the root handler's formatter type at emit time or from captured stdout as one JSON line with `logger == "app.config"`.
- **S2:** `app/maintenance.py:141-142` and `app/tender/demo_seed.py:198-199`. To make "warned at every start" hold literally, call `log_startup_warnings(settings)` after `setup_logging` there as well. It costs one line each. This is optional, since only the API serves trials.
- **S3:** `runner.py:226`. The success branch still records the handler's own `(tin, tout)`, not `usage`. I traced every handler and the two are equal today. Still, the failure branch now treats `usage` as "the one source". For consistency, the success path could record `usage` too, or log the same mismatch warning. That way a future handler that under-reports cannot under-record a successful task.
- **Nit:** e2e.sh accepts a trailing `\r` in a value (for example, from a CRLF-edited env file). It is harmless for the fake provider. Refusing `$'\r'` alongside `$'\n'` would cost one more pattern.

## Top issue

None blocking. The most useful follow-up is S1: replace the source-order test with a behaviour test.
