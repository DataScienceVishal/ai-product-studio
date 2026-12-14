# Review: p/sme-council-tender-drafting/T-474 (head 32119eae)

Reviewer: reviewer agent, 2026-12-14. Diff: `git diff main...p/sme-council-tender-drafting/T-474` (3 files, +39 / -15).

## Verdict: PASS

## Summary

T-474 does the two follow-ups from T-473-review suggestions 1 and 2:

1. `cleanAttestNote(raw)` in `app/frontend/src/pages/tender.tsx` (around line 1290) removes U+FE00-FE0F and U+E0100-E01EF and then trims. `attestNoteProblem` checks that string, and the POST body sends the same string (`note: cleanAttestNote(text)`, around line 1351; before this it sent `text.trim()`). So a note with about 490 visible characters plus more than 1500 selectors no longer reaches the server's `AttestIn.note` `max_length=2000` limit and gets a generic 422 back.
2. The literal invisible characters in the tests are now `\u` escapes.

## Evidence

- `npx vitest run src/pages/tender.test.tsx`: 171 passed. `npx tsc --noEmit`: clean, no output.
- `python3 -m pytest -q -p no:cacheprovider tests/test_tender_t313b.py`: all passed (43 dots).
- **The new vitest fails on main.** I made a detached worktree of `main` and copied in the branch's test file. To isolate the POST-body change, I added only a `cleanAttestNote` export and left main's `text.trim()` send. Result: `× T-474: sends the note without variation selectors...` failed with 1 failed and 170 passed. Received was the padded string with selectors, expected was the 490-character visible string. I removed the worktree afterwards.
- **Test meaning is unchanged.** I printed main's removed lines with `unicode_escape` and compared them with the branch's escapes:
  - All 9 Python lines match code point for code point. Examples: `"́"*12`, `"️"*12`, `"⃝"*12`, `"́̂̀"*8`, `"́"*30`, `"✅️"`, `"️"*400`, `"abcdefghi️️️"`, and the route note.
  - The TSX "accepts" case on main decodes to `abcdefghij` + `e U+0323 U+0302 U+0301`. The branch has `"abcdefghijệ́"`, which is identical.
- **Client and server agree.** The server `attest_note` (`app/backend/app/routes/tender.py:694-726`, regex at line 691) also removes `[︀-️\U000e0100-\U000e01ef]` first and then strips, so the ranges and the order match. Running the server on the client's cleaned string gives the same result: there are no selectors left, and Python `strip()` after JS `trim()` only removes extra characters (U+0085, U+001C-001F) that the client already refuses as Cc. The stored note is therefore the same whether the client cleans it or not. The send test also checks that the body is at most 2000 characters. The padded input is 2093 code points, more than the server's raw limit, so the test exercises the real failure.
- The comments and docstring on `cleanAttestNote` explain the non-obvious reason for it (the raw limit). The mirror comment linking it to `attest_note`, `_IGNORABLE_MARKS` and `_FILLERS` is still there.

## Critical issues

None.

## Suggestions (non-blocking)

1. **Two invisible literals are still in `tests/test_tender_t313b.py`:** line 129 has U+E000 (private use) and line 131 has U+0378 (unassigned). Both are invisible in an editor, which is the problem T-474 item 2 was meant to fix, and the task only converted the lines T-473 flagged. Convert them to `` and `͸` next time the file is touched. The Thai, Devanagari and Tamil literals are ordinary visible script and can stay as they are.
2. These differences are already known and the client is stricter in each, so none blocks this branch:
   - JS `trim()` removes U+FEFF, but Python `strip()` does not.
   - JS `.length` counts astral characters twice in places (the 500 check uses `[...note].length`, so that one is fine).
   - Trailing U+0085 is the case the builder deliberately left alone.

   Because the client now sends the cleaned string, a leading or trailing BOM is removed before the request is sent. The server never sees it, which is the same as before (main's `text.trim()` removed it too).

## Security / performance

No new endpoints, queries or AI calls. The server still runs `attest_note` on its own, so the client cleaning cannot weaken anything on the server. The regex is linear.
