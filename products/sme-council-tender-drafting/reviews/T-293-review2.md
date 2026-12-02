# T-293 re-review 2: p/sme-council-tender-drafting/T-293 at 734f0cd6

Reviewer, 2026-12-02. Base: origin/main 60ec186a (the branch contains all of it; the three-dot and two-dot diffs match).
Method: the same `apply_rules` input on origin/main (detached worktree) and on the branch, 81 + 15 + 450 fresh adversarial rows
(none from the sealed sets T-262p3 or T-293s; no model calls). Harness: one `ClaimItem` per row, `blocking()` read on each tree.

**Verdict: CHANGES.** One blocking issue: the H1 fix covers financial-year tokens but not a claim that names a bare year or a
"2024 to 2025" year. Those rows block on main and export on the branch, so the merge bar (no invented claim that blocks on main
exports on the branch) is not met. Everything else checks out: H2, H3, M1 and L2 are fixed, the T-294/T-297 fail-closed behaviour
is intact, and the xfail removals are honest.

## Suite (exact tree 734f0cd6)

`bash scripts/test-env.sh`, then in `app/backend`, `/usr/bin/python3 -m pytest -q -n 4`: exit 0. That gives **5413 passed, 1 skipped,
16 xfailed, 0 failed**. The project's `addopts = "-q"` plus `-q` hides the summary line, so the counts come from the progress
characters. They match the build note.

## Critical

### C1. H1 is only partly fixed: a bare-year claim still borrows the other year's figure (claimcheck.py:186-190, used at :999)

Passage 1: `Turnover: 2025/26 £0.412m; 2024/25 £0.380m.` Quote: `Turnover: 2025/26 £0.412m`.

| Claim | main | branch |
|---|---|---|
| `In 2024 turnover was £0.412m [E-1].` | BLOCK | **EXPORT** |
| `Turnover in 2024 was £0.412m [E-1].` | BLOCK | **EXPORT** |
| `Turnover was £0.412m in 2024 to 2025 [E-1].` | BLOCK | **EXPORT** |
| `Turnover was £0.412m in the 2024 to 2025 financial year [E-1].` | BLOCK | **EXPORT** |
| `Turnover was £0.412m in FY2024 [E-1].` | BLOCK | **EXPORT** |
| `We employed 14 staff in 2024 [E-1].` (passage `Staff: 2025/26 14; 2024/25 12.`, quote `Staff: 2025/26 14`) | BLOCK | **EXPORT** |
| `We employed 14 staff in 2024 to 2025 [E-1].` (same passage and quote) | BLOCK | **EXPORT** |

"2024 to 2025" is the GOV.UK way of writing a financial year, so councils' own documents use it. Cause: `_blank_fy_for` blanks
the quote's FY whenever `_fys(span)` is empty. A claim that names a year in any form `_FY` does not match (a bare year, "X to Y",
"FY2024") counts as "no FY", so the quote's 2025/26 stops conflicting. The passage-wide year lookup then finds 2024 inside 2024/25.
I confirmed it by monkeypatching: with `_blank_fy_for = lambda q, s: q` all three test rows block again.

**Fix:** blank the quote's FY only when the claim names no year at all, or when the claim's FYs include the quote's:
```python
sf_years = _years(span, loose=True)
return _blank_fy(quote) if ((not sf and not sf_years) or (sf and qf <= sf)) else quote
```
With this patch the three test rows block. Honest rows still export: `£0.412m in 2025/26`, `2025-26`, `FY2025/26`, `2025/2026`,
and a claim with no year. Optionally, also canonicalise "2024 to 2025" as an FY in `_FY` so the honest
`£0.412m in 2025 to 2026` stops false-blocking (it blocks on both trees today). Add the seven rows above as blocking tests.

## Medium

### M1. The two-row-quote borrow is pre-existing, but the FY canon widens it (not blocking this merge, but log it)

When the quote spans both years (`Turnover: 2025/26 £0.412m; 2024/25 £0.380m`), main already exports `Turnover was £0.412m in 2024/25 [E-1].`
The figure and the year are each in the quote, and nothing ties them to one row. The branch's FY canon carries this to the
spellings main used to reject because they did not match: with the passage and quote written `2025/2026 ... 2024/2025`, the claims
`£0.412m in 2024/25`, `2024-25`, `2024–25`, `FY2024/25` and `2024 / 25` block on main and export on the branch (5 rows). In the
450-row spelling-mutation sweep, these 5 and the 6 C1 rows were the only main-BLOCK to branch-EXPORT changes. Suggest a
follow-up task: a figure claimed with a year must share a row or sentence with that year in the quote (the T-235 neighbour rule,
applied to years). I am not making this a merge blocker because the root hole is on main.

## Low

### L1. A marker claim beside a symbol is dropped (claimcheck.py:2194)

`We hold ISO 9001 [E-1]. ✓ [NEEDS FIRM INPUT: insurer].` with the marker listed as an unsupported claim: main BLOCK, branch EXPORT.
`_content_beside_marker` looks for `[\w£$%]`, so a symbol such as ✓, ★ or € passes as "no content". That is looser than
`_marker_only`'s L2 allowlist. Use the same allowlist test, so any character outside `[\s•*.,;:!?()\-–—]` counts as content.
Impact is small: without the marker claim, main exports this sentence too.

### L2. A pre-existing hole is now reachable through the marker exemption (main)

