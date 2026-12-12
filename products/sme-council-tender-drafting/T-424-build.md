# T-424 build note

Branch `p/sme-council-tender-drafting/T-424`. Test and e2e hygiene from the T-398c review. No merge to main.

## What changed
1. GAP-F5a: `app/frontend/src/api.ts` `problemText` maps any validator min-length text ("String/List should have at least N character/item(s)") to plain English: N=1 gives "<Field label> can't be empty." (e.g. "Pack title can't be empty."), N>1 gives "<Label> is too short (at least N characters)." Vitest case added in `api.test.ts`. `tender_inputs.cjs` GAP-F5a console.log is now two hard assertions (no raw validator text, message is "Pack title can't be empty.").
2. F1: see root cause below. Added `test_a_timeout_from_the_ai_call_ends_as_code_timeout_not_internal` (`backend/tests/test_tender_extract.py`): real extract task through `runner.run_one` and `run_task`, provider raising `TimeoutError`, asserts task `failed` with `error_code == "timeout"`. The F1 e2e scenario now asserts the banner says "took too long to answer", does not say "something went wrong on our side", and that every failed task in `/status` has `error_code == "timeout"`.
3. L2: `test_each_script_ranks_its_own_document_first_in_one_tenant` uploads Hindi, Tamil and Urdu into one tenant; each query's top hit is its own document and it appears only at position 0.
4. `tender_inputs.cjs`: scratch files now live in `fs.mkdtempSync` under `E2E_FIXTURES` (or os.tmpdir()) and are removed in a `finally`. Unused `fx` removed.
5. TESTPLAN section 6: T-398b line says "(since closed in T-398c)"; GAP-F5a marked closed in F5 row and section 6.

## Root cause of item 2
Could not reproduce "stored as internal". On this tree a plain `TimeoutError` from `FlakyScriptedAI.complete` propagates unwrapped (`run_task` only settles the budget and re-raises; `extract_handler` resets pack status and re-raises) to `run_one`, whose `except TimeoutError` branch (added in T-405, commit fc7d6d98, before T-398c) stores `timeout`. Evidence: e2e api.log shows "ai task timed out" with that traceback, and the e2e database row is `extract | failed | timeout`. The frontend maps `timeout` to "the AI service took too long to answer". The T-398c note was a wrong inference: its e2e assertion only matched `/did not finish/`, which both the timeout and internal texts contain, so it could not tell them apart. No product-code change was needed; the fix is the tightened assertions plus the pytest above. If a different provider wrapped its timeout in another exception type, that would still map to `internal`; the Azure adapter already raises `AIUnavailable` (code `ai_unavailable`, also shown as "took too long").

## Verification (on the committed branch tree, Postgres 16 local)
- Backend: `cd app/backend && .venv/bin/python -m pytest -p no:cacheprovider --junitxml=junit.xml` : 13597 passed, 65 skipped, 31 xfailed, 0 failed (junit: tests=13693, failures=0, errors=0, skipped=96 incl. xfail).
- Frontend: `cd app/frontend && npx vitest run` : 12 files, 352 passed, 0 failed; `npx tsc --noEmit -p .` exit 0; `npm run build` ok.
- E2E: `cd app && NODE_PATH=$(npm root -g) bash scripts/e2e.sh` : exit 0, 19 `E2E PASS`, 0 `E2E FAIL`, 0 `GAP` lines. No leftover `not-evidence.png` / `empty-evidence.txt` after the run.
