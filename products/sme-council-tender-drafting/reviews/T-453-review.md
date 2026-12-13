# Review: p/sme-council-tender-drafting/T-453

Commit 4fe40db9 on main 49dc0f71. Diff: `app/frontend/src/pages/tender.tsx` (+3), `app/frontend/src/pages/tender.test.tsx` (+10/-2).

## Summary

T-446 removed `FLAG_TEXT["pack_moved_on"]` (following T-439 N2, which said the row flag can never show). That broke
`test_tender_caps_t253.py::test_every_note_code_has_plain_english_flag_text_in_the_frontend`, which needs every
`runner.NOTE_CODES` code (`cap_reached`, `backstop_reached`, `pack_moved_on`, runner.py:65) to have plain-English text.
This branch puts the entry back, with a comment explaining it is a fallback only. Its wording matches the checklist Alert
(tender.tsx:578). The vitest case that expected the raw "pack moved on" now expects the plain sentence, and a new
generic unknown-flag fallback test keeps the coverage for `flagText`'s `replace(/_/g, " ")` path. Restoring the entry
is the right fix. The other option, exempting `pack_moved_on` in the backend test, would weaken a guard that exists to
stop jargon reaching users.

## Evidence

- Parser check: I ran `_strip_ts_comments` and `_flag_text_entries`, taken from the test file, against the branch
  tender.tsx. All three NOTE_CODES resolve. `pack_moved_on` resolves to "An AI extraction finished after you confirmed
  the checklist, so its suggestions were not added". The value has no underscore and no double quote, and it is not
  equal to the code with underscores swapped for spaces. The `//` comment lines inside the object literal are stripped
  before the regex runs, and the block's closing `\n};` is unchanged. Parsed keys: backstop_reached, cap_reached,
  duplicate, limit_conflict, limit_unverified, low_confidence, pack_moved_on, quote_unverified, text_truncated.
- The comment does not affect parsing either way. If it were not stripped, `pack_moved_on is` does not match
  `[a-z_]+:\s*"`.
- `npx vitest run src/pages/tender.test.tsx` gives 126/126 passed. The caller reported vitest 13 files 443/443, tsc
  clean, and the target backend file at 57 passed. I did not rerun the backend file because psycopg is missing from
  this shell, so the conftest import fails.
- `flagText` has one caller, the row Badge at tender.tsx:480. The Alert at :578 uses literal text, so it is not
  affected and cannot render twice because of this change.

## Critical issues

None.

## Suggestions (non-blocking)

- S1. The row-badge wording ("...so its suggestions were not added") reads a little oddly on a single row. That is
  acceptable because T-439 N2 shows no row can carry this flag. It is fallback text whose job is to satisfy the
  "no jargon" guard.
- S2. In the long term, the backend guard could separate "row flags" from "task notes" so that a task-only note does
  not need a FLAG_TEXT entry. The comment states the current coupling clearly, so this does not need doing now.
- S3. The new test name "falls back to plain words for an unknown row flag" has no task tag. This is a minor
  inconsistency with its neighbours.

## Verdict

PASS
