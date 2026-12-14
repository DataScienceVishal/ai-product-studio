# T-360 build: T-356 review lows

Branch `p/sme-council-tender-drafting/T-360` (cut from origin/main). Tests and docs only; no product behaviour changed.

- S1: `test_apply_rules_16_to_64kb_ratio_is_near_linear` (tests/test_tender_claimcheck_t321.py). 16 KB vs 64 KB, best of 3 per size, interleaved, one re-measure before failing, bound 8x (geometric mean of linear 4x and quadratic 16x; catches a quadratic share of about half the linear cost, against about 4x for the 8 to 32 KB test; justified in the docstring). Checked by hand: an injected quadratic sleep was caught, linear passes.
- S2: `test_run_refuses_a_closed_group_and_writes_nothing` (tests/test_eval_ledger_q23.py): non-dry `run()` returns 7, stderr names the closed group, the output dir is not created, the provider is never touched.
- S3: EVAL.md has a new "Ledger test hook" row naming `eval.ledger._TEST_ALLOW_ANYWHERE` as the only escape.

## Tests
- Targeted (test_eval_ledger_q23.py + test_tender_claimcheck_t321.py): 98 passed.
- Full backend suite (`pytest -q` in app/backend, local Postgres 16, non-superuser role with CREATEDB): 13886 passed, 73 skipped, 31 xfailed, 0 failed (counted from the progress dots; -q output printed no summary line).
- Commit with the changes: see `git log` on the branch (this note is committed after it).
