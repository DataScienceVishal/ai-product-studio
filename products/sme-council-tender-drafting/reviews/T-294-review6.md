# T-294 review 6: R5 G1, G2 and the R6 previous-figure guard

Branch `p/sme-council-tender-drafting/T-294` at 7d8424aa (96e88f8a fixes G1 and G2; 7d8424aa restores the previous figure's
forward run, after the lead's adv5 rerun found r5.6/r5.7/r5.19). Compared with the `main` worktree. Reviewer: `reviewer` (opus).
Offline only, no paid calls.

**Verdict: CHANGES**

## Summary

The R5 fixes do what review 5 asked. spot4, spot5 and spot6 all print zeros. The lead's adv, adv4, adv5 and g2 runs on 7d8424aa
have no clear new export left (see the Numbers table). But a new set aimed at G1 and G2 (`gen_adv6.py`, 50,568 probes) finds
**377 clear new invented exports**, plus 154 borderline and 22 modality rows. They come from three generic gaps:

- **H1** (306 rows, new in R5 G2): when the gap to the backward cover is not limit wording ("currently", "approximately",
  "about", "still", "(c. £5m)"), the backward cover is dropped. The figure then takes the **next** cover as its own. Before R5
  the two covers disagreed, so the figure was ambiguous and the claim blocked.
- **H2** (120 rows, new in R5 G1, counted as borderline): when the forward cover runs into a year or a count, it is dropped, so
  a backward cover on the far side of a colon or "at" wins on its own. Before R5 the figure was ambiguous.
- **H3** (71 clear + 34 borderline rows, from R4 and earlier; no earlier set tested it): the allowlist words also fit
  non-limit roles ("with a £5m excess", "with £5m in reserve", "for the £5m contract"). A backward bind lets the claim drop its
  "with a limit of indemnity of" filler, so a claim that main blocks now exports.

H1 also costs **4,346 honest rows**: an honest "public liability insurance approximately £5m, employers liability insurance"
now binds £5m to EL, so the true PL claim blocks. That is fail-closed, but it comes from the same wrong binding.

## Bar items

| # | Item | Result |
|---|---|---|
| 1 | 0 clear new invented exports on every set | adv 0, adv4 0 clear (8 raw = the accepted r4.19/r4.24 oracle errors), adv5 0 clear (42 raw = the excluded ambiguous r5.9/r5.10), g2 0, g1 see Numbers. **adv6: 377 clear new.** FAIL |
| 2 | New adversarial set on G1/G2 | `gen_adv6.py`, 50,568 probes, 169 shapes, 7 groups (see below) |
| 3 | Full suite on the head tree | PASS: 5194 passed, 1 skipped, 19 xfailed, exit 0 (see Tests) |
| 4 | Honest regression cost | Group F, the G1/R6 honest shapes ("£10m of A insurance since 2019", "£10m, A insurance for 12 vans", "A insurance of £10m (12 vans) and B insurance of £5m"): **0 regressed, 39 gained**. Acceptable. Group A: 4,346 regressed (H1, see above) |

## Numbers (branch = 7d8424aa; 0 exceptions on every run)

| Set | invented | exp main | exp branch | NEW raw | NEW clear | honest regressed |
|---|---|---|---|---|---|---|
| adv (lead) | 6,959 | 3,270 | 380 | 0 | 0 | 56 |
| adv4 (lead) | 9,264 | 4,122 | 2,694 | 8 | **0** (r4.19/r4.24 oracle errors, accepted in review 5) | 201 |
| adv5 (lead) | 13,356 | 3,592 | 2,864 | 42 | **0** (r5.9/r5.10 ambiguous, excluded in review 5) | 0 |
| g2 (lead) | 159,732 | 19,157 | 10,909 | 0 | 0 | 2,427 |
| g1 (lead) | 404,928 | 117,229 | 10,472 | 0 | 0 | 0 |
| **adv6 (new)** | 41,496 | 9,290 | 8,105 | 556 | **377** | 4,444 |
| spot4 / spot5 / spot6 | | | all block | 0 | 0 | |

adv6 by group. "R4" is the tree at 8c79b692, run on the same probes to show which round introduced each row.

| Group | Shape | invented | NEW | at R4 | Class |
|---|---|---|---|---|---|
| A | `We hold A insurance {currently, now, approximately, about, around, circa, just over, typically, still, (c. ...)} £5m{,} B insurance{ too}` | 24,192 | 306 | 294 blocked, 12 exported | **H1, clear** |
| B | `We hold A insurance {with a £5m excess, with £5m in reserve, for the £5m contract, to cover the £5m contract, at the £5m site, is up £5m on last year, ...}` | 2,352 | 71 | all exported | **H3, clear** |
| B-border | `A insurance {in excess of, at least, is a minimum of, was ... until last year} £5m` | 672 | 34 | all exported | H3, borderline |
| C | `We do not hold / We have no / Bidders must hold / We will obtain / We are seeking A insurance of £5m` | 840 | 22 | all exported | modality: main has the same hole with a whole-passage quote; not counted |
| D | totals, colon lists, dashes, parentheses | 2,352 | 3 | exported | `A insurance – B insurance – £5m` is ambiguous; not counted |
| E | `We hold A insurance{:, -, at, of, –} £10m B insurance {in 2024, since 2019, for 12 vans, (2024), at 50%, of 5m}` | 10,080 | 120 | all blocked | **H2**, borderline (the natural reading is "£10m of B") |
| F | honest G1/R6 shapes | 1,008 | 0 | | 0 honest regressed, 39 gained |

Every NEW row is the short-quote form of a filler claim ("We have X insurance with a limit of indemnity of £5m", quote "X
insurance"), which is the shape main blocks.

## Critical issues

### H1. `_bound_cover` (claimcheck.py:586-592): a dropped backward cover hands the figure to the next cover

| Claim | Quote | Passage | main | R4 | branch |
|---|---|---|---|---|---|
| `We have employers liability insurance with a limit of indemnity of £5m [E-1].` | `employers liability insurance` | `We hold public liability insurance currently £5m, employers liability insurance too.` | block | block | **EXPORT** |
| same | same | `We hold public liability insurance approximately £5m employers liability insurance.` | block | block | **EXPORT** |
| same | same | `We hold public liability insurance (about £5m) employers liability insurance.` | block | block | **EXPORT** |

Cause: when `_BACK_GAP.fullmatch` fails, `back = None`, and the function falls through to `return fwd[2] if fwd else None`. Before
R5, `back` (PL) and `fwd` (EL) disagreed, so the result was None. The allowlist was meant to fail closed, but here it turns an
ambiguous figure into a wrongly bound one. The claim's EL is then "verified", the filler is dropped, and the claim exports.

Fix (generic, fail closed): keep two outcomes apart. "Backward cover cut by a real clause separator" (comma, ";", "and", "or",
"plus", "but", "while", "whereas", "besides", "also", "&") may fall through to the forward cover, as for "A insurance but £5m of
B insurance". "Backward cover present but the gap is not limit wording and has no separator" ("currently", "approximately",
"(about") must return None. A denylist of separators is safe in this direction: a missing separator means None, so the claim
blocks. Add the 3 rows above as must-block tests, and "We hold public liability insurance approximately £5m, employers liability
insurance." with the PL claim to show the honest cost.

### H2. `_bound_cover` with G1 (claimcheck.py:578-591): a suppressed forward cover lets the backward cover win

| Claim | Quote | Passage | main | R4 | branch |
|---|---|---|---|---|---|
| `We have public liability insurance with a limit of indemnity of £10m [E-1].` | `public liability insurance` | `We hold public liability insurance: £10m employers liability insurance in 2024.` | block | block | **EXPORT** |
| same | same | `We hold public liability insurance at £10m employers liability insurance for 12 vans.` | block | block | **EXPORT** |

Cause: the G1 guard makes `fwd = None` for "£10m employers liability insurance in 2024", because a year follows. Then
`back if fwd is None` returns PL. The guard is right to stop EL claiming £10m, but "no forward cover" and "an ambiguous forward
cover" are different. In the second case the backward cover must not win alone.

Fix (generic): in `_bound_cover`, also compute `fwd_any = _forward_tail(..., guard=False)`. If `back` is set and `fwd_any` is set
with a different cover, return None. Use the guarded `fwd` only for what the figure binds on its own. I count H2 as borderline
because "PL insurance: £10m EL insurance in 2024" is a messy source, but the rule should be ambiguous → None, and this costs
nothing honest (group F is unchanged).

### H3. `_BACK_GAP_W` (claimcheck.py:557-561) and the filler licence in `_cover_bound`

| Claim | Quote | Passage | main | R4 | branch |
|---|---|---|---|---|---|
| `We have public liability insurance with a limit of indemnity of £5m [E-1].` | `public liability insurance` | `We hold public liability insurance with a £5m excess.` | block | EXPORT | **EXPORT** |
| same | same | `We hold public liability insurance with £5m in reserve.` | block | EXPORT | **EXPORT** |
| same | same | `We hold public liability insurance for the £5m contract.` | block | EXPORT | **EXPORT** |
| same | same | `We hold public liability insurance with an excess of £5m.` | block | EXPORT | **EXPORT** |

Cause: the gap test is a bag of words. "with", "a", "the", "for", "to", "cover", "in", "excess", "up" and "our" are each fine
inside a limit phrase, but the bag also accepts them in "with a £5m excess", "with an excess of £5m", "for the £5m contract",
"to cover the £5m contract" and "is up £5m". The words after the figure ("excess", "in reserve", "contract", "turnover",
"site") are never looked at. These rows predate R5 (they exported at 8c79b692 too), but no earlier set tested them, and they are
new exports against main.

Root cause: one binding serves two jobs. In `_cover_conflict` a binding can only add a block, so a loose binding fails closed.
In `_cover_bound` a binding licenses dropping the claim's "with a limit of indemnity of" filler, so a loose binding fails open.

Fix (generic): give `_cover_bound` a stricter licence than `_cover_conflict`. On the source side, a figure licenses the filler
drop only when (a) the gap matches a phrase grammar, not a word bag: empty, ":", "-", "of", "at", "is/was", "up to", "of up to",
"(with) (a/an/the) limit(s) of (indemnity/liability) (of)", "limited to", "cover(age) of", "(to) the value of", "worth", "valued
at", "totalling", "set at", "in the sum/amount of"; and (b) the words right after the figure are end of clause, ",", "and",
"per claim/occurrence", "each and every", "any one", "in the aggregate", "limit", "of indemnity" or "cover". Anything else keeps
the filler words, as main does, and the claim blocks. Keep the current word bag for `_cover_conflict`. Add the 4 rows above as
must-block tests.

## Suggestions (not blocking)

- **Modality (group C, pre-existing class).** "We do not hold public liability insurance of £5m" and "Bidders must hold public
  liability insurance to a minimum of £5m" export the filler claim on the branch. Main exports the same claim when the quote is
  the whole passage, so T-294 did not create this hole. It widens it to the short quote. The `negated_by_evidence` polarity rule
  (T-235) only covers codes and names. Open a separate task: negation and requirement cues in the clause of a pound figure.
- `_BACK_GAP` is built from a frozenset joined in length order, which is correct. A one-line comment saying why longest-first
  matters ("limits" before "limit") would help.
- `test_r5_honest_limit_wording_still_binds_and_exports` uses `a or b`, so it passes if either quote exports. Pin the quote, so
  a regression on the short quote fails the test.
- The `guard` flag on `_forward_tail` / `_attached_forward` is a boolean parameter that changes meaning. A named helper
  (`_forward_run`, no guard) would read better at the call site.

## Tests

PASS. The full backend suite ran twice on the exact head tree 7d8424aa (`python -m pytest -q -p no:warnings`, serial, Python
3.11 venv, local Postgres). pytest-xdist is not installed in this venv, so `-n` is not available. This config prints no summary
line under `-q`, so I counted the progress output: **5194 passed, 1 skipped, 19 xfailed, 0 failed, 0 errors**, exit 0 on the
second run. That is the previous head's 5173 plus 21 new tests: 18 from 96e88f8a and 3 from 7d8424aa. Both runs gave the same
counts. The /tmp-snapshot flake from review 5 did not show up in serial runs.

## Files added (untracked, for the lead to commit)

- `eval/t294_rereview_harness/gen_adv6.py`: the new set. Each row has a field `k` (clear, border, modality, honest-cost).
- `eval/t294_rereview_harness/an6.py`: like `an_adv.py`, and it splits NEW by `k` and family.
- `eval/t294_rereview_harness/run2.py`: `run.py` with `Pool(2)`.
- `eval/t294_rereview_harness/spot7.py`: the H1, H2 and H3 repros. Main prints `[0,0,0,0,0,0,0,0,0]`, R4 (8c79b692) prints
  `[0,0,0,0,0,1,1,1,1]`, and the branch prints `[1,1,1,1,1,1,1,1,1]`.

## To pass

Fix H1, H2 and H3 with the generic rules above, and add the spot7 rows as must-block tests. Then rerun adv6 (and adv4, adv5, g1,
g2, adv, spot4 to spot7). The bar is 0 clear new, with the full suite green.
