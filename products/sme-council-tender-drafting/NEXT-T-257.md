# NEXT for T-257 (run 8a42, 2026-12-01)

Branch head e775e2bf (build 52291484 + review). Reviewer CHANGES: reviews/T-257-review.md.
Fix next run, then re-review and the full suite on the exact tree (venv: pip install -r app/backend/requirements-dev.txt; local Postgres):
- C1 (critical): code blanking hides a missing name at sentence start ("Halverton QMS-07 audit was passed [E-1]" flags on main, passes on branch). Blank only the code span, keep the neighbour tokens visible to the name rule (claimcheck.py ~741/755).
- C2: two one-word value cells ("Held | Yes") pass as a labelled row quote and the wrong row is picked (~376). Require the label cell to match, or a minimum content length per cell run.
- C3: _REF_CODE is quadratic on slash-joined text (45s at 32k segments). Make it linear and add a timing test like T-273's.
- S21: direction check only adds flags; fine, but document it. S22: the "2025/26" fiscal-year token is the cause of the £0.412m / 93.1% false flags; make that a separate generic follow-up (not tuned on eval/probes/T-257, which is spent).
Held-out score already taken on 52291484 (eval/probes/T-257/scores/REPORT.md): catch 16/27 -> 21/27, false flags 5/28 both. Do not re-score on that set to tune.
