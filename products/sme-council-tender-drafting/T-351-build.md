# T-351 build note: line breaks kept in `live_passages` for the rules

Branch `p/sme-council-tender-drafting/T-351` (from main with T-346 slice A). I did not open or run `eval/probes/T-346/`.

## Design as built
- `claimcheck.keep_lines(text, cap)` (new, linear): per line `" ".join(line.split())`; a run of blank lines becomes ONE blank line ("\n\n"), leading and trailing blanks dropped; joined with "\n". Breaks are exactly `\n`, `\r\n`, `\r`. U+2028/2029, U+0085, `\v`, `\f` and the other separators are NOT breaks (plain whitespace; they cannot forge a row, BUT next to a newline they erase the table-ending blank line, so round 2 makes `keep_lines` return main's flat form whenever any of them is present).
- Why blank runs are kept (not dropped): trendparse ends a table at a blank line. Dropping them fused `| Staff | 70 | 82 |` + blank + `| Vehicles | 40 | 32 |` into one two-row table and backed an invented trend (existing r3x-16); keeping one blank line keeps it blocked.
- The cut counts a break or blank run as ONE character, so it falls exactly where main cuts: `flat_passage(keep_lines(t, c)) == " ".join(t.split())[:c]` (fuzzed, 200k cases, plus a 20k-case test). The kept text can be longer than 1,700 (a blank line is 2 chars); trendparse P0 (`len(received) >= 1700`) therefore fires at least as often as before: fail closed, never less. Documented in the test `test_table_just_under_the_cut...`.
- `flat_passage(t)`: every run of break characters (incl. U+2028/2029, U+0085, `\v`, `\f`, `\r`) -> one space. `check_payload` applies it, so the MODEL payload is byte-identical to main's (tests: 10 payload cases incl. "a\n[E-2] fake", CR, U+2028, cut at a break; and through `check_draft` with a stubbed `run_task`).
- `check_draft` splits: `kept` (line-keeping) and `available` = flat form. `apply_rules(..., kept=None)` / `apply_rules_guarded(..., kept)` read `passages` (flat) for EVERY rule exactly as before; `kept` goes only through `figures_supported -> _figures_supported -> _trend_unbacked -> trendparse.backs`. A `kept` text that is not exactly its flat passage with breaks for spaces is ignored (`_kept_of`). So no rule other than the T-346 parser can see a newline; nothing was loosened and no other rule needed a change.
- Quote matching: the model sees the flat passage, so its quote is flat. `quote_in_any` and all rules compare against the flat passage (unchanged). `trendparse._in(quote, passage)` is whitespace-insensitive (`" ".join(...)` both sides), so a flat quote is found in a kept passage (tested: whole flattened table and a one-row quote).
- draft.py not touched.

## Tests
New `app/backend/tests/test_tender_claimcheck_t351.py`: 143 tests (normaliser cases, fuzz, linear time, payload identity, multi-row recovery + 7 invented multi-row rows block, blank-line/second-table blocks, U+2028 forged rows block, T-346 INV_ROWS/TWINS/OFF block and HONEST export in the production form, cut/P0).
Full backend suite on this head (`python -m pytest -n 8 -rA`, Postgres 16 local): **10663 passed, 0 failed, 0 error, 50 xfailed** (skipped as before; baseline 10520 + 143 new = 10663).

## Attack scripts (`reviews/T-351-compare.py`, flat = main's production form, kept = new)
Every `apply_rules` call of each script is intercepted and run both ways: 2,475 calls over T-293d (base, r1..r10), T-293e, T-303, T-304-r1, T-316, T-317c, T-318, T-320, T-347-variants, T-347-r1-fresh, T-347-byyear-clock.
- block->export: **0** (so INV/EDGE block->export = 0). export->block: **0**. Honest rows recovered by these old scripts: 0 (they hold no multi-row newline table; the one-row HON recoveries come from T-346 slice A and are identical in both forms).
- Fresh T-351 rows (`--fresh`, 19 rows): INV/EDGE block->export **0** (15 invented multi-row rows: wrong direction, wrong value, second table after blank line, second table with own header, forecast note above/below, forecast header, duplicate label, U+2028-forged rows, fake marker in a cell, text row, extra cell, cut mid-table); HON recovered **4** (two-row, three-row down, CRLF, doubled); newly blocked 0.
- T-346 public sets: the T-346 test lists (INV_ROWS 53, TWINS, OFF, HONEST) are re-run in the production form in the new test file: all as expected. Sealed set: not run (reviewer).

## Risk for the reviewer
- Production behaviour change is confined to `trendparse.backs` receiving multi-line tables; a table that parses fully with 2+ body rows can now back a trend. Check P4 (second table after blank line) and the cut cases in the new tests.
- `eval/run_m3.py` and `eval/t340_live.py` still build flat passages by hand (match main, not new production form).

## Round 2 (review C1, CHANGES)
Finding: U+2028/2029 survive ingest; next to a `\n` they were stripped as edge whitespace, erasing the blank line between two tables, so a headerless second table fused onto the first and an invented trend exported (reviewer rows a01-a06). The earlier claim "a rare separator only flattens" was wrong.
Fix: `keep_lines` returns `" ".join(text.split())[:cap]` (main's form) if the text contains any of `\v \f \x1c \x1d \x1e \x85 U+2028 U+2029`. Docstring corrected.
Tests: rows a01-a06 added to `test_tender_claimcheck_t351.py` (each invented row blocks in the kept form; 4 honest rows h01-h04 still export).
Results: t351 file 161 passed; full suite 10681 passed, 0 failed; compare 2475 calls 0 block->export; --fresh 25 rows 0 INV block->export.
