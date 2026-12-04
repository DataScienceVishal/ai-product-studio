# NEXT: T-331 (run d0d2 hand-off, 2026-12-04T21:00Z)

Branch head after review: 6ba94630. Reviewer verdict: CHANGES (reviews/T-331-review.md).
Build 15c30b60: suite 9373 pass / 0 fail; t326_measure identical to main (qa-honest 0/168); probes identical to main; timing fine.

Do next (one builder round, then reviewer re-check):
1. C1 (blocking, regression): claimcheck.py ~2195. Pieces after and/or that start with a determiner or `it` are dropped by `_list_item`, so `for payroll and the pension scheme`, `for resale and our VIP clients`, `or any emergency call-outs`, `and IT support` now pass (main flags them). Strip the leading determiner and test the rest instead of returning []. Reviewer's scratch patch restored all determiner rows with no honest change. Handle `IT support` (capital IT is not the pronoun) separately.
2. C2 (blocking, narrow): ~2202. A 3+ word piece ending in -ly is dropped whole (`emergency cover daily`, `fleet cover weekly`, `export to Italy` pass). Strip only the adverb; never treat a capitalised word as an adverb. Prefer a short adverb list over `_LY_NOUNS`.
3. Add tests for every review probe row; rerun full suite, t326_measure, probe327*.
Follow-ups for the board (non-blocking): list end misses `then`/`plus`/`as well as`/trailing `, X.`; 4+ word items fail the whole list; `contract management` vs "managing the contract" stem mismatch; xfail for `and kept dry`.
