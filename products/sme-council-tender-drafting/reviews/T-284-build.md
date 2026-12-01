# T-284 build note

Changes
- `app/backend/tests/test_tender_caps_t253.py`: new `test_every_note_code_has_plain_english_flag_text_in_the_frontend` parses the `FLAG_TEXT` block of `frontend/src/pages/tender.tsx` (same cross-tree Path approach as `test_spa.py`) and asserts every `runner.NOTE_CODES` code has a non-empty, jargon-free entry. Sanity-checks that the parser sees the block.
- T-281 suggestion 5: the identity-only `test_note_codes_are_shared_between_runner_and_extract` is replaced by `test_note_codes_values_are_the_wire_codes`. Behaviour of extraction under each limit (codes on the task and on rows, tie rule) is already covered by the cap/backstop tests in the same file, so no grep-on-source test was added.
- T-281 suggestion 3: the add-route 409 (`app/routes/tender.py`) now reads "This pack has reached its limit of stored items, including removed ones. Edit or restore a removed item instead, or start a new pack for this tender.", matching the extraction notice wording.

Suites (final tree)
- Backend `pytest -q`: 4703 passed, 1 skipped, 8 xfailed, 0 failed (local Postgres 16).
- Frontend `vitest run`: 271 passed (7 files); `tsc -b` clean.
