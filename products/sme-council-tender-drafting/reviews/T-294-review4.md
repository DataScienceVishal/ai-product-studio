# T-294 review 4: R3 (no backward bind across a claimed cover run) and S2 (shared forward tail)

Branch `p/sme-council-tender-drafting/T-294` at 4a12cab2 (fix commit dde56451). Compared with an `origin/main` worktree
(claimcheck.py identical to `origin/main` 52a65377). Reviewer: `reviewer` (opus). Offline only.

**Verdict: CHANGES**

## Summary

R3 is fixed as reported: the 6 review-3 rows block, and the three existing harness sets show **0 new invented exports**. The
numbers match the builder's NEXT note exactly. The suite is green. But a new adversarial set aimed at the R3 code finds
**42 clear invented claims that block on main and export on the branch**. They have two generic causes:

- **F1**: any non-pound number between the two figures (a count, a year, "(2 policies)") hides the previous pound figure from
  the new no-backward-bind rule.
- **F2**: the forward tail takes the next figure's cover-first label. dde56451 newly accepts a comma after the figure, so
  "£10m, public liability insurance of £5m" binds PL to £10m. The same thing happens with a short joiner ("£10m with PL
  insurance of £5m"), which was already open at 781b026a.

The bar is zero, so this fails.

## Bar items

| # | Item | Result |
|---|---|---|
| 1 | 0 new invented exports (g1, g2, adv, spot4, new adv4) | g1 0, g2 0, adv 0, spot4 ok. **adv4: 42 clear new (58 raw)**. FAIL |
| 2 | R3 rows block; strict xfails same as main | PASS. spot4: main `[0,0,0,1,0,0]`, branch `[0,0,0,0,0,0]`. All 8 strict xfails also xfail with the test file copied onto main (main: 18 failed, 70 passed, 8 xfailed; branch: 88 passed, 8 xfailed) |
| 3 | Full suite on the head tree | PASS. 5163 passed, 1 skipped, 19 xfailed, 0 failed, exit 0 (`pytest -n 4`, counted from progress and summary) |
| 4 | Code quality | Reasonable. S2 is done well: one `_forward_tail`, and `_bound_cover` is now short and readable. See S2 and S3 below |

## Harness numbers (outputs in a scratch dir; Python 3.13 venv; 0 exceptions on either tree)

| Set | invented | exported main | exported branch | **NEW** | closed | honest | honest regressed |
|---|---|---|---|---|---|---|---|
| g1 | 404,928 | 117,229 | 11,044 | **0** | 106,185 | 149,760 | 0 |
| g2 | 159,732 | 19,157 | 10,909 | **0** | 8,248 | 13,284 | 2,427 (synonyms, fail closed) |
| adv (review 3) | 6,959 | 3,270 | 255 | **0** | 3,015 | 6,793 | 83 |
| **adv4 (new, this review)** | 9,264 | 4,122 | 2,357 | **58** | 1,823 | 5,376 | 294 |

How the 58 adv4 hits break down:

| Family | Source shape | Rows | Class |
|---|---|---|---|
| r4.0, r4.1, r4.3, r4.4 | `£10m of A insurance {for 12 vans / since 2019 / (2 policies)} and B insurance, and £5m ...` | 20 | **F1, invented** |
| r4.5, r4.10, r4.12 | `£10m, B insurance of £5m` / `£10m with B insurance of £5m` / `£10 million, B insurance of £5 million` | 20 | **F2, invented** |
| r4.22 | `£10m each of goods in transit and PL insurance, then £5m and £2m of cyber` (PL bound to £5m) | 2 | **invented** (the run is not seen as attached because "goods in transit" has no cover word) |
| r4.23 | `A insurance of £10m and B insurance, plus £5m` (B bound to £5m) | 8 | ambiguous source, see S1 |
| r4.19, r4.24 | `£5m, B insurance` / `of which £5m is B insurance` | 8 | my oracle was wrong (these are honest readings), so not counted |

Clear new: 20 + 20 + 2 = **42**.

## Critical issues

### F1. `_bound_cover` (claimcheck.py:561-568): `prev` is the last number of any kind, not the last pound figure

Repro: `python eval/t294_rereview_harness/spot5.py <backend>` gives main `[0,0,0,0,0,0,0]` and branch `[1,1,1,0,1,1,1]`.

| Claim | Quote | Passage | main | branch |
|---|---|---|---|---|
| `We have public liability insurance with a limit of indemnity of £5m [E-1].` | `public liability insurance` | `We hold £10m of employers liability insurance for 12 vans and public liability insurance, and £5m.` | block | **EXPORT** |
| same | same | `We hold £10m of employers liability insurance since 2019 and public liability insurance, plus £5m overall.` | block | **EXPORT** |
| same | same | `We hold £10m of employers liability insurance (2 policies) and public liability insurance, and £5m in reserve.` | block | **EXPORT** |
| control: same passage without "for 12 vans" | | | block | block |

Cause: the loop at :562-564 sets `prev` to every `_NUM` match, including "12", "2019" and "2". It also moves `cut` past them.
`_attached_forward(text, prev)` at :568 is then asked about "12", which claims no cover. So the R3 rule never sees £10m,
"public liability insurance" is bound backwards to £5m, `_cover_bound` (:822) is True, and the filler is stripped.

Fix (generic, fail closed): run the no-backward-bind test against the last **pound** figure in the clause (`n.group(1)`),
whatever plain numbers come after it. If that figure has a forward-attached cover, nothing between it and `m` binds backwards.
Also run it when that pound figure is before a plain-number `cut`. Add the 3 rows above as must-block tests.

### F2. `_forward_tail` (claimcheck.py:529-543) takes a cover that is the next figure's cover-first label

| Claim | Quote | Passage | main | branch | 781b026a |
|---|---|---|---|---|---|
| `Our public liability insurance has a limit of £10m [E-1].` | `public liability insurance` | `We hold £10m, public liability insurance of £5m.` | block | **EXPORT** | block (new in dde56451) |
| same | same | `We hold £10m with public liability insurance of £5m.` | block | **EXPORT** | EXPORT |
| `... has a limit of £10 million [E-1].` | same | `We hold £10 million, public liability insurance of £5 million.` | block | **EXPORT** | block (new in dde56451) |

Cause: the tail is cut at the next figure (:534-535), but the cover just before that figure is that figure's own cover-first
binding ("public liability insurance of £5m"). `_forward_tail` still hands it to the earlier figure. £10m has no backward
cover, so `_bound_cover` returns the forward one. The comma-after acceptance in dde56451 (`lstrip(" ,")` at :538) widened this.

Fix (generic, fail closed): in `_forward_tail`, if the tail was cut at a following figure (`n2`), and nothing between the
cover's end and `n2` separates them (no comma, "and", "or", "plus", "&" or clause cut), then that cover is the next figure's
backward candidate. Return None (ambiguous). This also covers `_attached_forward`. Add the 3 rows above as must-block tests,
and check that the R2 honest shape `£10m, A insurance, and £5m, B insurance` still behaves as it does now.

## Suggestions (not blocking)

- S1. r4.23 (`PL insurance of £10m and motor fleet insurance, plus £5m`): the branch binds motor fleet to £5m. The source
  does not say what the £5m is for. Consider failing closed when a backward cover is cut off from the figure by a comma
  plus a joiner ("..., plus £5m"). Main blocks these 8 rows.
- S2. `test_r3_honest_cyber_exports_or_fails_closed` asserts nothing, so it only checks that the call does not crash. Either
  pin the current result (export or block) or rename it to say it is a smoke test.
- S3. The `_bound_cover` docstring still says "with no 'and' or comma between" for the forward case, but a leading comma is
  now accepted. Update it.
- S4. Honest regressions in adv4 (294) are mostly coordinated runs followed by a count ("£10m of A and B insurance across 3
  sites, and £5m of cyber") and comma lists. They fail closed, so they can wait for T-289.

## Files added in this commit

- `eval/t294_rereview_harness/gen_adv4.py`: 14,640 probes, 25 source shapes, 8 claim templates. Run it with `run.py` on each
  tree, then `an_adv.py`.
- `eval/t294_rereview_harness/spot5.py`: the F1 and F2 repros (7 rows; all must print 0 except the control, which already does).

## To pass

Fix F1 and F2 generically and add the 6 must-block rows. Then rerun gen/run/an (g1, g2), gen_adv/an_adv, gen_adv4/an_adv
and spot4/spot5 on both trees. The bar is 0 clear new on every set, with the full suite green.
