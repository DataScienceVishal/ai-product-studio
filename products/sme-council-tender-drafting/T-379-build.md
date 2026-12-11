# T-379 build: coordinated heads with no row, synonyms, more coordinators

Change (app/backend/app/tender/trendclaims.py, `_mult_backed`): 
- A coordinated conjunct with no matching table row blocks when it is a known measure noun (staff, headcount, workforce, employees, volunteers, budget, turnover, revenue, income, spend, cost(s)), unless some cited row label mentions the word anywhere (combined row). Non-measure modifiers still export. The "appears nowhere in prose" alternative was not used: it blocked "Staff in sales and marketing".
- Synonym group staff/workforce/employee(s)/headcount/people/personnel: the conjunct is matched to the row and checked with the expanded subject.
- Coordinators added: "together with", "along with", "&", "/".
- One row whose label names every conjunct ("Health & safety training hours", "Staff and volunteers") counts as one combined measure and is not split.

Probes (raw / flat / production, main vs branch), reviews/T-379-probe.py (24 new: 10 INV, 14 HON) plus all of T-375-probe, T-375-probe-r1, T-366-probe, T-366b-probe, T-366c-probe/2/3, T-376-probe/r1:
- Honest export to block: 0 on every probe file (all h/t probes same as main; two honest twins t03, t10 regressed mid-work and were fixed by the combined-row rule).
- Invented block to export: 0.
- Fixed (export on main, block on branch, raw and production): n01, n02, n03, n05, n06, n08, i05, i06, i08, i09 (T-375); a01-a10 (T-379). 
- Still blocking on branch where main blocks: everything else. Remaining pre-existing honest flat-path blocks (h01-h07, n09, t01 etc. on flat) are identical to main.

Tests: tests/test_tender_trendclaims_t379.py (19 invented, 17 honest, each on raw and production paths). Targeted run from app/backend (`/home/user/venv-t379/bin/python -m pytest -q -p no:warnings tests/test_tender_trendclaims*.py tests/test_tender_claimcheck*.py`, needs local Postgres, started with pg_ctlcluster 16 main) exited 0, no F/E. Full suite not run.

Risk for reviewer: _MEASURE list closed and small; a genuine invented conjunct outside the list (customers, contracts) still exports; "cost/income" as a non-head modifier word with no row could block an honest claim whose cited row has a differently-worded label.

## Round 2 (reviewer CHANGES)
- Combined-row shortcut now applies only when no conjunct has a row of its own other than the combined row (fixes x01, x12: decoy labels no longer skip the per-conjunct checks).
- Synonym groups: staff/workforce/employees/headcount/people/personnel/fte/post(s) and income/revenue/turnover (fixes r04, r05).
- Probes vs main 5efcc697 on all files incl. T-379-probe-rev.py (raw/flat/production): honest export->block 0, invented block->export 0; one improvement (r07). Tests: 4 cases added (x01, x12, r04, r05); targeted run exit 0.

## Round 3
- y03: synonyms expand only when no row matches the conjunct's own words. y09: only a measure-noun conjunct's own row turns off the combined-row shortcut. Probes main vs branch (all files incl. T-379-probe-rev): 0 honest export->block, 0 invented block->export; targeted tests exit 0.
