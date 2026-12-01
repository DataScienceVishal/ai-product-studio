# NEXT: T-294 (run 670f hand-off, 2026-12-01T19:55Z)

State: branch head after review e28fd4b9. Reviewer CHANGES (reviews/T-294-review.md). Do NOT merge yet.
The target holes are closed (rebuilt grid 35/72 -> 0/72 invented exports; ~7,900-probe differential: insurance set 581 -> 186,
FY set 229 -> 79), but 22 invented claims that block on main now export. Fail closed first:

1. C1 (12 new exports, claimcheck.py:689-692 used at :657): `_COVER_FILLER` is stripped from every claim/scope even when
   `_cover_conflict` binds no cover (goods in transit, hirer's, third-party liability; "insurance of £5m, employers liability").
   Fix: strip filler only when both sides bind to the same cover type, or treat any "<words> insurance/liability/indemnity/cover"
   phrase as a cover type. Add the review's 12 rows as blocking tests.
2. C2 (10 new exports, claimcheck.py:264-266 and :659): FY canonicalisation (2025/26 == 2025/2026) lets claims reach weak
   count-to-noun matching ("In 2025/26 we employed 3 staff" vs "14 staff in 2025/2026 across 3 depots").
   Fix: the noun after a claimed count must sit next to that same figure in the source. Add the 10 rows as tests.
3. Then re-run the reviewer's differential harness (in the review) and the full suite; re-review.
Secondary (not blocking, may go to T-289): table figures get no cover binding (36 leaks on both trees), per-claim vs aggregate
swaps, "£10m each" binds only to the last cover named (honest false block).
After merge, T-293 (CHANGES H1-H3/M1) rebases on this; its H2 overlaps C1.
