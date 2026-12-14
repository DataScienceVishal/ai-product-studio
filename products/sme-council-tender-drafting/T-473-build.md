# T-473 build: attest_note variation selectors (T-472 review follow-up)

Branch `p/sme-council-tender-drafting/T-473`.

- Variation selectors (U+FE00-FE0F, U+E0100-E01EF) are removed from the note before validation and before storing, server (`attest_note`) and client (`attestNoteProblem`). They count zero, so they cannot pad the 12-visible minimum. U+034F, U+17B4-5, U+180B-D/F stay refused; the 3-mark cap is unchanged.
- 422 `invalid_note` message and `ATTEST_NOTE_HELP` now read "... on one line, with no hidden characters, for example: Payroll export Nov 2026."
- `attest_note` docstring rewritten. Cross-reference comments added on both copies of the ignorable list.
- T-472 tests: literal invisible characters rewritten as `\u` escapes.
- Frontend mirrors server `_FILLERS` (U+115F, U+1160, U+3164, U+FFA0, U+2800): a note of 12 Hangul fillers + "abc" is now refused by the client too.

## Tests
- Backend full suite (Postgres 16, Python 3.12, `-n 3`): 14052 passed, 73 skipped, 37 xfailed, 0 failed (baseline 14046).
- New backend: emoji+VS16 and CJK+IVS accepted and stripped; VS-only and VS-padded notes refused; route stores note without VS; message mentions hidden characters.
- Frontend vitest: 492 passed (baseline 488). `tsc --noEmit` exit 0.
