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
