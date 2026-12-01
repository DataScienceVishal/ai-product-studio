# T-280 review: `_post_cite_tail` invariant comments and pin tests

Branch `p/sme-council-tender-drafting/T-280` at c70587dc, compared with origin/main. Reviewer: `reviewer`.

## Verdict: PASS

## Evidence
- **No behaviour change in claimcheck.py.** `ast.dump(ast.parse(...))` of `app/tender/claimcheck.py` on origin/main and on the branch are identical (`AST equal: True`). The diff adds 9 comment lines and nothing else.
- **Tests:** `pytest -o addopts= tests/test_tender_claimcheck_t278.py tests/test_tender_claimcheck_t280.py` gives 42 passed, 0 failed. The builder reports the full suite at 4658 passed, 1 skipped, 8 xfailed, 0 failed.
- **The pin test fails when a unit goes missing.** I made two temporary changes and reverted both afterwards (`git status` clean):
  - Removing `month` from `_HEAD_VERBLESS` (line 1304) made `test_head_verbless_covers_every_vl_strong_unit` FAIL (1 failed, 4 passed).
  - Removing `week` from `_HEAD_VERBLESS` also made it FAIL.
- **The comments are accurate.**
  - `_VL_STRONG_IN` (line 1319) does lack `week|month|year`.
  - `_HEAD_VERBLESS` (lines 1302-1304) carries `_VL_NUM` followed by `(hour|minute|min|day|week|month|year|hr)s?`.
  - It is tested on every group (line 1427).
  - The containment description matches the scan loop: a "(" group ends at the matching ")" with depth <= 0, and a ";" group ends at the next ";" with depth <= 0.
  - Chained groups are contiguous: `j = k + 1` for "(" and `j = k` for ";".
- **The t278 source-grep test is replaced by a behaviour test** over `_COMMIT_CLAUSE`, `_HEAD_COMMIT`, `_HEAD_VERBLESS` and `_VL_STRONG`. Each must match 24/7 and 24/7/365 and reject four date forms. That is better: it tests the outcome instead of the source text.

## Critical issues
None.

## Suggestions (non-blocking)
1. Invariant (2) in the comment says "The skipped group would be tested with `_VL_STRONG_IN` (kind "(")". The real risk runs the other way. An enclosing "(" group is scanned with the weaker `_VL_STRONG_IN`, and it can contain a skipped ";" group that would otherwise have been scanned with `_VL_STRONG`. The conclusion still holds, because `_HEAD_VERBLESS` covers every unit, but the sentence could be clearer: "the examining group may have used `_VL_STRONG_IN` ...".
2. The regression cases in `test_nested_alternation_with_a_late_commitment_blocks` still pass with `week` removed from `_HEAD_VERBLESS`, so some other path catches "ten weeks". The pin test is the real guard here, and that is fine. Just don't count those cases as coverage of the `_HEAD_VERBLESS` unit list.
3. `_vl_strong_units` parses the regex source of `_VL_STRONG`. If the pattern is restructured, the test fails loudly through `assert m`, which is acceptable. A shared `_VL_UNITS` constant would remove the need for that parsing, but it is a code change and belongs to a later task.
