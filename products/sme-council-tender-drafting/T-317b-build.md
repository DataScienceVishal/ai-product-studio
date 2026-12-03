# T-317b build note (step 1 only: S315-04 column exemption)

Branch p/sme-council-tender-drafting/T-317b from main. Code head 9a6119de (this note is a docs-only commit after it). S315-01 and S315-08 NOT touched.

## Change (app/backend/app/tender/claimcheck.py)
`_column_fit` calls `_full_count_completion`: the "wrong column" verdict is skipped only when ALL hold: every cell holding the figure is an n/m cell with n==m==figure; no negation in the claim (not/never/no/none/nor/yet to/fail*/without/outstanding/incomplete/unable/any n't, curly apostrophe too); no other figure in the claim ("in 2 years", "every 3 years"); every word of the row's label cell (bracketed asides dropped) is in the claim (security F4); the claim words beside the figure (minus all/complet*) are all in the row ("16 cleaners").

## Tests (tests/test_tender_claimcheck_t317.py)
34 tests in the file: 29 passed, 5 xfailed (all strict). 5 honest S315-04 variants export; 21 S315-04 leak rows must block (cleaners, 16 cleaners, COSHH, chainsaw, lone working, GDPR, refresher figure, EDGE "in 2 years" x2, not/all-not/yet to/failed/none/no, security-licence F4, first aid, fire marshal, label missing). Strict xfails: S315-01 honest (step 2), S315-08 honest newline (step 3), and 3 pre-existing negation gaps ("16 haven't", curly, "16 officers never completed") that export on main too (no other rule checks negation vs a full-count row); the exemption itself refuses them (unit test passes). Follow-up needed outside this step.
Before the fix on main: 4 honest tests fail (as intended).

## Grids (main worktree vs branch, 0 invented flips)
T-293d attack + r1..r10, T-293e attack (187 rows), T-302, T-309, T-316, T-318: output identical (diff 0). T-317 attack: 0 NEW LEAK; only changes are honest C6, C9 fixed. T-317 security probe: only changed row is fc_16of16_text (honest "16 of 16"), F2/F4 rows still block. No T-299 FY script exists under reviews/; the T-293e FY rows (fy01..) are the FY grid covered.

## Replay (PYTHONPATH=app/backend python -m eval.replay_t317)
Of 66 supported+cited claims: honest rule blocks 3 -> 2 (only S315-04 now supported); S315-01 and S315-08 still blocked (steps 2/3); 6 block-label rule blocks unchanged.

## Suite
Venv /tmp/V317 py3.13, Postgres 16 role studio. Full backend (-n 4): **8890 passed, 1 skipped, 51 xfailed, 0 failed** (402 s) on code head 9a6119de.
