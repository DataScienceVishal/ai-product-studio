# T-467 slice 1: S1, S2, S3 from the T-463 review

Branch `p/sme-council-tender-drafting/T-467` (from origin/main). Only S1, S2, S3; the T-462 carry-over items are untouched.

## Changes
- S1 (`app/backend/app/tender/claimcheck.py`, comment above `_FRAG_JOIN_UC`): the T-463 comment now says the flat class `[junk, marks, spaces]*` is a strict superset of the old language (a mark may follow a space, e.g. "S² ́arah") and only adds joins, so it is fail-closed. No code change.
- S2 (`tests/test_tender_claimcheck_t463.py`): `Mr™ Smith`, `Dr² Jones`, `St™ Albans` added to `HONEST` (evidence holds the name).
- S3 (same file): two non-ASCII-capital rows added to `test_l12_junk_before_capital_blocks`: `T™Ōur` and `S¹Ō`. The first guess (`S¹Ásda`, `To①Ōnes`) still blocked through other readings, so it did not kill M6; `T™Ōur` and `S¹Ō` block only through `_FRAG_JOIN_UC` (probed on and off the mutant).

## Mutation results (t463 file)
| mutant | result |
|---|---|
| M3: allow `\s` in the `_FRAG_JOIN_UC` junk class | killed: 3 failed (`Mr™ Smith`, `Dr² Jones`, `St™ Albans` in `test_l12_honest_names_still_pass`) |
| M6: ASCII-only `(?=[A-Z])` lookahead in `_FRAG_JOIN_UC` | killed: 2 failed (`T™Ōur`, `S¹Ō` in `test_l12_junk_before_capital_blocks`) |
Both reverted; the source diff is the comment only.

## Tests
- 12 files that reference `names_in` / `names_missing` (t463, t462 and the others): 448 passed, 0 failed.
- Full backend suite (`pytest tests -n 4`, Python 3.13, local Postgres 16, db starter_test, scratch venv from requirements-dev.txt + pytest-xdist): 14024 passed, 73 skipped, 37 xfailed (counted from the progress dots; this pytest config prints no summary line), 0 failed, 0 errors. The earlier note T-462 recorded 31 xfailed; the extra xfails were not investigated and none failed.
