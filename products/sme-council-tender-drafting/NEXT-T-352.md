
## Handoff from run a5ec (2026-12-05T21:56Z), branch head 59f50f28
State: slice 1 (03f8e9a5) reviewed, CHANGES (reviews/T-352-review.md). 0 block->export anywhere (sealed T-346 invented 94/94 raw/kept, 91 flat on both; T-351 harness 4,950 calls 0 flips; fresh invented 22/22 vs main 18/22), but honest over-blocks: sealed honest 39->42 (T346-101, -138, -140) and 12 of 14 fresh honest tails main exports.
Round 2 must fix (block-only kept):
1. `_BREAK` must not split on a thousands comma ("1,420"): -138, -140.
2. "up from" / "down from" (comparison to the earlier figure) is not a second metric: -101.
3. "while", "also", "due to", "in line with", "per cent", and spelled counts that equal a digit in the quote ("two" vs "2") must not block on their own; only a real unbacked ratio/forecast/second metric does.
4. Tests for the reviewer's fresh honest rows (raw + flat). The builder must not open eval/probes/T-346/.
Then reviewer re-check 1, full suite on the exact tree (`python -m pytest -n 3 -q` in app/backend; Postgres + pytest-xdist set up as in T-350b-build.md Round 4 notes), merge. A full suite on 03f8e9a5 was stopped at 63% with 0 failures when the CHANGES verdict came in.
