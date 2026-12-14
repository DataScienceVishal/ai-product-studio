# T-476 build: T-305 review leftovers S1-S5 (claimcheck.py), no behaviour change

Branch `p/sme-council-tender-drafting/T-476` from origin/main. Code: `app/backend/app/tender/claimcheck.py`. Not merged.

## What changed
- S1: `_missing_in_context` computes `mcls = _claim_sign_class(m)` once per claim figure, outside the `any(...)` generator.
- S2: `_bare_cell` computes `sign`/`tsign` only under `if cls:` (both are empty otherwise).
- S3: `_signed_cells_only` drops the nested `other()` closure. It computes `is_other` once per source figure and states the verdict as `t302_block or t305_block`, one comment each.
- S4: `_bare_cell` is reverted to the narrow minus set `[-U+2212 U+2013 U+2014]` (the claim side reads only these as a sign), with a comment. This only narrows a pass path. Outcomes did not move: see below.
- S5 + C1 property test: new `tests/test_tender_claimcheck_t476.py`.
  - 144-pair grid of claim sign (none, +, 8 minus-likes, `minus`, `down`) x cell sign (none, +, 8 minus-likes, `minus 30`, `30-`), run through `apply_rules` in both placements (A and B). Each outcome is pinned to what main exports/blocks at T-476 (62 exports, 82 blocks), and a second test states the rules (no plus claim backed by a minus cell, no minus claim by a plus cell, no unsigned claim by a signed cell; same-sign honest claims export).
  - S5 known limits: `Eastvale —30 staff` reads signed (documented-behaviour test); `30+` vs `| 30+ |` and `minus 30` vs `-30` under a mismatched column are strict xfail, the suite's convention for a known limit.
  - Test bodies take about 1.5 s; the file's wall time of about 20 s is the conftest database setup.

## Proof of no behaviour change
- `reviews/T-305-probe.py`: 375 rows, 750 placements. Output of main and the branch is byte-identical (`cmp`). main-block -> branch-export 0, new blocks 0, still-export 278.
- `reviews/T-302-probe.py`: 116 rows, 232 placements. Byte-identical. 0 block -> export, 0 new blocks.
- The 144-pair grid (288 placements): identical on main, on the S1-S3 tree with the wide minus set, and on the final tree with the narrow set.

## Tests
- t305 + t302 + t321: 265 passed on the S4-reverted tree (before adding t476).
- t476: 290 passed, 2 xfailed.
- Full backend suite (`TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/tender_test python -m pytest -q -n 4 -o addopts=""`, local Postgres 16): **14451 passed, 73 skipped, 39 xfailed, 1 failed** (758 s). The 1 failure is the wall-clock assertion `test_tender_claimcheck_t321.py::test_apply_rules_30kb_span_length_quote_is_fast[up 5 ]` (3.12 s against a 3.0 s limit, with four workers loading the CPU). It passed 3 of 3 re-runs alone (22 passed each). It is the same timing flake family as the t287 one in T-305-build.md, not caused by this change (the patch only reorders sign computation). Earlier full runs on T-305: 14162 passed; this run adds the 290 t476 tests, and the two xfails are the new strict ones.
- The full run was on the code tree of commit da9f52db; the only later change is this note.
