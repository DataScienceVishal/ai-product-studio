# T-463 build: T-462 review leftovers S10 and L12

Branch `p/sme-council-tender-drafting/T-463` (from origin/main). Not merged. Only `claimcheck.py` and two test files changed.

## What changed
1. **S10 (test gap and redundant code).**
   - Added tests in `tests/test_tender_claimcheck_t462.py` that pin the NFKC reading of the fixed text in `names_in`. The row is `S<U+0301><junk> arah Jones`, where the junk is ² ¹ or ™. Only the composed text reads `Śarah Jones`. A monkeypatch test shows the name goes unread without that reading.
   - Removed the walk-back over combining marks in `_cf_context.fix()`. The `_drop_marks_before_junk` pre-pass already removes those marks, so behaviour is identical (the review's mutation: 109 passed, 26,480 probes identical). A comment says so.
2. **L12 (done).** Added `_FRAG_JOIN_UC`: a 1-2 letter capital fragment, then junk directly (no space), then an upper-case letter, is also read as one word (`S¹As` -> `SAs`, `To①O'nes` -> `ToO'nes`). It is another reading in `_frag_join`, so it is unioned and only adds blocks.
   - Fuzz of 30,000 strings against the previous head: 0 regressions (nothing blocked before is now passed), 50 new blocks.
   - The honest-name list (23 names, in `test_tender_claimcheck_t463.py`) has zero new false blocks.
   - Side effect: `T™Our` (a one-letter fragment glued to a capital) now blocks. That fails closed.
3. **Found and fixed while testing L12 (pre-existing, from T-462).** `_FRAG_JOIN` had a nested quantifier `(?:junk junk* \s*)+`. It was exponential on `To` plus N junk characters: N=22 took 3 s, N=40 would not finish. It is now one flat class with the same language. A regression test is included. The earlier "linear" timing checks missed this because they never had junk followed by a non-lower-case letter in a long run.

## Tests
- The 11 files that call `names_in` / `names_missing`, plus the new `test_tender_claimcheck_t463.py`: 443 passed.
- Full backend suite: see the bottom of this file.

## Left, and why
Nothing in scope is left. Out-of-scope leftovers (L1, L2, L5, L10, L11, S5-S9) were not touched. Evidence side: a mark glued to a name in the evidence (`Núñez²`) makes the draft's `Núñez` block. This is the same on main and fails closed, so it was not changed.

## Full backend suite
Run on the code of head 65a076c9 (the later commits only touch this note), as 4 parallel pytest shards by file (165 test files, each shard with its own Postgres 16 database), Python 3.13:
**14,019 passed, 73 skipped, 37 xfailed, 0 failed, 0 errors** (shards: 2301/15/0, 3292/11/12, 3671/37/11, 4755/10/14 for passed/skipped/xfailed).
