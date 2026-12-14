# T-463 review: S10, L12 and the exponential `_FRAG_JOIN` fix

Branch `p/sme-council-tender-drafting/T-463`, head 739f59b3 (code head 65a076c9), compared with origin/main 2505b141. The backend is identical
to the merge base d24f0fea. Reviewer run 20261214T051942Z-run-b84d.

**Verdict: PASS.**

## Summary

- **Exponential regex (the most important change).** Main's `_FRAG_JOIN` really is exponential. On main, `_frag_join("To" + "①"*N + "O")`
  takes 0.013 s at N=14, 0.05 s at N=16, 0.2 s at N=18 and 0.8 s at N=20 (4x for every 2 more characters, so 2^N). One draft line could
  stall the claim check, so this fix alone is worth merging. The new pattern is flat and linear. Timings are below.
- **S10.** Removing the walk-back is behaviour-neutral. `_drop_marks_before_junk` tests the same condition on the same junk-run extent,
  `s[e]` can never be a mark or junk, and the fuzz shows 0 differences in the regression direction. The new NFKC tests are meaningful: they
  kill the "drop NFKC(joined)" mutant, which survived in T-462 Re-check 4.
- **L12.** `_FRAG_JOIN_UC` is one more reading in the union. Against main it has 0 regressions and adds blocks for exactly the L12 shapes
  (`S¹As`, `To①O'nes`, `S™As`, `Ś™Jones`, ...). It adds no false blocks on honest names.

## Evidence

- **Tests.** The 11 `names_in` / `names_missing` files plus `test_tender_claimcheck_t463.py` gave **443 passed, 0 failed** (71.6 s,
  Python 3.13, local Postgres 16). The run used a scratch venv built from `requirements-dev.txt`. I did not re-run the full 14,019 suite:
  only `claimcheck.py` changed, and every file that calls these functions is in the set above.
- **Fail-closed fuzz, branch against main** (65,640 probes on `names_missing` and `_uncovered_invented`, `We work with X today.`, evidence
  `Tom Jones / Tesco / Trustpilot / Sarah O'Brien`):
  - The T-462 grid has 8 names (`Tom|kins`, `S|arah Jones`, `As|da`, `Tesc|o`, `O'Br|ien`, `Jon|es`, `T|omkins`, `To|mkins`), 15 marks and
    11 junk characters (™ ℠ ® ² ½ ¹ ZWSP ① ℡ SHY U+2063), in 13 shapes. Those shapes include mark+junk, mark+junk+space, junk+space+mark,
    junk+capital and space+junk.
  - The L12 grid has 16 fragments (`S T A To Mc Al De Le Mr Dr Ms Ab Of In Á Ś`), the same 11 junk characters and 15 tails, in 7 shapes.
    The shapes cover marks on either side of the junk, CGJ and a space.
  - There are also 30,000 random strings (seed 463).
  - **Result: 0 regressions on `names_missing` and 0 on `_uncovered_invented`. 0 exceptions.** There are 1,879 new `names_missing` blocks
    and 1 new `_uncovered_invented` block. 279 of the new blocks come from the `_FRAG_JOIN` widening (see S1). The rest are L12 shapes.
- **Honest names** (58 strings, four contexts each: mid-sentence and sentence-initial, with the evidence holding the name either without or
  with its mark):
  - The builder's 23 names, plus `McDonald`, `O'Neill`, `DeVere`, `MacDonald`, `LeRoux`, `DiCaprio`, `McDonald's`, `Al Rashid`, `De Vere`,
    `Mc Donald`, `Le Roux`, `Mr Smith`, `Dr Jones`, `Mr™ Smith`, `Ms² Jones`, `UK² Tesco`, `A² Tesco`, `US¹ Tesco`, `EU² Asda`,
    `St™ Albans` and `St Albans`.
  - Plus glued forms: `BT®Openreach`, `O2™Arena`, `AI™Platform`, `Co<SHY>Op`, `Mc<ZWSP>Donald`, `A<ZWSP>Tesco`, `To<ZWSP>Tesco`,
    `Tesco<ZWSP>Asda`, `Ó²Briain`, `Mr¹Smith`, `IT²Asda` and `Ab¹Cd`.
  - **Branch and main give identical results on all 232 checks: 0 new false blocks.** Every name written normally passes. The glued forms
    that block do so identically on main (fail-closed, pre-existing).