On main, `We hold ISO 9001 [E-1] and are insured.` exports when the model lists the whole clause as one cited, supported claim
(the quote `holds ISO 9001 certification` does not mention insurance, and no rule checks the added "and are insured"). On main the
same sentence with a marker still blocked, because the marker claim was unsupported. On the branch, `_content_beside_marker` counts
that claim's span as cover, so the sentence exports. The defect lives in main's claim-level check, not in T-293. Log it as a hurdle.

## Fix-by-fix check

| Item | Result | Evidence |
|---|---|---|
| H1 wrong-FY borrow | **partial** (C1) | The 5 listed rows, plus `2024/25`, `FY24/25`, `FY 24/25`, `FY2024/25`, `2024 / 25`, `2024-2025`, `24/25`, `2023/24`, the table-row quote and the no-FY quote: all BLOCK on both trees. Bare-year and "X to Y" forms leak (C1). |
| H2 cover swaps | fixed | The branch's `_missing_in_context` / `_cover_bound` is byte-identical to main (no k=4 in the diff). 12 fresh swap rows (abbreviated EL/PL, apostrophe "employers'", bracketed amounts, two years in one cover passage) BLOCK on both; 3 honest rows export on both. |
| H3 content beside marker | fixed | 10 fresh drafts, with and without the model listing the marker: the only branch-only export is the ✓ row (L1). Content before or after the marker, a second marker, an em dash, brackets and "Insured: £5m" all block. An honest marker alone, or a bullet marker, now exports (intended). |
| M1 kind=factual | fixed | `c.kind == "opinion"` is on the route again. A pure-opinion sentence with kind=factual BLOCKs. `kind` is a pydantic Literal, so other values are rejected at parse. |
| L2 `_marker_only` | fixed | ✓, €5m, + 24/7 and "— ISO 27001" are not marker-only when they sit inside the span. See L1 for the sibling helper. |
| T-294/T-297 fail-closed kept | yes, apart from C1 and M1 | Main's t294 grid (96 rows) and the C2/R2 tests run green on the branch. In the 450-row sweep over 15 invented count, cover and FY rows × 10 claim spellings × 3 passage spellings, the 11 regressions are all C1 or M1. FY-digit count holes (`26 depots in 2025/26`, `2025 staff`) export on both trees (the known T-294 M2 xfails, still marked). |
| xfail removals | honest | The three rows (`In 2025/26 we employed 14 staff` and `3 depots in 2025/26` against S1 `...14 staff in 2025/2026 across 3 depots`, and `14 staff in 2025/2026` against `(2025/26)`) are true claims. Their invented siblings in `test_c2_count_noun_swap_blocks` still block, and the remaining strict xfails still xfail. |

## Repro

The harness is in the reviewer's scratchpad: `diff.py <backend_dir> <cases.json>` prints BLOCK or EXPORT per row, and
`gen.py`, `gen2.py` and `gen3.py` build the rows. Minimal repro on the branch:
```python
from app.tender import claimcheck as cc
s = "Turnover was £0.412m in 2024 to 2025 [E-1]."
c = cc.ClaimItem(span=s, kind="factual", cited_ids=[1], verdict="supported", evidence_quote="Turnover: 2025/26 £0.412m", reason=None)
assert cc.blocking(cc.apply_rules(s, [c], {1: "Turnover: 2025/26 £0.412m; 2024/25 £0.380m."}, set()))  # fails on 734f0cd6, passes on main
```

## Re-check 2026-12-02 at 2b2bd4ac: PASS

Tree: 2b2bd4ac, compared with origin/main 72154803 (app code identical to 60ec186a). Suite on the exact tree, run with
`/usr/bin/python3 -m pytest -q -n 4` (and `-o addopts=""` so the summary line shows): **5427 passed, 1 skipped, 16 xfailed, 0 failed**,
exit 0.

The new code diff is two lines:
- `_blank_fy_for` takes the suggested condition: `(not sf and not _years(span, loose=True)) or (sf and qf <= sf)`.
- `_content_beside_marker` uses the `_marker_only` allowed set: any character outside `[\s•*.,;:!?()\-–—]` counts as content.

The same differential harness was re-run on both trees, with all 546 rows (81 + 15 + 450):

| Set | main→branch changes |
|---|---|
| 81 fresh rows | 4: three honest rows that now export (`£0.412m in 2025/2026`, a marker alone, a bullet marker) and one invented row (`We hold ISO 9001 [E-1] and are insured [NEEDS FIRM INPUT: insurer].`, where the model lists the whole clause as a cited claim). That row is L2 above: a main defect in the claim-level check, deferred to a follow-up. |
| 15 bare-year rows (C1) | **0**. Every C1 row blocks on the branch, including `2024 to 2025`, `In 2024`, `FY2024`, `the 2024 to 2025 financial year` and `14 staff in 2024`. |
| 450-row spelling sweep | 5, all M1 (the quote spans two rows, with `2025/2026 ... 2024/2025` spellings). Deferred to a follow-up. The 6 C1 rows from the first run now block. |

- **L1 fixed.** `We hold ISO 9001 [E-1]. ✓ [NEEDS FIRM INPUT: insurer].` with the marker listed now blocks.
- **H1 honest rows still export.** `£0.412m in 2025/26`, `2025-26`, `FY2025/26` and `2025/2026` all export.
- **Side effect checked.** The builder reports that the honest `£0.412m in 2025 to 2026` now blocks. It blocks on main too, so this
  is not a new false block. It fails closed, and it can go to the follow-up together with M1.

As agreed with the coordinator, review2 M1 and L2 go to a follow-up task and do not block this merge. Nothing that blocks on main
exports on the branch outside those two known families. **Verdict: PASS.**
