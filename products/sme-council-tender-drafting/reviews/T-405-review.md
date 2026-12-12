# T-405 review: T-397 suggestions S-1 to S-4 and README test counts

Branch `p/sme-council-tender-drafting/T-405`, head `499c2244`, against `main` (`git diff main...FETCH_HEAD`, 10 files, +169/-14).
Reviewer: `reviewer` agent, 2026-12-11.

**Verdict: PASS**

## Summary

All four suggestions are done, and the tests check behaviour that matters. Two mutation checks show the new guard tests really catch the bugs they target.

- **S-1:** `failedTaskText` now uses the "took too long" wording only for `timeout` and `ai_unavailable`. `internal` gets "something went wrong on our side…". `run_one` stores a builtin `TimeoutError` as `timeout`. Every other crash still stores `internal`.
- **S-2:** `confirmAll` now guards with a `useRef` flag, and `finally` always resets it.
- **S-3/S-4:** `apiErrorMessage` puts the field label in front of raw validator text, and sentences the server has already finished pass through unchanged. The backend `field_label()` turns unknown field paths into readable labels, and the new `q` label reads "Search".
- **README:** the counts are true. See the evidence below.

## Evidence

| Check | Command (in a scratch worktree of `499c2244`) | Result |
|---|---|---|
| Frontend unit tests | `cd app/frontend && npx vitest run` | 12 files, **341 passed** (README says 341 in 12 files) |
| Type check | `npx tsc --noEmit -p .` | exit 0 |
| Runner and T-397 tests | `pytest tests/test_tender_ai.py tests/test_tender_t397.py` | **48 passed** |
| Other files touching validation and the runner | `pytest tests/test_auth.py tests/test_t87_leftovers.py tests/test_tender_ai_gate.py tests/test_tender_draft.py tests/test_tender_extract.py` | **175 passed** |
| Backend count in README | `pytest --collect-only -q`, per-file counts summed | **13657 collected** = 13561 + 65 + 31, which matches the README's "13561 passed, 65 skipped, 31 xfailed". The old "820 passed" was out of date. |
| Full backend suite | `pytest -q` (local Postgres 16, frontend not built) | exit 0; outcome characters counted: **13560 passed, 66 skipped, 31 xfailed**. The one extra skip is `tests/test_spa.py:166` "frontend not built" (checked with `pytest tests/test_spa.py -rs`). With `npm run build` done, as in the maker's run, this gives the README's 13561 / 65 / 31. |
| Mutation: S-2 ref guard | swap `if (inFlight.current) return;` back to `if (confirming) return;` | "two clicks before React re-renders still send one request" **fails**. The test needs the ref. |
| Mutation: S-2 reset | remove `inFlight.current = false` from `finally` | "the guard resets after a failure" **fails**. |

## Correctness checks asked for

**Can catching TimeoutError misclassify other errors?** Barely, and never in a harmful way.
- On Python 3.12+ (the project requires 3.12 or later), builtin `TimeoutError` is the same class as `asyncio.TimeoutError`, `socket.timeout` and `concurrent.futures.TimeoutError`.
- It does not catch `httpx.TimeoutException`, `sqlalchemy.exc.TimeoutError` (`PoolTimeout`), psycopg errors or `redis.exceptions.TimeoutError`. None of these subclass the builtin, so those failures still store `internal`.
- The handler sits after `LeaseLost` and `AppError`, so those paths are unchanged.
- The model provider (`ai.py:523-531`) already turns httpx timeouts into `AIUnavailable`, which stores `ai_unavailable`. So in production the new branch mainly catches a raw socket or futures timeout. That could come from a non-AI dependency, and the user would then read "the AI service took too long". This is no worse than before, when every failure said that. See suggestion 1.

**Does the frontend still handle every code?**
- `timeout` and `ai_unavailable` go to the slow text.
- `internal` goes to the new text.
- Codes in `FAILED_REASON` keep their reasons.
- Any other code gets the generic text.
- Raw codes are never shown. The test checks `not.toContain("(internal)")`.

**Is the useRef guard always reset?**
- The flag is set before the `try`. Nothing between setting it and the `try` can throw: `setConfirming` and `setProblem` are state setters.
- `finally` resets the flag on success, on failure and on a throw from `errorText`.
- The mutation check above confirms the reset is tested.

**Does 422 labelling leak internal paths or odd text?**
- Numeric list positions are dropped, and a body-level error (`field: ""`) with raw text falls back to "Some fields need fixing.".
- The `json_invalid` sentence and the "X is too long (at most N characters)." rewrites pass through unchanged, as tested.
- Only names of request-model fields can appear, so no internal paths leak.
- One pre-existing oddity passes through untouched: custom `ValueError` validators reach the user as "Value error, Enter a valid email address." See suggestion 2.

## Critical issues

None.

## Suggestions (non-blocking)

1. **`runner.py:152` `timeout` is shown as an AI delay.** A builtin `TimeoutError` from a non-AI source would be shown as "the AI service took too long".
   - Option: keep `except TimeoutError` but log `type(error).__name__`, so support can tell the two apart.
   - Option: only map a `TimeoutError` raised by the provider call.
   - Low priority, because the provider already wraps its own timeouts.
2. **`errors.py:77-93` "Value error, " prefix.** Pydantic adds "Value error, " to the messages of `ValueError` validators (`routes/auth.py` `_email`, `_company`; `textsafe._check`).
   - This is pre-existing and not introduced here. But the S-3 goal is plain messages, and these finished sentences pass through with the prefix.
   - Fix: strip it in the handler when `e["type"] == "value_error"`, for example `problem = str((e.get("ctx") or {}).get("error") or problem)`, and add a test on a bad sign-up email.
3. **`api.ts:27` prototype keys.** `FIELD_LABELS[field]` reads the prototype chain. A field named `constructor` or `toString` would return a function, and `label.toLowerCase()` would then throw inside the error handler.
   - It is not reachable today: no request model has such a field, and no model uses `extra="forbid"`, which would echo client keys.
   - Use `Object.hasOwn(FIELD_LABELS, field)` or a `Map` to make it impossible.
4. **`errors.py:44-58` / `api.ts:26-36` singularising.** Stripping a final "s" gives "Statu" for `status.0` and "Addresse line" for `addresses.0.line`. No current list field hits this (probed with `field_label`), so it is cosmetic. Add labels when such fields appear.
5. **Two label maps.** The backend and frontend `FIELD_LABELS` and humanisers are duplicated and already differ: the frontend adds `email`, `password`, `text`, `word_limit` and `name`, and returns `""` instead of "This field" for an empty path. The comment says one "mirrors" the other. Either say they differ on purpose, or keep the labels in one place (the backend could send `label` in each `fields` entry).
6. **`api.ts:45` label-already-present check.** `problem.toLowerCase().includes(label.toLowerCase())` skips the prefix when the label appears anywhere in the problem text. A short label such as "Text" or "Name" could match by chance. This is harmless today because all raw pydantic messages are generic.

## Maintainability

The diff is small and focused. Comments explain the non-obvious parts: why the ref is used, why the `TimeoutError` class is the same as asyncio's on 3.11+, and when sentences pass through. The tests check what users see, request counts and stored codes. The maker's note is accurate.
