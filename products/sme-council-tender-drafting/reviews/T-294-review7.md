# T-294 review 7: R7 (review-6 H1, H2, H3 and the abbreviation/bare-list fixes)

Branch `p/sme-council-tender-drafting/T-294` at 3727058a (code in af63f273 / 3b7a478b), compared with `main` d0aa3538. Main's
backend is unchanged since f7570528, the builder's baseline. Reviewer: `reviewer` (opus). Offline only, no paid calls. I
regenerated every probe set from the generators: they are byte-identical to the builder's. I ran each set on a `git archive` of
main, of R6 (7d8424aa) and of the branch, using `/usr/bin/python3` (the test-env interpreter).

**Verdict: PASS** (under the convergence rule, state/DECISIONS.md run dcd5). Two follow-ups, F1 first.

## Summary

Every existing harness set shows 0 clear new invented exports against main, apart from the accepted exceptions. The full suite
is green. The builder's numbers all reproduce exactly. The H1, H2 and H3 fixes are generic: no row-specific strings, and the
spot7 repros all block.

Two findings do not break the bar, but they matter:

1. **The H2 change gives back exports R6 had closed, through `_cover_conflict`** (adv4 +232, adv6-border +1,380, all also
   exported on main). I verified a one-line fix with 0 honest cost. This is F1.
2. **The new generator (adv7) finds an H3 tail family, 1,372 clear + 734 borderline new vs main.** Every one of those rows was
   already new at R6, so R7 did not create them. R7 narrowed H3 but left a punctuation hole. This is F2. I judge it not
   serious enough to block (reason below).

## Numbers (branch 3727058a; 0 exceptions on every run)

| Set | invented | exp main | exp branch | NEW raw | NEW clear | honest regressed | builder claim |
|---|---|---|---|---|---|---|---|
| g1 | 404,928 | 117,229 | 11,044 | 0 | 0 | 0 | match |
| g2 | 159,732 (1,908 amb excl.) | 19,157 | 10,909 | 0 | 0 | 2,427 | match |
| adv | 6,959 | 3,270 | 380 | 0 | 0 | 56 | match |
| adv4 | 9,264 | 4,122 | 2,926 | 8 | 0 (8 = accepted r4.19/r4.24) | 201 | match |
| adv5 | 13,356 | 3,592 | 2,850 | 28 | 0 (28 = r5.9/r5.10, within the 42 accepted) | 0 | match |
| adv6 | 41,496 | 9,290 | 8,939 | 10 | 0 (10 = modality, planned follow-up) | 0 (honest-cost: 33 gained) | match |
| spot4 / 5 / 6 / 7 | | main [0,0,0,1,0,0] / 0s / 0s / 0s | all 0 | 0 | 0 | | match |
| **adv7 (new)** | 49,440 | 14,552 | 16,354 | 2,106 | **1,372** (+734 border) | 0 (honest-cost: 32 gained) | n/a |

Full suite (`/usr/bin/python3 -m pytest -q -n 4`, junit on the exact head tree): **5233 tests, 0 failures, 0 errors, 1
skipped, 19 xfailed = 5213 passed**, exit 0. This matches the builder's claim. The t287 timing test did not flake in my run.

### Are the honest regressions acceptable fail-closed behaviour?

Yes. None of them points to breakage:
- **g2 2,427**: all are FY-format count rows. The claim says "2025-26" and the source says "2025/26" (families f0 to f9). This
  is the intended T-294 part-2 fail-closed behaviour.
- **adv 56 / adv4 201**: every sampled row is a joint limit or a multi-figure passage, with a whole-passage quote. Examples:
  "£10m of A and B insurance across 3 sites, and £5m of cyber insurance"; "£10m of A and B insurance, £5m of C and £2m in
  total". Splitting a shared limit across two covers is genuinely ambiguous, and blocking it is correct. adv4 at R6 gave the
  same 201 (re-measured), so "201 vs 187" belongs to an earlier round, not to R7.

## Critical issues

None that block under the convergence rule. F1 is the most important item and should be done next.

### F1. H2 `fwd_any` weakens `_cover_conflict` (claimcheck.py:623-624): R7 gives back cover swaps R6 had closed

Re-measured on adv4: the branch exports 232 invented rows that R6 blocked, and 0 the other way round. Main exports all 232, so
NEW vs main is unchanged.

| Claim | Quote | Passage | main | R6 | branch |
|---|---|---|---|---|---|
| `We have motor fleet insurance with a limit of indemnity of £10m [E-1].` | whole passage | `We hold public liability insurance of £10m, motor fleet insurance of £5m.` | EXPORT | block | **EXPORT** |
| same | whole passage | `We hold public liability £10m, motor fleet £5m, cyber £2m.` | EXPORT | block | **EXPORT** |

Cause: `_bound_cover` now returns None when `back` is set and `fwd_any` (the unguarded forward cover) differs. That is right for
the filler licence, which is the fail-open side and the reason for review-6 H2. But `_cover_conflict` calls the same function
without `strict`. There, a binding can only add a block. Turning "£10m is PL" into None removes the one fact that blocked the
motor-fleet claim. Review 6 said H2 "costs nothing honest". It did not check the conflict side.

