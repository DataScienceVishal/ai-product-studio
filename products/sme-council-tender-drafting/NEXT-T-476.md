# NEXT: T-476 (run a6b6 hand-off, 2026-12-14T12:15Z)

Branch `p/sme-council-tender-drafting/T-476`. Reviewer verdict CHANGES (reviews/T-476-review.md, probes in reviews/T-476-probe/).

Done: S1-S3 pure refactors (reviewer OK), S5 documented-behaviour test + 2 strict xfails, apply_rules sign grid tests/test_tender_claimcheck_t476.py. T-305/T-302 probes identical to main.

To do before re-review:
1. Revert the S4 narrowing: restore the wide `_MINUS_CH` set in `_bare_cell` (as on main) and add a comment saying why it must stay wide: `_counts_ok_in` (~l.1554-1586) relies on it to mark the figure weak, so ref-code claims like `REF-0042 changed by -30` vs a `‒30`/`－30` cell block. Narrowing moved 4,352/147,840 fuzz placements block->export.
2. Add ref-code rows (e.g. `REF-0042 ... -30` with each unicode minus cell) to the t476 grid so this is pinned.
3. Re-run the reviewer's fuzz in reviews/T-476-probe/ (must be 0 block->export vs main), the T-305/T-302 probes, and the full suite; then reviewer re-check 1.

Timing tests (t321 `up 5`, t346) flake under -n 4 on main and branch alike; not caused by this change.
