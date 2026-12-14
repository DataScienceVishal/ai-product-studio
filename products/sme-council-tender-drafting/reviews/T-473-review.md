# Review: p/sme-council-tender-drafting/T-473 (head b16d9a78)

Reviewer: reviewer agent, 2026-12-14. Scope: `git diff main...p/sme-council-tender-drafting/T-473` (tender.py `attest_note`, tender.tsx `attestNoteProblem`, tests). Follow-ups from `reviews/T-472-review.md`.

## Verdict: PASS

## Summary
Variation selectors (U+FE00-FE0F, U+E0100-E01EF) are now removed before any check on both server and client. `_IGNORABLE_MARKS` no longer lists them, so after stripping, an honest note with an emoji+VS16 or a CJK IVS name is accepted. The 422 and the client help text both say "no hidden characters". The docstring matches the code. The client resets `hasBase` on the server's `_FILLERS`.

## Evidence
- Backend (Postgres up): `pytest tests/test_tender_t313b.py tests/test_tender_t312.py` all pass, including all 11 T-472 refusal cases, 6 honest-note cases and the 5 new T-473 tests (strip, no padding, route stores the stripped note, 422 text).
- Frontend: `npx vitest run src/pages/tender.test.tsx` gives 169 passed of 169.
- **Stored note is the stripped one:** in `attest_claim` (tender.py ~879), `note = attest_note(body.note)` and `ClaimAttestation(note=note)`. The export and the coverage view read `a.note` from the row (tender.py:819). The test `test_t473_route_stores_the_note_without_selectors` reads the DB row back and gets `"Payroll export Nov 2026 ✅"`.
- **Stripping happens before every check,** including `is_blank`, `.strip()`, the 12-visible minimum, the 500 limit and the 3-mark run. So the 500 limit applies to the stored text. Selectors cannot pad the minimum: `"abcdef"+VS16*400` and `"a️"*12` interleaved with letters each count as 6 and 12 visible respectively. The second is legitimately 12 real letters.
- **Stripping exposes nothing new.** Selectors are Mn, so removing them only shortens mark runs and cannot lengthen them. `"á́️́́..."` is still refused (4 marks after strip). Selectors at the edges reveal whitespace, and the strip after removal trims it. `​` and `͏` next to a selector are still refused. Removal cannot create a control or format character.
- **Client and server agree.** I ran a 12-case probe through Python `attest_note` and an extracted copy of `attestNoteProblem`, covering selectors between marks, at the edges, beside ZWSP, CGJ, fillers, newline and NEL. 11 of the 12 verdicts are the same. The one difference is a trailing U+0085: the client refuses it and the server accepts it, because Python `str.strip()` trims NEL. That was already true on main, it is not a regression, and the client is the stricter side.

## Critical issues
None.

## Suggestions (non-blocking)
1. **Raw cap versus stripped cap** (tender.py:683, tender.tsx:1347). `AttestIn.note` has `max_length=2000` on the raw text, but the client sends `text.trim()` with the selectors still in it. A note of about 490 visible characters plus more than 1500 selectors passes the client check and then gets pydantic's generic 422 rather than the friendly message. This is unrealistic in practice. Fix: send the stripped string from the client, or document the raw cap.
2. **Leftover literal invisible characters.** `test_t473_selectors_do_not_pad_the_minimum` (test_tender_t313b.py) still holds literal U+FE0F characters, and `test_t473_route_stores...` and the vitest accept list still hold literal combining marks. That is the same readability nit as T-472. Convert them to `\u` escapes.
3. **Already on main:** a leading orphan combining mark (`"́Payroll export Nov 2026"`) and leading Hangul fillers are accepted and stored. Neither counts toward the minimum, so this is cosmetic. If you want, strip or refuse them in a later hygiene pass.
4. Stripping an IVS changes the glyph variant of a CJK name in the exported Word file. That is acceptable, and it is documented in the docstring.
