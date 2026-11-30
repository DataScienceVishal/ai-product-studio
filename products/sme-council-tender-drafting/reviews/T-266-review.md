PASS

# Review: p/sme-council-tender-drafting/T-266 (head 9aede361) vs origin/main

Reviewer run, 2026-11-30. I used a clean worktree at the branch head and a second worktree at origin/main, with the new
test file copied in and one mutant applied, to show that the new tests catch the old behaviour.

## Summary

T-266 closes T-265 review suggestions 1 to 4 and drops the `_safe_loc` alias. 5 files changed, +210/-14.

- **Lock:** `_cache_put` locks the pack row and the document row with `FOR KEY SHARE`.
- **Deleted documents:** extract passes `document_id`, so no cache row is written for a tender document deleted while
  the model was running.
- **Maintenance crashes:** `maintenance.main()` logs a crash through the redacting logger and exits with code 1.
- **Tests:** a handler test checks that `pack_id` is forwarded, and the alias is gone.

The lock is correct and I found no deadlock path. Tenant isolation is unchanged. The race test was stable in 6 out of 6
runs. No blocking issues.

## Item-by-item

| Item | Verdict | Evidence |
|---|---|---|
| S1: race lock in `_cache_put` | PASS | llm.py:193-196. See "Lock semantics" below. test_tender_t266.py:67 checks that both existence queries end in `FOR KEY SHARE`. The two-session race test (l.84) passes on the branch. **Mutant check:** I removed only `.with_for_update(...)` from the branch's llm.py. The race test then failed 3 out of 3 times with `assert 1 == 0`, which is the orphan row. So the test checks behaviour, not just the SQL text. |
| S2: no cache row when the tender document was deleted mid-call | PASS | `extract.py:417-419` passes `document_id=doc_id`, and llm.py checks `SourceDocument` with the same tenant scope and lock. In test l.118, the document is deleted during the provider call. The caller still gets its answer and no row is written. Test l.137 checks that every extract call passes a UUID `document_id`. Draft and claimcheck pass only `pack_id`, which is correct: their input is not tied to one tender document. |
| S3: `maintenance.main()` crash is redacted and exits non-zero | PASS | maintenance.py:154-156: `except Exception: log.exception(...); sys.exit(1)`, with `dispose()` still in `finally`. `SystemExit` from argparse and `KeyboardInterrupt` are not caught, which is right. Test l.147 raises with `SECRET` in the message and asserts exit code 1, the "maintenance failed" line, and no secret in stdout or stderr. The t265 test was updated to expect `SystemExit`. |
| S4: handlers forward `pack_id` | PASS | Test l.177 spies on `run_task` in extract, draft and claimcheck and runs all three through the real job runner. As expected, it also passes on origin/main, because it guards behaviour that already worked against future regressions. |
| S5: drop the `_safe_loc` alias | PASS | llm.py:258 uses `safe_loc` directly. No other references remain (`grep -rn _safe_loc app tests`). |

## Lock semantics (checked against the code paths)

- **The delete commits first.** Both delete paths run `DELETE` on the row under READ COMMITTED: `delete_pack` through
  `_lock_pack` (FOR UPDATE) and then `delete_row`, and the tender branch of `delete_document` through `delete_row`.
  - If the delete committed before the put's SELECT, the row is not visible. The put gets None and writes nothing.
  - If the delete has not committed yet, the SELECT waits for the delete's row lock and then re-checks the row. The row
    is gone, so the put gets None and writes nothing.
- **The put locks first.** `FOR KEY SHARE` conflicts with the `FOR UPDATE` lock that `DELETE` takes, and with the
  explicit FOR UPDATE in `_lock_pack`. So the delete waits until the put commits.
  - In `delete_row`, `db.delete(row)` is flushed by autoflush before the ORM-enabled `delete(AICache)` runs.
  - The cache DELETE is a new statement under READ COMMITTED, so it takes a fresh snapshot and sees the put's committed
    row. The race test shows exactly this.
