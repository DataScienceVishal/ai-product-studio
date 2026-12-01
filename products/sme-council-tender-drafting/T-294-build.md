# T-294 build note

Two fail-closed fixes in `app/backend/app/tender/claimcheck.py` (already open on main; found by the T-293 review, M2). Generic rules only; nothing tuned on eval/probes.

1. **Insurance cover binding.** `_cover_conflict` (called from `figures_supported`, add-only like the direction test): each pound figure of the claim is bound to a cover type (employers, public, product, professional indemnity, cyber, motor, contract works, property, crime, D&O, ...: `_COVER_TYPES`) by the nearest cover term before it in its clause (else one directly after, no "and"/comma between). The claim is blocked when every occurrence of that figure in the quote or its row/sentence is bound to a different cover type. "limit of indemnity" is not a cover type. Cover filler (`with a limit of indemnity of`, `has a limit of`, `per claim`, `for any one occurrence`) and `liability cover` -> `liability insurance` are normalised in `_norm_words`, so the honest claims match their own figure's neighbours.
2. **Financial-year digits.** A financial year (2025/26, 2024-25, 2024/2025, FY24/25) is one token in `fact_tokens` (`_FY_TOKEN`), so its digits never back a standalone count, and FY digits are dropped from the scope figures of `_missing_in_context`.

## Grid (tests/test_tender_claimcheck_t294.py, `grid_numbers()`): 4 passage shapes x 3 cover pairs x 2 covers x 4 claims = 96 (72 invented, 24 honest)
| | main | T-294 |
|---|---|---|
| invented claims exported | 35 / 72 | 0 / 72 |
| honest claims exported | 21 / 24 | 24 / 24 |
(The T-293 review's own grid had 47/72 on main; this grid is rebuilt from its description, so main differs.)

## Tests
`tests/test_tender_claimcheck_t294.py`: 35 tests (all repro rows blocking, honest controls; the blocking ones fail on main). Full backend suite (`pytest -n auto`, local Postgres 16): 5110 passed, 1 skipped, 11 xfailed, 0 failed, on the pushed tree.
