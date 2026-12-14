# NEXT T-477 slice 1 (C1 fix done, awaiting reviewer re-check 1)

Fix done: see reviews/T-477-fix1-build.md (bracket must close before any end marker; 6 BLOCK rows; grid 0 new invented). Remaining: reviewer re-check, then merge.

(Original note below.)

Branch head before this note: 7e8f0bb6 (build ff638c0c + reviews/T-477-review.md). Run 080c, 2026-12-14.

Must-fix C1 (reviews/T-477-review.md): `_RESTATE_END` (claimcheck.py ~1093, used ~1099) accepts `.`, `|`, line break or end of text
while the restatement bracket is still open, and `\.(?!\w)` accepts a `.` followed by `)`. Invented tails main blocks now export:
`(cover £5m.) excess.`, `(cover £5m.) (excess).`, `(aggregate £5m.) not held.`, `(cover £5m | excess).`, `(cover £5m\nexcess).`, `(cover £5m. pending).`

Fix: if the tail opened a bracket, require that bracket to close before any end marker; do not let `.` be followed by `)`/`]`.
Add the rows above to BLOCK in test_tender_claimcheck_t298.py. Re-run the reviewer's scratch grid (restatement words x figure spellings x
suffixes; 308 rows were new invented exports) plus adv4/6/7 and r298; must show 0 new invented exports. Then full backend suite on the
exact merged tree and reviewer re-check 1.

Everything else in the review passed (S2 numeric compare, strict xfails, look-alikes). Suggestion: `£5.000.000` and `5,0m` still export (both main and branch).
