# Review: T-416 / T-417 (branch p/sme-council-tender-drafting/T-416)

- Reviewer: reviewer agent, 2026-12-12
- Commit reviewed: `22a203ba` (merge of origin/main into the branch). The diff against origin/main is the same as at the builder's `5a511036`: `git diff 5a511036 22a203ba` on the four changed code files is empty.
- Diff: `git diff origin/main...HEAD`: 6 files, +64/-4 (api.ts, api.test.ts, errors.py, test_field_labels_t417.py, plus the build and NEXT notes)

## Verdict: CHANGES

T-416 is correct and its test is good. T-417's parity test can miss drift: an entry the frontend adds with a quoted key or single quotes is skipped without any error, and the test still passes. A dotted key such as `"items.0.text"` has to be quoted in TypeScript, so this is a likely way the lists will drift in future. The fix is about three lines in the test.

## Summary

**T-416 (api.ts).** The new `asObject()` turns a parsed error body that is `null`, a number or a string into `{}`. It is applied in all three helpers (`api`, `apiJsonDownload`, `apiDownload`). Before this change, `data.error` on `null` threw a TypeError:
- In `apiDownload` and `apiJsonDownload`, the outer catch reported that TypeError as `ApiError(0, "network")`.
- In `api()`, which has no outer catch, it escaped as a raw TypeError.

Now each case gives `ApiError(status, "error", "Something went wrong.")`. Other behaviour is unchanged:
- Valid object bodies pass through as before.
- An array body is an object, so `.error` is undefined and the generic message is used. This was also safe before.
- The session-end check (`endSessionIfSignedOut`) still gets `data.error`, and no session-end event fires on a non-object body, which the test asserts.
- The success path of `apiJsonDownload` still uses `JSON.parse(text)` with no `asObject`. That is right: a 200 export body is returned as-is.

**T-417 (errors.py).** It adds email, password, text, word_limit and name. Each new label is exactly what the old humanize fallback already produced ("Email", "Password", "Text", "Word limit", "Name"), so backend messages do not change. Backend and frontend now hold the same 9 entries.

**Security.** No new inputs or endpoints. `asObject` returns `any`, which is the same looseness as before. Error messages are still the server's own strings, rendered as text. No concerns.

## Evidence

All commands were run on HEAD `22a203ba` unless noted.

| Check | Command | Result |
|---|---|---|
| Frontend tests | `cd app/frontend && npm ci && npx vitest run` | 12 files, 351 tests passed |
| Types | `npx tsc --noEmit` | exit 0 |
| Backend: new test and tests that touch errors.py | `pytest -q -rfE` on test_field_labels_t417, test_tender_t397, test_hardening, test_t87_leftovers, test_account_export_stream_t401, test_tender_t199, test_tender_ingest, test_tender_ai, test_tender_eval, test_billing, test_ai, test_tender_model, test_team, test_ratelimit_redis | exit 0, 939 passed, 0 F/E. The `-q` summary line is not printed in this setup, so the count comes from the progress dots. |
| T-416 test catches a regression | Changed `asObject` to `return value;` and ran `npx vitest run src/api.test.ts` | 1 failed (the T-416 test), 51 passed. File restored afterwards. |
| Parity: frontend has an extra key | Added `phone: "Phone"` to the frontend | FAILED (correct) |
| Parity: frontend label changed | Changed to `q: "Find"` | FAILED (correct) |
| Parity: backend has an extra key | Added `"phone": "Phone"` to errors.py | FAILED (correct) |
| Parity: frontend has an extra key in another quote style | Added `phone: 'Phone', "vat_number": "VAT number"` | **PASSED (drift missed)** |

All the edits above were reverted. `git status` is clean.

## Critical issues

1. **The parity test skips entries it cannot parse, so it misses drift.** This is in `app/backend/tests/test_field_labels_t417.py:15`.
   - The pattern `(\w+)\s*:\s*"([^"]*)"` only matches keys that are bare words and values in double quotes. Any other entry inside the `FIELD_LABELS` block is skipped without an error.
   - Entries that would be skipped include:
     - a quoted key, which a dotted path like `"items.0.text"` must use;
     - a single-quoted value;
     - a template literal;
     - a value that contains an escaped `\"`.
   - The `len(front) >= 5` guard does not catch one missing entry.
   - Why it matters: catching drift in both directions is the whole point of T-417. As written, the frontend can gain a label the backend lacks and CI stays green.
   - Fix: make the parse complete or fail.
     - Accept quoted or bare keys and either quote style for values, for example `r'''["']?([\w.]+)["']?\s*:\s*(["'])((?:\\.|(?!\2).)*)\2'''`.
     - Then require that the block's entry count matches what was parsed, for example `assert len(pairs) == len([p for p in re.split(r",\s*", block.strip()) if p.strip()])`. A simpler alternative: remove every matched pair from the block and assert that only commas and whitespace are left.
     - Add a self-test for the parser on a fixed sample string with a quoted dotted key, so the parser itself cannot quietly regress.

## Suggestions (non-blocking)

- `api.ts:21` still says "mirrors FIELD_LABELS in backend/app/errors.py". Add "(checked by backend/tests/test_field_labels_t417.py)" so frontend editors know a test enforces it.
- The block regex `\{(.*?)\};` ends at the first `};`. That is fine today. A value containing `};` would cut the block short, but the completeness check above would then fail loudly instead of passing.
- `asObject(): any` could return `Record<string, any>` for a little more type safety. This is minor.
- Builder notes: the full backend pytest summary line was not printed. The lead's full-suite run should confirm the count.

## Re-check 1 (commit ab160589): PASS

The critical issue is fixed. In `tests/test_field_labels_t417.py`, the parser now:
- accepts bare, double-quoted and single-quoted keys (including dotted keys and keys starting with `$`), and labels in either quote style;
- asserts that nothing but commas and whitespace is left after the parsed entries are removed;
- refuses duplicate keys;
- has parser self-tests: one that every entry form is read, and five that unparsed text (bare identifier, spread, comment, template literal, duplicate key) is refused.

The rest of the branch is unchanged since 22a203ba, apart from this review file.

**Evidence.** Each drift probe was applied to the working tree, the test was run with `pytest -q tests/test_field_labels_t417.py`, and the file was restored afterwards. `git status` is clean.

| Probe | Exit |
|---|---|
| clean tree | 0 |
| frontend gains `phone: 'Phone', "vat_number": "VAT number"` (my original probe) | 1 |
| frontend gains `"items.0.text": "Item text"` | 1 |
| frontend gains `phone: \`Phone\`` | 1 |
| frontend label changed (`q: "Find"`) | 1 |
| frontend key removed (`name`) | 1 |
| backend gains `"phone": "Phone"` | 1 |

Other checks:
- `pytest -q -rA tests/test_field_labels_t417.py`: 7 PASSED. Adding `tests/test_tender_t397.py` gives 14 PASSED, 0 FAILED.
- Frontend: `npx vitest run` gives 351 passed. `npx tsc --noEmit` exits 0.

**Remaining note (non-blocking).** A label that contains an escaped quote makes the test fail rather than parse. That is the safe direction. The `api.ts:21` comment suggestion from the first review still stands.
