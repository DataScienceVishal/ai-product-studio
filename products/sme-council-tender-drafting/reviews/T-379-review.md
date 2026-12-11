# T-379 review: coordinated heads with no row, synonyms, more coordinators

Branch `p/sme-council-tender-drafting/T-379` at ab5ac4c0, compared with origin/main at 5efcc697.

**Verdict: CHANGES**

## Summary

The change mostly works. All 30 targeted holes are now fixed: n01-n03, n05, n06 and n08; i05, i06, i08 and i09; and a01-a10. None of the existing probe files shows an honest regression. But 24 fresh reviewer probes (`reviews/T-379-probe-rev.py`) found two problems:
- The new "combined row" shortcut lets **2 invented claims flip from block to export**. Main blocked them.
- The closed measure-noun rule makes **2 honest claims flip from export to block**.

Both break the bar of zero flips.

## Probes (raw / flat / production `apply_rules`, main vs branch)

| File | Rows | Invented block to export | Honest export to block | Gains (invented export to block) |
|---|---|---|---|---|
| T-366-probe | 22 | 0 | 0 | 0 |
| T-366b-probe | 70 | 0 | 0 | 0 |
| T-366c-probe / 2 / 3 | 90 / 36 / 19 | 0 | 0 | 0 |
| T-375-probe | 33 | 0 | 0 | 4 (i05, i06, i08, i09) |
| T-375-probe-r1 | 9 | 0 | 0 | 6 (n01-n03, n05, n06, n08) |
| T-376-probe / r1 | 96 / 44 | 0 | 0 | 0 |
| T-379-probe | 24 | 0 | 0 | 10 (a01-a10) |
| **T-379-probe-rev (new, 12 HON / 12 INV)** | 24 | **2 (x01, x12)** | **2 (r04, r05)** | 7 (x04-x08, x11); r07 honest goes from block to export |

Targeted test `tests/test_tender_trendclaims_t379.py`: 36 passed. The full suite was left to the lead.

## Critical issues

1. **The combined-row shortcut lets invented claims through.** See `trendclaims.py:531-532`.

   ```python
   if any(all(h & {_stem(w) ...lab...} for h, _w in pieces) for lab in labels):
       return True
   ```

   Any cited row whose label happens to contain every conjunct word skips all the per-conjunct checks, even when each conjunct also has its own row that contradicts the claim. Two examples:
   - **x01:** "Budget and staff doubled". Rows: Budget 100 to 200, Staff 20 to 25, "Staff training budget £k" 5 to 6. Main blocks; the branch exports on raw and production.
   - **x12:** "Income and staff costs doubled". Rows: Income 100 to 200, Staff costs 50 to 55, "Staff costs as % of income". Main blocks; the branch exports on raw and production.

   Council tables often have ratio and sub-budget rows like these ("Budget per staff member", "Staff costs as % of income").

   **Fix:** take the shortcut only when no conjunct has a row of its own. That means at least one piece matches no label with `_row_matches` except labels that name every conjunct. Alternatively, require that the combined label is the row `_mult_backed_one` used to back the claim. Add x01 and x12 as regression tests.

2. **The closed `_MEASURE` rule blocks honest claims whose table uses a different word.** See `trendclaims.py:538-539`.
   - **r04:** "Budget and staff doubled". Rows: Budget 100 to 200 and "FTE posts" 20 to 40. Main exports on raw and production; the branch blocks. This claim is honest, and FTE or posts is the standard council wording for staff numbers.
   - **r05:** "Revenue and staff doubled". Rows: Income 100 to 200 and Staff 20 to 40. Main exports; the branch blocks. This one is arguable, but revenue and income are used interchangeably in SME accounts.

   **Fix:**
   - Add `fte`, `post` and `posts` to the staff synonym group.
   - Add a second group: `income revenue turnover`. Then the conjunct is checked against the differently-worded row instead of blocking because no row exists.
   - Add r04 and r05 as honest tests.

## Suggestions

- **x02** exports on both main and the branch, so it is not a regression. It is "Budget & staff doubled" with a decoy row "Budget per staff member" and Staff +25%. Fixing issue 1 in the stricter form (the combined label must be the row that backs the claim) probably closes it too.
- **x03** exports on both. It is "Turnover and customers doubled" with no customer row. The builder already flagged it: `_MEASURE` is a closed list. Widening the list (customers, clients, contracts, sites) is a follow-up, and each new noun needs an honest twin.
- **Clarity:** the label-stem set `{_stem(w) for w in re.findall(r"[a-z]+", lab.casefold())}` is computed twice per label per piece. Compute it once per label: `lab_stems = [...]`. The cost is negligible (tables are small), but this would read more clearly.
- **Slash as a coordinator:** this is safe on the probes tried. These all keep main's result:
  - "income/expenditure ratio" (r03)
  - "cost per site/visit" (r09)
  - "Fees/charges income" (r08)
  - "2021/22 to 2023/24" (r12)

  r08 and r12 block on both main and the branch for reasons that predate this change. r12 uses financial-year labels; worth a separate probe task.
- **Performance:** no concerns. The extra work is O(conjuncts × rows) set operations on small tables, with no I/O and no AI calls.
