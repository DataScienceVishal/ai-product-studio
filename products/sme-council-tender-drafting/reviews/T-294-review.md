# T-294 review: insurance cover binding and financial-year tokens

Branch `p/sme-council-tender-drafting/T-294` at 08799d15, compared with `origin/main`. Reviewer: `reviewer` (opus).

**Verdict: CHANGES**

## Summary

The two targeted holes are closed. The builder's 96-row grid goes from 35/72 invented exports to 0/72, and the two board examples
(`We hold public liability insurance of £10,000,000 [E-1].` against PL £5m / EL £10m, and `In 2025/26 we employed 26 staff [E-1].`
against 14 staff) now block. Across ~7,900 adversarial probes, the net number of invented exports drops a lot (table below).

But the change is not add-only. Two of the loosenings turn **22 invented claims that block on main into exports**. In a
fail-closed gate, any new invented export means CHANGES, even when the total gets better.

Method: a harness calls `cc.apply_rules(draft, [claim], {1: passage}, set())` and `cc.blocking()` on both trees with the same
ClaimItem (`verdict=supported, kind=factual, cited_ids=[1]`, given `evidence_quote`). It reports EXPORT when nothing blocks and the verdict
stays supported. Probe sets: g1 has 5,670 insurance claims (9 passage shapes: prose, label lists, a table, EL/PL/PI abbreviations,
per-claim vs aggregate, cover types outside `_COVER_TYPES`; 10 claim templates; 9 figures; 3 quote styles). g2 has 2,202 claims
(FY counts in 7 passage shapes, plus filler words outside insurance). Nothing under eval/probes was opened.

| Probe set | invented exported, main | invented exported, T-294 | honest exported, main | honest exported, T-294 | new invented exports |
|---|---|---|---|---|---|
| g1 insurance (4,452 invented / 1,218 honest) | 581 | 186 | 438 | 466 | **12** |
| g2 FY + filler (2,153 invented / 49 honest) | 229 | 79 | 23 | 29 | **10** |

No case blocks on the branch that exported on main (no new false blocks), and there were no exceptions.

## Critical issues

### C1. `_COVER_FILLER` in `_norm_words` makes some invented claims export (claimcheck.py:689-692, used by `_missing_in_context` at :657)

The filler (`with a limit of indemnity of`, `aggregate limit of indemnity of`, `per claim`, `any one occurrence`) is removed from the
claim and the scope for every claim. That holds even when `_cover_conflict` cannot bind the figure: the cover type is not in
`_COVER_TYPES`, or the claim puts the cover after a comma. On main, the leftover filler words were what blocked these claims.

| Claim (quote = label, e.g. `goods in transit insurance`) | Passage | main | T-294 |
|---|---|---|---|
| `We have goods in transit insurance with a limit of indemnity of £5,000,000 [E-1].` | `We carry goods in transit insurance of £50,000 and public liability insurance of £5,000,000.` | BLOCK | **EXPORT** |
| `We hold goods in transit insurance with an aggregate limit of indemnity of £5m [E-1].` | same | BLOCK | **EXPORT** |
| `We have public liability insurance with a limit of indemnity of £50,000 [E-1].` | same | BLOCK | **EXPORT** |
| `We have hirer's liability insurance with a limit of indemnity of £5m [E-1].` | `We hold third party liability insurance of £5,000,000 and hirer's liability insurance of £1,000,000.` | BLOCK | **EXPORT** |
| `We have third party liability insurance with a limit of indemnity of £1m [E-1].` | same | BLOCK | **EXPORT** |
| `We hold insurance of £5m, employers liability [E-1].` | `We hold employers liability insurance with a limit of indemnity of £10,000,000 and public liability insurance with a limit of indemnity of £5,000,000.` | BLOCK | **EXPORT** |

Why it matters: a wrong insurance limit is a pass/fail item in council tenders. The gate exists to stop exactly this.

Fix (generic): make the normalisation conditional, the same way the cover test is add-only. Strip cover filler only for a figure
whose claim cover and source cover are both determinate and the same (`_bound_cover` on both sides gives a non-empty
intersection). Otherwise leave the words in place, so main's behaviour stays. Another option is a generic cover term: any
`<1-3 words> (insurance|liability|indemnity|cover)` noun phrase before the figure, so unlisted types like goods in transit,
third party, hirer's, marine and plant also bind and conflict. Put the six rows above into the tests as must-block rows.

