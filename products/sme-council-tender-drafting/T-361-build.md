# T-361 build: one structural pipe-table reader, planclaims reads flattened tables

Branch `p/sme-council-tender-drafting/T-361`. I did not open eval/probes/T-361/ or T-346's attack set.

## What changed
- New `app/backend/app/tender/pipetable.py`: `read(text) -> Read(tables, unreadable, prose)`, pure, one pass over the pipe positions, input capped at 12000 chars, cached by text.
  Grammar: caption? HEADER SEP BODY* trailer?. The separator row (`|---|`, `:--`, `:-:`, `--:`) sets width N; the N cells before it are the header;
  the cell stream after it is cut into rows of exactly N cells (so `| |` as an empty cell never shifts a column); only whitespace may sit between rows.
  Caption = text before the header's first pipe (last non-empty line, else the last 200 chars). Same result for lines, one flat line, blank-line rows, \f, U+2028.
  Pipe-led blocks of 2+ lines with no separator row are still read line by line (as before).
- Unreadable: a run with a separator row that cannot be read (row with another cell count, a cell broken over lines, header of another width in line form,
  leftover pipes after the last whole row) goes to `Read.unreadable`, never a silent `[]`.
- `planclaims._tables` / `_prose_lines` use the reader; `_in_thousands` uses `Read.tables` and `Read.prose`. The `word and "|" in ln -> False` special case is removed.
  The per-figure thousands-marker test on a prose line is now once per line (without that, a 30 KB one-line passage was quadratic: t321 went 0.3 s -> 33 s).
- `planclaims.unreadable_table(span, quote, pool)` + `UNREADABLE_REASON` ("A table in the cited passage could not be read; check this figure by hand."), wired in
  `claimcheck.apply_rules` before `figures_supported`. Per the 2026-12-06T02:30Z decision it blocks ONLY a claim with a (non-year) figure that occurs inside the unreadable run.
- No deny-word lists. trendclaims (`_flat_table`) and claimcheck `_ROW_SPLIT` are NOT changed in this slice (they still use their own splitters).

## Tests
`tests/test_tender_planclaims_t361.py`: 23 twins x 4 forms (raw, flat, chunk_pages, trailing \f) = 92, plus 30+ reader/unit tests (empty cells, ragged ->
unreadable, caption, two tables in one passage in 3 forms, linear-time on pathological input, table cap, flat header after prose with pipes) and the unreadable block /
leave-alone tests. All 23 twins print OK in all four forms with the diagnosis runner.

## Judgement calls to review
- A header wider than the separator is only detected in line form; in flat form text before a header may hold pipes of its own prose (a real doc: `| **Owner:** ... | Course | ...`).
  A flat wide header reads as its last N cells (can only add blocks).
- Flat caption is the last 200 chars before the header, so a thousands marker within 200 chars before a flat table scopes it (line form: previous line only, as before).
- Left (not in this slice): DOCX `a | b | c` grammar (no leading pipe, dropped empty cells); R1 duration-figure skip in `_claim_figs`; chunk_pages keeping table line breaks;
  moving trendclaims `_flat_table` and `_ROW_SPLIT` onto the reader.

## Suite
Full backend suite on the exact tree (`python -m pytest -n 3`, Postgres 16 local, pytest-xdist + hypothesis installed): 11662 passed, 28 skipped, 30 xfailed, 0 failed, exit 0.
One test file edited: `test_tender_claimcheck_t293g.py` had two strict-xfail "pre-existing on main" shapes (last table without a separator row) that now block through the unreadable rule (20 XPASS), so I removed the xfail marks.
