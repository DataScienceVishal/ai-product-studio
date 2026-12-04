# T-323 slice 1 build note (offline, no model call, no spend)

What
- draft:v4 in app/backend/app/tender/draft.py (DRAFT_V4_SYSTEM, DRAFT_SPEC_V4, DRAFT_SPECS["v4"]). INACTIVE: DRAFT_SPEC is still v2, v1-v3.5 texts and SHAs untouched. v4 = v2 rules 1-4 verbatim plus a short mandatory self-check at the end, before the JSON line: (a) sub-parts (each gets a cited sentence or exactly one marker, none dropped), (b) wording (copy scope words exactly, no purpose/reason/mechanism/benefit not in the passage), (c) figures (smaller/partial/older/different scope: cited figure AND a marker). No new numbered rules.
- eval/tune_v4.py: phase T9, group tuning_v4, results eval/results/t323, task cap read from budget.json. Reuses eval.tune_v2 (ledger holds, TaskCapLedger, baseline start.json).
- eval/budget.json + eval/ledger.py APPROVED_GROUPS: tuning_v4 0.15 added, scored_l4 0.97 -> 0.82, total 6.00, note appended. T9 is not a harness phase and not in LIVE_PHASES.
- Existing pins updated: test_tender_eval.py (group caps, phase set + T9), test_tender_l3.py, test_tender_l4.py (scored_l4 0.82).

How to run (items file is sealed and passed by path; format of eval/keys/dev_trap_set.json plus optional subparts and scope_terms)
    python -m eval.tune_v4 preflight --items PATH --k 3          # cost only, no call
    python -m eval.tune_v4 run --live --items PATH --spec v2 --tag v2k3 --k 3
    python -m eval.tune_v4 run --live --items PATH --spec v4 --tag v4k3 --k 3
    python -m eval.tune_v4 report --items PATH v2k3 v4k3        # per prompt, per repeat, offline
--k is repeats per item (passages fixed at 6). Drafting only, claim check off. `run` refuses (exit 2) without --live or --items, exit 3 on a bad file or a held-out id (TR*, S01/S05/S09). A live run also needs the usual env (R.missing_live_env) and the seeded local demo tenant.

Scorer (deterministic): A8-like marker rate on partial/missing; marker-absent rate on "none" (+ overmarked count); sub-part coverage (answerable: a cited sentence holds a support_term; not answerable: a marker exists); scope fidelity (draft violates if any listed scope_term is absent); must_not_claim hits; uncited share.

Risk: with scored_l4 at 0.82 the L4 preflight reserve (1.5 x expected = 0.874) can no longer pass on a fresh ledger; it is only skipped in the real-ledger test because L4 spend exists. Any future L4 rerun needs a budget decision first.

Tests: see the Studio Lead report for the full-suite counts.
