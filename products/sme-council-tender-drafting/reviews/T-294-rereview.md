# T-294 re-review: insurance cover binding and financial-year tokens (after C1/C2 fixes)

Branch `p/sme-council-tender-drafting/T-294` at f3cf885e, compared with `main` at cc9deb52. Reviewer: `reviewer` (opus). Offline only.

**Verdict: CHANGES**

## Summary

The 12 rows named in the first review (6 for C1, 5 for C2, plus the `38 staff` row) now all block on the branch. The suite is green.
But the fixes are row-shaped, not generic. A rebuilt and widened differential harness still finds **1,454 invented claims that block
on main and export on the branch**: 175 insurance and 1,279 FY/count. The bar for this gate is zero, so it fails.
Both root causes from the first review are still there, reached through paths the fixes did not cover:

- C1: the "every figure is bound" test (`_cover_bound`) relies on `_bound_cover`, and that binds wrongly for figure-first sources.
- C2: FY canonicalisation still reaches the weak binding through the scope path, noun-less counts, table cells, and an FY check
  that works per sentence instead of per figure.

## Method (my own harness, rebuilt; builder's tests and probes not used)

Each probe calls `cc.apply_rules(draft, [ClaimItem(verdict="supported", kind="factual", cited_ids=[1], evidence_quote=q)], {1: passage}, set())`
and `cc.blocking()` on both trees, with the same ClaimItem. EXPORT means nothing blocks and the verdict stays supported. Truth comes
from a structured oracle: each passage is generated from its facts, and a claim is honest only when its (cover, amount) or
(FY, noun class, count) is one of those facts. Synonyms staff/employees/people count as one noun class. FY claims with no year
against a passage with several years are left out as ambiguous (1,908 probes).

- **g1 insurance:** 44 cover pairs (7 listed and 6 unlisted types), 12 passage shapes (prose, "has a limit of", schedule with `;`,
  label list, table, EL/PL abbreviations, figure-first `£X of A insurance`, parentheses, sentence per cover, comma-after, `cover
  with an aggregate limit of indemnity`), 3 amount pairs in 3 money formats, 12 claim templates (all filler variants), 3 claim
  covers x 3 amounts, up to 4 quote styles (label, label + insurance, clause, full passage).
