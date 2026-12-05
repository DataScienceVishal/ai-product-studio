# T-342 build: tie ledgers to approvals, close sealed_t340

Branch `p/sme-council-tender-drafting/T-342`. Code commit `2acc19d9c48690e779e1e1dc543925e4be8bd2a6` (the commit after it only adds this note).

## What changed
- L1, `eval/ledger.py`: each `APPROVALS` entry has a `"ledger"` file name (`ledger.jsonl` for Q-19, `ledger_q23.jsonl` for Q-23). `Ledger.__init__` raises `BudgetConfigError` when a non-dry ledger's file name is not its cfg's approval's name (also for an approval with no pinned name). Q-23 cfg on `ledger.jsonl`, Q-19 cfg on `ledger_q23.jsonl`, and either cfg on a fresh name are refused. Dry ledgers write nothing and are exempt.
- Test-only way to get a temporary live ledger: a temp directory with the approval's own file name, e.g. `tmp_path/"x"/"ledger.jsonl"`. The name is still enforced. Residual limit: the check is on the file NAME, not the directory; the CLIs hard-code the committed pairs (t340_live.py, run.py, run_m3.py, tune_v2.py, tune_v4.py all verified by grep and by the suite).
- L2: `sealed_t340` added to `APPROVALS["Q-23"]["closed"]` and `"closed": true` in `eval/budget_q23.json`. No new group added; a T-341 run needs a fresh approval.
- L3: `scored_preflight_worst_usd` is required again when qid is Q-19.
- M1: already fixed on main (the dry-run test compares the ledger before and after); kept.
- Tests: `tests/test_eval_ledger_q23.py` gains the four refusal cases, the happy paths, the closed-group hold refusal (nothing written), an unknown-approval case and the Q-19 required-key case; hold-arithmetic tests re-open the group on a copy of the cfg. Other tests that used temp ledgers named `l.jsonl`, `live.jsonl` etc. now use `<tmpdir>/ledger.jsonl` (v33, v34, v35, l4, tune_v2, eval).

## Verify
`cd products/sme-council-tender-drafting/app/backend && python -m pytest -q -n 4 -o addopts=""` (py3.13, local Postgres 16 started with `service postgresql start`; `pip install -r requirements-dev.txt pytest-xdist` was needed in this sandbox).
Result on commit 2acc19d9: **9525 passed, 2 skipped, 48 xfailed, 0 failed** (704 s). The t287 timing test did not flake. No model calls, no network, zero spend.
