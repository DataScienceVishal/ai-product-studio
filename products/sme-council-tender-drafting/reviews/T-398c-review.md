# Review: p/sme-council-tender-drafting/T-398c (T-398 slice 3 + T-423)

Reviewer: reviewer agent, 2026-12-12. Diff: `git diff main...p/sme-council-tender-drafting/T-398c` (8 files, +282/-9). Test-only work plus docs; no product code under `backend/app` or `frontend/src` changed.

## Verdict: CHANGES (one small fix, all else good)

The tests are sound, assert the TESTPLAN behaviour, and pass. One blocking item: the F1 test hook's flag file defaults to a fixed name in the shared, world-writable system temp directory, and `e2e.sh` does not override it. Fix is two lines.

## Evidence

| Command | Result |
|---|---|
| `cd app/backend && .venv/bin/python -m pytest -q tests/test_tender_parse_broker.py tests/test_tender_indic_evidence.py -rA` | exit 0; all PASSED incl. 6 `test_indic_evidence_is_accepted_and_searchable[...]`; 5 SKIPPED (need root/setpriv, pre-existing) |
| `pytest -k saturated_broker` run 5 times in a row | `0 0 0 0 0` (no flake in the T-423 thread assertion) |
| `cd app && NODE_PATH=$(npm root -g) bash scripts/e2e.sh` | EXIT 0; 19 `E2E PASS` lines, 0 FAIL; new: `tender bad input (F5)`, `tender session revoked in another tab (U5)`, `tender AI timeout in the worker (F1)`. Output contains `GAP-F5a: whitespace pack title shows raw validator text: "Pack title: String should have at least 1 character"` |
| `grep` for `e2e_app` / `FlakyScriptedAI` / `E2E_AI_FAIL` outside `tests/e2e/` | only `scripts/e2e.sh:39` (uvicorn launch). `app/Dockerfile:20-22` copies only `backend/app`, `migrations`, `alembic.ini`; `tests/` is never in the image |
| `ls /tmp/e2e_ai_fail` after the run | absent (the `finally` cleanup worked) |

Full backend suite was not re-run (budget); the build note claims 13595 passed.

## Critical issues

1. **Flag file in a shared, world-writable path** — `app/tests/e2e/e2e_app.py:14` and `app/tests/e2e/tender_inputs.cjs:9` default to `<tmpdir>/e2e_ai_fail` (`/tmp/e2e_ai_fail`); `scripts/e2e.sh:35-39` and `:70-72` do not set `E2E_AI_FAIL_FLAG`.
   - Why it matters: the hook never reaches production (good), but (a) any other process or user on the host can create `/tmp/e2e_ai_fail` and silently make every AI call in any e2e server fail; (b) if the node scenario is SIGKILLed between `writeFileSync` (`tender_inputs.cjs:137`) and its `finally` (`:163`), the stale flag survives and the *next* e2e run fails in `tender_flow.cjs` (which runs before `tender_inputs` and never clears the flag), with a confusing failure far from its cause; (c) overlapping runs on one host would interfere with each other.
   - Fix: in `e2e.sh`, set `ai_fail_flag="$logs/ai_fail"` (the per-run `mktemp -d` dir), pass `E2E_AI_FAIL_FLAG="$ai_fail_flag"` to the uvicorn command and to every `node` scenario, and add `rm -f "$ai_fail_flag"` to `cleanup()`. Optionally make the hook refuse to start without the env var (drop the `/tmp` default) so it can only be armed by a per-run path.

## Suggestions (non-blocking)

