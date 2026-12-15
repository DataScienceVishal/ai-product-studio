# NEXT for T-490c (branch p/sme-council-tender-drafting/T-490c, head 4adaac53 + review commit)

Status: reviewer CHANGES twice (reviews/T-490c-review.md, Re-check 1). Not merged.

Good parts (reviewer: correct in both rounds): B-488-4 extra-figure check reads mn/mln/Mio/MM/millions/thousand, middle dot, underscore, U+066C, space-before-comma, e6 (only adds blocks); B-488-3 £5 mn/mln/Mio support a £5m claim.

Blocking: the space-grouped join ('£12 500' -> 12500) still decides "figure ends here" from the QUOTE. A model-added '.' or ',' at quote end (passage "Price £12 500 units sold.", quote "Price £12 500.") exports a £12,500 claim; main blocks.

Decision (run ab61, see DECISIONS.md): next run REMOVES the space-grouped join entirely (leave '£12 500' failing closed, as on main), keeps the mn/mln/Mio and B-488-4 parts, keeps the reviewer's leak rows as must-block tests, then re-review + full backend suite on the exact tree, then merge.

Full-suite tips: `pip install -r app/backend/requirements-dev.txt` (fakeredis, hypothesis); run with `RL_invariant=1` so reportlab PDF param ids match across xdist workers (otherwise "Different tests were collected").
