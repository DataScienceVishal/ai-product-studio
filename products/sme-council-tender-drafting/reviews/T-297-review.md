# T-297 review: review-7 follow-ups F1 and F2, plus the R6 H1 test nit

Branch `p/sme-council-tender-drafting/T-297`. Code head 81fcbb3c (58a3869d on top only touches `state/BOARD.md`). Compared
with the original backend f7570528 ("main" in the harness, the same method as review 7) and with today's `origin/main`
(T-294 R7 merged, "R7"). Reviewer: `reviewer` (opus). Offline only, no paid calls. Interpreter `/usr/bin/python3` after
`bash scripts/test-env.sh`. Each tree is a `git archive` of the backend into the scratchpad.

**Verdict: PASS** (under the convergence rule, state/DECISIONS.md run dcd5). There are no blocking issues. Three follow-ups
for the F2 tail are listed below. None of them is new against today's main.

## Summary

- **F1** (`_bound_cover`, claimcheck.py:628) is exactly the one-liner verified in review 7. The unguarded forward cover now
  only widens the strict (filler licence) side. `_cover_conflict` blocks motor-fleet swaps again.
- **F2** (`_STRICT_AFTER`, claimcheck.py:578-584) is generic: one shared `_QUAL` alternation plus an opener clause, with no
  row-specific strings. After "(", "[", "-", "–" or "—", it accepts only a qualifier, a closing bracket, or an optional single
  word followed by a figure.
- The test nit was applied: `test_r6_h1_honest_cost_...` now pins `r is False`.
- Against R7, the branch adds **0 invented exports and loses 0 honest exports on every harness set I ran** (g1, adv4, adv6,
  adv7). It closes 232 (adv4), 1,380 (adv6 border), 1,372 (adv7 clear) and 572 (g1) invented exports. Because R7 had
  0 clear NEW vs f7570528 (review 7), and the branch's exports are a subset of R7's on every set, the branch also has 0 clear
  NEW vs f7570528. The direct main runs below confirm this.
- Every builder number I re-measured reproduces exactly.

## Numbers (probes regenerated from the generators; 0 exceptions on every run)

Commands: `gen_<set>.py` -> `run.py <tree>/app/backend <probes> <out>` for main/r7/br -> `an_adv.py` (adv4), `an6.py` (adv6,
adv7). g1 was run on r7 and the branch only, with a direct comparison script (subset argument above).

| Set | invented | exp main (f7570528) | exp R7 | exp T-297 | NEW vs main | NEW vs R7 | honest regressed vs main | honest lost vs R7 | builder |
|---|---|---|---|---|---|---|---|---|---|
| g1 | 404,928 | (117,229, review 7) | 11,044 | **10,472** | 0 (subset of R7) | 0 | 0 | 0 of 94,716 | match |
| adv4 | 9,264 | 4,122 | 2,926 | **2,694** | 8 (accepted r4.19/r4.24) | 0 | 201 (same as R7) | 0 | match |
| adv6 clear | 28,896 | 5,546 | 5,441 | 5,441 | 0 | 0 | 0 | 0 | match |
| adv6 border | 10,752 | 3,214 | 3,214 | **1,834** | 0 | 0 | 0 | 0 | match |
| adv6 honest-cost | 1,008 | 267 | 41 | 41 | 0 | 0 | 0 (33 gained) | 0 | match |
| adv6 modality | 840 | 263 | 243 | 243 | 10 (modality, planned) | 0 | 0 | 0 | match |
| adv7 clear | 31,440 | 9,396 | 10,768 | **9,396** | **0** (R7: 1,372) | 0 | 0 (honest 180/180) | 0 | match |
| adv7 border | 17,520 | 5,156 | 5,586 | 5,586 | 734 borderline ("," tail 686 + group B 48) | 0 | 0 | 0 | match |
| adv7 honest-cost | 480 | 0 | 0 | 0 | 0 | 0 | 0 (32 gained) | 0 | match |
| spot4 / 5 / 6 / 7 | | [0,0,0,1,0,0] / 0s / 0s / 0s | | all 0 | 0 | | | | match |

g2, adv and adv5 were not re-run. The diff cannot add exports there: F1 only makes `_bound_cover` return None less often on the
non-strict side, which can only add conflict blocks. F2 only narrows `_STRICT_AFTER`. Both changes are monotone towards
blocking for the licence. The builder reports those sets unchanged.

**Full suite** (`/usr/bin/python3 -m pytest -q -n 4` in app/backend, working tree = head 58a3869d, product tree identical to
81fcbb3c): see the "Suite" line at the end.

## Adversarial tails (my own; claim "PL limit of indemnity £5m", quote "public liability insurance", passage "We hold public liability insurance of £5m<tail>")

1 = exported. Columns: main f7570528 / R7 / T-297.

