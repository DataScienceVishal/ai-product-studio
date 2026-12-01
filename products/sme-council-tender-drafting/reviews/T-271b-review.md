# T-271b review (fallback for T-271)

Branch `p/sme-council-tender-drafting/T-271b` at e08ff0e3, compared with `git diff origin/main...HEAD`. Reviewer: `reviewer` (opus).

**Verdict: PASS**

## Summary
This branch ports T-268 review findings 2, 3, 4 and 6 into `app/backend/app/tender/claimcheck.py` and adds some extra strong terms. It
leaves finding 1 (honest headings) alone on purpose, so those headings still fail closed as they do on main. Every change in the diff
makes the checker block more, never less:
- new alternatives in `_COMMIT_CLAUSE` and `_HEAD_VERBLESS`;
- an extra `or _strong_hit(seg)` on the gated-segment check;
- a new early `return` for the trailing segment, which sits before main's `break`;
- an extra `or (n > 0 and _VL_STRONG...)` on the run check;
- a narrower "Within <Title>" exemption (`raw_chk` falls back to `raw` in more cases).

`_outside_brackets` behaves exactly as before. It is now a wrapper over `_bracket_words(seg, False)`. Where the branch returns a clause
early, main would have gone on to `fact_triggers`. Both outcomes block. Only `claimcheck.py` uses these regexes.

## Evidence
- **Tests.** I ran `pytest tests/test_tender_claimcheck*.py` in a scratch venv from requirements-dev.txt, against local Postgres 16:
  **1560 passed, 8 xfailed, 0 failed** (156 s). I did not re-run the full suite. The build report claims 3513 passed.
- **The new tests check behaviour.** I ran `test_tender_claimcheck_t271b.py` against main's `claimcheck.py`, loaded as a scratch module.
  **30 tests fail on main** and pass here: every f2, f3 (all six "Within Every Site / Hours / Forty-Eight Hours ..." leads), f4
  (waiving, waiver, around the clock, all year round, on all council/our sites), strong-term and trailing-run case. The f3 and f6 tests
  check the partial-clause reason, so they cannot pass through the fact trigger alone.
- **Superset grid (my own).** 15 labels x 24 commitment values x 6 separators x 6 layouts = **12,960 probes**. Layouts covered:
  heading line, trailing after the cite, heading then claim, bracket, semicolon, and inline. Main blocks 8,931 and the branch blocks
  12,618. **Blocked on main but passing on the branch: 0.**
- **New false blocks on honest prose.** I tested 75 honest heading and tail variants: case-study headings, "Section 3: ...", "(10 weeks to
  go-live)", "(see method statement)", "(BICSc)", "(zero tolerance ...)", "(fixed rota)" and others. Main blocks 31 and the branch blocks
  33. The only 2 new blocks are `[E-1] (two-day induction)` and `[E-1] - (two-day induction)`. That is an uncited figure, so blocking
  it is defensible and fails closed. The 31 blocks main already has are the known finding-1 limitation, kept as xfail.
- **ReDoS.** The new regexes stay linear on 100k-character adversarial input. Each regex took 0.2 s or less on "on all a a ...",
  "Every-Every-...", repeated "price " and repeated "1 ".

## Critical issues
None.

## Suggestions (not blocking; all of these also pass on main)
1. **"around the clock" on a heading line passes.** `Staffing - around the clock cover\n<claimed>` passes on both main and the branch,
   while `round-the-clock` and `24/7` in the same layout block. The cause is that `_COMMIT_CLAUSE` got "around the clock", but the gated
   segment check uses `_HEAD_VERBLESS` / `_VL_CORE`, which did not. Fix: add `around\s+the\s+clock|all\s+year\s+round` to `_VL_CORE`.
   This is 75 of the 342 grid probes that still pass.
2. **Weak words after a cite still pass.** `[E-1] (service credits).`, `[E-1]; service credits.`, `[E-1] - service credits.` and
   `Label: <claimed> [E-1] service credits.` pass on both trees. This is the documented weak-words-in-tail gap. It is the other 267
   passing probes. It belongs with the finding-1 work (line-unit judging) rather than here.
3. Operator precedence: `_VL_CORE` ends with `|\b + _VL_NUM`, so the time-unit suffix in `_VL_STRONG` / `_VL_STRONG_IN` applies only to
   the number branch. The word list matches on its own. That is the intent, but a comment or an explicit group would stop someone
   "fixing" it later.
