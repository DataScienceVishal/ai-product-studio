# Review: p/sme-council-tender-drafting/T-404 (head bcaf1fe6)

Reviewer: reviewer agent, 2026-12-12. Diff: `git diff origin/main...bcaf1fe6` (5 files, +48/-5).
Scope: follow-ups to T-400 review lows 2, 3, 5 and nit 8.

## Verdict: PASS

No must-fix items. The two suggestions below (S1 and S2) are worth a small follow-up task.

## Evidence

- Tests: `pytest tests/test_tender_caps_t253.py tests/test_tender_draft.py` on my own Postgres 16 (port 5443, torn down afterwards): **75 passed**, 0 failed. That includes both new tests: an AI redraft prunes the oldest version, and an AI redraft that cannot make room fails the task with `too_many_versions` and saves nothing.
- Frontend: I did not run vitest because there is no `node_modules` in this environment. The change adds one entry to `FAILED_REASON`, and the new assertion (`toContain("new question")`) matches the string by inspection.

## What I checked

**Locking (draft.py:551-570).** `enforce_version_cap` runs inside the same transaction as the pack's `FOR SHARE` lock, and before `save_version`.
- **User save vs AI save on the same question:** both are serialized. `edit_draft` takes the pack `FOR UPDATE` (`_lock_pack`), which conflicts with `FOR SHARE`.
- **Attestation vs AI save:** also serialized, because `attest_claim` uses `_lock_pack` too. So an AI prune cannot delete a version that is being attested at the same moment.
- **AI vs AI:** `_queue_draft` allows only one live task per (pack, target). A pack-wide task only drafts questions that have no drafts yet, so the cap can only bite on a targeted redraft. The count-before-advisory-lock ordering is therefore not reachable in practice. Taking `draft:{rid}` before the cap check would still make it robust (see N2).

**Rollback-and-raise.**
- `db.rollback()` undoes any partial work and releases the `FOR SHARE` lock before the raise.
- Earlier per-question commits in a multi-question task are kept, which matches the handler docstring.
- The runner maps the `AppError` to `failed` / `too_many_versions` and does not retry it.
- `reset_pack_after_exhausted` is unaffected.

**Token settlement.**
- `tin`/`tout` already include this draft's tokens: they are incremented at line 549, before the session opens. So `error.task_tokens = (tin, tout)` reports the paid call correctly.
- Budget spend is settled inside `draft_answer` before the refusal, so the tenant's budget correctly reflects real spend.
- Gap: the new test does not assert `task.input_tokens > 0` on the failed task (N1).

**Frontend mapping.** `too_many_versions` is in `FAILED_REASON`, and `failedTaskText` renders it. The 409 text from the PUT path and the task-failure text are consistent ("new question or start a new pack"), and both actions are ones the product actually offers (`POST /packs/{id}/requirements`, `POST /packs`).

**DATA.md accuracy.** I verified both claims against the code:
- The `ExportRecord` model (`tender_models.py:223`) has only pack_id, signoff_id, docx_sha256, created_by and created_at. "Export records name no draft version" is true.
- `drafts_digest` is only recomputed against the live (non-voided) sign-off: `export.py:77` and `routes/tender.py:749` filter `voided_at IS NULL`, and `gate.py:216` checks that one. "Nothing re-verifies a voided digest today" is true.
- "An exported pack is never pruned, so it can reach a permanent 409" matches `enforce_version_cap`.

## Critical issues

None.

## Suggestions

**S1. The model is paid for before the cap refusal is known, and the redraft limit does not count these attempts (medium, cost and UX).**
- **Where:** `draft.py:541-566` and `routes/tender.py:515-533`.
- **What happens:** the cap is checked only after `draft_answer` has spent tokens. Refused drafts create no `Draft` row, so `REDRAFTS_PER_REQUIREMENT_PER_DAY` (which counts `author == "ai"` rows) never trips. A user on an attested or exported question at the cap can therefore press Redraft repeatedly, and each press costs one model call and ends in the same failure.
- **Limits on the damage:** spend is bounded by one live task per question and by the tenant's AI budget, so it is not an unbounded studio cost.
- **Fix:** add a read-only "can make room?" helper, for example `version_cap_room(db, tenant, rid, cap) -> bool` that shares its logic with `enforce_version_cap`. Then:
  - call it in `redraft` and return 409 `too_many_versions` synchronously, before queuing;
  - call it again in `draft_handler` before `draft_answer` for targeted tasks;
  - keep the post-call `enforce_version_cap` as the authoritative check.

**S2. The failed-task wording says "did not run" (low).** `failedTaskText` prints "The last step (Drafting answers) did not run." For `too_many_versions`, the AI did run and the result was discarded. If S1 is done, the async path becomes rare and this matters less. Otherwise consider "did not save".

## Nits

- **N1.** In `test_ai_redraft_that_cannot_make_room_fails_the_task_cleanly`, also assert `task.input_tokens > 0`, to pin the token reporting on the refusal path.
- **N2.** Optionally take `pg_advisory_xact_lock('draft:{rid}')` before `enforce_version_cap` in `draft_handler`, so the cap check and the insert sit under the same lock as in `edit_draft`. It is re-entrant within the transaction, so the second take in `save_version` is harmless. This is defence in depth: today the pack lock plus single-task-per-target already prevent the race.
- **N3.** The 409 message says "none can be removed" even when some could be removed, just not enough (`len(victims) < excess` with `victims` not empty). This is only reachable if the cap is lowered while a question is over it. The wording could be "not enough can be removed".

## Re-check 1 (head fd79a0d4, diff bcaf1fe6..fd79a0d4)

**Verdict: PASS**

- **S1 fixed.** `_cap_plan` now holds the whole decision; `enforce_version_cap` deletes its victims, and `check_version_room` discards them. That makes the semantics the same by construction: a prunable full cap returns victims and raises nothing, so the read-only check gives no false 409. `test_ai_redraft_prunes_the_oldest_version_like_a_user_save` still passes with the route check in place.
- **Locks and transactions.** In `routes/tender.py` the check runs after the per-requirement advisory xact lock, in the same transaction, and does SELECTs only. An AppError rolls back and releases the lock. In `draft_handler` the check sits in its own short session, with `rollback()` on both paths, and no lock is held across the model call. The post-draft `enforce_version_cap` stays as the race backstop. Pack-wide drafting only targets questions that have no drafts, so the check is a single count query.
- **Tests are not vacuous.** I disabled both early checks in a throwaway worktree. `..._queues_nothing` then failed (`202 == 409`) and `..._makes_no_model_call` failed (`_CountingAI.calls`, `1 == 0`). The backstop test asserts `input_tokens > 0`, which closes N1. N3's wording was changed to "not enough can be removed".
- **S2 fixed.** `failedTaskText` now returns "did not save a new draft" for `too_many_versions`, and the frontend test asserts it.
- **Tests.** `test_tender_caps_t253.py` and `test_tender_draft.py` gave 77 passed on my own Postgres on port 5443, now torn down. I did not run the frontend vitest because `node_modules` was absent.
- **Remaining nit (optional).** `search_evidence` runs before the room check. It is a local DB query with no model cost, so the order only costs a wasted query.
