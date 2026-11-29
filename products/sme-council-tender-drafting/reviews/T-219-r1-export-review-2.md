# Review round 2: p/sme-council-tender-drafting/T-219-r1-export

Reviewer, 2026-11-29. Fix round `7ab3bcd..1656344`: one import in `eval/run.py`, one line in `app/tender/llm.py`, tests in `test_tender_eval.py` and `test_tender_ai.py`, and NEXT.md history restored. The round 1 review is `reviews/T-219-r1-export-review.md`.

## Verdict: PASS

The blocking item is fixed. `python -m eval.run export-recorded` now runs end to end as a real subprocess. All four suggestions were handled. Each new test fails when its fix is reverted. The frozen config is unchanged, and the merged tree passes the full suite.

## Evidence

All checks ran in scratch worktrees under `/tmp/claude-0/` with venv `/tmp/claude-0/venv`, all `AZURE_OPENAI_*` variables unset, and no live model calls.

### Blocking item: `RECORDED_DIR`

- `eval/run.py:27` now has `from .seed import RECORDED_DIR`. That is the same path `seed.load_cache` reads (seed.py:25).
- `export_recorded` reads it when called (`run.py:464`, `RECORDED_DIR if recorded_dir is None`), not as a default argument fixed when the function is defined. So the test's monkeypatch takes effect.
- **CLI run as a real subprocess.** Set-up: fresh database `rev_t219_r2_e2e`, `alembic upgrade head` (to 0019), demo tenant inserted, run `python -m eval.run export-recorded` from the product directory.
  - With an empty cache: exit **4**, message `ai_cache is empty for the demo tenant: nothing to export`.
  - After inserting three ai_cache rows (extract, draft, claimcheck): exit **0**, `{"counts": {"claimcheck": 1, "draft": 1, "extract": 1}, "written": 3, "removed": 0}`. The three files landed in `app/backend/fixtures/recorded/{extract,draft,claimcheck}/<key>.json`.
  - The files and the database were removed afterwards.

### The new tests fail without the fixes

Each fix was reverted in the scratch worktree, the test run, and the file restored with `git checkout`.

| Reverted | Test | Result |
|---|---|---|
| removed `from .seed import RECORDED_DIR` | `test_export_recorded_cli_happy_path_and_empty_cache` | FAIL: `AttributeError: <module 'eval.run'> has no attribute 'RECORDED_DIR'` |
| `llm.py:215` back to returning `model_validate(data)` without `_clean_output` | `test_a_recorded_fixture_with_a_nul_is_cleaned_too` | FAIL: `assert 'a\x00b' == 'ab'` |
| mutated `score_e1.main` to drop an item when a row has `elapsed_s` | `test_scorers_ignore_the_extra_elapsed_field` | FAIL: the score dicts differ |

### Suggestions from round 1

1. **Recorded-fixture NUL (`llm.py:215`):** done. It is inside the existing `try`, so a `ValidationError` raised when the output is revalidated still maps to `ai_invalid_output`. The docstring's "one choke point" claim is now true for live, cache-hit (JSONB cannot hold NUL) and recorded answers.
2. **NEXT.md history:** done. On the branch, NEXT.md is the new block, then `---`, then main's NEXT.md byte for byte (checked with `diff`). The R1 recipe and every earlier STATUS block are back.
3. **Behavioural scorer test:** done. It runs `score_e1.main()` on the first two real E1 rows, once with `elapsed_s` and once without, and asserts identical score JSON. It writes only under `tmp_path`, because `RESULTS` is monkeypatched. The real `E1.score.json` was untouched: the worktree was clean after the suite.
4. **Self-comparing cache-key test:** removed. It was replaced by the recorded-fixture NUL test above.

### Frozen config

- The diff touches no prompt, effort, cap, retrieval or chunking file.
- `eval.run.current_freeze_problems()` returns `[]` on both the branch and the merged tree.

### Merge into origin/main (6f15d3b)

- **Not a clean auto-merge:** there is a single text conflict, in `products/sme-council-tender-drafting/NEXT.md`.
- **Why:** both sides added the same "T-219 L3, run ef0e" STATUS block at the top, and the branch also put its own block above it.
- **Fix:** the branch side is a strict superset of main's file. Resolve with `git checkout --theirs products/sme-council-tender-drafting/NEXT.md`, which loses nothing.
- No code file conflicts. main's new files since the merge base (R1 partial results and ledger, E2 qa sheet) come through unchanged.

### Full suite on the merged tree

- Setup: origin/main plus this branch, NEXT.md resolved as above. The conftest made a fresh per-run Postgres database and dropped it afterwards.
- Result: **1507 passed, 1 skipped, 0 failed** in 310 s, exit 0. That is the previous 1506 plus one net new test.
- The skip is `test_spa.py:166`, "frontend not built", which is expected.
- Targeted files (`test_tender_eval.py` and `test_tender_ai.py`): 277 passed.

## Critical issues

None.

## Suggestions (non-blocking)

1. **Resolve the NEXT.md conflict on merge as described above.** Do not hand-merge it, or the T-219 L3 block can end up duplicated.
2. **Scorer test coverage:** `test_scorers_ignore_the_extra_elapsed_field` covers `score_e1` only. score_e2..e4 read rows the same way, by named keys, which I checked in round 1. Running the same with/without check over `score_e2` to `score_e4` would make the R2 timing change fully regression-proof. It is low priority.
3. **Real fixtures directory:** the subprocess CLI writes into `app/backend/fixtures/recorded` in the checkout it runs from. When R1 is re-run and exported, commit only the intended fixtures, and use `--replace` deliberately.
