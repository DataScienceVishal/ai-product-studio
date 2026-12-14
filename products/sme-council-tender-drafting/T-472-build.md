# T-472 build: attest_note hardening (T-471 security L1, L2, I1)

Branch `p/sme-council-tender-drafting/T-472`.

- L1: `attest_note` refuses default-ignorable marks outright (U+034F, U+17B4/5, U+180B-D/F, U+FE00-FE0F, U+E0100-E01EF), like Cf.
- L2: more than 3 Mn/Me marks in a row -> 422 `invalid_note`.
- I1: the unexpected-IntegrityError log now carries `constraint` (schema identifier only).
- Frontend `attestNoteProblem` mirrors L1, L2, the one-mark-per-base count, and Co/Cn/Cs refusal; length counted in code points.
- Known gap (unchanged): client does not mirror the server's Hangul/braille filler list; the server stays authoritative.

## Tests
- Backend full suite (Postgres 16, Python 3.12, `-n 3`): 14046 passed, 73 skipped, 37 xfailed, 0 failed (631 s). Previous baseline 13976 passed.
- New backend tests: `tests/test_tender_t313b.py` (T-472 section: 10 refusals, 6 honest notes).
- Frontend vitest: 14 files, 488 passed; new block in `src/pages/tender.test.tsx` (7 refused, 5 accepted). `tsc --noEmit` exit 0.
