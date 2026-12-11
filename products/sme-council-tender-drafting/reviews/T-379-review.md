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

## Re-check 1 (commit 3448c1d4)

**Verdict: CHANGES**

Round 2 fixes everything from round 1:
- x01 and x12 block again on all three paths.
- r04 and r05 export on raw and production again, the same as main. (Flat blocks on main as well.)
- x02, which exported on main, now blocks.

I added 10 new probes (y01-y10, 6 invented and 4 honest) to `reviews/T-379-probe-rev.py`. They target the new shortcut condition and the new synonym groups.

**Probes, main vs branch** (raw / flat / production):
- **Existing probe files** (T-366, T-366b, T-366c 1-3, T-375, T-375-r1, T-376, T-376-r1, T-379; 443 rows): 0 honest export to block, 0 invented block to export.
- **T-379-probe-rev** (34 rows): 1 invented block to export (y03) and 1 honest export to block (y09). The gains are x02, x04-x06, x08, x11, y02 and y04, plus r07, which is honest and now exports. y01, y05 and y06 block on both; y07 blocks on both (honest, not a regression); y08 and y10 match main.

**Targeted test:** `tests/test_tender_trendclaims_t379.py` passed with 40 tests.

### Critical issues

1. **"turnover" in the income synonym group causes y03 to flip from block to export** (`trendclaims.py:511`, the `_SYN` group "income revenue turnover").
   - **y03:** "Staff turnover and budget doubled". Rows: Budget 100 to 200, Income 100 to 200, "Staff turnover %" 10 to 11. Main blocks; the branch exports on raw and production.
   - **Why:** the head of "Staff turnover" is `turnover`. The synonym group expands it to income, so the Income row (which doubled) backs it, even though the "Staff turnover %" row shows almost no change.
   - **Why it matters:** "staff turnover" is a common HR measure in council tenders.
   - **Fix:** don't expand a conjunct to its synonyms when a row already matches its own heads (here, "Staff turnover %"). Enforce the original heads first, and expand only when no row matches. Alternatively, drop `turnover` from the group when the conjunct includes `staff`. Add y03 as a regression test.

2. **The tightened shortcut now blocks an honest combined noun, y09** (`trendclaims.py:533-535`).
   - **y09:** "Health & safety training hours doubled". Rows: "Health & safety training hours" 50 to 100, plus "Training hours" 40 to 45. Main exports on raw and production; the branch blocks.
   - **Why:** the conjunct "safety training hours" (head `hour`) matches the separate "Training hours" row. That disables the shortcut, so the per-conjunct check then fails.
   - **Fix:** a row of a conjunct's own should only disable the shortcut when that conjunct is a measure noun from `_MEASURE` or its synonyms. A head like `hour`, which is the shared head noun of the combined phrase, should not count. Another option: exclude labels that are a suffix of a combined label ("Training hours" inside "Health & safety training hours"). Add y09 as an honest test.

## Re-check 2 (commit e4cabdfc)

**Verdict: CHANGES**

Round 3 fixes both round-2 issues:
- **y03** now blocks on all three paths, the same as main.
- **y09** now exports on raw and production, the same as main.

I added 6 new probes, z01-z06, to `reviews/T-379-probe-rev.py`.

**Probes, branch vs main** (raw / flat / production):
- **Existing probe files** (443 rows): 0 honest export to block and 0 invented block to export. The only changes are the known gains: T-375 has 4, T-375-r1 has 6 and T-379 has 10. All the others have 0 changes.
- **T-379-probe-rev** (40 rows): 0 honest export to block, and **1 invented block to export (z04)**.
- **Synonym expansion when the conjunct has its own row:**
  - z01 (own Revenue row +10%, Income doubled) blocks.
  - z02 (own Revenue row doubled, Income +5%) exports.
  - Both give the same result as main.
- **A non-measure extra row beside a combined row:** z03, "Repairs and maintenance hours doubled" with an extra "Maintenance hours" row up 10%, changes from block to export. That is a gain.
- **Same as main:** z05 (invented) blocks and z06 (honest) exports, on raw and production.

