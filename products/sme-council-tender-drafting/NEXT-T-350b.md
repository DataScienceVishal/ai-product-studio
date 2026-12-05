# NEXT T-350b

Done: planclaims.py (four block-only checks), call site, 55 dev probes, 66 tests, build note.
Left:
- Reviewer: code review and the sealed T-346 run (builder did not open it); full suite on the merged tree.
- Not done: bare-year column headers for class 2 (main's T-304/T-317c cover simple cases), `£m` header units for class 4, an export path for honest '000 conversions ("£412,000" from "412") which main blocks and this slice must not change, comparison claims for FY columns.
- Verify: `python -m pytest tests/test_tender_claimcheck_t350b.py` (needs Postgres, see T-350-build.md), probes `python3 -I eval/probes/T-350b-dev/probes.py <backend dir>`.
- Round 2 left: one-line tables (A4,B3), present-tense plan claims (A2,A3,A7), prose-only FY (B2), restatement wording 'first published/initially/amended' (C1,C2). Sealed T346-033/068 not re-run by builder (reviewer to re-run).

## Handoff from run cc26 (2026-12-05T20:58Z), branch head 26e65f97
State: round 3 (eb28f247) reviewed, Re-check 2 CHANGES (reviews/T-350b-review.md). Sealed T-346: invented blocked 90->94 raw/kept (91 flat), all four target rows (030/033/052/068) block raw/kept, 0 block->export. Harness 0 flips. Targeted tests 965 pass / 30 skip.
Must fix (round 4), block-only kept:
1. Class 1: stop reading plan words that come AFTER the claim's figure (honest fresh R1, R2 newly block).
2. Class 4 non-£ units: ignore the first (corner/label) header cell and "unless stated" markers when scoping '000 (sealed honest T346-107 and fresh R3 newly block).
3. Tests for both (R1-R3 raw + flat). The builder must not open eval/probes/T-346/; the reviewer re-runs it.
Then: reviewer re-check 3; on PASS full suite (`python -m pytest -n 3 -q` in app/backend; needs `pip install -r requirements-dev.txt pytest-xdist` on a fresh container, Postgres local) on the exact tree, merge to main. Full suite NOT run on any T-350b head to completion yet (a round-3 run reached 27% with 0 failures before it was stopped at handoff).
Remaining invented leaks (one-line tables, present-tense plans, prose-only FY, 'first published/initially/amended') go to a follow-up task, not more rounds of this slice.
