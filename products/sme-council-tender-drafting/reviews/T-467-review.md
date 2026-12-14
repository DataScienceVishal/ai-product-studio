# T-467 review: S1 to S3 from the T-463 review

Branch `p/sme-council-tender-drafting/T-467`, head `74890842`, reviewed against `origin/main`.

**Verdict: PASS**

## Summary

The branch does S1, S2 and S3 from `reviews/T-463-review.md` and nothing else. The source change is one comment line. The tests add 5 rows. Both mutants that survived in T-463 (M3 and M6) are now killed. The branch adds no xfails: `main` also shows 37.

## Checks

1. **The source diff is comment-only (S1).** `git diff origin/main...74890842` changes one line in `app/tender/claimcheck.py`, line 522. That line is a `#` comment, and neither regex changed. The comment is accurate. The old pattern was `(?:[J][J M]*\s*)+(?=[a-z])` (commit `455c30ad`), where every group after a space had to start with a junk character. The new class is `[J][J M \s]*`, so a mark may now follow a space (`S² ́arah`). That makes it a strict superset of the old language. The new pattern only adds joins, so it is fail-closed. This matches the T-463 fuzz finding (279 new blocks, 0 honest false blocks).
2. **The mutants are killed.** Each was applied in a scratch worktree at `74890842`, tested with `tests/test_tender_claimcheck_t463.py`, then reverted:

   | run | result |
   |---|---|
   | baseline | 45 passed |
   | M3: `\s` added to the `_FRAG_JOIN_UC` junk class | **killed**, 3 failed: `test_l12_honest_names_still_pass[Mr™ Smith / Dr² Jones / St™ Albans]` |
   | M6: lookahead `(?=[{_UC}])` changed to `(?=[A-Z])` | **killed**, 2 failed: `test_l12_junk_before_capital_blocks[T™Ōur / S¹Ō]` |
   | after revert | 45 passed, worktree clean |

3. **Tests.** The 12 files that use `names_in` / `names_missing` include t462 and t463. They gave **448 passed, 0 failed** (44 s, Python 3.13, local Postgres 16, `-n 4`). The scratch venv was built from `requirements-dev.txt`, with pytest-xdist installed separately because the hashed requirements file does not pin it. That is 5 more than the 443 in T-463, which matches the 5 new rows.
4. **The xfail count matches main.** The branch's test diff contains no `xfail`. I ran all 12 test files that contain `xfail` on both trees:
   - branch `74890842`: 2844 passed, **37 xfailed**
   - `origin/main`: 2844 passed, **37 xfailed**

   The branch adds no xfails. The figure of 31 in the T-462 note came from an earlier `main` and does not apply to this branch. Pytest prints no summary line here because `addopts = "-q"` plus `-q` gives `-qq`. Running with `-o addopts=""` restores the summary line, so later builders don't have to count progress dots.

## Critical issues

None.

## Suggestions (not blocking)

- The builder note says its first S3 guesses (`S¹Ásda`, `To①Ōnes`) still blocked through other readings. It might help to add a short comment on the new row saying that `T™Ōur` / `S¹Ō` block only through `_FRAG_JOIN_UC`. Otherwise someone could later "simplify" them to the weaker rows.
- The T-462 carry-over items listed in T-463 are still open (the builder note says they were out of scope), so keep them on the board.