**Targeted test:** `tests/test_tender_trendclaims_t379.py` passes (42 tests).

### Critical issue

1. **The shortcut gate does not recognise "personnel", so z04 flips from block to export.** See `trendclaims.py:534`, the condition `if h & _MEASURE`.
   - **z04:** "Budget and personnel doubled". Rows: Staff 20 to 25, and "Personnel budget £k" 100 to 200. Main blocks; the branch exports on raw and production.
   - **Why:** `personnel` is in the staff synonym group but not in `_MEASURE`. So that conjunct's own synonym row (Staff, +25%) does not turn the shortcut off. Meanwhile the decoy label "Personnel budget" names both conjuncts, so the shortcut fires and backs the claim.
   - The same gap covers `people`, `employee`, `fte` and `post`. (`employees` is listed in `_MEASURE`, but in its plural form.)
   - **Fix:** test `_syn_expand(h) & _MEASURE` in the gate, or add every synonym-group word to `_MEASURE`. Add z04 as a regression test.

## Re-check 3 (commit 43721ed5)

**Verdict: PASS**

Round 4 is the one-token fix recommended in re-check 2. At `trendclaims.py:534` the shortcut gate now tests `_syn_expand(h) & _MEASURE` instead of `h & _MEASURE`. A conjunct that is only a synonym of a measure noun (personnel, people, employee, fte, post) now has its synonym row turn the combined-row shortcut off. The change only affects those synonym-only conjuncts. Conjuncts already in `_MEASURE` behave exactly as before. Two regression tests were added: z04 itself, and a "people" twin.

I added 9 new probes, z07-z15, to `reviews/T-379-probe-rev.py`:
- **Invented (z07-z10):** the employee, FTE, post and people variants of z04. Each has a decoy combined label at x2 while the synonym row is flat.
- **Honest (z11-z15):** the shortcut still has to serve them. They pair a combined row with a synonym-matching extra row (People/Posts/Employee/FTE combined rows, Personnel own rows).

**Probes, branch vs main** (raw / flat / production; main = origin/main 62817c7a):

| Probe file | Rows | Honest export to block | Invented block to export | Other changes (gains) |
|---|---|---|---|---|
| T-366-probe | 22 | 0 | 0 | 0 |
| T-366b-probe | 70 | 0 | 0 | 0 |
| T-366c-probe / 2 / 3 | 90 / 36 / 19 | 0 | 0 | 0 |
| T-375-probe | 33 | 0 | 0 | 4 (i05, i06, i08, i09) |
| T-375-probe-r1 | 9 | 0 | 0 | 6 (n01-n03, n05, n06, n08) |
| T-376-probe / r1 | 96 / 44 | 0 | 0 | 0 |
| T-379-probe | 24 | 0 | 0 | 10 (a01-a10) |
| T-379-probe-rev | 49 | 0 | 0 | 12 (r07, x02, x04-x08, x11, y02, y04, z03, z09) |
| **Total** | **492** | **0** | **0** | 32 |

- **z04** now blocks on all three paths, the same as main.
- **Same probes on the pre-fix commit 79152739:** z04, z08 (FTE), z09 (post) and z10 (people) all exported there. All four block on 43721ed5. So the fix closes the whole synonym class, not just "personnel". z07 (employee) already blocked before the fix.
- z09 is a gain over main: main exports it.
- All honest z11-z15 rows give the same result as main (export on raw and production).

**Targeted test:** `tests/test_tender_trendclaims_t379.py` gives `44 passed in 4.69s`. I did not run the full suite here; the lead is running it separately. Merge still needs that suite to be green.

### Suggestions (non-blocking)
- Add z08 (FTE) and z10 (people, Workforce row) as tests next to z04. They cover the same gate from the other two synonym spellings.
- The flat path still blocks most honest coordinated claims on both main and the branch. That predates this change, as noted in earlier rounds.
