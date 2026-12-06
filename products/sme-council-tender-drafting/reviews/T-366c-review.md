# T-366c review: subject-to-row binding (trendclaims.py)

Branch `p/sme-council-tender-drafting/T-366c` @ c92b4832 vs `origin/main` @ 83382785. Reviewer: reviewer agent.

**Verdict: CHANGES.** One new class of invented claims goes block->export in production.

## Summary
The branch fixes every hole the T-366b review listed. On the T-366b probe, all 9 named invented holes (i11, i18, i24, j01, j03, j04, j05, j06, j12) go export->block, and honest k01 goes block->export. Nothing regresses on that probe. The T-351 harness shows 0 flips. The `twice as many` union and the row-modifier rule both held against fresh probes.

The problem is the new isolated-verb walk-back in `_clause_pick`. It walks **right to left** and takes the *nearest* non-skippable clause. A mid-sentence absolute or parenthetical that does not start with a word in `_OPEN` ("budget permitting", "budget allowing", "budget wise", "the budget being tight") is not skippable, so it becomes the subject. Main took the sentence-initial clause and blocked these claims.

## Evidence

### 1. Fresh probe `reviews/T-366c-probe.py` (49 INV, 41 HON; raw unbacked / flat / apply_rules)
| class | level | main -> branch | count |
|---|---|---|---|
| INV | raw | export -> block | 16 |
| INV | apply_rules | export -> block | 15 |
| **INV** | **raw** | **block -> export** | **7** |
| **INV** | **apply_rules** | **block -> export** | **6** |
| HON | raw / apply_rules | export -> block | 1 / 1 (s16, same root cause) |
| HON | any | block -> export | 0 |
| any | flat | any | 0 (multi-row flat is still unread, as on main) |

The block->export rows are all one class, a comma-isolated verb preceded by a non-adjunct parenthetical. Table SB has Staff going 20->30 and Budget £k going 100->200, followed by " between 2021 and 2023":
- r08 "Staff, budget wise, doubled": raw export, apply export
- r08b "Staff, budget permitting, doubled": export, export
- r08c "Staff numbers, budget allowing, doubled": export, export
- r08d "Staff, budget cuts or not, doubled": export, export
- r08e "Staff numbers, budget pressures and all, doubled": raw export (apply_rules still blocks)
- r08f "Staff, the budget being tight, doubled": export, export
- r08g "Staff, budget willing, doubled": export, export

The honest twin s16 ("Staff, budget permitting, doubled" on SB2, where staff did double) goes export->block for the same reason.

Risky spots, which held:
- **Row-modifier rule:** m01-m12 and n01-n15. These cover modifiers in adjuncts, relative clauses, dashes and `twice as many ... mostly agency`, with honest twins 'Agency staff', 'Repeat calls', 'Online visits', 'Use of agency staff', 'Staff from agencies' and 'Agency-supplied staff'. There are no honest regressions and no new exports. m05 (modifier in a bracket), m07 ('Calls on repeat lines') and m10 ('twice as many staff as agency workers') still export, **the same as main**. m13 and m14 (the reverse-modifier case, a claim 'Agency staff' against a bare 'Staff' row) export on both, as NEXT notes.
- **`twice as many` / N-times union:** u01-u12 and v01-v10. u10, u11 and u12 are new blocks, and no honest regressions appear. u01 "The budget paid for twice as many staff" and u03 "Thanks to the budget there were twice as many staff" still export, **the same as main**. In both, the clause before the phrase names the row that doubled. v05 "There were 2 times as many staff" blocks on both, as before.
- **Reopen attempts:** r03 (a two-word adverb), r05 ('as per'), r07 ('whose') and r14-r16 block. r01, r04 (hyphen dash without spaces), r06/r13 ('in 2023 budget lines' / 'from 2021 budget', where the year strip leaves 'budget' in the head), r09 ('alongside'), r10 ('Staff and budget both') and r12 ('on the budget line', first-PP-by-design) still export **on both**. None of these is a regression.

### 2. T-366b probe (reviews/T-366b-probe.py), main vs branch
There are 10 diffs. 9 are INV export->block (i11, i18, i24, j01, j03, j04, j05, j06, j12) and 1 is HON block->export (k01). There are 0 INV block->export and 0 HON export->block. j07 still exports raw and is blocked in apply_rules, as noted.

### 3. T-351 harness, main vs branch
21 scripts, `--child <script> kept`: **2,475 calls, 0 block->export, 0 export->block.** T-320 needs `PYTHONPATH=<backend>/tests` without `-I`.

### 4. Tests
`pytest tests/test_tender_claimcheck_t366c.py t366b t366 t357 t350` passes on the branch, with 0 F and the flat multi-row twins skipped. The full suite was too slow for the time box: at about 3% (roughly 250 tests) it had 0 F. The Studio Lead should run the full suite before merging.

## Critical issues

1. **`app/tender/trendclaims.py` lines 380-386 (`_clause_pick`, `for c in reversed(clauses[:-1])`).** The nearest non-skippable clause to the left of an isolated verb is often an absolute or parenthetical modifier ("budget permitting", "the budget being tight"), not the subject. As a result, 6 fresh invented claims export in production, all of which main blocked.
   **Fix:**
   - Walk **left to right**. Take the first clause that is not `_skippable` and has heads. This is the sentence subject after any leading adjuncts.
   - Fall back to `clauses[0]` only if no such clause exists.
   - This keeps j01 ("Despite budget growth," is skipped, so "staff") and j03 ("Budget aside," is skipped, so "staff") blocked. It also makes r08-r08g resolve to "Staff" and block, and the honest s16 export again.
   - Add r08b, r08f and s16 as must-block / honest-twin tests (raw and apply_rules).
   - Re-run both probes. The bar is 0 INV block->export.

## Suggestions (not blocking; all exist on main too)
- Reverse modifier (m13/m14): when the claim has a modifier before the head that the label lacks, fail closed unless the label has the same modifier.
- The time-adjunct strip leaves a following noun in the head: "Staff numbers in 2023 budget lines doubled" gives {budget, line}. Strip only when the year ends the segment, or treat the noun after it as a new segment.
- `twice as many` with another metric before it (u01, u03): when the after-phrase has a head, consider binding to the after-phrase alone if the before-clause is an adjunct or a verb phrase ("paid for", "thanks to").
- The hyphen without spaces ("numbers-like the budget-doubled", r04) is not treated as a dash. This is fine (compounds), but note it.
- `_heads` has `part is not text`, an identity check on strings. It works only because `split(",")` returns new objects when there is a comma. Replace it with an explicit flag.

## Commands
```
git worktree add <scratch>/rev366c c92b4832 ; git worktree add <scratch>/main366c origin/main
python3 -I reviews/T-366c-probe.py <backend>   # both backends, diff per label and per level (table above)
python3 -I reviews/T-366b-probe.py <backend>   # both backends: 10 diffs, all fixes
python3 -I reviews/T-351-compare.py <backend> --child <script> kept <out.json>   # 21 scripts x 2: 2475 calls, 0/0
cd app/backend && python3 -m pytest -q tests/test_tender_claimcheck_t366c.py tests/test_tender_claimcheck_t366b.py tests/test_tender_claimcheck_t366.py tests/test_tender_claimcheck_t357.py tests/test_tender_claimcheck_t350.py
```
