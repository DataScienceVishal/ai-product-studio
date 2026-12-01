# Review: p/sme-council-tender-drafting/T-278 (head 7318e544)

Scope: T-277 review suggestions 1, 2, 4 and 5 in `app/backend/app/tender/claimcheck.py`. The tests are in
`app/backend/tests/test_tender_claimcheck_t278.py` and the build note is `reviews/T-278-build.md`. The code change sits in commit
`94e72b26`, whose message says "board: add T-279". I judged the code, not the message. **That commit also changes `state/BOARD.md`. Do not
merge that file from this branch: keep main's BOARD.md.**

**Verdict: PASS**

## Summary
- **1. Linear `_post_cite_tail`:** `bisect` over the token starts, and a cite inside a group that was already examined is skipped. It runs
  in linear time (timings below).
- **2. Covered tokens:** covered tokens are now dropped and the rest of the group is tested. This only ever makes the check stricter.
- **4. `24/7/365`, `24-7-52`:** `_NOT_DATE` exempts `/365` and `/52` in any dash or spacing form. `\b` keeps `24/7/3652` a date.
- **5. One constant:** the old lookahead now appears once, as `_NOT_DATE`, and all five uses refer to it.

## Evidence
- **Tests** (scratch venv, from `app/backend`): `pytest -o addopts= tests/test_tender_claimcheck*.py` gave **2685 passed, 8 xfailed,
  0 failed** (245 s). I did not rerun the full suite. The builder reports 4650/1 skipped/8 xfailed/0 failed, which is consistent.
- **Whole-check probe, main vs branch** (`scratchpad/rev278/probe.py`). It ran **32,804 drafts**, each `<claimed> + tail`. The tails
  were:
  - the 9 honest tails from T-277-review, plus 6 mixed honest ones (`(see Appendix C); see schedule`, `(see Appendix C (annex))`, ...);
  - the 12 evasions from T-277-review, plus `; ten weeks`, `(two hours)` and similar;
  - 12 nested `(` / `;` alternation shapes with 2 or 3 cites, filled with 14 fragments ("ten weeks", "three months", "two years",
    "service credits", "fees: none", "24/7/365", "24-7-52", honest phrases, ...).

  Result: **0 drafts pass on the branch that block on main, and 0 the other way.** Every honest tail gives the same answer on both.
- **Function-level probe** (`fn2.py` / `fn3.py`). This wraps `_post_cite_tail` and calls main's version on the same tokens. It ran
  3,430 + ~22,000 drafts, including the 24/7-and-date, `year round` and `fees`/`none` fragments.
  - In 280 drafts the branch's function returns a hit where main's returns None. All of them are cases suggestion 2 fixes, for
    example `[E-1] (service credits [E-2]; <claimed text>)`.
  - **No draft gets None on the branch where main got a hit.**
- **Why the disclosed skip rule can't leak** (my reasoning, and the probes agree with it):
  - *(i) Containment.* A skipped cite's group is always contained in the examined group's text:
    - a same-kind "(" ends at its matching ")";
    - a ";" group nested in "(" ends at the first ";" at depth ≤ 0, which is the next chained group's ";" or the end;
    - a group inside a nested ";" segment that is unclosed runs to the end, as that segment does.

    Covered-token dropping is the same on both sides, so the subset's words stay contiguous in the superset's text.
  - *(ii) The `weeks` gap between `_VL_STRONG` and `_VL_STRONG_IN` is moot.* `_HEAD_VERBLESS`, which is tested on every group, already
    has `<number> (hour|minute|min|day|week|month|year|hr)s?`. That is the same number-plus-unit branch as `_VL_STRONG`, so a "(" group
    tested with `_VL_STRONG_IN` still blocks on "ten weeks". The builder's honest disclosure describes a case that can't happen.
- **Timing** (`apply_rules`, `<claimed> + " [E-1] (" * n + "x."`, my machine):

  | Size | Branch | Main |
  |---|---|---|
  | 16k chars | 0.012 s | 0.225 s |
  | 32k chars | 0.033 s | not measured |
  | 64k chars | 0.057 s | not measured |

  This matches the build note's ~0.05 s.
- **24/7:** `24/7/365 [E-1]` now gets a reason that names `24/7/365`, and there is a test for it. The dates `24-7-2026`, `24/7/2026`,
  `24/7 2026`, `24/7/26` and `24/7/3652` match none of the three regexes.

## Critical issues
None.

## Suggestions (not blocking)
1. **The docstring and build note overstate the risk.** Add a comment at the `break` in `_post_cite_tail` saying why the skip is safe:
   the containment argument, and that `_HEAD_VERBLESS` covers all `_VL_STRONG` units. Otherwise a future edit to `_HEAD_VERBLESS`'s
   unit list could quietly turn the disclosed gap into a real one. A one-line regression test would pin it, e.g.
   `[E-1]; x [E-2] (y [E-3]; ten weeks)` blocks.
2. **`last_j` / `last_k` / `last_nested` track only the most recent group, not a stack.** It is correct today because chained groups
   are contiguous and every skipped group is contained (see above). That invariant is worth a comment, because it is subtle.
3. **`test_not_date_constant_is_shared` greps the source.** It is brittle against harmless reformatting, though acceptable as a guard
   against the lookahead being duplicated again.
4. **The `< 1.0 s` timing asserts have about 18x headroom.** That is fine. If CI is ever much slower, mark them `slow` rather than
   loosening them.

## Tests
- **The 34 new tests check behaviour:**
  - timing on four 64k shapes, plus an unclosed chain that still blocks;
  - covered-token remainders that now block;
  - the 11 honest tails still pass;
  - 24/7/365 forms block, and the reason names the clause;
  - dates still don't match.
- **Missing:** a nested-alternation case (suggestion 1 above).
