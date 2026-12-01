# T-279 build note (T-277 review suggestion 3, T-280 review suggestions 1 and 3)

Code: `app/backend/app/tender/claimcheck.py`. Tests: `app/backend/tests/test_tender_claimcheck_t279.py` (28 tests), `test_tender_claimcheck_t280.py` (pin test edited).
Offline, no spend, nothing tuned on an eval set; examples are invented.

## What changed
1. **New `_sep_tail`** (called per cite from `_post_cite_tail`). A weak or strong verbless commitment noun after a cite and a separator
   (`,`, `/`, `[`, `&`, or the words `and`/`or`) now blocks: `[E-1], weekend rates.`, `[E-1] and service credits.`, `[E-1] / weekend rates.`,
   `[E-1] [weekend rates].`. The segment runs from the separator to the next cite, boundary token (`;` `(` `)` `:` newline) or sentence end,
   so `[E-1], [E-2].` and `[E-1] and [E-2].` hold no words. Covered words are dropped first (same rule as the "(" groups). Same test as the
   groups: `_VL_STRONG`, `_HEAD_VERBLESS`, `_COMMIT_CLAUSE`. A bare word right after a cite with no separator is still left to the run logic.
2. **Linear:** each segment ends at the next cite and is found with `bisect`; timing test over 9-12k repeated cites each, under 1.5 s.
3. **T-280 comment fixed:** the second invariant now says the danger is an enclosing "(" group scanned with the weaker `_VL_STRONG_IN`
   swallowing a skipped ";" group.
4. **`_VL_UNITS` / `_VL_UNITS_IN`** constants feed `_HEAD_VERBLESS`, `_VL_STRONG` and `_VL_STRONG_IN`; the t280 pin test reads `cc._VL_UNITS`
   instead of parsing regex source. A new test checks both regexes against every unit.

## Verdict-change measurement
No probe scripts survived from T-278 (they lived in an old scratchpad), so I rebuilt a grid: `<claimed> [E-1]` + 11 separators x 24 fragments
(weak nouns, time units, 24/7 forms, honest phrases, `[E-2]` forms, nested groups) x 4 endings x with/without space = **2,092 drafts**,
run on origin/main and on this branch.
- **328 changed, all pass -> block, 0 block -> pass.**
- Every changed draft holds `weekend rates` (136), `service credits` (64), `rates are in Appendix C` (64) or `emergency response` (64) after a
  `,` / `and` / `/` / `[` (also after a later `[E-2]` joined by `and`/`,`/`/`). Nothing else changed.
- Honest fragments (`see Appendix C`, `certificates are attached`, `annual review`, `[E-2]`, `our staff`, `BICSc`) did not change.
- Disclosure: `rates are in Appendix C` after a separator now blocks, matching the existing behaviour for `(rates are in Appendix C)`
  (fails closed, clear reason).

## Suite
From `app/backend`, `python -m pytest -o addopts= -q -p no:cacheprovider -rsx tests` on the final code tree (only this note added after): **4701 passed, 1 skipped, 8 xfailed, 0 failed** (772 s). T-278 baseline 4650; +51 (28 new in t279; the rest is other work already on main since T-278).
