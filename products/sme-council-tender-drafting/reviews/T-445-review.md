# Review: p/sme-council-tender-drafting/T-445 (head 5b4007b6), T-445 (T-443 review F-1..F-5) + T-455 (T-446b review S1, S3, nit)

Reviewer run, 2026-12-13. Diff: `git diff origin/main...HEAD` (10 files, +292/-24).

## Verdict: PASS

No critical issues. Every item in scope does what the two earlier reviews asked for, and the targeted tests are green.

## Evidence (tests run on this tree, local Postgres 16)

- Backend: `.venv/bin/python -m pytest -p no:cacheprovider -o addopts="" -q tests/test_tender_t445.py tests/test_tender_ai.py
  tests/test_tender_trial_allowance_t447.py tests/test_tender_caps_t253.py tests/test_tender_claimcheck.py tests/test_tender_draft*.py`:
  **530 passed**, 0 failed.
- Frontend: `npx vitest run src/pages/tender.test.tsx`: **130 passed**. `npx tsc --noEmit`: clean (rc 0).
- I did not repeat the full suite. The build note reports 13739 passed / 0 failed over 4 shards.
- I compiled `count_undrafted`'s SQL for Postgres (see F-1/F-2 below) to confirm the correlation.

## Checks requested

### F-1/F-2: one shared NOT EXISTS rule (draft.py:519-539, routes/tender.py:648)
- Compiled SQL: `... WHERE requirements.tenant_id = :t AND requirements.pack_id = :p AND status = 'confirmed' AND kind = 'question'
  AND NOT (EXISTS (SELECT * FROM drafts WHERE drafts.tenant_id = :t AND drafts.requirement_id = requirements.id))`. The EXISTS is
  correlated to the outer `requirements` row (auto-correlation also holds inside the `.subquery()` used for the count). It does not
  become a cartesian `FROM drafts, requirements`.
- **Tenant scoping is preserved.** Both the requirement filter and the drafts filter carry `tenant_id`, and both callers pass the same
  `me.tenant.id` / `task.tenant_id`. `test_t445_f2_another_tenants_drafts_and_questions_do_not_change_the_count` covers a foreign
  tenant's draft and a foreign pack queried with the wrong tenant (0).
- **The results are the same as before.** `drafts.requirement_id` is `NOT NULL` (tender_models.py:143), so `NOT IN (subquery)` and
  `NOT EXISTS` are equivalent here. There is no NULL trap. The filters, `order_by(seq)` and `limit(MAX_PER_TASK)` in `draftable` are
  unchanged, and the `target` path is unchanged. `drafts.requirement_id` has `index=True`, so the probe is an index lookup.
- The route still runs after the pack is fetched with `get_scoped` and the FOR UPDATE, so authorization is unchanged.

### F-3: aria-describedby (tender.tsx:55-57, 433)
- `checkDescribedBy(held, checkReady)` lists exactly the hints that are rendered. `ai-hint` renders iff `held` (AiHint), and
  `check-hint` renders iff `!checkReady` (line 434). An empty list gives `undefined`, so React omits the attribute. This keeps the
  earlier test "verified users get no aria-describedby" passing. The draft button still uses `heldProps`. The unit test covers all
  four combinations, and the page test checks that the referenced ids exist in the DOM.

### F-4: `role="list"` on both `<ol>` (tender.tsx:424, 442)
- Correct. The page test checks the explicit attribute. `findByRole("list")` would match an `<ol>` in jsdom anyway, so the
  attribute assertion is the meaningful one.

### F-5: lease-expiry reaper tests (test_tender_t445.py:229-267)
- These are real behaviour tests against `claim_next`: an expired `running` task is taken over (attempts 1 -> 2, ends `done`); at
  `MAX_ATTEMPTS` it is failed with `attempts_exhausted` (and `reset_pack_after_exhausted` runs through the failure hook); a live lease
  is left alone (`run_one` returns False, the row stays `running`). The build note is honest that reaping needs a polling worker
  (`AI_WORKER_THREADS > 0`).

