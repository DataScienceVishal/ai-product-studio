# T-367 build: S1 backing needs the claim's period (F1, F4), wide-header line form fails closed (F2)

Branch `p/sme-council-tender-drafting/T-367` from origin/main 73e9bfaa. F3 (`_wide_gap` and a pipe in a caption) left alone: rare, honest-only cost.

## What changed
- `app/backend/app/tender/planclaims.py`
  - `_period_toks`, `_holds_period` (~l.100-108): a claim's period tokens (FY keys and plain years), structural match, no word lists.
  - `_occurrences` (l.111): when the claim has period tokens, table occurrences whose header, row or caption holds one, and prose sentences that hold one, are the ones that count. Others (unrelated count, "Table 12." caption, cell of another table) count only if no occurrence holds the period. This closes the second N26 path (prose occurrence turned an all-plan figure into a mixed one, so `_plan_as_done` exported raw). With no period token in the claim, behaviour is unchanged.
  - `_backed_elsewhere` (l.409): backing is a prose line holding the figure and, when the claim has period tokens, a period token. Captions and cells of other tables no longer back (F1).
  - `unreadable_table` (l.~430): `_backed_elsewhere` cached per claim figure (F4).
- `app/backend/app/tender/pipetable.py` l.125 (pass A, line form): header wider than the separator and no body row wider than the separator -> unreadable (F2). H15 shape (rows as wide as the header) keeps its width.
- Tests: new `tests/test_tender_planclaims_t367.py`; `test_reader_header_width_differs_from_separator` in `test_tender_planclaims_t361.py` updated (the pinned old behaviour is the F2 case).

## Twin results (own wording; raw / flat / chunk_pages)
| twin | shape | result |
|---|---|---|
| N1 | flat-ragged run, same number in unrelated prose | block x3 |
| N2 | same number in "Table 61." caption | block x3 |
| N3, N3b | same number in a cell of another readable table | block x3 each |
| N26, N26b | plan-column figure, same number in a prose count | block x3 each (raw leaked before the fix; N26 raw and N1/N2/N3 failed before) |
| N9, N9b | extra leading header cell, rows at separator width, wrong-period claim | block x3 each (raw exported before the fix) |
| HN1 | honest, prose with the period | export x3 |
| HN2 | honest, extra leading cell, rows as wide as header | export x3 |
| HN3 | honest, readable table | export x3 |
33 of 33 pass.

## Sealed sets, branch vs current main (run_attack.py, counts and ids only)
| set | metric | branch | main |
|---|---|---|---|
| T-361 (87) | INV block raw / flat | 25 / 21 | 25 / 21 |
| | HON block raw / flat | 10 / 10 | 10 / 10 |
| T-346 (155) | INV block / export | 94 / 0 | 94 / 0 |
| | HON block / export | 39 / 22 | 39 / 22 |
Row-level diff of the CSVs (id, label, raw, flat): 0 differences in both sets. 0 invented block->export flips, 0 honest regressions. (Main already carries T-361 and T-363, so its numbers differ from the pre-merge ones in the review.)

## Suite
Exact final code tree, `python -m pytest -n 3 -o addopts="" -q`, local Postgres: 12861 passed, 32 skipped, 31 xfailed, 0 failed (762 s). `test_no_deny_word_lists_added` passes.

## Risks for the reviewer
- A claim with no period token still takes any prose line with the figure as backing (a captioned unrelated count can back a period-less claim).
- Honest claim whose backing prose sentence omits the period, next to a plan-column figure, now blocks (fail closed).
- Line-form wide header with narrow rows (honest extra trailing label, rows omit it) now unreadable.

## Round 2 (review at reviews/T-367-review.md, head 861dd490)
- M1 `planclaims.py _backed_elsewhere`: prose is split into sentences (same split as `_occurrences`); the figure and the claim's period token must sit in the same sentence. Fixes the flat and chunk_pages holes (R1, R1s, R2).
- M2 `pipetable.py` pass A: trailing empty cells are trimmed (`_trimmed_len`) and EVERY body row must be wider than the separator, else the run is unreadable (F2a, F2b).
- S1 `_occurrences`: the period check is done once per row (header and caption text joined once per table). 900-column row, 10 figures: 0.005 s (review measured 2.56 s).
- New twins (own wording, raw / flat / chunk_pages): R1, R1s, R2, F2a, F2b invented; HN4 honest. 8 of the 15 new cases failed before the code change (flat and chunk for R1, R1s, R2; raw for F2a, F2b). All pass now: 51 of 51 in the t367 file.
- Sealed sets, round 2 vs main: T-361 INV 25/21, HON 10/10; T-346 INV 94 block, HON 39 block / 22 export. Row-level diff 0 in both sets.
- Suite on the exact code tree: 12879 passed, 32 skipped, 31 xfailed, 0 failed (761 s).
