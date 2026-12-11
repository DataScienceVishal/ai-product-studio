# T-375 build: coordinated subjects need every head backed

Change (app/backend/app/tender/trendclaims.py): `_coord_heads` splits the pre-verb subject on commas, and, both, as well as, too, alike, included, also, plus.
With two or more content conjuncts, `_mult_backed` now requires the old single-subject check AND a backed row for every conjunct (`_mult_backed_one` with a subject override). Block-only by construction (an extra AND). Also `allowing`/`permitting` added to `_OPEN`, so such clauses are skipped like other adjuncts (fixes q08).

Tests: app/backend/tests/test_tender_trendclaims_t375.py, 30 tests, pass. With trendclaims.py reverted to main, 13 fail (the invented rows plus q08).

Probe flips, main vs branch (raw / flat / apply_rules):
- T-366c-probe: invented block->export 0; honest export->block 0; invented export->block: r01, r10.
- T-366c-probe2: no changes (l12/l14 SB2 twins stay fail-closed; not retried, no cheap safe fix).
- T-366c-probe3: invented block->export 0; v01, v04, v05, v06, v07 export->block (v02, v03 untouched, outside the coordination class); honest export->block 0; q08 raw block->export (honest).
Known cost: a list inside a prepositional phrase ("Staff in sales and marketing doubled") now needs a row for each noun, so it can block an honest claim; fail closed.

## Round 2 (reviewer CHANGES: honest compound nouns blocked)

Fix (trendclaims.py `_mult_backed`): the every-head rule is enforced only for a coordinated piece that some cited table row label matches (`_row_matches`). A piece with no row of its own ("Health and safety training", "sales and marketing", "trainees") is left to the existing single-subject check. Still block-only versus main for the invented forms.

Tests: 9 honest compound-noun cases (reviewer h07-h14, h17) added to test_tender_trendclaims_t375.py; they export.

Probe flips, main vs branch (raw / flat / apply_rules), run with /tmp/v13 python:
- T-375-probe (33): honest export->block 0 (h07-h14, h17 match main). Invented export->block: i01, i02, i03, i10, i14, i15. Invented block->export: 0. i12 (Staff, permitting volunteers, doubled) block->export on raw and production: the `_OPEN` change, read literally the subject Staff did double (reviewer classes it ambiguous).
- T-366c-probe (90): invented export->block r01, r10; honest export->block 0.
- T-366c-probe2 (36): no changes.
- T-366c-probe3 (19): invented export->block v01, v04, v05, v06, v07; q08 (honest) raw block->export; honest export->block 0.
Correction: "block-only by construction" holds for the coordination rule, not for the `_OPEN` allowing/permitting change (i12).