### T-455 S3: the runner success path records `usage` (runner.py:232-238)
- **Can a real path record fewer tokens than were billed? No.** Every billed call goes through `llm.run_task`, which calls
  `_note_usage` on both the answer and the `AIUnavailable` path (verified in review T-446b; there is still no other `.complete(` call
  site). `usage` is therefore an upper bound on what any handler tally can contain. Recording `usage` can only raise the recorded
  number toward the true bill, never lower it. In `draft_handler` (draft.py:548-596), the `break` (pack closed) and `continue`
  (requirement removed) paths add `d`'s tokens before they leave the loop, so the handler tally still equals `usage` today and no
  spurious warning fires.
- **Double-counting? No.** The value is passed once to `_finish_retrying`, which adds it under the `(attempts, status=running)` fence.
  A landed-but-unacknowledged write is a no-op on retry (`test_b5_a_write_that_landed...` still asserts 7/3 once). `usage` is a fresh
  list for each `run_one`, and the ContextVar is reset in `finally` (`test_t436_usage_note_is_reset_between_tasks`). A takeover
  attempt has its own `usage`, so the tokens of each attempt are added once, as on the error paths.
- A handler that returns something that cannot be unpacked still raises inside the `try` and ends `failed/internal`, as before.
- The mismatch warning logs counts only. The `extra` keys `usage` and `handler_tokens` are not LogRecord attributes and do not match
  the redaction pattern, so they are not shown as `[redacted]`.

### Changed fake handlers in test_tender_ai.py
- **They do not weaken the tests.** `_billed(tin, tout)` notes the tokens in `TASK_USAGE` exactly as `run_task` would, then returns
  them. So the four adjusted tests still assert the same recorded 7/3 and 5/2, now through the production source of truth. The fakes
  left unchanged (lines 478, 607, 655, 665, 675, 699, 963) do not assert token counts. Line 607 asserts 0 because the write never
  lands, which was already true. Two new tests pin the new rule: one where the handler under-reports (40/9 is recorded, with a warning)
  and one where the counts match (no warning).

### T-455 S1: behaviour test for the startup warning (test_tender_trial_allowance_t447.py:112-127)
- Good. It runs `create_app`, parses stdout as JSON lines, and requires exactly one WARNING from `app.config` that carries
  `request_id`, which only `JsonFormatter` adds. It saves and restores the root handlers and level. `ai_worker_threads` defaults to 0,
  so no threads are leaked.

### T-455 nit: e2e.sh refuses CR (scripts/e2e.sh:61)
- `[[ ... == *$'\r'* ]]` is correct under `set -euo pipefail`. The value is still never echoed, and `trap cleanup EXIT` is still set
  before this point. The parametrised test runs the real line in bash: LF, CR and CRLF give rc 2; empty and `"A=1 B=2"` give rc 0.

## Critical issues

None.

## Suggestions (non-blocking)

- **L1 (a11y, carried over from T-443 F-3, second half):** the check hint is still not a live region. When the hint changes from
  "still running" to the button being enabled, nothing is announced. `role="status"` on the check-hint span (or on a wrapper that is
  always rendered, since a live region that mounts already filled is often not read) would close the rest of F-3.
- **L2 (nit, tender.tsx:424):** `<ol ...>  {/* T-445 F-4 ... */}` on the same line as the tag makes JSX emit a `"  "` text child
  inside the `<ol>`. It is harmless (whitespace only, and `space-y-*` targets elements), but moving the comment to its own line, or
  above the tag, keeps the list's children clean.
- **L3 (nit, test_tender_t445.py:318-319):** the e2e test finds the line by its exact prefix. A reformat makes it fail with a bare
  `StopIteration` rather than a clear message. `next(..., None)` plus an assert with a message would help the next person.
- **L4 (nit, draft.py:537):** `count_undrafted` wraps a `select(Requirement)` (every column) in a subquery. Postgres flattens it, so
  the cost is the same. `select(func.count(Requirement.id)).where(<same filters>)` would read more plainly. Optional.

## Top issue

Nothing blocks the merge. The most useful follow-up is L1: make the check hint a polite live region.
