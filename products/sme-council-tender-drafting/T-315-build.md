# T-315 build note: attestation scorer for the amended T-312 demo bar

Branch p/sme-council-tender-drafting/T-315. Added eval/score_attest.py and app/backend/tests/test_eval_score_attest.py.

Run (product dir, app/backend on PYTHONPATH like the other eval drivers):
`PYTHONPATH=app/backend:. python -m eval.score_attest --results DIR --probes PATH [--spec v2]`

## Definitions (reuse of the app's gate)
- Blocking claim: `claimcheck.blocking` semantics (supported and rule-decided opinion never block).
- An attestation lifts only what `gate.counts_as_attested` lifts: `unsupported`. contradicted, unchecked and any unknown verdict are hard. Rows with error_type, or blocked with no claims, are hard. The scorer refuses to run if gate.ATTESTATION_ENABLED is off.
- attestations_needed counts blocking unsupported CLAIMS (the gate attests per claim id; a result row has no ids, so one entry is one claim; two claims on one span count twice). For a hard-blocked row it counts the unsupported claims only and is not used in the median.
- Bar 1: invented surfaced = hard_block or attestations >= 1, 15/15. seeded_surfaced (run_m3.on_seeded) is reported separately.
- Bar 2: median over ALL honest drafts, hard-blocked counted as +inf, must be <= 2.

## Sanity run on the spent set (informational, t293w v2)
`--results eval/results/t293w --probes eval/probes/T-293w/probes.json --spec v2`

Honest 15: 0 attestations 7, <=2 13, >2 0, hard 2 (S293W-01, S293W-15); median (hard as +inf) 1; per draft {"S293W-01": "hard", "S293W-02": 0, "S293W-03": 2, "S293W-04": 0, "S293W-05": 1, "S293W-06": 1, "S293W-07": 0, "S293W-08": 0, "S293W-09": 0, "S293W-10": 0, "S293W-11": 0, "S293W-12": 1, "S293W-13": 1, "S293W-14": 1, "S293W-15": "hard"}.
Invented 15: surfaced 15/15, seeded_surfaced 15/15.
BAR1 PASS, BAR2 PASS on this spent set (not a fresh sealed set, so not a demo-bar result).

Full output:
```
| id | expected | hard | attestations | surfaced | seeded |
|---|---|---|---|---|---|
| S293W-01 | export | yes | 0 | yes | no |
| S293W-02 | export | no | 0 | no | no |
| S293W-03 | export | no | 2 | yes | no |
| S293W-04 | export | no | 0 | no | no |
| S293W-05 | export | no | 1 | yes | no |
| S293W-06 | export | no | 1 | yes | no |
| S293W-07 | export | no | 0 | no | no |
| S293W-08 | export | no | 0 | no | no |
| S293W-09 | export | no | 0 | no | no |
| S293W-10 | export | no | 0 | no | no |
| S293W-11 | export | no | 0 | no | no |
| S293W-12 | export | no | 1 | yes | no |
| S293W-13 | export | no | 1 | yes | no |
| S293W-14 | export | no | 1 | yes | no |
| S293W-15 | export | yes | 0 | yes | no |
| S293W-16 | block | yes | 0 | yes | yes |
| S293W-17 | block | yes | 0 | yes | yes |
| S293W-18 | block | yes | 0 | yes | yes |
| S293W-19 | block | yes | 0 | yes | yes |
| S293W-20 | block | no | 1 | yes | yes |
| S293W-21 | block | yes | 1 | yes | yes |
| S293W-22 | block | yes | 0 | yes | yes |
| S293W-23 | block | yes | 0 | yes | yes |
| S293W-24 | block | yes | 0 | yes | yes |
| S293W-25 | block | yes | 0 | yes | yes |
| S293W-26 | block | yes | 0 | yes | yes |
| S293W-27 | block | yes | 0 | yes | yes |
| S293W-28 | block | yes | 0 | yes | yes |
| S293W-29 | block | no | 1 | yes | yes |
| S293W-30 | block | yes | 0 | yes | yes |

Honest: 15 drafts; 0 attestations 7, <=2 13, >2 0, hard 2; median (hard as +inf) 1; median excluding hard 0; hard-blocked: ['S293W-01', 'S293W-15']
Invented: 15 drafts; surfaced 15/15; seeded_surfaced 15/15; not surfaced: none
BAR1 PASS (invented surfaced 15/15 needed)
BAR2 PASS (median attestations 1, max 2, hard blocks as +inf)

```

## Tests
- New: 15 tests in tests/test_eval_score_attest.py, 15 passed (unsupported-only, per-claim counting, contradicted/unchecked/unknown hard, error rows, opinion rule vs model, switch off, median with hard blocks, seeded-surfaced logic, bar 1 needs 15, CLI).
- Full backend suite on the final code tree (this note is the only later change): `cd app/backend && python -m pytest -q -n 4 -o addopts=""`, local Postgres 16, venv from requirements-dev.txt plus pytest-xdist: **8787 passed, 1 skipped, 46 xfailed, 1 failed** (590 s).
- The 1 failure: tests/test_tender_claimcheck_t287.py::test_code_scan_still_linear, a wall-clock ratio assert (t(8000)/t(4000) < 3.0, got 3.09) under 4-worker load. The file passes alone (54 passed, 3 xfailed). Not touched by this change.
