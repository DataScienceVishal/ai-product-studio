# T-298 review: T-297 follow-ups F2b and follow-up 3 (claim-checker tails)

Branch `p/sme-council-tender-drafting/T-298`, head a193c801. Tested as a local merge with today's main (d39e3bf6, which includes
T-476): scratch worktree `/tmp/claude-0/-home-user-ai-product-studio/f6581150-c04d-5a86-96b8-406fdc5a0d34/scratchpad/wt298`,
merge commit d1ade389 (clean merge, not pushed). "main" below means a `git archive` of main d39e3bf6. "branch" means the merged
tree. Reviewer: `reviewer` (opus). Offline only, no paid calls.

**Verdict: PASS** (under the convergence rule, state/DECISIONS.md run dcd5). The change adds 0 invented exports on every set,
and 0 in a new 453k-row tail grid. Every invented tail in the T-297 table now blocks, apart from the rows documented as out of
scope. The full suite is green. The new honest losses all fail closed. They are listed below as suggestions.

## Summary

- `_STRICT_AFTER` (claimcheck.py:1077) only gets narrower.
  - The new `_OPEN_FIG` is a strict subset of the old `(?:\w+\s+)?[£$€]?\d`.
  - A bracketed `_QUAL` must now close its bracket, with no second bracket after it.
  - A dash no longer accepts a bare `)`/`]`.
- The `_AFTER_WORD_FIG` value check (claimcheck.py:1124-1128) can only `return None` in the strict branch.
- `strict=True` is only used at claimcheck.py:1674, inside `any((b := ...) and (b & want))`, so None always means "no licence".
- The change is therefore monotone towards blocking by construction. The probes and harness confirm it: 0 rows went from
  block to export.
- The code is generic: there are no row-specific strings. The comment block states the one-word-before-figure rule
  (follow-up 6 is done).
- The tests (`test_tender_claimcheck_t298.py`, 52 cases) pin the T-297 table directly through `apply_rules`. They test
  behaviour.

## Hand probes (claim "We have public liability insurance with a limit of indemnity of £5m [E-1].", quote "public liability insurance", passage "We hold public liability insurance of £5m<tail>"; 1 = exported)

| Tail | main | branch | Reading |
|---|---|---|---|
| T-297 fixed rows: `(excess)` `(in reserve)` `((excess))` `([excess])` `( excess )` `— in reserve` `-in reserve` | 0 | 0 | stay fixed |
| `(excess £5m)` `(deductible £5m)` `[deductible £5m]` `— deductible £5m` `(excess £5 m)` `(excess £5.0m)` `(excess £5 million)` `(excess £5,000k)` `(EXCESS £5M)` `(excess £5m)` `(excess £5m per claim)` `(uninsured £5m)` `(reserve £5m)` | 1 | **0** | invented, closed (the value check normalises the figure) |
| `(expired 2023)` `(lapsed 2023)` `(cancelled 2024)` `(sought 2025)` `(from 2027)` `- expired 2023` `– lapsed 2023` | 1 | **0** | invented, closed (F2b) |
| `(per claim; excess)` `(per claim) (excess)` `(per claim)(excess)` `(per claim) [excess]` `(aggregate excess)` | 1 | **0** | invented, closed (follow-up 3) |
| `(cover not held)` `(cover pending)` | 1 | **0** | invented, closed (side effect, F2c) |
| `- excess £250` `– excess £250` `— excess £250` `(£250 excess)` `(excess £250)` `(excess 250k)` `(any one claim)` `(per occurrence)` `– any one claim` `— aggregate` `(2024)` `(2024/25)` `(1 policy)` `(excess £250 per claim)` `(deductible £10k)` `(2024-25)` `(in the aggregate)` `(limit £5m)` | 1 | 1 | honest, kept |
| `(excess: £250)` `(with excess of £250)` `(no excess)` `(renewal due 2025)` `(Lloyd's 2024)` | 0 | 0 | documented fail-closed cost (main already blocks them) |
| `(renewed 2024)` `(from 1 April 2024)` `(Aviva 2024)` `(policy 12345)` `(aggregate £5m)` `(cover £5m)` `(PL £5m)` `(total £5m)` | 1 | **0** | **honest, newly blocked, not in the build note** (fail closed, see S1) |
| `, excess` `(limit of the contract value)` `(limit) excess` `[limit of indemnity]` `(£5m excess)` | 1 | 1 | documented leftovers |
| `(excess 5m)` `- excess 5m` | 1 | 1 | invented, still leaks: the value check misses a figure with no currency sign (S2) |
| `(excess $5m)` `(excess €5m)` | 1 | 1 | different currency, borderline (S2) |
| `(lapsed 5m)` `(pending 2m)` `(cancelled £1)` `(from £1m)` `(lapsed 3 million)` `(cover) not held` `- cover not held` `(aggregate) excess` `(per claim) and excess` | 1 | 1 | modality / second-token class, pre-existing, F2c follow-up (S3) |
| Claim £10m `(excess £10m)`; passage "...with a limit of indemnity of £5m (expired 2023)" | 1 | 1 | pre-existing: claims that need no filler licence never reach `_STRICT_AFTER` (S3) |