- **Timing** (`_frag_join` alone, then `names_missing` + `_uncovered_invented`, 10k / 100k characters). I tested 13 adversarial shapes:
  `To+①*N+O'nes`, `To+(① )*N+O'nes`, `T+²*N+1`, `T+(² )*N+1`, `T+(²´)*N+Á`, `T+´*N+x`, `T+´*N+²x`, `(T²)*N`, `(S¹As )*N`,
  `(To+²*99+ )*`, `(T+ZWSP*50+1 )*`, `T+(™CGJ )*N+A` and `A+²*N+a+²*N`.
  - Every ratio from 10k to 100k is 9.5–10.5x, so growth is linear.
  - The worst `_frag_join` time is 0.11 s at 100k (`T+´*N+x`). The worst full check is 1.73 s at 100k (`(S¹As )*N`), which is dominated by
    the existing readings and not by the new regex (`_frag_join` is 0.096 s there).
  - Why it is linear: in both patterns the repeated class `[junk, marks, (spaces)]` cannot contain an upper-case letter, so it never
    overlaps `[_UC]`. The lookbehind means only the fragment directly before a run starts a scan. Each run is therefore scanned once, plus
    one O(run) backtrack through the lookahead. `[_MN]*` in group 1 is separate from `[_JUNK_START]`, so it backtracks in O(run) once.
- **Mutations** (applied in the scratch worktree and reverted; t462 + t463 tests, 151 in total):

| mutant | result |
|---|---|
| M1 restore the nested `(?:junk junk* \s*)+` | killed (pytest-timeout >60 s on `test_frag_join_no_exponential_backtracking`) |
| M2 drop `_FRAG_JOIN_UC` from `_frag_join` | killed (L12 rows) |
| M4 no lookbehind and any-length fragment in UC | killed (2 failed; it is also quadratic: 195 s) |
| M7 one junk character only in UC | killed |
| M9 one-letter fragment only in UC | killed |
| S10-a drop `nctx` and NFKC(`joined`) | killed by the new S10 test |
| S10-c drop NFKC(`joined`) only | killed |
| **M3 allow `\s` in the UC junk class** | **survives** (see S2) |
| M5 drop the lookbehind in UC | survives (low impact) |
| M6 ASCII-only `(?=[A-Z])` lookahead | survives (no test with a non-ASCII capital after the junk) |
| M8 swap the order of the two subs | survives (equivalent in practice) |
| S10-b drop `nctx` only | survives (covered by NFKC(`joined`) for the pinned rows) |

## Critical issues

None.

## Suggestions (not blocking)

- **S1. The comment on `_FRAG_JOIN` is inaccurate** (`claimcheck.py:522`: "now one flat class, same language"). The language is a strict
  superset. The old pattern needed a junk character to start every group after whitespace, so `S² <U+0301>arah Jones` (junk, space, then a
  mark) did not join. The new class `[junk mark \s]*` joins it. That is fail-closed: 279 of the new blocks in my fuzz come from it, and it
  causes 0 regressions and 0 honest false blocks. But the comment should say "superset (a mark may follow a space); only adds joins".
- **S2. The "no space" honest guard for L12 is not pinned by a test.** The comment says `Mr™ Smith` is untouched. If `\s` were allowed in
  the `_FRAG_JOIN_UC` class, `Mr™ Smith` would read `MrSmith` and false-block, and all tests still pass (M3). Add `Mr™ Smith`,
  `Dr² Jones` and `St™ Albans` (evidence holding the name) to `HONEST` in `test_tender_claimcheck_t463.py`.
- **S3. Add one non-ASCII-capital L12 row** (for example `S¹Ásda` or `To①Ōnes`). It kills M6, and `_UC` is deliberately wider than A-Z.

## Files

- `products/sme-council-tender-drafting/app/backend/app/tender/claimcheck.py` (lines 502–531)
- `products/sme-council-tender-drafting/app/backend/tests/test_tender_claimcheck_t462.py` (S10 tests)
- `products/sme-council-tender-drafting/app/backend/tests/test_tender_claimcheck_t463.py` (new)
