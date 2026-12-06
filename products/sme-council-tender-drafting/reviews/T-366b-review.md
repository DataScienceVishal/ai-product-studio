# Review: T-366b (subject-to-row binding, 'factor of 4.0')

Branch `p/sme-council-tender-drafting/T-366b` @ 9ac423ff, base main 159ad4fc. Reviewer, 2026-12-06.

## Verdict: CHANGES

## Summary
The branch replaces the T-357 subject heuristic with a head-noun one: `_heads()` cuts the words before the multiplier into segments at commas, prepositions and conjunctions, then takes the last two content words of the **first** and the **last** segment. `_label_heads()` reads a row label only up to its first preposition or bracket. A claim with no subject now stands only on a single row with a generic label. It also closes the 'factor of 4.0' band (`exponent >= 0`). The approach is structural, with no phrase lists, and it closes every evasion named in the task. It also closes several more that my probes found (prepositional labels, bracketed subjects, 'twice as high ... as was the budget').

It also opens a new hole. In the verb form, main used only the clause after the last comma. The branch reads across commas and adds the head of the **first** segment. When a sentence opens with an adjunct that names another metric ("Despite budget pressure, staff numbers doubled"), that metric becomes part of the subject, and the claim binds to the row that really doubled. Invented claims that main blocked now export, through the full `apply_rules` path too.

## Evidence

### 1. Fresh probes (`reviews/T-366b-probe.py`, 24 invented and 24 honest, new and not from any sealed set)
Each case is run three ways: `tc.unbacked` with the raw table, `tc.unbacked` with a flattened passage, and the full `cc.apply_rules` with `keep_lines`. Main and branch were diffed.

| | raw unbacked | flat unbacked | apply_rules (production) |
|---|---|---|---|
| INV block->export | **7** | 0 | **3** |
| INV export->block (fixes) | 7 | 1 | 7 |
| HON export->block | 0 | 0 | 0 |
| HON block->export | 0 | 0 | 0 |

