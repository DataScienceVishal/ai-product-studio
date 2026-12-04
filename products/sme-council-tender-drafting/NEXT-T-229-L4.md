# NEXT T-229 L4 (freeze prepared and reserve decided, no live run yet)

Done: L4 freeze prepared on branch p/sme-council-tender-drafting/T-229-l4-freeze (run.py phases L4E2-L4E4 gated, L3E2-L3E4 closed, budget group scored_l4, EVAL.md amendment 2026-12-04, tests). No model call, no spend.

Decision taken (Studio Lead, 2026-12-04, run ed1a): the preflight shortfall is resolved. Finished tuning groups are closed at their spend rounded up (tuning_v3 0.44, tuning_v32 0.23, tuning_v34 0.13, tuning_v35 0.38; `closed: true`, now enforced: a closed group refuses live holds), scored_l4 is 0.97, sealed_m3 stays open at 0.45, total 6.00. For scored_l4 only the preflight reserve is 1.5 x measured L3 spend (L4E2 0.3756, L4E3 0.1252, L4E4 0.0818) per unfinished phase, less its spend: 0.874 before L4E2. L2/L3 preflight unchanged. See EVAL.md amendment 2026-12-04 and eval/budget.json notes.

Merged to main 953711cd (run ed1a, reviewer PASS, suite 8968/1/46xf/0). Next: the live runs L4E2, L4E3, L4E4 in that order (needs the seeded local DB and Azure env vars; `python -m eval.run L4E2 --live`).

Verify: `cd products/sme-council-tender-drafting && python -m eval.run config` and `python -c "from eval import run; print(run.current_freeze_problems())"` (expect []); tests: `cd app/backend && PYTHONPATH=../.. python -m pytest -q -o addopts="" tests/test_tender_l4.py`.