- **`FOR KEY SHARE` is the right strength.** It does not conflict with `FOR NO KEY UPDATE`, which is what the plain
  `UPDATE tender_packs SET status=...` writes take, nor with the FOR SHARE reads in draft and claimcheck. So it does
  not slow down the status updates on the hot path.
  - It does briefly serialise with `_lock_pack` callers (sign-off, reopen, delete). That is harmless: the put
    transaction is one SELECT, one INSERT and one commit, and it runs in its own `sessions()` session.
- **Deadlock check:**
  - The tender models have no ORM `relationship` cascades. Child rows are removed by database-level `ON DELETE CASCADE`.
  - Pack delete locks in this order: pack row, then documents through the cascade. The put locks pack, then document,
    which is the same order.
  - Deleting a document does not lock its parent pack (a delete on the child side of a foreign key takes no parent lock).
  - The insert into `ai_cache` takes KEY SHARE on `tenants`. That conflicts only with deleting a tenant, which is
    already a separate flow.
  - No lock cycle.
- **Self-block check.** The extract, draft and claimcheck handlers end their read sessions with `db.rollback()` before
  calling `run_task`. Their pack locks (`extract.py:426`, `draft.py:491`, `claimcheck.py:1491`) are taken after
  `run_task` returns. So no worker keeps a FOR UPDATE on the pack open in another session while `_cache_put` waits.
  This means there is no deadlock across two sessions in the same thread that Postgres would fail to detect.

## Tenant isolation

Both existence checks filter on `tenant_id` and the id. Another tenant's `pack_id` or `document_id` gives None, so
nothing is written. Nothing is leaked either: `_cache_put` returns nothing. The delete paths still use `get_scoped`.
There are no new endpoints or input surfaces.

## Test runs (mine, clean worktree)

- New and updated files (`test_tender_t266.py`, `test_tender_t265.py`): all pass (10 tests).
- Race test (`-k commits_first`), 6 consecutive runs: **6/6 passed**, 1.7 to 1.9 s each. It is not flaky in practice:
  - the deleter thread waits on an Event that is set only once the lock is held;
  - the 1.0 s Timer just keeps the put's transaction open;
  - every wait has a timeout (10 s or 15 s), so a regression fails instead of hanging.
- Full backend suite (`pytest -o addopts= -q -p no:cacheprovider`, database `rv266full`), exit 0:
  **2503 passed, 1 skipped, 2 xfailed** in 7m47s.
- New tests on origin/main: **6 failed, 1 passed**. S4 passes, as expected for a regression guard. Failing:
  - `test_s1_existence_checks_lock…`
  - `test_s1_a_delete_that_commits_first…`
  - `test_s2_no_cache_row…`
  - `test_s2_extract_passes_the_document_id`
  - `test_s3_a_crash…`
  - `test_s5_the_safe_loc_alias_is_gone`

## Critical issues

None.

## Suggestions (non-blocking)

1. **Orphaned comment.** llm.py:167-168, "Error locations go outside the DATA block…", used to sit on top of the
   `_safe_loc` alias. It now sits above `_cache_get`, which it does not describe. Move it next to the repair prompt
   (l.258) or delete it.
2. **The race test covers only pack deletes.** test l.84 exercises the two-session ordering only for a pack delete. The
   tender-document delete path has the same lock semantics, but its only test is the sequential one (l.118). A
   parametrised version of the race test with `document_id` and `delete_row(db, doc)` would lock that path in too.
3. **Race test hygiene.** It patches `llm.pg_insert` by assigning to it directly instead of using `monkeypatch`, and it
   never joins the Timer thread. Both are cleaned up today, by the `finally` block and by the timer expiring. Using
   `monkeypatch.setattr` and `timer.join()` would be more robust if the test grows.
4. **Nits.**
   - maintenance.py:30: `import sys` sits between `json` and `logging`, out of alphabetical order.
   - llm.py:208: the new docstring line is 155 characters long. Wrap it like the lines around it.

## Verdict

**PASS.** Mergeable once it is green on main.
