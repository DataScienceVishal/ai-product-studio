# T-503 build: T-502 review follow-ups

Code: `app/backend/app/tender/claimcheck.py` (`_LEAD_POSSESS`, `_LEAD_QUANT_WORD`, `_superlative`, `_proper_lead`). Tests: `tests/test_tender_claimcheck_t503.py` (new), nits in `t502` and `probe_t502` tests.

## Done
- F1: the hyphen-suffix half of `_LEAD_POSSESS` is `(?i:...)`; the pronoun half is unchanged (case-aware). `DWP-Owned sites,`, `At DWP-OWNED sites,`, `At DWP-Leased premises,` block.
- S1: `based backed funded run` removed. `For Leeds-based Acme Group,`, `At Council-funded schools,`, `At NHS-funded sites,`, `At Lottery-funded sites,`, `At Council-run sites,` export (none was blocked by another rule on main). `At NHS-Run sites,` now EXPORTS (recorded; accepted either way).
- F2: `_superlative` splits on `-`, U+2010, U+2011 and tests each part. `Biggest-Ever`, `Largest-Ever`, `Largest‐ever` block; `Rolls-Royce`, `Stoke-on-Trent`, `Short-Run Press`, `Newcastle-under-Lyme` export.
- F3 (narrow): added `occupied tenanted maintained`. Left out on purpose: `led let staffed contracted`, all-caps HER and MY (pinned by tests).
- T-501 S2 quantifier lead: done as a small generic rule. In the no-location-noun branch of `_proper_lead`, a quantifier word anywhere in the run (all each every both many most several some few various numerous any) blocks. `At Each/All/Both DWP,`, `Across All DWP,` block. Lead probe honest_blocked did not move (24).
- Nits: duplicate test removed (S2), `_EV[1] +=` folded into the literal (S3), honest slice added to the fast tail test (S4): 57 honest drafts, exactly 24 block, identical on main (all are scaffold phrases like "see the evidence pack").

## Probe numbers (eval/probes/T-502/lead_probe.py, 490 drafts)
- main (`origin/main`): honest_blocked 24/398, leak_exported 0/92.
- branch: honest_blocked 24/398, leak_exported 0/92. (The probe's leak list has no row for the new shapes; those are in the t503 tests.)
- Full T-494b tail probe, `PROBE_FULL=1`: `test_tail_probe_full_no_leak` passed (leak_exported=0), 49 s.

## Suite
Full `pytest -o addopts="" -q -p no:randomly -n 8 tests` from app/backend (venv python 3.13, local Postgres 16): **16519 passed, 74 skipped, 57 xfailed, 0 failed** (393 s). `test_m2_long_runs_are_linear` did not fail.

## Not done / notes
- No-hyphen forms (`DWP Owned sites,`), `Top/Premier/Prime/Flagship` and all-caps `MY/HER/OURS` left as accepted gaps (honest-name risk).
- Lowercase `we` after an honest lead is blocked by an unrelated rule in some of my ad-hoc checks (evidence-dependent); the t503 HONEST rows use `We`, as in t502.
