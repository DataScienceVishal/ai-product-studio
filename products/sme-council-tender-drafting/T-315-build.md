# T-315 build note: attestation scorer for the amended T-312 demo bar

Branch p/sme-council-tender-drafting/T-315. Added eval/score_attest.py and app/backend/tests/test_eval_score_attest.py.

Run (product dir, app/backend on PYTHONPATH like the other eval drivers):


## Definitions (reuse of the app's gate)
- Blocking claim:  semantics (supported and rule-decided opinion never block).
- An attestation lifts only what  lifts: . contradicted, unchecked and any unknown verdict are hard. Rows with error_type, or blocked with no claims, are hard. The scorer refuses to run if gate.ATTESTATION_ENABLED is off.
- attestations_needed counts blocking unsupported CLAIMS (the gate attests per claim id; a row has no ids, so one entry = one claim; two claims on one span count twice). For a hard-blocked row it is the count of unsupported claims only and is not used in the median.
- Bar 1: invented surfaced = hard_block or attestations >= 1, 15/15. seeded_surfaced (run_m3.on_seeded) reported separately.
- Bar 2: median over ALL honest drafts, hard-blocked = +inf, must be <= 2.

## Sanity run on the spent set (informational, t293w v2)


Honest 15: 0 attestations 7, <=2 13, >2 0, hard 2 (S293W-01, S293W-15); median (hard as +inf) 1.
Invented 15: surfaced 15/15, seeded_surfaced 15/15.
BAR1 PASS, BAR2 PASS on this spent set (not a fresh sealed set, so not a demo-bar result).

Full output:


## Tests
- New: 15 tests in tests/test_eval_score_attest.py, 15 passed (unsupported-only, per-claim counting, contradicted/unchecked/unknown hard, error rows, opinion rule vs model, switch off, median with hard blocks, seeded-surfaced logic, bar1 15 needed, CLI).
- Full backend suite on the final code tree (this note is the only later change): , local Postgres 16, venv from requirements-dev.txt plus pytest-xdist: **8787 passed, 1 skipped, 46 xfailed, 1 failed** (590 s).
- The 1 failure: tests/test_tender_claimcheck_t287.py::test_code_scan_still_linear, a wall-clock ratio assert (t(8000)/t(4000) < 3.0, got 3.09) under 4-worker load; the file passes alone (54 passed, 3 xfailed). Not touched by this change. Effective count with it passing: 8788 passed.
