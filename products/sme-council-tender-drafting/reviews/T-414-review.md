# Review: p/sme-council-tender-drafting/T-414

Reviewer: reviewer agent, 2026-12-12. Diff: `git diff main...origin/p/sme-council-tender-drafting/T-414` (4 files, +22/-2).

## Summary

Two small follow-ups from T-405-review:

1. `backend/app/errors.py:88-89` strips pydantic's `"Value error, "` prefix from 422 field problems, only when `type == "value_error"` and the text really starts with that prefix.
2. `frontend/src/api.ts:27` `fieldLabel` uses `Object.hasOwn(FIELD_LABELS, field)`, so `constructor`, `toString` and other prototype names fall through to the humanizer instead of returning a function.

Both changes are correct, small and tested.

## Evidence

- Tests (run by the lead, not re-run here as asked): vitest 350/350, tsc clean, vite build ok, `tests/test_auth.py` all green. Full backend suite runs separately.
- New tests check behaviour: `test_validator_messages_have_no_pydantic_prefix` posts a bad email to `/api/auth/signup` and asserts the exact message `"Enter a valid email address."` with no `Value error` prefix. The vitest block asserts `fieldLabel("constructor") === "Constructor"` and `"toString" -> "ToString"`. On main these would return `Object`/`toString` functions, so the test fails before the fix.

## Other message paths checked

- **Frontend `problemText` (api.ts:42-47):** it does not depend on the prefix. It passes through any text ending in `.`/`!`/`?`. Before this change, `"Value error, Enter a valid email address."` passed through with the prefix still on it. Now the clean sentence passes through. Messages without a full stop still get the `Label: ` prefix as before. No regression.
- **Other validators that raise `ValueError`:** `routes/auth.py:34,36,53` and `textsafe.py:27` (`_check`) all go through the same `value_error` type, so all of them benefit. The `ValueError`s in `config.py`, `ai.py`, `aicost.py`, `billing.py`, `db.py` and `ratelimit.py` are startup or internal errors, not request validation, so they never reach this handler.
- **pydantic's own `value_error` messages** (for example email-validator's "value is not a valid email address: ...") have no `"Value error, "` prefix, so the `startswith` guard leaves them unchanged.
- **`assertion_error`:** no request validator uses `assert`. The `assert`s in `billing.py`, `tender/claimcheck.py` and `tender/draft.py` are module-level invariants, so the "Assertion failed, " prefix can't reach users. Out of scope, and no action needed.
- **Existing tests:** `git grep "Value error"` on main finds no test that asserts the old prefixed text.
- **Dedupe (B-9):** stripping happens before the duplicate check, so dedupe still compares the final text. Fine.
- **Backend `field_label`:** uses `name in FIELD_LABELS` on a Python dict. Dicts have no inherited keys, so it doesn't have the prototype problem.
- **`Object.hasOwn` support:** tsconfig target/lib is ES2022, which includes it. All evergreen browsers have supported it since 2022.

## Critical issues

None.

## Suggestions (non-blocking)

- The frontend comment says `FIELD_LABELS` mirrors the backend. A shared fixture or a parity test would stop the two lists drifting apart. This is a nice-to-have.
- If a validator ever adds `PydanticCustomError` or `assert`, consider handling `assertion_error` the same way. Not needed today.

## Verdict

**PASS**, provided the separately running full backend suite comes back green.