- **GAP-F5a is soft-logged only** (`tender_inputs.cjs:53-54`). That is the honest choice and it is written in TESTPLAN, NEXT-T-398.md and the build note, so it is not hidden. But it is not on `state/BOARD.md` or `state/HURDLES.md` (grep finds nothing), so it can be forgotten. Add a board task "map whitespace-title 422 to plain words in `api.ts`, then make the GAP-F5a line an assertion". Same for the F1 note (plain `TimeoutError` maps to code `internal`, so the reader sees "something went wrong on our side", not "took too long").
- **L2 search check is weak**: each parametrised case has a fresh tenant with exactly one document, so `res[0]["document"] == name` (`test_tender_indic_evidence.py:47`) cannot fail on ranking. Uploading all three scripts into one tenant and checking that each query returns only its own script would prove "search in each script" more strongly.
- **U5 `/api/auth/me` 401** (`tender_inputs.cjs:119`) may pass because the client dropped its cookie after the redirect, not because the server revoked the session. Checking a request that replays the original cookie value would pin server-side revocation. The TESTPLAN "form content kept or user told" is met by the "Your session ended" message only loosely; the message does not say the half-filled form is lost.
- **Fixed temp file names** `not-evidence.png` / `empty-evidence.txt` in `os.tmpdir()` (`tender_inputs.cjs:71,81`): use `E2E_FIXTURES` or `fs.mkdtempSync` instead, and they are never removed.
- `const fx` at `tender_inputs.cjs:124` is unused.
- The empty-title click at `:48` has no direct assertion; it is covered only by the pack count at `:55`. Fine, but a comment saying so would help.
- TESTPLAN section 6 still carries the T-398b line listing F1, F5, L2, L3, U5 as HUNT-RUN; it is history, but readers may misread it. Consider "(since closed in T-398c)".

## What is good

- T-423: the thread now captures and asserts the slot holder's reply after `join()`, so a dropped first request can no longer pass. Stable across 5 runs.
- F1 asserts the full TESTPLAN expectation: failed task, friendly banner with a way forward, no raw code, no requirements left behind, tender document kept, retry with the same button succeeds and the banner clears.
- F5 bypasses the browser limits with direct API calls and asserts the field name, the limit and that nothing was stored; the 375px no-sideways-scroll check is real.
- The hook lives under `tests/e2e/`, overrides only `complete`, which is the single AI entry point (`backend/app/tender/llm.py:233`), and is not in the Docker image.

## Fix applied (Studio Lead, run 74ca, 2026-12-12)
- Top issue fixed: E2E_AI_FAIL_FLAG no longer has a shared default. e2e.sh exports `$logs/ai_fail`, removes it at start and in cleanup(); e2e_app.py turns the hook off when the variable is unset; tender_inputs.cjs refuses to run without it.
- Evidence: `bash scripts/e2e.sh` exit 0, 19 "E2E PASS", 0 FAIL (GAP-F5a logged); flag file absent from the log dir after the run.
- GAP-F5a and the weak L2 ranking check go to board task T-424.

## Re-check 1 (reviewer, commit ab639b9f, static review only)

**Verdict: PASS**

Evidence:
- `app/scripts/e2e.sh:10-11` exports `E2E_AI_FAIL_FLAG="$logs/ai_fail"` and `rm -f`s it before any server starts. `$logs` is `mktemp -d` unless `E2E_LOG_DIR` is set, so the path is private to the run. The export comes before the uvicorn launch (around line 40) and the `node` scenario calls (lines 70-78), so both processes inherit it. `cleanup()` (line 45) removes it, and `trap cleanup EXIT` (line 53) runs it on every exit path once the servers are up.
- `app/tests/e2e/e2e_app.py:13-19`: no default path. `FLAG` is `None` when the variable is unset or empty, and `complete()` checks `FLAG is not None` first, so the hook is off.
- `app/tests/e2e/tender_inputs.cjs:9-10`: throws at load time if the variable is unset. There is no `os.tmpdir()` fallback.
- `grep -rn "e2e_ai_fail\|E2E_AI_FAIL"` across `app/` finds no shared `/tmp` default left.
- `bash -n scripts/e2e.sh`, `node --check tests/e2e/tender_inputs.cjs` and `ast.parse(e2e_app.py)` all pass. The Studio Lead's run on this tree reports exit 0, 19 PASS, 0 FAIL. I did not re-run it, as instructed.

Still open (minor, already listed above): fixed names `not-evidence.png` and `empty-evidence.txt` in `os.tmpdir()`, and the unused `fx`. Neither blocks the merge.
