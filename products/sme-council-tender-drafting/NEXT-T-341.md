# T-341 next steps

Done: driver `eval/t341_live.py`, Q-24 approval and `eval/budget_q24.json`, tests (45), synthetic fixture, build review.
Left, in order:
1. A second agent checks the blind set's labels against its passages (PREREG); fix or drop drafts; counts then scale automatically.
2. Reviewer gate on this branch (`reviews/T-341-build.md`), then the full suite from the lead, then merge to main.
3. Put the sealed set at `eval/t341/sealed_set.json`, commit it BEFORE the run.
4. `python -m eval.t341_live preflight --items eval/t341/sealed_set.json` (run from the product dir with `PYTHONPATH=.:app/backend`).
   Expected about $0.13 to $0.20; worst case about $0.44 needs `--accept-worst-case` on `run`.
5. The ONE live run: `python -m eval.t341_live run --items eval/t341/sealed_set.json --out eval/results/t341 --accept-worst-case`
   (needs the live Azure env vars). Then `report`, commit `eval/results/t341/`, record PASS/FAIL per PREREG.
6. Close the group afterwards: add `sealed_t341` to `APPROVALS["Q-24"]["closed"]` and set `"closed": true` in budget_q24.json.
