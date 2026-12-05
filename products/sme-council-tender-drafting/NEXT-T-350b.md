# NEXT T-350b

Done: planclaims.py (four block-only checks), call site, 55 dev probes, 66 tests, build note.
Left:
- Reviewer: code review and the sealed T-346 run (builder did not open it); full suite on the merged tree.
- Not done: bare-year column headers for class 2 (main's T-304/T-317c cover simple cases), `£m` header units for class 4, an export path for honest '000 conversions ("£412,000" from "412") which main blocks and this slice must not change, comparison claims for FY columns.
- Verify: `python -m pytest tests/test_tender_claimcheck_t350b.py` (needs Postgres, see T-350-build.md), probes `python3 -I eval/probes/T-350b-dev/probes.py <backend dir>`.
- Round 2 left: one-line tables (A4,B3), present-tense plan claims (A2,A3,A7), prose-only FY (B2), restatement wording 'first published/initially/amended' (C1,C2). Sealed T346-033/068 not re-run by builder (reviewer to re-run).
