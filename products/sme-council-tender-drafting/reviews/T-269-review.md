# Review: p/sme-council-tender-drafting/T-269 (81573555)

Reviewer, 2026-11-30. Diff: `git diff origin/main...HEAD`, 3 files, +18/-15.

**Verdict: PASS**

## Summary

T-269 closes the five non-blocking suggestions from `reviews/T-266-review.md`. The changes are hygiene only and do not
change app behaviour.

| Nit | Status | Evidence |
|---|---|---|
| 1. Orphaned comment above `_cache_get` (llm.py:167-168) | Deleted | The code it described (l.255 `safe_loc`, plus a stateless re-ask that does not repeat the previous answer) is unchanged and matches what the comment said. Deleting the comment was one of the two fixes the review offered. |
| 2. Race test covered only pack deletes | Parametrised on `pack` / `document` | test_tender_t266.py:85. The document case uses `document_id=doc_id` and `delete_row(db, SourceDocument)`. |
| 3. Direct assignment to `llm.pg_insert`, Timer never joined | `monkeypatch.setattr`; `finally` sets the release event and joins the timer (5 s) and the deleter (15 s) | The test cleans up even when `_put` raises. |
| 4. Import order in maintenance.py | `logging` now comes before `sys` | Import order only. |
| 5. llm.py docstring line was 155 characters | Wrapped | Docstring only. |

**No behaviour change:** the only edits in `app/` are one comment, one docstring and one import line. I filtered
`git diff origin/main...HEAD -- app` to code lines that are not comments: what is left is the moved `import sys` and the
wrapped docstring.

## Test evidence

- I ran the full backend suite on 81573555 in `/tmp/claude-0/v269`, using `pytest -o addopts= -q`:
  **2504 passed, 1 skipped, 2 xfailed, 0 failed** (486 s). This matches the builder's report.
- **Flakiness:** I ran the parametrised race test 5 times in a row. It passed 2/2 every time, in about 3 s per run.
- **Mutant check:** in a scratch copy of the backend (the worktree was not touched), I removed only
  `.with_for_update(read=True, key_share=True)` from `_cache_put`. Both parameters then failed, 3 runs out of 3. So the
  new document case tests the lock's behaviour, not just the SQL text.
- No new skips. No skip or xfail markers were added.

## Critical issues

None.

## Suggestions (non-blocking)

1. In `deleter()`, an exception inside the thread (for example, `put_has_lock.wait` timing out) is not re-raised in
   the main thread. It shows up only indirectly, as `assert delete_done.is_set()`. That assert still fails correctly,
   but if the thread's exception were captured and re-raised, a failure would be easier to diagnose.
2. The reason for `safe_loc` is now recorded only in the T-266 review: model-chosen dict keys could carry injected
   text outside the DATA block. A one-line comment at llm.py:255 would keep that reason next to the code. This is
   optional.
