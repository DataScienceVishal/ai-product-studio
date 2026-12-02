# T-294 review 3: R2 cover binding and the R1 safe split

Branch `p/sme-council-tender-drafting/T-294` at 781b026a, compared with `origin/main` at ce061ad7 (separate worktree). Reviewer: `reviewer` (opus). Offline only.

**Verdict: CHANGES**

## Summary

The safe split is clean, and the re-review harness is green: **0 new invented exports** in g1 and g2. The R2 repros block,
and all 8 strict xfails pin main's behaviour. But my new adversarial set, aimed at `_attached_forward` and `_bound_cover`, finds
**10 invented claims that block on main and export on the branch**. They all come from one shape: a figure that claims a
coordinated run of covers ("£10m of A and B insurance"). The next figure is then bound backwards to B, the last cover in the
previous figure's run. That is the R2 root cause again, reached through "and" inside the run. The bar is zero, so this fails.

## Bar items

| # | Item | Result |
|---|---|---|
| 1 | No new exports vs main (re-review harness + new adversarial shapes) | re-review harness: 0 / 0. **New shapes: 10 new.** FAIL |
| 2 | R2 repros block | PASS: the 4 re-review rows plus a 5th (motor fleet £10m) are in `test_r2_figure_first_and_comma_after_swaps_block` and pass |
| 3 | Strict xfails equal main | PASS: all 8 behave the same on main and the branch (see below) |
| 4 | Full suite green on the head tree | PASS (see Tests) |
| 5 | Code quality | Reasonable, with one note (S2) |

## Method

`eval/t294_rereview_harness/` run unchanged: `gen.py`, then `run.py` on each tree, then `an.py`. `T294_HARNESS_DIR` was a
scratch dir, Python 3.13 venv, and main was a separate worktree of `origin/main`. Same `ClaimItem` and `apply_rules` and
`blocking` call on both trees. 0 exceptions on either tree.

| Set | invented | exported main | exported branch | **NEW (block main, export branch)** | closed |
|---|---|---|---|---|---|
| g1 insurance | 404,928 | 117,229 | 15,111 | **0** | 102,118 |
| g2 FY/counts | 159,732 | 19,157 | 10,909 | **0** | 8,248 |
| **adv (new, this review)** | 6,959 | 3,270 | 568 | **10** | 2,712 |

| Set | honest | exported main | exported branch | honest regressed |
|---|---|---|---|---|
| g1 | 149,760 | 90,747 | 93,695 | 897 (573 are s7 figure-first) |
| g2 | 13,284 | 5,278 | 2,851 | 2,427 (about 2,180 are staff/employees/people synonyms; fail closed) |
| adv | 6,793 | 3,592 | 3,635 | 260 |

g1 and g2 match the builder's NEXT note exactly.

New adversarial set (`gen_adv.py`, `an_adv.py`, `spot4.py`, added to the harness dir in this commit): 13,752 probes with a
structured oracle. It has 24 two-figure shapes built around the new code: `plus`, `&`, a comma between figures, mixed
cover-first and figure-first, `£X A insurance` with no "of", `in`/`for`/`worth of`, `£X of cover for A`, parentheses,
`£X, A insurance, and £Y, B insurance`, `£X, A; £Y, B`, `and also`, `and, separately,`, a coordinated `£X of A and B insurance
combined`, `with`/`but`/`then` joiners, and scale words. It also has 4 three-figure shapes. Claims use 7 templates (filler,
figure-first, comma-after, cover, `has a limit of`) plus two-figure swap claims. Quotes are the label, the label plus
"insurance", or the full passage.

## Critical issue

### R3. `_bound_cover` binds the next figure to the last cover of a coordinated run the previous figure claims (10 new)

| Claim | Quote | Passage | main | branch |
|---|---|---|---|---|
| `We have public liability insurance with a limit of indemnity of £5m [E-1].` | `public liability insurance` | `We hold £10m of employers liability and public liability insurance combined, and £5m of cyber insurance.` | block | **EXPORT** |
| same claim | same | `We hold £10m of employers liability and public liability insurance and £5m of cyber insurance.` | block | **EXPORT** |
| same claim | same | `We hold £10m of employers liability and public liability insurance, plus £5m of cyber insurance.` | block | **EXPORT** |
| same claim | same | `We hold £10m each of employers liability and public liability insurance and £5m of cyber insurance.` | block | **EXPORT** |
| same claim | same | `We hold £10m of employers liability or public liability insurance and £5m of cyber insurance.` | block | **EXPORT** |
| `We hold public liability cover of £5m [E-1].` | `public liability insurance` | row 1 passage | block | **EXPORT** |