| Tail | main | R7 | T-297 | Reading |
|---|---|---|---|---|
| ` (excess).` ` (in reserve).` ` ((excess)).` ` ([excess]).` ` ( excess ).` ` — in reserve.` ` -in reserve.` | 0 | 1 | **0** | fixed (nested brackets too) |
| ` - excess £250.` ` – excess £250.` ` — excess £250.` ` (£250 excess).` ` (excess £250).` | 0 | 1 | 1 | honest, kept |
| ` (any one claim).` ` (per occurrence).` ` – any one claim.` ` — aggregate.` ` (2024).` ` (2024/25).` ` (1 policy).` | 0 | 1 | 1 | honest, kept |
| ` (excess £5m).` ` (deductible £5m).` | 0 | 1 | 1 | **invented** (same figure is the excess) |
| ` (expired 2023).` ` (lapsed 2023).` ` (cancelled 2024).` ` (sought 2025).` ` (from 2027).` | 0 | 1 | 1 | **invented / modality** (word + bare year) |
| ` (cover not held).` ` (cover pending).` | 0 | 1 | 1 | **invented / modality** (`cover\b` in `_QUAL`) |
| ` (per claim; excess).` ` (per claim) (excess).` ` (aggregate excess).` | 0 | 1 | 1 | invented-ish (only the first token after the opener is checked) |
| ` , excess.` | 0 | 1 | 1 | known "," borderline (adv7 border) |
| ` (excess: £250).` ` (with excess of £250).` ` (no excess).` ` (renewal due 2025).` ` (Lloyd's 2024).` | 0 | 1 | **0** | honest, now blocked (fail-closed cost vs R7; main blocked them too) |
| ` (limit of the contract value).` ` (limit) excess.` ` [limit of indemnity].` | 1 | 1 | 1 | pre-existing on main |

Every invented tail that still exports on T-297 was already exported on R7, which is today's main. So nothing gets worse on
main. Against f7570528 they are the same H3/F2 class review 7 accepted (new at R6), not a new family. Under the dcd5 rule,
these go to a follow-up and do not block.

## Critical issues

None.

## Suggestions / follow-ups (for the lead to file; not blocking)

1. **F2b: word + bare number in the opener clause** (claimcheck.py:583, `(?:\w+\s+)?[£$€]?\d`). The currency sign is
   optional, so "(expired 2023)", "(sought 2025)", "(cancelled 2024)" and "(excess 2023)" pass. Fix: require a currency sign
   (or a figure unit such as m/k/million) when a word comes before the number. Keep the bare-figure branch for "(2024)".
   Sketch: `(?:\w+\s+[£$€]\d|[£$€]?\d)`. Also block when the bracketed figure equals the cited figure
   ("(excess £5m)", "(deductible £5m)"). That needs a value comparison, not only a regex.
2. **F2c: `cover\b` / `coverage\b` in `_QUAL`** lets "(cover not held)" and "(cover pending)" through after an opener. This
   sits with the planned modality follow-up (adv6 r6.114-118). Either drop `cover|coverage` from the opener clause (keep them
   for the bare case) or have the modality rule scan the bracket contents.
3. **Only the first token after the opener is checked**: "(per claim; excess)", "(per claim) (excess)", "(aggregate excess)".
   Low real-world likelihood. If addressed, require the bracket to close after the qualifier (`_QUAL\s*[)\]]`).
4. **Honest cost vs R7** (fail closed, so not a regression by the bar): "(excess: £250)", "(with excess of £250)", "(no
   excess)" and "(renewal due 2025)" now block. If a writer's sources use these often, allow `\w+:?\s+(?:of\s+)?£\d` and
   "no excess". This is not urgent, because blocked claims fail closed.
5. Remaining, as in the builder note: adv7 border 734 ("," tail and group B), modality 10, FY-format counts.
6. The comment on `_STRICT_AFTER` mentions "(excess £250)" as honest, but not the one-word limit. One more line ("at most one
   word before the figure") would make the intent explicit for whoever does F2b.

## Convergence rule (dcd5)

The sets re-run this round were g1, adv4, adv6, adv7 and spot4-7. Every one shows 0 clear new invented exports vs main beyond
the accepted exceptions (adv4 r4.19/r4.24 8; adv6 modality 10; adv7 border 734 borderline, unchanged since review 7). There
were no new honest regressions (adv4 201 and g2 2,427 are the same as review 7). I added no new generator this round. The
hand-probe tails above found only R6/R7-era classes, which are recorded as follow-ups F2b and F2c. **PASS.**

## Suite

`cd app/backend && /usr/bin/python3 -m pytest -q -n 4 --junitxml=...` on the head tree: exit 0. JUnit: **5247 tests, 0
failures, 0 errors, 20 skipped (1 skip + 19 xfail) = 5227 passed**. This matches the builder's claim (R7 5213 + 14 new).
