# T-352 slice 1 build
New block-only module app/backend/app/tender/tailclaims.py, called in claimcheck.apply_rules after planclaims (raw and folded span). Tail = text after the first comma/semicolon/dash/bracket following the first trend word of a sentence. Any ratio (tenfold, double, times), forecast (will, forecast, next year), spelled figure (ninety, quarter), second-metric word (as did, while, also) or second trend word in the tail must also be a word of the cited quote, else block. Never exports; runs after the T-346 backing, so honest tails stay exporting only when the quote uses the word.
Probes: eval/probes/T-352-dev/probes.py, 13 rows (9 invented tails block, 4 honest twins export), raw and flat, all as expected.
Tests: tests/test_tender_claimcheck_t352.py 28 pass. Targeted t352+t350b+t350+t346+t304: 1039 tests, 0 fail, 30 skipped.
Risk: trend-word plus "while/also/too/spelled number" in a tail blocks honest claims the quote does not echo (over-blocking by design).