### C2. FY normalisation unmasks the count-label hole (claimcheck.py:264-266 `fact_tokens`, :659 `_missing_in_context`)

On main, a claim whose FY was written differently from the passage (`2025/26` vs `2025/2026`, `2024-25` vs `FY24/25`) failed the
figure test, and that hid main's weak count-to-noun binding. Now the two FY spellings share one key, so the claim reaches that
weak binding and exports:

| Claim | Quote = passage | main | T-294 |
|---|---|---|---|
| `In 2025/26 we employed 3 staff [E-1].` | `We employed 14 staff in 2025/2026 across 3 depots.` | BLOCK | **EXPORT** |
| `We employed 3 staff in 2025/26 [E-1].` | same | BLOCK | **EXPORT** |
| `We delivered 14 contracts in 2025/26 [E-1].` | same | BLOCK | **EXPORT** |
| `We delivered 3 contracts in 2025/26 [E-1].` | same | BLOCK | **EXPORT** |
| `We had 12 vehicles in 2024-25 [E-1].` | `FY24/25: 12 staff. FY25/26: 14 staff.` (quote `FY24/25: 12 staff`) | BLOCK | **EXPORT** |

The same count swap with the FY written the same way already exports on main. For example, `In 2025/26 we employed 38 staff [E-1].`
exports against `In 2025/26 we employed 14 staff and delivered 38 contracts.` on both trees. So the root cause is older than
this branch, but T-294 widens it.

Fix (generic): when a claim count is backed by a scope figure, require the claim's head noun after the count ("staff",
"contracts", "vehicles") to be that figure's own neighbour in scope (the `_near_words(..., label=True)` window of the same
figure), not just anywhere in the sentence. At minimum, block when the claim noun is the neighbour of a *different* figure in the
scope. Add the five rows above, plus the `38 staff` row, as must-block tests.

## Suggestions (not blocking)

- S1. Cover binding gives no answer in tables: `_COVER_CUT` cuts at `|`, so `| Employers liability | £10,000,000 |` binds no cover, and
  table swaps fall back to main's behaviour (36 table-quote leaks remain on both trees). Bind a figure cell to its row's label cell.
- S2. Per-claim vs aggregate qualifier swaps (`Our employers liability insurance is £10m per claim` against `... £10m in the
  aggregate`) export on both trees. With `per claim` and `aggregate limit of indemnity` now treated as filler, the gate is blind
  to this by design. Record it as a known gap, or keep `aggregate` and `per claim` as tokens that must match.
- S3. Shared limits with "each" (`Employers and public liability insurance of £10m each`) bind only to the last listed type. That gives
  honest false blocks for the first type. It fails closed, so it is fine, but worth a test.
- S4. Honest false blocks: `In FY25/26 we had 14 staff` against `In 2025/26 we employed 14 staff` blocks on both trees ("had" vs
  "employed", not FY-related). `We employed 14 staff in 2025` against a `2025/26` passage now has no `2025` token. It blocks
  (fail closed), which is acceptable.
- S5. `_covers` re-runs `re.fullmatch` over all 15 patterns for every match. This is fine at current sizes.

## Tests

- Full backend suite on the branch (`pytest -n auto`, local Postgres 16, Python 3.13 venv): **5110 passed, 1 skipped, 11 xfailed,
  0 failed**. This was counted from the progress output, because addopts `-q` prints no summary line. It matches the build note.
- `tests/test_tender_claimcheck_t294.py`: 35 passed on the branch. The same file copied onto main gives 13 failed and 22 passed, so the
  new tests do test the fix.
- The tests check behaviour: the grid and the repro rows go through `apply_rules` and `blocking`. They are missing must-block rows
  for unlisted cover types, the comma-after cover, and FY-format-mismatched count swaps (C1, C2).

## To pass

Fix C1 and C2 so there are 0 new invented exports against main on these probe families, and add the 11 rows above as must-block
tests. The probe harness is generic (same ClaimItem on both trees) and easy to rebuild from the method above.
