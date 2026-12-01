# T-281 review: T-261 review suggestions (backstop note, shared note codes, takeover clears note, _finish tests)

- Branch: `p/sme-council-tender-drafting/T-281`
- Reviewed HEAD: `7faebd2de1ee03ad8da5715f3ce488aee41d31ff` (diff `main...HEAD -- products/`, 5 files, +90/-11)
- Reviewer: reviewer agent, 2026-12-01

## Verdict: PASS

## Evidence

| Check | Result |
|---|---|
| Backend `pytest -q -o addopts=""` (venv313, Postgres `starter_test`) | **4673 passed, 1 skipped, 8 xfailed** in 436 s (exit 0; was 4664 at T-261, +9 new tests) |
| Frontend `npx vitest run` | **270 passed** (was 269, +1) |
| Frontend `npx tsc -b` | clean, exit 0 |

## Summary

All four T-261 suggestions in scope are addressed:

1. **Separate backstop note.** `extract.py` now splits `room` into `room_live` and `room_total`. When `room_total < room_live`, the task gets `backstop_reached` instead of `cap_reached`. The checklist shows a separate info notice, `backstopNoticeText`, that does not tell the user to remove items, because removing items would not help. The existing backstop test now expects `backstop_reached`, and a new frontend test checks the separate text and that the "full" text is absent.
2. **Shared constants.** `runner.CAP_REACHED`, `runner.BACKSTOP_REACHED` and `runner.NOTE_CODES` are defined once. `extract.py` no longer has its own copy. `_finish` keeps the existing `error_code` only if it is in `NOTE_CODES`; otherwise it sets NULL.
3. **A takeover clears the note.** `claim_next` sets `error_code=None` in the same statement that sets `running` and bumps `attempts`.
4. **`_finish` unit tests.** A parametrised test covers `done` with each note code, `done` with another stale code (ends NULL), `done` with no code, and `failed` with a code overriding a note. It also checks that token counts are added.

## Points checked closely

- **Fencing.** `_owned` matches on tenant, id, `attempts` and `status == running`. It does not use `error_code`, so clearing that column cannot change which attempt owns the row. The takeover still bumps `attempts`, so the old attempt's fenced note update and its `_finish` both match 0 rows, as before.
- **`attempts_exhausted`.** That branch runs before the clearing line and sets its own code. `test_exhausted_task_still_fails_with_attempts_exhausted` starts from a row that carries `cap_reached`, and the row still ends `failed` / `attempts_exhausted`.
- **Clearing loses no information.** `claim_next` only picks `queued` rows or expired `running` rows. A queued row is always freshly created with no `error_code`; no route re-queues a failed row (grep shows `"queued"` only in reads). A running row can only carry a note, because no handler writes any other code mid-run. Retries and the UI never read the previous attempt's `error_code`. If the takeover attempt is capped again, it writes the note again under its own fence.
- **`case(... in_(sorted(NOTE_CODES)), AITask.error_code)`** compiles to a CASE expression on the row's value from before the update, so the semantics match T-261. The parametrised test confirms this on Postgres.
- **Frontend.** `noteCode` is read only when the latest extract is `done` and nothing is busy. `FailedTask` still fires only for `failed`, so neither note shows as an error.
- **Security and performance.** No new endpoints, queries or AI calls. The tenant fence is unchanged.

## Critical issues

None.

## Suggestions (non-blocking)

1. **The row flag still says "full" when the backstop binds.** `extract.py:465` always adds the flag `cap_reached` to rows written by a capped run. `FLAG_TEXT` (`tender.tsx:340`) shows it as "The checklist is full, so some items were not added". In the backstop case, that per-row text contradicts the new pack-level notice. Fix: use the same `note` value as the flag (and add a `backstop_reached` entry to `FLAG_TEXT`), or use neutral wording such as "Some items found were not added (pack limit)".
2. **On a tie, the wrong note is chosen.** `extract.py:458` uses `room_total < room_live`. When the two are equal, both limits bind, but removing items still frees no room, because the backstop is unchanged. So `<=` should pick `backstop_reached`. This only happens when removed rows equal `cap x (multiplier - 1)` (600 by default), so the impact is cosmetic.
3. **Inconsistent advice.** The add-route 409 (`routes/tender.py:394`) tells the user to "Edit or restore a removed item", while the extraction notice says "Start a new pack". Both are defensible for their own flow, but one shared sentence about the backstop would read better.
4. **DESIGN.md:254** still says a capped extraction ends with `error_code = cap_reached`. Add `backstop_reached`.
5. **`test_note_codes_are_shared_between_runner_and_extract`** only checks `extract.runner is runner`, which is true by construction. A grep-style check that `extract.py` has no `"cap_reached"`/`"backstop_reached"` literal for the task code would catch a future regression better. This is optional.
