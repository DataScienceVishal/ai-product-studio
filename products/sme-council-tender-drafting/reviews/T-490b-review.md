# Review: p/sme-council-tender-drafting/T-490b (head f2e31c53)

Reviewer: reviewer agent, 2026-12-15. Scope: `git diff main...p/sme-council-tender-drafting/T-490b` (one commit, 4 files, +26/-6). It fixes the three Low findings L1 to L3 in `reviews/T-490-review.md`.

## Verdict: PASS

## Summary

- **L1** (`app/backend/app/errors.py:76`): the merge order is now `exc.extra | body(code, message)`, so the standard keys win. `body()` (`errors.py:38-39`) always returns `error`, `message` and `request_id` (from `request_id_var`, which defaults to `"-"` in `logs.py:21`), so `extra` can no longer override any of the three. Only two call sites pass `extra`: `routes/tender.py:849-850` (sign-off) and `routes/tender.py:973-974` (export). Both pass only `{"codes": [...]}`, so nothing relied on the old override behaviour, and the change has no effect on current responses.
- **L1 test** (`tests/test_hardening.py`, final test): builds a bare FastAPI app with `install()` and checks that a spoofed `error`, `message` and `request_id` in `extra` are ignored while `codes` comes through. The request_id assertion does catch the bug: under the old order, `request_id` would be `"spoofed"` and the test would fail. Without the request middleware, the real value is `"-"`.
- **L2** (`frontend/src/pages/tender.test.tsx`): both 409 fixtures now match the real server shape (plain-English message plus `codes`). The tests check that the plain sentence is rendered and that the raw `evidence_removed` code is not.
- **L3** (`tests/test_tender_export.py:311,320`): the comment now describes the never-checked case correctly. The new API-level assertion matches `_NEVER_CHECKED_TEXT` in `app/tender/gate.py:190`.

## Findings

| # | Severity | File:line | Issue | Fix |
|---|---|---|---|---|
| S1 | Nit | `tests/test_hardening.py` (last line) | `assert j.get("request_id") != "spoofed"` would also pass if `request_id` were missing from the body altogether. That makes it weaker than it needs to be, though `body()` always sets the key. | Optional: `assert j["request_id"] == "-"` (the contextvar default with no middleware), or assert the key exists. |
| S2 | Nit | `tests/test_hardening.py` (before the new test) | Three blank lines before the new test function. PEP 8 asks for two. | Optional cleanup. |

No critical issues and no security or performance concerns. The change makes the error shape stricter, because callers can no longer spoof the request_id through `extra`.

## Evidence

- Targeted backend tests, using the shared Postgres on 5432 (left running):
  `/tmp/claude-0/v490/bin/python -m pytest tests/test_hardening.py::test_app_error_extra_cannot_override_the_standard_error_fields tests/test_tender_export.py`
  gave `24 passed in 16.45s`.
- Frontend (after `npm ci` in `app/frontend`): `npx vitest run src/pages/tender.test.tsx` gave `Test Files 1 passed (1), Tests 171 passed (171)`.
- `grep "extra=" app/` found only the two `AppError(..., extra={"codes": ...})` call sites. Every other match is a logging `extra=`, which this change does not touch.
- The full backend suite was not run, as instructed. The lead is running it.
