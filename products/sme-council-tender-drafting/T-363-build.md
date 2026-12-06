# T-363 build note: DOCX tables as GFM pipe tables (slice 1)

Branch `p/sme-council-tender-drafting/T-363`, cut from main. Not merged.

## What changed
`app/backend/app/tender/parse_worker.py`: new `table_markdown()` (used by `parse_docx`) replaces the old `a | b | c` row rendering.
- `| h1 | h2 |`, then `| --- | --- |` after the first row (only when the table has 2+ rows; a single-row table has no separator), then body rows. This is the grammar `pipetable.read` (used by `planclaims._tables`) and `trendclaims.tables_of` already parse.
- Empty cells stay empty, so columns stay aligned. A row with no text at all is skipped.
- Horizontal merges: python-docx repeats one cell object across the span; consecutive cells with the same `_tc` are written once (identical text in distinct cells is kept).
- A literal `|` in cell text becomes `/` (readers split on every `|`; `\|` is not honoured by all of them). Newlines and tabs in a cell become single spaces.
- The whole table is ONE entry (rows joined by single `\n`), so the existing `"\n\n".join` and `blocks()` keep it as one contiguous block; the quota (characters joined) is counted on the same text. `split_long` only splits a table over 10,000 chars, per row.

## Tests
`app/backend/tests/test_tender_docx_tables_t363.py`: 14 tests, real .docx built with python-docx and parsed through `ingest.parse_upload` (the sandboxed worker, as uploads do). 8 parse-output tests (header/separator/empty cell, contiguity, merged cell, pipe, multi-line cell, empty row, single row, single column, reader round trip raw and via chunk_pages, page-break mode) and 7 end-to-end tests (`parse_upload -> chunk_pages -> cc.apply_rules`, via the T-361 `_run` helper).
No existing test pinned the old `a | b | c` format; none was changed.

## Before / after (end-to-end, .docx -> chunk_pages -> apply_rules)
| | old rendering | new rendering |
|---|---|---|
| invented claims blocked (plan column as delivered, wrong column, empty-cell shift) | 0 / 3 | 3 / 3 |
| honest twins exported | 3 / 3 | 3 / 3 |
("old" is reproduced in the test by `_old_render`, same chunk_pages path.)

## Full suite
`pytest -n 8 -q -o addopts=""` in app/backend, Postgres 16 local, on commit abe72572 (code) : **12820 passed, 32 skipped, 31 xfailed, 2 failed** (219 s).
The 2 failures are `test_tender_claimcheck_t321.py::test_apply_rules_30kb_span_length_quote_is_fast[up 5 ]` and `[staff 3 ]`: wall-clock asserts (< 3.0 s, got 3.98 s and 3.55 s) under 8-way load. They do not touch parse_worker; the file passes alone (77 passed). Reviewer may want to re-run on a quiet machine. (xfailed 31 vs 30 in T-368's note: the suite grew since; not from this change, which adds no xfail.)

## Known leftovers
- Bare-pipe `a | b | c` grammar (L1 reader) for non-DOCX text (txt/PDF) is untouched.
- Tables over 10,000 chars are split per row by `split_long`, losing header grouping.
- Nested tables, and cells that contain tables, are still read as flat text through `cell.text`.
- `/` replaces `|` in cell text, so a figure like `1|2` reads as `1/2`.
