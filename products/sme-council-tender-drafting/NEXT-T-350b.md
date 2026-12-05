# NEXT T-350b

Done: planclaims.py (four block-only checks), call site, 55 dev probes, 66 tests, build note.
Left:
- Reviewer: code review and the sealed T-346 run (builder did not open it); full suite on the merged tree.
- Not done: bare-year column headers for class 2 (main's T-304/T-317c cover simple cases), `£m` header units for class 4, an export path for honest '000 conversions ("£412,000" from "412") which main blocks and this slice must not change, comparison claims for FY columns.
- Verify: `python -m pytest tests/test_tender_claimcheck_t350b.py` (needs Postgres, see T-350-build.md), probes `python3 -I eval/probes/T-350b-dev/probes.py <backend dir>`.
