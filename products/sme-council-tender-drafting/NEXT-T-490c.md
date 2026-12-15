# NEXT for T-490c (branch p/sme-council-tender-drafting/T-490c, head 4adaac53 + review commit)

Status: reviewer CHANGES twice (reviews/T-490c-review.md, Re-check 1). Not merged.

Good parts (reviewer: correct in both rounds): B-488-4 extra-figure check reads mn/mln/Mio/MM/millions/thousand, middle dot, underscore, U+066C, space-before-comma, e6 (only adds blocks); B-488-3 £5 mn/mln/Mio support a £5m claim.

Blocking: the space-grouped join ('£12 500' -> 12500) still decides "figure ends here" from the QUOTE. A model-added '.' or ',' at quote end (passage "Price £12 500 units sold.", quote "Price £12 500.") exports a £12,500 claim; main blocks.

Decision (run ab61, see DECISIONS.md): next run REMOVES the space-grouped join entirely (leave '£12 500' failing closed, as on main), keeps the mn/mln/Mio and B-488-4 parts, keeps the reviewer's leak rows as must-block tests, then re-review + full backend suite on the exact tree, then merge.

Full-suite tips: `pip install -r app/backend/requirements-dev.txt` (fakeredis, hypothesis); run with `RL_invariant=1` so reportlab PDF param ids match across xdist workers (otherwise "Different tests were collected").

Update (run ab61, after hand-off): the full suite on 4adaac53 with `RL_invariant=1 -n 8` collected fine and finished with exactly one failure: tests/test_tender_caps_t253.py::test_ai_task_cap_per_tenant (409 duplicate_document). Likely caused by the flag itself: invariant mode makes generated PDFs byte-identical, so the upload dedupe rejects the second one. That is not from this branch. Better: run the suite without RL_invariant and with `-n 8`, and if the collection mismatch appears, run tests/test_tender_ingest.py separately without xdist and the rest with `-n 8 --deselect` that file, or ask the reviewer to confirm the t253 test also fails on main with RL_invariant=1.
