# NEXT: T-294 R4 fix (review 4 CHANGES: F1, F2). Do NOT merge.

Fix (claimcheck.py): F1 `_bound_cover` uses the last POUND figure as prev (plain counts/years do not hide it). F2 `_forward_tail`
returns None when its cover runs straight into the next pound figure with no separator ("£10m, A insurance of £5m", "£10m with A insurance of £5m").
S1 (extra, fail closed): a backward cover cut off from the figure by a comma/;/and/or/plus/then is not bound to it.
Tests: 10 new rows in tests/test_tender_claimcheck_t294.py (7 spot5 rows + 2 joiner rows + 1 smoke).
Results vs origin/main (harness outputs in scratch dir):
- g1: NEW 0 (invented exported main 117,229, branch 9,902; honest regressed 0)
- g2: NEW 0 (main 19,157, branch 10,909; honest regressed 2,427 synonyms)
- adv: NEW 0 (main 3,270, branch 629; honest regressed 56)
- adv4: NEW 8, all r4.19/r4.24 ("£5m, B insurance", "of which £5m is B insurance"), which review 4 itself calls honest readings (oracle wrong); clear new 0 (was 42 + 8 r4.23/r4.22). honest regressed 201
- spot4 [0,0,0,0,0,0]; spot5 [0,0,0,0,0,0,0] (main spot5 all 0)
- Full suite pytest -n 4: 5173 passed, 1 skipped, 19 xfailed, 0 failed.

---
# NEXT: T-294 R3 fix (review 3 CHANGES, reviews/T-294-review3.md). Do NOT merge.

Fix (claimcheck.py): new `_forward_tail(text, end)` shared by `_attached_forward` and `_bound_cover` (S2). `_bound_cover` no longer
binds backwards when the previous figure has a forward-attached cover (everything between belongs to it; falls to this figure's
forward tail); and when the figure has its own forward cover that differs from a backward one it returns None (fail closed).
Tests: 11 new rows in tests/test_tender_claimcheck_t294.py (6 review rows + or/each variants must block; honest cyber exports or fails closed).

Results (harness in eval/t294_rereview_harness, outputs in a scratch dir, main = origin/main worktree):
- g1: invented 404,928; exported main 117,229, branch 11,044; NEW 0; honest regressed 0 vs main (branch honest 94,794 vs main 90,747)
- g2: invented 159,732; exported main 19,157, branch 10,909; NEW 0; honest regressed 2,427 (synonyms, fail closed, T-289)
- adv: invented 6,959; exported main 3,270, branch 255; NEW 0; honest regressed 83 (was 260)
- spot4: main [0,0,0,1,0,0], branch [0,0,0,0,0,0]
- Full backend suite (pytest -n 4): 5163 passed, 1 skipped, 19 xfailed, 0 failed.
Note: the forward tail in _bound_cover now also accepts a comma straight after the figure ("£5m, public liability"), as _attached_forward did.

---
# NEXT: T-294 (R1/R2 slice, safe split taken)

State: R2 closed generically; R1 NOT closed, the documented safe split was taken (FY canonical key dropped, main's exact FY spelling
behaviour restored). Do NOT merge before re-review.

## What changed (claimcheck.py)
- R2: `_bound_cover` no longer binds a figure to a cover that the previous figure claims on its right ("£10m of A and £5m of B",
  "£10m, A, and £5m, B"; helper `_attached_forward`, scale word "million" counted as part of the figure). The figure then has only
  what follows it, else None, so `_cover_bound` is False and the filler stays (main behaviour). `_cover_conflict` also reads a
  comma-after label ("insurance of £5m, goods in transit") against the source's bound cover. The "liability/indemnity cover" ->
  "insurance" normalisation is now applied only when the cover binding is verified (same flag as the filler); before it unmasked
  main's neighbour-word rule (found by the harness, 18 new exports).
- R1 safe split: `fact_tokens` has no FY canonical key; `_missing_in_context` no longer strips FY digits from scope figures.
  `_counts_ok` stays (it only blocks more). So the scope path equals main, apart from the cover rules.
- Consequence: main's FY-digits hole ("We employ 26 staff" vs "Staff: 2025/26 14") is open again, as on main; 2 tests that pinned it
  and 6 honest differently-spelled FY rows are strict xfail with reason (go to T-289).

## Numbers (reviewer harness, T294_HARNESS_DIR scratch, main = origin/main ce061ad7 worktree, branch = this head)
| set | invented | exported main | exported branch | NEW invented exports | closed |
| g1 insurance | 404,928 | 117,229 | 15,111 | 0 | 102,118 |
| g2 FY/counts | 159,732 | 19,157 | 10,909 | 0 | 8,248 |
Honest regressed (export main, block branch): g1 897 (was 4,541 in the re-review), g2 2,427 (mostly staff/employees synonyms; fail closed).
Builder's own differential harness was scratch and is not in the repo, so it was NOT re-run; only the reviewer's harness was.
Grid: 0/72 invented, 24/24 honest (tests). tests/test_tender_claimcheck_t294.py: 77 passed, 8 xfailed (9 new R1/R2 test groups).
Full backend suite (pytest -n 4, local Postgres 16, Python 3.13) on the final tree: 5152 passed, 1 skipped, 19 xfailed, 0 failed.

## Left for later (T-289)
Per-figure FY binding (table row/column, multi-FY sentence, noun-less counts, scope path) so the FY key can return; synonym set
(staff/employees/people).

---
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