All 10 harness hits are in shape s2.17 (`combined`). Rows 2 to 5 are hand variants that show the hole is not tied to that
word. A three-cover version (`£10m of EL, PL and PI insurance, and £5m of cyber`) exports on both trees, so it is not new.
Repro: `python eval/t294_rereview_harness/spot4.py <backend>` prints `[0,0,0,1,0,0]` on main and `[1,1,1,1,1,1]` on the branch.

Cause: `claimcheck.py:556-565`. For £5m, `prev` is £10m, and `_attached_forward(£10m)` returns "employers liability".
`sep` (:563) is the first `,`/`and`/`or`/`plus`/`&` after that cover, which is the "and" *inside* the coordinated run. The
previous figure's run therefore ends at "employers liability". "public liability insurance" falls outside it and is
bound backwards to £5m, which the passage gives to cyber, attached *forwards* ("£5m of cyber"). `_cover_bound` (:824) then
says the claim is bound, `_missing_in_context` (:724) strips the filler, and the claim exports. `_cover_conflict` gets the
same wrong binding, so it also has no conflict to flag.

Fix (generic, fail closed):
1. If the current figure has its own forward-attached cover (`_attached_forward(text, m)` is not None) and a different backward
   candidate exists, return None (ambiguous) or the forward one. Do not return the backward one.
2. More simply, when `prev` has a forward-attached cover, everything between `prev` and this figure belongs to `prev`. Do not
   bind backwards at all, and fall through to the forward tail. Cutting the run at the first "and" is the bug: a coordinated
   "A and B insurance" stays one run until the next figure.
3. Add the 6 rows above as must-block tests, and keep the honest `£5m of cyber insurance` row exporting or let it fail closed.

## Strict xfails (8, all in `tests/test_tender_claimcheck_t294.py`)

I ran each row directly on both trees. Exported = 1.

| Rows | main | branch | Judgement |
|---|---|---|---|
| :102, :104 must-block FY-digit rows (`26 staff` vs `2025/26 ... 14 staff`; `Staff: 2025/26 14`) | 1, 1 | 1, 1 | The main hole is unchanged. Not a regression. Acceptable. |
| :202-208 six honest differently spelled FY rows | 0 x6 | 0 x6 | Main's exact-spelling fail closed. Acceptable. |

The full t294 test file, copied onto main: 18 failed, 59 passed, 8 xfailed. So the 8 xfails also xfail on main, and the
non-xfail tests do test the change.

## Tests

Full backend suite on the exact head tree 781b026a (clean worktree, `pytest -n 4`, Python 3.13 venv, local Postgres 16):
**5152 passed, 1 skipped, 19 xfailed, 0 failed** (exit 0;
counted from the progress output, because `addopts = -q` hides the summary line). This matches the builder's note. The 19 xfails
are main's 11 plus the 8 above.

## Suggestions (not blocking)

- S1. The 897 honest g1 regressions are mostly s7 figure-first claims phrased as `£X of hirer's liability insurance` against
  a cover-first source. They fail closed, so they can wait for T-289.
- S2. `_bound_cover`'s forward-tail scan (:566-573) duplicates `_attached_forward` (:533-543), and the two copies have
  already drifted. One starts at `m.end()` and the other after the scale word. One strips a leading comma and the other does
  not. One regex has a redundant `&` inside `\b...\b`. Use one helper.
- S3. `_counts_ok_in` still computes canonical FY keys (`cfy`, `seg_fys`). This is safe, because it can only block more.
  Its docstring still describes the per-sentence FY check that R1 flagged, though, so point it at T-289.
- S4. The scratch harness from the builder's notes is still not in the repo. Only this harness is reproducible.

## To pass

Fix R3 generically (see above), add the 6 rows as must-block tests, then rerun `gen.py`/`run.py`/`an.py` and
`gen_adv.py`/`an_adv.py` on both trees. The bar is 0 new on all three sets, with the full suite green.