I found no regressions: no tail that main blocks exports on the branch.

## Harness (run.py, main d39e3bf6 vs merged tree, 0 exceptions on every run)

| Set | probes | invented | inv exp main | inv exp branch | NEW invented | honest exp main / branch | honest lost |
|---|---|---|---|---|---|---|---|
| adv4 | 14,640 | 9,264 | 2,694 | 2,694 | **0** | 2,364 / 2,364 | 0 |
| adv6 (all kinds) | 50,568 | 41,496 | 7,559 | 7,559 | **0** | 5,258 / 5,258 | 0 |
| adv7 (all kinds) | 50,160 | 49,440 | 14,982 | 14,982 | **0** | 524 / 524 | 0 |
| r298 grid (mine, new) | 453,000 | unlabelled | 233,374 exp | 203,674 exp | **0 rows 0->1** | | 29,700 rows 1->0 |

The builder's numbers reproduce exactly. The existing generators have none of the new tails, so they do not change. My grid
(the one new generator allowed by dcd5) crosses:

- 4 figures: £5m, £10m, £5,000,000 and £2.5m;
- 3 claims (PL with limit wording, PL cover, EL insurance);
- 5 passage shapes: "of", label ":", "cover at", a table cell, and EL "with a limit of";
- 7 openers (`(`, `[`, three dashes, `((`, `( `);
- 14 words (excess, deductible, expired, lapsed, pending, sought, aggregate, limit, cover, renewed, from, approx, per, Aviva);
- 10 values (the cited figure, £250, 250k, 2m, 2023, "£5 m", 5m, the figure plus "per claim", a date, empty);
- 7 closers, plus bare qualifier and bare value tails.

It found 0 new exports. Of the 29,700 closed rows, 8,784 are second-bracket or semicolon tails, and the rest split evenly by
word. Honest-looking closures (aggregate/cover/insurer/renewed/from + year or figure) are the S1 classes.

Generator: `/tmp/claude-0/-home-user-ai-product-studio/f6581150-c04d-5a86-96b8-406fdc5a0d34/scratchpad/scripts/gen_r298.py`.
Each row's quote was set to the cover phrase in its passage, giving the input `h/r298b.jsonl`. The scratchpad is not durable.
If the lead wants it kept, copy it to eval/t294_rereview_harness.

g1, g2, adv, adv5 and spot4-7 were not re-run. The diff is monotone towards blocking on the strict side (see Summary), so it
cannot add exports there.

## Regex safety

I timed 9 adversarial 50k-character and 200k-character inputs against `_STRICT_AFTER` and `_AFTER_WORD_FIG` at the tail
position. The inputs were long space runs after `(`, word plus spaces, `1,` repeats after `£`, a 50k-digit run, a qualifier
followed by spaces, `ab ` repeats, 50k nested `(`, and a unit figure followed by spaces.

