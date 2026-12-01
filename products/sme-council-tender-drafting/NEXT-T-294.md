# NEXT: T-294 (run 34fa hand-off, 2026-12-01T21:00Z)

State: branch head after re-review 9b0b0725 + this note. Re-review CHANGES (reviews/T-294-rereview.md). Do NOT merge.
The builder's C1/C2 fixes (f3cf885e) close the 12 named review rows, but the reviewer's independent harness
(eval/t294_rereview_harness/, set T294_HARNESS_DIR for outputs; gen.py -> run.py on each tree -> an.py) still finds
1,454 invented claims that block on main and export on the branch (insurance 175, FY/count 1,279).
Full suite on f3cf885e: 5143 pass / 1 skip / 11 xfail.

Must-fix:
1. R1 (C2 open), claimcheck.py: :634 figure-in-cited-sentence-but-not-in-quote path skips _counts_ok; :732-736 seg_fys
   checks FY per sentence, not per figure; :740/:744 skip table cells and noun-less counts.
   Repros (must block): "We employed 14 staff in 2024-25" vs "Staff numbers: 14 in 2025/26 and 12 in FY24/25.";
   "Our headcount in FY25/26 was 3" vs "We employed 14 staff in 2025/26 across 3 depots."
2. R2 (C1 open), claimcheck.py: _bound_cover :530-551 binds a figure to the previous figure's cover in figure-first and
   comma-after passages, so _cover_bound (:793) strips filler at :692.
   Repro (must block): "We have public liability insurance with a limit of indemnity of £5m" vs
   "We hold £10m of public liability insurance and £5m of motor fleet insurance."
Recommended (Studio Lead, run 34fa): if R1 does not close in one slice, take the reviewer's safe split: ship the cover
fix and keep main's exact FY spelling (drop the FY canonical key) until each count is checked against its own year.
Accept on: differential 0 new invented exports on BOTH harnesses (builder's and reviewer's), grid 0/72 + 24/24, full suite green.
Known, fails closed (OK for now, log to T-289): ~2,100 honest synonym blocks ("14 staff" vs "14 employees").

---
Previous note (builder, run 34fa):
# T-294 build note (after review CHANGES: C1 and C2 fixed)

Branch p/sme-council-tender-drafting/T-294. Do not merge before re-review.

## Commits (on top of review e28fd4b9 / note 8bdd20a)
1. T-294 fix review C1 and C2 (claimcheck.py, tests)
2. T-294 count check lazy (quote, then cited passages), skip standard codes (ISO 9001 etc.)

## What changed
- C1: `_COVER_FILLER` ("with a limit of indemnity of", "per claim") is stripped only when `_cover_bound` says every pound figure of the
  claim is bound to a cover type that also binds the same figure in the source. Otherwise the words stay (main's behaviour).
  Cover types outside the list (goods in transit, hirer's, third party, marine ...) are now generic cover terms named by the
  1-3 words before insurance/cover/liability/indemnity, so they bind and conflict like listed types. The cover test now also
  runs when the claim holds only a generic cover term.
- C2: new `_counts_ok`: a claimed count with a noun after it needs that noun beside the same figure in the quote (else in the cited
  passages): after it, or as its "noun: 14" label (a label word cut off by another figure does not count). The claim's financial
  year must be one of the FYs in that source sentence when it names any. Skips pound figures, percentages, years, table cells, ISO/BS codes.

## Differential harness (main vs branch, same ClaimItem; ~350k insurance probes, ~6.7k FY probes; rebuilt, with a truth oracle)
| | invented exported main | invented exported T-294 (before fix, as reviewed) | invented exported now | NEW invented exports vs main |
|---|---|---|---|---|
| g1 insurance (309,096 invented) | 10,584 | 560 new at first rerun of my rebuilt harness | 3,552 | 0 |
| g2 FY/counts (5,152 invented) | 472 | 89 new at first rerun | 0 | 0 |
Honest exported: g1 13,482 -> 20,352; g2 108 -> 292. Honest exported on main but blocked now: 0 in both sets.
Grid (tests): rebuilt grid 0/72 invented exports, honest 24/24.

## Tests
- tests/test_tender_claimcheck_t294.py: 68 passed (adds 12 C1 and 11 C2 must-block rows, 10 honest rows).
- Full backend suite (pytest -n 4, local Postgres 16, Python 3.13): 5143 passed, 1 skipped, 11 xfailed, 0 failed.
  (An intermediate run had 3 failures: lazy-scope test, T-230 name-in-other-sentence, ISO 9001 code; fixed in commit 2.)

## For the reviewer
- `_counts_ok` is new blocking logic on claims whose figure IS in the quote (also on main-identical FY spellings): honest claims that
  use a different noun than the source ("14 staff" vs "14 employees") now block (fail closed).
- Known and left alone (may go to T-289): table figures get no cover binding; per-claim vs aggregate swaps; "£10m each" binds the last cover only.
