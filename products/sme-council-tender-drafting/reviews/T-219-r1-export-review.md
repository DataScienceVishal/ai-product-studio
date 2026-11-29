# Review: p/sme-council-tender-drafting/T-219-r1-export

Reviewer, 2026-11-29. Diff `b933c6a..1cf1b7b` (eval/run.py, app/tender/llm.py, two test files, DESIGN.md, NEXT.md).

## Verdict: CHANGES

One blocking bug: the CLI `export-recorded` cannot run at all. Everything else checks out.

## Evidence

- Targeted tests, fresh DB `tender_rev_t219` (alembic upgrade head to 0019), venv `/tmp/claude-0/venv`, all `AZURE_OPENAI_*` unset:
  `tests/test_tender_eval.py tests/test_tender_ai.py`: **276 passed**, exit 0.
- Freeze gate from the product dir: `current_freeze_problems()` prints `[]`.
- `git merge-tree origin/main HEAD`: merges cleanly. main's partial `eval/results/R1.jsonl` (17 rows, no `elapsed_s`) still resumes, because resume reads only `row["item"]` (run.py:352).
- Reproduced the bug:
  ```
  >>> import eval.run as R; R.export_recorded(None, None)
  NameError name 'RECORDED_DIR' is not defined
  >>> hasattr(R, 'RECORDED_DIR')
  False
  ```

## Critical issues

1. **`eval/run.py:463`: `RECORDED_DIR` is never defined or imported in `eval/run.py`.**
   `main()` calls `export_recorded(sessions, tenant_id, replace=...)` with no `recorded_dir`, so line 463 raises `NameError` on every real run of `python -m eval.run export-recorded`. The `except ExportError` handler does not catch it, so the user gets a traceback. That is the whole point of change (1), and it fails right after R1.
   The tests miss it because every `export_recorded` test passes `tmp_path` explicitly, and `test_export_recorded_cli_guards` only covers the `--live` (exit 3) and remote-DB (exit 5) branches, which return before line 463.
   **Fix:** `from .seed import RECORDED_DIR` (seed.py:25 already defines the same path that `load_cache` reads), or define it from `PRODUCT`. Add a CLI happy-path test: seed a demo tenant, put cache rows, monkeypatch `R.RECORDED_DIR` to `tmp_path`, then assert `R.main(["export-recorded"]) == 0` and that the files exist. Also add an empty-cache CLI test that asserts exit 4.

## Checks that passed

- **Task derivation:** both `DRAFT_SPEC` and `SHORTEN_SPEC` have `name="draft"` (draft.py:57,68), and run_task looks up `recorded(spec.name, key)` (llm.py:210). So exporting shorten rows into `draft/` is correct. The three output models have disjoint top-level key sets, the code matches on the exact key set and then validates, and anything else raises. Those are the only four TaskSpecs in the app. It cannot misfile.
- **Write order and determinism:** all rows are classified, and the key is checked as sha256 hex, before anything is written. Output uses sorted keys, indent 2 and a trailing newline, and the test asserts identical bytes on a second export.
- **`--replace`:** it unlinks only `recorded_dir/*/*.json` files that this export did not plan to write. On main, `fixtures/recorded` is empty.
- **Local-DB guard and `--live` refusal:** both apply, through the shared `main()` path.
- **Round trip:** export, then `seed.load_cache` into a fresh tenant, gives identical rows. `ScriptedFakeAI.recorded_answer` reads the exported file.
- **Timing:** `elapsed_s` is a top-level key and `wall_seconds` is in the phase summary. score_e1..e4, score.py and sample.py read `item`, `result`, `draft` and other named keys only, never iterating a row's keys. Timing is never sent to the model.
- **NUL fix:**
  - `_clean_output` runs once, after validation and before `_cache_put` and the return.
  - The cache key is computed from the payload beforehand, so it is unchanged.
  - Revalidation after stripping is safe: the output models have no length or validator constraints.
  - The cache-hit path cannot contain NUL, because JSONB rejects it.
  - It does not change scored model behaviour: it is post-processing of a character Postgres cannot store. The completed E1-E4 live phases wrote their cache with no crash, so none of their scored rows held a NUL. Frozen config (prompts, efforts, caps, retrieval, chunking) is untouched, and the gate shows `[]`.

## Suggestions (non-blocking)

1. **Recorded-fixture path (`llm.py:213`):** it returns `model_validate(data)` without `_clean_output`. Exported fixtures are clean because they come from JSONB. But a hand-edited fixture holding `\u0000` would reach callers and crash the later drafts/claims write. Calling `_clean_output` there too would make the "one choke point" claim in the docstring true.
2. **NEXT.md:** about 700 lines of earlier STATUS blocks were deleted, including the R1 recipe ("reseed demo tenant first", "slice 1 recipe below") that the next R1 rerun needs. Git keeps them, but the handoff note should keep at least the run recipe. Put the new block on top and keep the older ones, as previous runs did.
3. **`test_scorers_ignore_the_extra_elapsed_field`:** it greps source text, which is brittle. Running `score_e1.main()` against a small results file whose rows have `elapsed_s` would test the behaviour.
4. **`test_nul_stripping_leaves_the_cache_key_alone`:** it compares a key with itself, so it proves nothing about stripping. The first NUL test already shows the key is stable, because the second call hits the cache. Drop this test or make it meaningful.
