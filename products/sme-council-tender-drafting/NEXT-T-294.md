# NEXT for T-294 (written by run 089a, 2026-12-02)

Branch head before this note: 7d8424aa. Not merged; main unchanged.

## Done this run
- R5 G1: `_forward_tail` guard fires on any following number (not only £). R5 G2: backward bind only over `_BACK_GAP_W` limit wording.
- R6 (lead-found on adv5): the previous figure keeps its forward run when a plain number follows (`_attached_forward(..., guard=False)` for the prev check).
- Lead harness on 7d8424aa: g1 0 new (invented exports 117,229 -> 10,472, 0 honest regressed), g2 0 new, adv 0 new, adv4 only the 8 accepted oracle rows, adv5 only the 42 ambiguous r5.9/r5.10. Full suite 5194 passed / 1 skipped / 19 xfailed (reviewer).

## Review 6: CHANGES (reviews/T-294-review6.md, adv6 = 50,568 probes, 377 clear new)
1. H1 (306, from G2): a non-limit word with no separator ("currently", "approximately") drops the backward cover and the figure binds forward. Fix: separator in gap -> may fall through to forward; non-limit gap without separator -> None.
2. H2 (120, borderline, from G1): compute `fwd_any = _forward_tail(..., guard=False)`; if back is set and fwd_any differs -> None.
3. H3 (71, older than R5): "PL insurance with a £5m excess / with £5m in reserve / for the £5m contract". Fix: source-side licence for the filler drop needs a phrase grammar for the gap (not a word bag) AND clause end / "," / "and" / "per claim" after the figure. See review lines 118+.

Next run: apply 1-3 with the review's must-block rows as tests, rerun g1/g2/adv/adv4/adv5/adv6 + spot4-7 (harness dir via T294_HARNESS_DIR; run.py <backend> <probes> <out>; review used run2.py/an6.py for adv6), full suite, review 7.
Local setup: python venv from app/backend/requirements-dev.txt; `service postgresql start` and create role studio/studio + db starter_test.

## Run 2026-12-02 (review-6 fixes verified, R7)
Code: H1/H2/H3 from 901ff696 now have tests (`test_r6_*`, `test_r7_*` in tests/test_tender_claimcheck_t294.py, 19 new). Two further generic fixes
found by adv6: (a) `_STRICT_GAP` accepts a leading "insurance/policy/cover" word (the cover span ends before it, so H3 had
blocked the honest "insurance of £5m" short quote, failing 6 existing tests); (b) `_COVER_CUT` no longer treats the full stop of
"approx." / "c." / "ca." / "est." / "apx." as a sentence end ("PL insurance (approx. £5m) EL insurance" exported the EL claim);
(c) in strict mode a bare cover list ("A insurance - B insurance - £5m") is not licensed for the filler drop.
Known pre-existing (main identical): short quote of "insurance cover of up to £5m" blocks; pinned in a test with the full quote.

Harness (T294_HARNESS_DIR=/tmp/claude-0/h/, main f7570528 vs branch):
| set | invented exports main -> branch | CLEAR NEW | honest regressed |
|---|---|---|---|
| g1 | 117,229 -> 11,044 | 0 | 0 |
| g2 | 19,157 -> 10,909 | 0 | 2,427 (FY "2025/26" vs "2025-26" count rows, the intended T-294 part-2 fail-closed; not re-baselined vs R5) |
| adv | 3,270 -> 380 | 0 | 56 (identical at 7d8424aa) |
| adv4 | 4,122 -> 2,926 | 8 (accepted r4.19/r4.24) | 201 (R5 head: 187) |
| adv5 | 3,592 -> 2,850 | 28 (all r5.9/r5.10, subset of accepted 42) | 0 |
| adv6 | 5,546+3,214+267+263 -> 5,441+3,214+41+243 | 0 clear, 0 border; 10 modality (pre-existing class, see review suggestions) | 0 (honest-cost: 33 gained) |
| spot4-7 | main [0,0,0,1,0,0] spot4 only | all branch rows 0 | n/a |
spot4: main exports 1 row, branch 0. spot5, spot6, spot7: all 0 on both.
adv4 note: branch exports 232 more invented rows than R5 (7d8424aa) on adv4 but all are rows main also exports (NEW unchanged); worth a look in review 7.

Full suite (exact final tree, `pytest -n 4`, junit): 5233 tests, 0 failures, 0 errors, 20 skipped/xfailed (1 skip + 19 xfail) = 5213 passed.
One timing flake seen under -n 4 load: tests/test_tender_claimcheck_t287.py::test_code_scan_still_linear (passes alone and on rerun).
Left open: modality cue ("do not hold", "no", "seeking") exports the filler short quote (10 adv6 rows) - separate task, same as on main with whole-passage quote.