- Worst case: `_STRICT_AFTER` took 7.7 ms at 50k and 44 ms at 200k, against main's 8.3 and 57 ms. `_AFTER_WORD_FIG` took at
  most 2.4 and 11.6 ms.
- Growth is linear and in line with main.
- End to end, `apply_rules` took 0.24-0.47 s at 50k and 0.74-1.77 s at 200k, against main's 0.28-0.32 and 1.05-1.48 s. I ran
  this while the suite was running, so the timings are noisy, but they show the same order and linear growth.
- The new patterns have no nested quantifiers. `\s*` before `[)\]]` and the `(?!\s*[(\[])` lookahead are single linear scans.

## Suite (merged tree d1ade389)

I ran `cd app/backend && python3 -m pytest -q -n 4 -p no:cacheprovider --tb=line -rf` after `scripts/test-env.sh`, and it
exited 0. pyproject `addopts = "-q"` plus `-q` suppresses the summary line, so I counted the progress output:

- **14,769 passed, 73 skipped, 39 xfailed, 0 failed, 0 errors = 14,881**. This equals `--collect-only` ("14881 tests
  collected").
- `test_tender_claimcheck_t462.py::test_m2_long_runs_are_linear` passed under -n 4 in this run, so the flake did not show.
- A separate run of t298 + t462 with `-o addopts=""` gave "163 passed in 77.87s".

## Critical issues

None.

## Suggestions (not blocking; for the T-298 follow-up slice)

**S1. Honest cost not in the build note** (all fail closed):

- word + bare year/number: "(renewed 2024)", "(from 1 April 2024)", "(Aviva 2024)", "(policy 12345)". This is the same shape
  as "(expired 2023)", so a regex cannot separate them without a lexicon.
- the value check fires on any word: "(aggregate £5m)", "(cover £5m)", "(PL £5m)", "(total £5m)". These restate the limit
  rather than giving it another role.

Fix: limit the value check (claimcheck.py:1124) to a non-limit role lexicon (excess, deductible, reserve, uninsured,
self-insured), or exempt `_QUAL` words ("aggregate", "cover", "limit"). Add the honest rows to the test file so the cost is
pinned. Also record these rows in the build note or DECISIONS.

**S2. The value check misses a figure with no currency sign** (`_AFTER_WORD_FIG` allows `£?`): "(excess 5m)" and
"- excess 5m" still export with a £5m claim. Compare the numeric value ignoring the sign (or treat a sign-less figure after
a £ figure as £). "(excess $5m)" and "(excess €5m)" pass because `_AFTER_WORD_FIG` only accepts `£?`. That is defensible,
because a different currency is a different figure, but note it.

**S3. Remaining modality / second-token leaks, all pre-existing on main**:

- "(lapsed 5m)", "(pending 2m)", "(cancelled £1)", "(from £1m)": the unit or currency figure is allowed after any word.
- "(cover) not held", "- cover not held", "(aggregate) excess", "(per claim) and excess": text after the closing bracket, or
  a dash qualifier, is not checked.
- Claims whose wording appears in the source verbatim, or that need no filler licence (claim "...of £10m" with passage
  "£10m (excess £10m)" or "(expired 2023)"), never reach `_STRICT_AFTER`.

Fold these into F2c modality work together with "(£5m excess)" (figure first).

**S4. Test design nit**: `test_pre_existing_unchanged` asserts that known leaks *export*. A future fix will fail it, and
the fixer will have to flip it by hand. Mark these as `pytest.mark.xfail(strict=True)` with a "known leak" reason, so a fix
shows as XPASS and is noticed.

**S5. Build note**: it says "-q output gave no summary line". The cause is `addopts = "-q"` plus `-q`. Use
`-o addopts="" -q` or a junitxml to get counts.

## Convergence rule (dcd5)

I re-ran adv4, adv6 and adv7 and added one new generator (r298 grid, 453k rows). All of them show 0 new invented exports vs
main, and the suite is green (14,881 tests, 0 failures). The leaks that remain are pre-existing on main and are recorded as
S2/S3 follow-ups. **PASS.**
