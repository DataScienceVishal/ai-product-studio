# NEXT for T-257 (run 8a42, 2026-12-01)

Branch head e775e2bf (build 52291484 + review). Reviewer CHANGES: reviews/T-257-review.md.
Fix next run, then re-review and the full suite on the exact tree (venv: pip install -r app/backend/requirements-dev.txt; local Postgres):
- C1 (critical): code blanking hides a missing name at sentence start ("Halverton QMS-07 audit was passed [E-1]" flags on main, passes on branch). Blank only the code span, keep the neighbour tokens visible to the name rule (claimcheck.py ~741/755).
- C2: two one-word value cells ("Held | Yes") pass as a labelled row quote and the wrong row is picked (~376). Require the label cell to match, or a minimum content length per cell run.
- C3: _REF_CODE is quadratic on slash-joined text (45s at 32k segments). Make it linear and add a timing test like T-273's.
- S21: direction check only adds flags; fine, but document it. S22: the "2025/26" fiscal-year token is the cause of the £0.412m / 93.1% false flags; make that a separate generic follow-up (not tuned on eval/probes/T-257, which is spent).
Held-out score already taken on 52291484 (eval/probes/T-257/scores/REPORT.md): catch 16/27 -> 21/27, false flags 5/28 both. Do not re-score on that set to tune.

## Review round 1 fixes (code at 676c8c43; this note is the only later change)
- C1: `_blank_present_codes` now also returns the capitalised runs touching a blanked code; `names_missing` checks them even at sentence start ("Halverton QMS-07 audit", "CERT-QMS-0001 Halverton"). Common first words and pointers ("See", "Ref") are dropped from the run.
- C2: `quote_cell_row` accepts a run of cells only if it starts the row or holds a cell of two or more words; two matching rows return None (ambiguous).
- C3: `_REF_CODE` lookbehind excludes "/" and segments are capped at 40 chars (linear); evidence codes cached (`_evidence_codes`).
- S21: docstring on `figures_supported` says the direction check only adds flags. S22 not done (separate follow-up). S23/S24 documented in the `_blank_present_codes` docstring.
- Tests: tests/test_tender_claimcheck_t257b.py (24 tests). Full backend suite on 676c8c43: 4768 passed, 1 skipped, 8 xfailed, 0 failed.