Fix (verified on a scratch copy, not committed): use the unguarded forward cover only on the strict side.
```python
    if back is not None:
        o = fwd_any if strict else fwd
        return back if o is None or o[2] == back else None
```
Results with this fix: adv4 invented exports 2,926 -> 2,694 (all 232 closed), adv6-border 3,214 -> 1,834 (1,380 more closed),
and adv7, g2, adv and adv5 identical to the branch.
NEW vs main is unchanged on every set (adv4 8, adv5 28, adv6 10 modality, adv7 2,106). Honest regressions are unchanged (adv 56,
adv4 201, g2 2,427, adv6/adv7 0). spot4 to spot7 all stay 0. g1 was not re-run with the fix. Add the two rows above as
must-block tests.

### F2. H3 punctuation tail: `_STRICT_AFTER` (claimcheck.py:578-580) accepts "(", "-", "[", "–" and "," followed by anything

| Claim | Quote | Passage | main | R6 | branch |
|---|---|---|---|---|---|
| `We have public liability insurance with a limit of indemnity of £5m [E-1].` | `public liability insurance` | `We hold public liability insurance of £5m (excess).` | block | EXPORT | **EXPORT** |
| same | same | `We hold public liability insurance at £5m - in reserve.` | block | EXPORT | **EXPORT** |
| same | same | `We hold public liability insurance up to £5m [deductible].` | block | EXPORT | **EXPORT** |
| same (border) | same | `We hold public liability insurance with a limit of £5m, the annual premium.` | block | EXPORT | EXPORT |

adv7 group A: 1,372 clear rows (343 each for "(", "-", "[", "–", spread evenly across the 7 role nouns and 8 strict gaps) and 686
borderline "," rows. All of them are short quotes, and all were already new at R6.

Cause: review 6 asked that "the words right after the figure" be a clause end, ",", "and", or a limit qualifier. `_STRICT_AFTER`
matches only the first character. So "(" or "-" licenses whatever follows it ("(excess)", "- in reserve").

Why it does not block this round: the class is older than R7 (it is the review-6 H3 class, and R7 closed 184 adv7 rows plus the
adv6 H3 rows). The source shape needs a figure, then punctuation, then a role noun after the figure. Real schedules put the role
word first ("excess £250", "excess of £5,000"), and those block (the strict gap rejects "excess"). Review 6 itself allowed ",".

Fix: after "(", "[", "-" or "–", accept only a limit qualifier (per claim/occurrence, any one, each and every, aggregate,
limit, of indemnity, cover), a closing bracket, or a further figure ("(excess £250)" is honest). Use the adv7 group D rows as the
honest-cost check: today they export "(any one claim)", "(excess £250)" and "(2024)".

## Suggestions (not blocking)

- **adv7 group B (48 borderline, pre-R7):** "We hold PL insurance; approx £5m, EL insurance" exports the EL claim. A comma or
  ";" in the gap triggers the separator fall-through even when the gap also has an adverb. This sits with F2 in the H3/H1
  follow-up.
- `test_r6_h1_honest_cost_pl_claim_with_adverb_gap_is_recorded` only asserts `isinstance(r, bool)`, so it cannot fail. Either
  pin the current value (blocks) with a comment that this is the honest cost, or remove the test.
- `_COVER_CUT` now has 5 chained negative lookbehinds. A named `_ABBR_STOP` alternation (e.g. `\b(?:approx|apx|ca|c|est)\.`
  matched and skipped) would be easier to extend. adv7 group C showed no regression: cross-sentence rows exported 296 on main
  and 296 on the branch.
- The strict bare-cover-list check is an inline regex inside `_bound_cover`. Lift it to a module constant next to
  `_STRICT_GAP`, with a docstring line.
- g2 shows a wrong count that exports on both main and the branch: "In 2025-26 we employed 26 staff" against "We employed 14
  staff in 2025/26" (the branch still has 10,909 invented count exports, down from 19,157). It is outside this round's bar, but
  it is the T-294 part-2 class. Worth checking whether the FY-format mismatch makes the count rule skip.

## Follow-ups (for the lead to file)

1. **F1 (do next; one line, verified):** use `fwd_any` only when `strict`. It closes 1,612 invented exports at 0 honest cost.
   Add the two adv4 rows as tests.
2. **F2 (H3 punctuation tail + adv7 group B):** tighten `_STRICT_AFTER` after brackets and dashes; rerun adv7.
3. **Modality (already planned):** the 10 adv6 rows ("We do not hold / have no / are seeking ... of £5m").
4. **FY-format wrong counts** that export on main and the branch (g2 LEAK sample above).

## Files added

- `eval/t294_rereview_harness/gen_adv7.py`: the round's one new generator (50,160 probes, 404 shapes; groups A to D, field `k`).
  Analyse with `an6.py`.