- **g2 FY/counts:** 10 passage shapes (the review's C2 shapes plus a table, `Staff numbers: 14 in A and 12 in B`, `Headcount (FY): N
  employees`, two-noun sentences), 6 FY spellings, 3 number sets (including 26/25 that collide with FY digits), 5 claim templates
  (including the noun-less `Our headcount in FY was N`), 4 claim years (own, other, wrong 2023, none), and 3 quote styles.

0 exceptions on either tree.

| Probe set | invented | exported main | exported branch | **NEW invented exports (block main, export branch)** | closed (export main, block branch) |
|---|---|---|---|---|---|
| g1 insurance | 404,928 | 117,229 | 22,608 | **175** | 94,796 |
| g2 FY/counts | 159,732 | 19,157 | 5,067 | **1,279** | 15,369 |

| Probe set | honest | exported main | exported branch | honest regressed (export main, block branch) |
|---|---|---|---|---|
| g1 | 149,760 | 90,747 | 89,934 | 4,541 (2,963 figure-first s7, 1,284 comma-after s10) |
| g2 | 13,284 | 5,278 | 4,475 | 2,516 (about 2,100 of them are synonym claims: employees/people vs staff) |

Spot repro (`spot*.py`, same call on both trees). Every first-review row now blocks on the branch: the 6 C1 rows, the 5 C2 rows,
and `In 2025/26 we employed 38 staff` (that one exported on main too, so it is now closed).

## Critical issues

### R1. C2 is not closed generically: FY canonicalisation still lets invented counts and years export (1,279 new)

| Claim | Quote | Passage | main | branch |
|---|---|---|---|---|
| `We employed 14 staff in 2024-25 [E-1].` | = passage | `Staff numbers: 14 in 2025/26 and 12 in FY24/25.` | block | **EXPORT** |
| `We had 14 staff in 2025–26 [E-1].` | `We operated 14 vehicles` | `We operated 14 vehicles and employed 3 staff in FY25/26.` | block | **EXPORT** |
| `In 2024-25 we employed 14 staff [E-1].` | = passage | `\| Year \| Staff \| Contracts \|` / `\| 2025/26 \| 14 \| 3 \|` / `\| FY24/25 \| 12 \| 30 \|` | block | **EXPORT** |
| `Our headcount in FY25/26 was 3 [E-1].` | = passage | `We employed 14 staff in 2025/26 across 3 depots.` | block | **EXPORT** |

Breakdown of the 1,279: noun-less `Our headcount in FY was N` 220 (across all shapes), and among claims with a noun: table quote 850,
multi-FY sentence `Staff numbers: ... in A and ... in B` 137, figure in scope but not in quote 72. In each row, the same claim with the FY spelled the way the source spells
it already exports on main. So this is again the C2 pattern: the old hole was masked by the spelling mismatch, and the FY key
now unmasks it. The specific gaps:

- `claimcheck.py:634`. When the figure is in scope but not in the quote, `figures_in(span, scope) and _missing_in_context(...)`
  never runs `_counts_ok`. The FY key reaches main's weak neighbour binding unguarded (row 2). The en-dash `2025–26` exports while
  `FY25/26` blocks, because the claim-side FY digits are handled differently in `_missing_in_context` (:695-700).
- `claimcheck.py:732-736` (`seg_fys`). The FY check is per sentence. A sentence holding both FYs accepts either year for any
  figure (row 1).
- `claimcheck.py:740` (`_bare_cell` skip) and `:744` (`if not cr: continue`). Table cells and counts with no noun after them
  (`headcount ... was 3`) get no count or FY check (rows 3 and 4).

Fix (generic). Simplest fail-closed option: the FY key may only *add* a match when the claim's figures are checked figure by
figure. Each count needs its noun (left or right, label included) **and** its FY bound to that same figure: the nearest FY in its
clause, or for a table the row's FY cell and the column header. Apply this on the scope path (:634) as well as the quote path.
If that cannot be decided, fall back to main's exact FY spelling (do not canonicalise). Add the four rows above as must-block
tests, plus one en-dash variant.

### R2. C1 is not closed generically: `_bound_cover` binds a figure to the previous figure's cover, so `_cover_bound` strips filler wrongly (175 new)

| Claim | Quote | Passage | main | branch |
|---|---|---|---|---|
| `We have public liability insurance with a limit of indemnity of £5m [E-1].` | `public liability insurance` | `We hold £10m of public liability insurance and £5m of motor fleet insurance.` | block | **EXPORT** |
| `We have employers liability insurance with a limit of indemnity of £5,000,000 [E-1].` | `employers liability insurance` | `We hold £10,000,000 of employers liability insurance and £5,000,000 of public liability insurance.` | block | **EXPORT** |
| `We have hirer's liability insurance with a limit of indemnity of £5,000,000 [E-1].` | `hirer's liability` | `We hold insurance of £10 million, hirer's liability, and insurance of £5 million, goods in transit.` | block | **EXPORT** |
| `We hold insurance of £5m, goods in transit [E-1].` | `goods in transit` | `We hold goods in transit cover with an aggregate limit of indemnity of £10m, and professional indemnity cover of £5m.` | block | **EXPORT** |

All 175 come from label quotes, in shapes s7 (figure-first, 125), s10 (comma-after, 27) and s11 (`, and X cover of`, 23).
`_bound_cover` (`claimcheck.py:530-551`) takes the nearest cover term *before* the figure, back to the previous figure. In
`£10m of public liability insurance and £5m of motor fleet insurance`, that binds £5m to "public liability", the previous figure's
cover. `_cover_bound` (:793-806) then reports the claim as bound, `_missing_in_context` (:692) strips the filler, and the words that
blocked on main are gone. The same binding feeds `_cover_conflict`, so the conflict test is also wrong for these shapes.

Fix (generic). A cover term that sits between the previous figure and this one belongs to whichever figure it attaches to:
`£X of <cover>` and `£X, <cover>` attach to £X, the earlier figure. Only bind it backwards to this figure when nothing attaches it
forwards to the earlier one. If both readings are possible, return None. When either side is undetermined, `_cover_bound` must return False, so filler stays (main
behaviour). Add the four rows above as must-block tests.

## Builder's flagged risks

- **`_counts_ok` blocks honest synonyms.** Confirmed, and it fails closed. 2,516 honest g2 claims regress (about 2,100 synonyms),
  for example `We have 14 staff` against `Headcount: 14 employees`, which exported on main and blocks now. The note's "honest
  exported on main but blocked now: 0" is not what my harness shows. It is acceptable under fail-closed, but put it in the build
  note and consider a small synonym set (staff/employees/people/headcount; vehicles/vans) later.
- **The cited-passages fallback (:715) is looser than the quote.** It cannot create new exports, because main already returned
  True at :629, but it keeps a main hole open. `We run 14 depots` with quote `We employed 14 staff` exports on both trees when
  another sentence has `In 2019 we ran 14 depots`. Not blocking. Record it for T-289.
- g1 honest regressions (4,541): mostly figure-first (s7) and comma-after (s10) honest claims that now block. The cause is the same
  wrong binding as R2, through `_cover_conflict`. Fixing R2 should recover most of them.

## Tests

- Full backend suite on f3cf885e (`pytest -n 4`, Python 3.13 venv, local Postgres 16): **5143 passed, 1 skipped, 11 xfailed, 0 failed**
  (5:26). This matches the build note.
- `tests/test_tender_claimcheck_t294.py`: 68 passed on the branch. Copied onto main: 22 failed, 46 passed, so the tests do test the fix.
  They pin the exact rows from the first review, but none of the shapes above.

## To pass

Get 0 new invented exports against main on a widened probe set: figure-first and comma-after cover shapes, FY tables, multi-FY
sentences, the scope path, and noun-less counts. Add the 8 rows in R1 and R2 as must-block tests. If a generic fix for R1 is not
practical inside T-294, a safe split is to ship the cover fix and keep main's FY spelling-exact behaviour (drop the FY key)
until the per-figure FY binding exists.
