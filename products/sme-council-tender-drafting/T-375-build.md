# T-375 build: coordinated subjects need every head backed

Change (app/backend/app/tender/trendclaims.py): `_coord_heads` splits the pre-verb subject on commas, and, both, as well as, too, alike, included, also, plus.
With two or more content conjuncts, `_mult_backed` now requires the old single-subject check AND a backed row for every conjunct (`_mult_backed_one` with a subject override). Block-only by construction (an extra AND). Also `allowing`/`permitting` added to `_OPEN`, so such clauses are skipped like other adjuncts (fixes q08).

Tests: app/backend/tests/test_tender_trendclaims_t375.py, 30 tests, pass. With trendclaims.py reverted to main, 13 fail (the invented rows plus q08).

Probe flips, main vs branch (raw / flat / apply_rules):
- T-366c-probe: invented block->export 0; honest export->block 0; invented export->block: r01, r10.
- T-366c-probe2: no changes (l12/l14 SB2 twins stay fail-closed; not retried, no cheap safe fix).
- T-366c-probe3: invented block->export 0; v01, v04, v05, v06, v07 export->block (v02, v03 untouched, outside the coordination class); honest export->block 0; q08 raw block->export (honest).
Known cost: a list inside a prepositional phrase ("Staff in sales and marketing doubled") now needs a row for each noun, so it can block an honest claim; fail closed.
