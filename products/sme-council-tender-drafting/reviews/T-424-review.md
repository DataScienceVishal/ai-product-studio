# T-424 review: T-398c follow-ups (GAP-F5a, F1 timeout code, L2 ranking, temp files)

Branch `p/sme-council-tender-drafting/T-424`, head d2d14279, diffed with `git diff main...p/sme-council-tender-drafting/T-424`.

**Verdict: PASS**

## Summary

This branch changes tests and one frontend message mapping (7 files, +80/-8). All four T-398c follow-ups are closed, and I checked each one myself. The builder said item 2 (a timeout stored as `internal`) rested on a wrong premise. That claim holds. I checked it in the code and confirmed it with a mutation test.

## Evidence (run by the reviewer on this branch)

| Command | Result |
|---|---|
| `cd app/backend && .venv/bin/python -m pytest -p no:cacheprovider -W ignore -rA tests/test_tender_extract.py tests/test_tender_indic_evidence.py` | exit 0, **99 passed**; both new tests PASSED |
| Mutation: in a throwaway worktree, `except TimeoutError:` in `runner.py:152` changed to `except ZeroDivisionError:`, then the new test was run | **FAILS** with `AssertionError: ('failed', 'internal')`. The test catches the regression, so it is not vacuous. |
| `cd app/frontend && npx vitest run` | 12 files, **352 passed** |
| `npx tsc --noEmit -p .` | exit 0 |
| `cd app && NODE_PATH=$(npm root -g) bash scripts/e2e.sh` | exit 0, **19 `E2E PASS`**, 0 `E2E FAIL`, 0 `GAP` lines |
| Leftovers after e2e | no `/tmp/not-evidence.png`, `/tmp/empty-evidence.txt` or `tender-inputs-*` dirs; working tree clean |

I did not rerun the full backend suite. The builder reports 13597 passed, 0 failed. The backend diff adds only two tests and changes no product code.

## Item-by-item

1. **F1 timeout code (the builder's root-cause claim): confirmed.**
   - `app/tender/runner.py:152-154` already has `except TimeoutError:`, which stores `timeout`. `git log -S` puts it in fc7d6d98 (T-405), which is on main.
   - `llm.run_task` (`llm.py:244-246`) settles the budget and re-raises the exception unchanged. `extract.py:371-373` resets the pack and re-raises. So a plain `TimeoutError` reaches `run_one` unwrapped.
   - `tender.tsx:176,182` maps `timeout` to "took too long to answer".
   - The new pytest uses the real extract handler through `run_one`. The mutation above shows it would catch a regression.
   - The e2e test now asserts three things:
     - the banner contains "took too long to answer";
     - the banner does not contain "something went wrong on our side";
     - every failed task has `error_code === "timeout"`, guarded by `failed.length >= 1`, so `every` cannot pass on an empty list.
   - The old `/did not finish/` match was ambiguous, as the builder says.
2. **GAP-F5a mapping (`api.ts:51-57`): correct for every case the API can produce today.**
   - The regex is anchored at both ends (`^...$`), so it does not touch `Field required`, the server's `... is too long (at most N characters).` sentences (those end in `.` and return early at line 49), or `String should have at most N characters`.
   - For N=1 the message is "<Label> can't be empty.". For N>1 it is "<Label> is too short (at least N characters)." The plural is always right because N>1.
   - With no label, the subject is "This field".
   - Every `min_length` in the API is on a string (`routes/auth.py`, `routes/tender.py`, `team.py`; for example the token fields, min 20). They all hit the `String` branch.
   - In e2e, the whitespace-title case is now two hard assertions: no raw validator text, and the exact text "Pack title can't be empty.".
3. **L2 one-tenant ranking test: adequate, and it does what the T-398c review asked.**
   - All three scripts are uploaded to one tenant. For each query, the top hit must be its own document, and its own document must appear only at position 0.
   - Search that ignored relevance and returned documents in upload order would fail the Tamil and Urdu queries, so this test has real discriminating power. The old single-document-per-tenant test had none.
4. **Temp files (`tender_inputs.cjs`):** the test now uses `fs.mkdtempSync` under `E2E_FIXTURES`, which is `$logs/fixtures`, a per-run `mktemp -d` directory. The `os.tmpdir()` fallback is only for running the script outside e2e.sh. The directory is removed in a `finally`, and the run left no leftovers. The unused `fx` is gone.
5. **TESTPLAN.md:** the F5 row and section 6 are updated accurately.

## Critical issues

None.

## Suggestions (non-blocking)

- **S1: `api.ts:52`. The List/Value/Set/Tuple alternatives can never match real pydantic text.**
  - Pydantic v2 writes collection too-short errors as `List should have at least 2 items after validation, not 0`. I checked this in the venv. The trailing `after validation, not N` breaks the `$` anchor.
  - The vitest case `"List should have at least 1 item"` tests a message the server never sends.
  - It is harmless today, because no list field has `min_length`. Either drop those alternatives or allow the suffix, for example `(?: after validation, not \d+)?`.
  - A sturdier fix would match the existing `string_too_long` handling in `app/errors.py:92-93`. Map `string_too_short`/`too_short` on the server using `ctx["min_length"]`, so the client does not regex English validator text that can change between pydantic versions.
- **S2: `tender_inputs.cjs:25-95`.** The body of the new `try { ... } finally` is not re-indented, so the block edge is easy to miss. This is cosmetic.
- **S3:** The L2 scripts share no tokens, so the test proves "matching versus non-matching" rather than ranking within one script. A second Hindi document that is weakly relevant would test ranking order too. This is optional and beyond what T-398c asked.
- **S4:** The builder's own caveat stands. A provider that wraps its timeout in another exception type would still map to `internal`. The Azure adapter raises `AIUnavailable` (`ai_unavailable`, also shown as "took too long"), so nothing needs doing now.

## Security / performance

There are no new endpoints and no change to the data path. The client-side mapping builds its message from a fixed label table (`fieldLabel` own-keys only) and a digit capture, and React escapes the output. Nothing in this change raises an injection or XSS concern, and nothing has a performance impact.
