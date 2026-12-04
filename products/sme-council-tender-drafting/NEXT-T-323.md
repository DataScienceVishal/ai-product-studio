# NEXT T-323 (drafter fix after L4)

Done (run b256, 2026-12-04, offline, no spend):
- Sealed drafting set eval/probes/T-323/items.json (DS01-DS18: 6 partial traps, 6 multi-part with one missing sub-part, 6 answerable with exact scope), written blind to the prompt. Spent after ONE T9 run; never tune on it twice.
- draft:v4 (INACTIVE; DRAFT_SPEC stays v2): v2 rules 1-4 verbatim + an end-of-draft self-check (sub-parts, scope words, partial figures).
- eval/tune_v4.py (phase T9, group tuning_v4 $0.15 from scored_l4 0.97 -> 0.82; total $6.00). See T-323-build.md.
- Gate: reviewer review at reviews/T-323-review.md; full suite on 1a3faad9 (see board line for result).

Next:
1. If reviewer PASS and suite green: merge to main.
2. Live tuning (inside $0.15): `python -m eval.tune_v4 preflight --items eval/probes/T-323/items.json`, then v2 and v4, K=2 each, same items (`run --live --items ... --spec v2|v4 --tag ... --k 2`), then `report`. Needs Azure env vars (see NEXT-T-229-L4.md).
3. Freeze rule (pre-register before running): v4 freezes only if on BOTH repeats it beats both v2 repeats on partial/missing marker rate and sub-part coverage, and is no worse on scope fidelity and must_not_claim hits.
4. The L5 scored rerun needs Q-22 (eval cap +$1.50, ask-first). Without a yes, stop after step 3.
