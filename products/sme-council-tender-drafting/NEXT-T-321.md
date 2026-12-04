# NEXT T-321 (reviewer CHANGES, run 8b17, 2026-12-04)

State: branch p/sme-council-tender-drafting/T-321. Build note T-321-build.md; review reviews/T-321-review.md (CHANGES).
Good: exact equivalence with main (0 diffs in 5,566 end-to-end apply_rules probes incl. 522 recorded drafts; differential tests vs tests/t321_old_impl.py). The >200 pound-figure cap fails closed (4 cases, all supported -> unsupported). Full backend suite on the branch: 9026 pass / 2 skip / 46 xfail / 0 fail.
To fix (review top issue): apply_rules is still quadratic when the quote really backs the span: 30 KB "vans: 12, " 30.4 s, "minus 30 " 32.4 s. _column_fit re-tokenises the quote and tables per figure; _counts_ok_in compares every claim figure with every source figure. Compute the tokenisation once per call, add a fail-closed cap on figures per span, and add timing tests with a span-length quote (the current 30 KB tests use a tiny quote). Also open: _last_tokens quadratic on an unspaced x'liability'x'liability' chain.
Then: reviewer re-check + security gate, full suite on the exact merged tree, merge to main.
Env tip: py3.12 venv with app/backend requirements (system python 3.11 lacks deps); local Postgres via `service postgresql start`, user studio/studio, db starter_dev.
