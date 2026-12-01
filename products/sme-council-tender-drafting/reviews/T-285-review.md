# T-285 review: FLAG_TEXT parser ignores commented-out entries

- Branch: `p/sme-council-tender-drafting/T-285`, head `50d6cdbd`, base `main` at `dedde579`
- Diff: one file, `app/backend/tests/test_tender_caps_t253.py` (+36/-4). Test-only; no product code changed.
- Verdict: **PASS**

## Summary

This fixes T-284 review suggestion 1. `_strip_ts_comments` is a single regex pass. Its alternation puts string literals first (`"..."`, `'...'`, `` `...` `` with backslash escapes), then `//` line comments, then `/* */` block comments (`re.S`). Strings come back unchanged and comments are replaced with nothing. `_flag_text_entries` runs the block regex and the entry regex from T-284 on the stripped source. The T-284 frontend test now uses the helper. A new unit test checks a line comment, a single-line block comment, a multi-line block comment and a `//` inside a string URL. It also proves the old naive parser would have counted the commented entries.

## Evidence

- `pytest -q tests/test_tender_caps_t253.py`: **45 passed** (44 at T-284 plus the new test). This file holds the T-284 tests.
- On the real `frontend/src/pages/tender.tsx`, the stripped parse gives the same dict as the old naive parse: `backstop_reached, cap_reached, duplicate, limit_conflict, limit_unverified, low_confidence, quote_unverified, text_truncated`. No change in behaviour on the current source.
- Mutation: I copied tender.tsx to scratch and commented out line 341 (`// backstop_reached: ...`). The new parser drops `backstop_reached`, so `test_every_note_code_has_plain_english_flag_text_in_the_frontend` would now fail as it should. Before this change it gave a false pass.
- Stripper edge cases, checked by hand:
  - `"a\"b // x" // c` gives `"a\"b // x" ` (escaped quote handled; `//` inside the string kept)
  - `'it\'s' /* z */ y` gives `'it\'s'  y`
  - `` `t ${a} // k` //c `` gives `` `t ${a} // k` `` (template literal kept)
  - `x = "http://e.com"; // c` gives `x = "http://e.com"; ` (URL in a string kept)
  - `/* a "b */ c "d"` gives ` c "d"` (a quote inside a comment does not start a string)
  - A multi-line template literal containing `//` is kept whole.
- Builder reports the full backend suite as 4704 passed, 1 skipped, 8 xfailed, 0 failed. That is consistent: T-284 had 4703 plus this one new test.

## Critical issues

None.

## Suggestions (non-blocking)

1. Known limits of a regex-based lexer, none of which affect the current file:
   - A JS regex literal that contains a quote (for example `/"/`) or `//` would put the scanner out of step.
   - A nested template inside `${}` would do the same.
   - The file's regex literals (`:44`, `:343`, `:587`) contain neither. If one is ever added, the failure is loud: the block goes missing or `cap_reached` and `quote_unverified` are not found. It is not a silent pass. A one-line comment on the helper stating this limit would help.
2. Not in scope but still open from T-284 suggestion 2: `test_every_note_code_has_plain_english_flag_text_in_the_frontend(client)` still takes the `client` fixture it never uses.
3. Small style point: `import re` is repeated inside three functions. A single module-level import would be tidier.