The invented block->export cases all have the same shape. The table is `Staff 20->30` and `Budget £k 100->200`, so staff did not double:
- i02 "Despite budget pressure, staff numbers doubled between 2021 and 2023": main b/b/b, branch **e**/b/**e**
- i05 "With budget support, staffing doubled between 2021 and 2023": main b/b/b, branch **e**/b/**e**
- i22 "Unlike costs, waiting times halved between 2021 and 2023" (Costs 200->100, Waiting days 40->30): main b/b/b, branch **e**/b/**e**
- i01, i03, i04 and i21 (comma adjuncts 'thanks to budget growth,', 'as the budget grew,', 'in a year of budget growth,', 'alongside call growth,'): branch exports in raw `unbacked`. The full path still blocks them through another rule.

Root cause: `_subject('Despite budget pressure, staff numbers doubled ...')` returns `{'budget', 'pressure', 'staff'}` on the branch. On main the subject was `{'staff'}`.

Fixes the branch gets right (main exported, branch blocks, in the production path):
- i08: no-comma adjunct
- i09 and i10: bracketed words
- i12: twice as high ... as was the budget
- i14 and i15: prepositional labels 'Spend per resident' and 'Budget for crews'
- i17: 'This doubled' over a lone 'Budget £k' row

### 2. T-351 harness, main vs branch
`T-351-compare.py <backend> --child <script> kept` for all 21 attack scripts, against each backend, diffed per call: **2,475 calls, 0 block->export, 0 export->block.**

### 3. New tests
I copied `test_tender_claimcheck_t366b.py` and the branch's `test_tender_claimcheck_t366.py` into a main worktree. On main, 9 tests fail: nocomma_bad, bracket_bad, twice_bad, label_bad x2, empty_bad x2, the helper-speed test (the helper does not exist on main), and factor_4_0. On the branch, all of them pass with 0 F (the flat multi-row honest twins are skipped). The tests check behaviour, and each must-block case has an honest twin.

## Critical issues

1. **`trendclaims.py` `_heads()`, the `return set(cs[0][-2:]) | set(cs[-1][-2:])` line, together with `_subject()` passing `head[-200:]` across commas.** A leading adjunct names another metric and becomes part of the subject. In production, 3 fresh invented claims go block->export (i02, i05, i22). The same cause also leaves the no-comma variant open whenever the adjunct contains a preposition: "After budget growth in 2022 staff numbers doubled between 2021 and 2023" exports on both main and branch, so the nocomma_bad test only passes because its adjunct has no inner preposition.
   **Fix (structural):**
   - Bind to the last comma clause that has content, as main did. Go to an earlier clause only when the last one is empty.
   - Inside that clause, if it **starts with a preposition or conjunction** (an adjunct: "Despite X ...", "After X in 2022 Y ..."), use the head of the last segment only.
   - If it starts with a noun ("Staff in the depots ..."), use the first segment's head. That keeps h23 and h11 working.
   - Add i02, i05, i22 and "After budget growth in 2022 staff numbers doubled" as must-blocks, each with an honest twin (h01 and h02 in the probe), in raw and flat form.

## Suggestions (not blocking)
- `_VERBS` lists `became` twice. `_PREP` holds conjunctions and 'thanks', 'due' and 'owing' as well, so a name like `_CUT` (segment breakers) would read more truthfully.
- Words like 'unlike' fall through as content heads (i22's subject includes 'unlike'). This is harmless, but it shows that the head picker relies on `_PREP` being complete. The clause-start rule above makes that matter less.
- These gaps already exist on main and are not regressions: i06 "Staff, like the budget, doubled", i07 "Staff numbers, not budget, doubled", i11 and i24 ('twice as many' with another row named after or before the phrase), and i18 (row 'Agency staff' satisfies 'Staff numbers'). Consider them for a follow-up.
- Honest h16 and h17 ("rose by a factor of 3 between 2021 and 2023", "3 times as high in 2023 as in 2021") block on both main and branch. The claims have no figures, so they are probably blocked by design. Note it in the next brief.
- NEXT-T-366b.md says the pytest summary was cut off. My run on the branch also printed no summary line, only the progress dots with no F. The Studio Lead's full-suite run should record the exact count.

## Commands
```
git worktree add --detach <scratch>/rev366b 9ac423ff ; git worktree add --detach <scratch>/rev366main 159ad4fc
python3 -I reviews/T-366b-probe.py <backend>        # each backend, diffed (counts above)
python3 -I reviews/T-351-compare.py <backend> --child <script> kept <out.json>   # 21 scripts x 2 backends: 2475 calls, 0/0 flips
pytest -q -p no:cacheprovider tests/test_tender_claimcheck_t366b.py tests/test_tender_claimcheck_t366.py   # branch: 0 F; main copy: 9 F
```

---

## Re-check 1 (round 2, head 488d3969)

### Verdict: PASS

### What changed
Round 2 adds a new `_clause_heads()` function, which now does the subject binding for the verb, 'twice as many' and 'N times'/'factor' forms. It reads the subject from the last comma clause that has content. If that clause opens with a `_PREP` word, only the head of its last segment counts. When the verb is set off by commas, the subject comes from the sentence-initial clause. The duplicate `became` is gone, and there are 8 new `adj_*` tests (4 must-block, 4 honest twins), each in raw and flat form. The change is structural and has no phrase lists. That fixes critical issue 1.

### Evidence
1. **Probes.** I added 22 new cases to `reviews/T-366b-probe.py`: 13 invented (j01 to j13) and 9 honest (k01 to k09). They cover:
   - prepositional and conjunction openers ('while', 'since', 'during'), two stacked adjuncts, and a factor or 'twice as many' after an adjunct;
   - the comma-isolated-verb fallback, including attempts to abuse it: a prepositional opener before the isolated subject (j01), 'as with the budget' (j02), a budget opener before an isolated staff subject (j03), and a fallback clause cut off by a 300-character preamble (j10);
   - a dash parenthetical, an 'in line with' phrase and a relative clause naming the other row.

   I ran the full 70-case set on main 159ad4fc and branch 488d3969:

   | | raw unbacked | flat unbacked | apply_rules (production) |
   |---|---|---|---|
   | INV block->export | **0** | **0** | **0** |
   | INV export->block (fixes) | 11 | 1 | 11 |
   | HON export->block | 1 | 0 | 1 |
   | HON block->export | 0 | 0 | 0 |

   - All 7 round-1 regressions (i01 to i05, i21, i22) now match main again.
   - The fallback now also closes main's i06 'Staff, like the budget,', i07 'not budget', j02 'as with the budget' and j11 'Since the budget uplift'.
   - The one honest export->block is k01, "Since 2021 staff in the depots doubled between 2021 and 2023". The prepositional-opener rule keeps only the last segment, {depot}, so the Staff row no longer binds. This fails closed, and I accept it. The comma form k08 "Over two years, staff in the depots doubled" still exports, so a writer can reword. Worth recording in DECISIONS.
2. **T-351 harness, main vs 488d3969:** 21 scripts, **2,475 calls, 0 block->export, 0 export->block.**
3. **New tests.**
   - On the branch: `test_tender_claimcheck_t366b.py` and `test_tender_claimcheck_t366.py` run with 0 F and 10 skips, all flat multi-row honest twins as documented.
   - On main: the t366b file fails 9 tests. Of the new `adj_*` cases, only `adj_after_bad[raw]` fails on main. That is expected: main already blocked despite/with/unlike, because those were regressions from round 1. Those three are regression guards for this branch's own heuristic, which is the right use for them.

### Still open (exist on main too, not blocking; propose a follow-up task)
These export on both main and branch:
- j03 "Budget aside, staff, remarkably, doubled"
- j04 dash parenthetical "Staff numbers - like the budget - doubled"
- j05 "in line with budget"
- j06 relative clause "that the budget paid for"
- i11 and i24 ('twice as many' with another row named after or before the phrase)
- i18 ('Agency staff' row satisfying 'Staff numbers')

j01 and j07 export in raw `unbacked` on both, and the production path blocks them.

Commands: same as above. `git -C <scratch>/rev366b checkout --detach 488d3969`; `T-366b-probe.py` on both backends; T-351 `--child <script> kept` for the 21 scripts on the branch, compared with the earlier main logs; the t366b test file copied into the main worktree and removed afterwards.
