# Review: p/sme-council-tender-drafting/T-397 (head e222161d)

**Verdict: PASS**

Scope: low bug-hunt fixes B-3, B-6, B-7, B-9, B-10, B-11, B-12 from `reviews/T-384-bughunt.md`. Diff `git diff origin/main...HEAD`: 13 files, +220/-20. Reviewer: `reviewer` agent, 2026-12-11.

## Evidence (re-run by the reviewer on e222161d)

- `pytest tests/test_tender_t397.py tests/test_tender_ingest.py tests/test_tender_docx_tables_t363.py`: all passed, 0 failures.
- A wider set: the 19 test files that mention `unsupported_type`, `image_only`, `fields`, `invalid_input`, `too long`, `.pdf`, `parse_upload` or `demo_seed`, plus `tests/test_auth.py`. Result: **877 tests, 0 failures, 0 errors** (junit summary, 153 s).
- I did not re-run the full 13.5k backend suite: `pytest-xdist` is not installed and a serial run takes too long. I rely on the maker's run for that (13484 passed, 0 failed).
- `npx vitest run`: **322 passed (322)**, 10 files.
- `npx tsc -b`: clean.

## Each bug against its fix

| Bug | Fixed? | Notes |
|---|---|---|
| B-3 | Yes | `failedTaskText` never shows a raw code. `internal`/`timeout`/`ai_unavailable` say "the AI service took too long". All other codes get the generic text. Codes stay in the API and logs. |
| B-6 | Yes | The `RequestValidationError` handler rewrites `string_too_long` as "Pack title is too long (at most 200 characters)." `errorText` and the auth forms now show field problems. Inputs have `maxLength` 200, which matches `PackIn` (`routes/tender.py:41-42`). |
| B-7 | Yes | `PackPageView` returns early with only the title, back link and alert when `pack.error && !p`. All hooks (`useLoad` x3, `usePackStatus`, `useState`) run before the early return, so the rules of hooks hold when the pack later loads. |
| B-9 | Yes | Duplicates are removed on the backend (same field and problem) and on the frontend (`Set`). Field `maxLength` 120 matches `auth.py:44`. The backend test checks that exactly one entry comes back. |
| B-10 | Yes (see S-2) | The `busy` prop disables the button after the first click. The `confirming` guard is redundant. |
| B-11 | Yes | `navigate("/login?reason=session-ended")`. **There is no redirect loop.** `SESSION_ENDED` fires only for a 401 `not_signed_in` on paths outside `AUTH_PATHS`, and `/api/auth/me` is in `AUTH_PATHS` (`api.ts:63`). So a fresh visitor's 401 from `/me` never sends them to the "session ended" URL, and `/login` itself makes no other API calls. `usePath` normalises the pathname, so the query string does not break routing. The PUBLIC/redirect guard is unchanged (`navigate("/login", true)` has no reason param, so a plain visit shows no message). |
| B-12 | Yes | A whitespace-only `.txt` now returns 422 `no_text`. A short text file returns `no_text` instead of the "Scanned pages" message (the check is now `image_only` only for PDFs). A text file renamed `.pdf` returns 422 `not_a_pdf`. |

## Callers of `parse_upload` (new `filename` kwarg)

- The keyword is optional and keyword-only, default `None`. Callers: `routes/tender.py:217` (passes `file.filename`), `tender/demo_seed.py:69` (does not pass it, which is correct: seeded files have no user filename), and tests in `test_tender_ingest.py` and `test_tender_docx_tables_t363.py`. All of these still work.
- The `not_a_pdf` check runs before the per-tenant lock and the global slot, so it costs nothing. `file.filename` is used only in `.lower().endswith(".pdf")`. It is never logged or echoed back, so this adds no injection surface.

## Wording changes in other callers

- The frontend has no code that depends on `unsupported_type`, `image_only`, `invalid_input` or "Some fields need fixing." (I grepped non-test sources). The backend tests that check these codes and messages pass (see the 877 above).
- The top-level `message` is still "Some fields need fixing." and `error` is still `invalid_input`, so API clients see no change.

## Critical issues

None.

## Suggestions (non-blocking; for a later low-priority slice)

- **S-1 B-3 wording is not true for every "internal" failure.** `runner.py:129-131` stores `internal` for *any* unexpected exception, including code bugs and DB errors, not only timeouts. Telling the user "the AI service took too long" can be false and could mislead support. Better: keep the "took too long" text for `timeout`/`ai_unavailable`, and for `internal` say "something went wrong on our side". Even better, have the worker map `TimeoutError` to a `timeout` code.
- **S-2 The B-10 guard is ineffective, and the test cannot tell.** `if (confirming) return` reads React state captured in the closure. Two clicks in the same tick, before a re-render, would both see `false`, so the guard does not cover the case its comment describes. In practice React 18 flushes discrete click events synchronously, so `busy` disables the button before the second click, and that is what the test (and real users) depend on. **Is a test that passes without the guard acceptable? Yes.** It checks the behaviour that matters ("a double click sends one request") and would fail if the `busy` prop were removed. If a real same-tick guard is wanted, use a `useRef` flag. Otherwise drop the state guard to avoid false confidence. Also, `setConfirming(false)` runs after `await refresh()` and is not in a `finally`. That is fine today because both calls are inside the `try`, but `finally` would be more robust.
- **S-3 `errorText` now shows raw pydantic text for other validation errors.** On the 25 `errorText` call sites, a 422 that is not `string_too_long` now shows e.g. "Field required" or "Input should be a valid integer" with no field name, where it used to show "Some fields need fixing." The same was already true on the auth forms. Consider prefixing the field label (`FIELD_LABELS`) in `apiErrorMessage` or in the backend handler, or falling back to `err.message` when the problems are not ones the backend rewrote.
- **S-4 Fallback labels for other fields read oddly.** The `string_too_long` rewrite covers every model. Fields missing from `FIELD_LABELS` get labels like "Q is too long" (`evidence_search` query) or "Items.0.text is too long". These are cosmetic. Add labels when those fields become user-visible.
- **S-5 B-12 edge case.** Binary non-PDF bytes named `.pdf` still get `unsupported_type`, because `sniff` refuses them before the filename check. Only text or docx bytes named `.pdf` get `not_a_pdf`. This is acceptable: the bug hunt's case was text renamed `.pdf`, and that is fixed.
- **S-6 B-7 on a transient error.** If the first pack load fails with a 5xx or network error, the page now shows only the alert, with no retry. That is acceptable for 404 (the case in the bug), but a "Try again" button would help with network blips.

## Maintainability

The changes are small and well placed. Comments explain the non-obvious parts (dedup, early return, `SLOW_CODES`). The tests check behaviour: messages a user sees, request counts, and that elements are absent. The maker's note discloses the B-10 test caveat honestly.
