# NEXT T-340

Done (branch p/sme-council-tender-drafting/T-340): CLAIMCHECK_SPEC_V4 (inactive), Q-23 approval path in eval/ledger.py plus eval/budget_q23.json and eval/ledger_q23.jsonl, eval/t340_live.py, tests, reviews/T-340-build.md. Targeted tests pass (t340, ledger_q23, tender_eval, t262p2, run_m3).

Left: the FULL backend suite did not finish in the session (pytest -n 4 was at 18% with 0 failures when I stopped). Run:
  su postgres -c "psql -c \"create role studio superuser login password 'studio'\""   # once, after pg_ctlcluster 16 main start
  cd app/backend && python3 -m venv /tmp/v && /tmp/v/bin/pip install -r requirements-dev.txt pytest-xdist
  PYTHONPATH=<product root>:. /tmp/v/bin/python -m pytest -n 4 -q -p no:cacheprovider tests
Then put the counts in reviews/T-340-build.md ("Full-suite result"). Live run only after reviewer PASS on the ledger change and a blind items file.
