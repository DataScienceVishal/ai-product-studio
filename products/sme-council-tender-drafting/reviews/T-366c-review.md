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

## Re-check 1 (round 2) - head 19bb664c

**Verdict: CHANGES.** The r08 family is fixed, and the new tests are good. But going left to right opens 2 new invented block->export cases versus main, in production (apply_rules). It also re-opens 8 cases that round 1 had closed.

### 1. r08 aside family: fixed
`reviews/T-366c-probe.py`, branch vs main vs round 1 (6fb1fa89):
- r08, r08b, r08c, r08d, r08e, r08f, r08g and r08h: all **block / block / block** (raw / flat / apply) on the branch. Round 1 exported 7 of them in raw and 6 in apply.
- Honest twin s16 (SB2) exports again (raw and apply), as on main.
- T-366c probe (90 rows): INV block->export vs main **0/0/0**, HON export->block vs main **0/0/0**. INV exported in apply: main 28, round 1 19, branch 13.
- T-366b probe (70 rows): 0 INV block->export, 0 HON export->block. INV exported in apply: main 7, branch 0.

### 2. Left to right opens a new hole (must fix)
New probe `reviews/T-366c-probe2.py`: 18 leading-noun sentences, each run on SB (budget doubled, staff did not) and SB2 (staff doubled, budget did not), so 36 rows. Compared on main, round 1 and the branch.

New invented block->export versus main (raw and apply; flat blocks everywhere because flat multi-row is not read):
| Probe | Table | main | round 1 | branch |
|---|---|---|---|---|
| l14 "Budget, staff - remarkably - doubled between 2021 and 2023" | SB | block | block | **export** |
| l15 "Despite cuts, budget, staff, remarkably, doubled between 2021 and 2023" | SB | block | block | **export** |

Both are invented under any reading. If "staff" is the subject, staff did not double. If "budget, staff" is a list, both had to double. The cause is `_clause_pick` (trendclaims.py:381). It now takes the **first** non-skippable clause with heads, so it picks "budget" and checks the claim against the budget row. Main and round 1 picked "staff".

The same change re-opens invented exports that round 1 had closed (back to main's level, so not below the bar, but a lost gain): l01 "Budget, staff, remarkably, doubled", l05, l06, l07, l08, l10, l13 and l16 on SB. That is 8 rows that went block (round 1) -> export (branch) in raw and apply. Their SB2 twins went export -> block. That is safe, but it means the honest reading is lost too.

Honest export->block regressions versus main: 1 (l14 SB2). Rows that changed versus main: 3 of 36 (l14 SB, l14 SB2, l15 SB). The rest are as on main.

The real problem is ambiguity. "X, Y, <adverb>, doubled" has two candidate subject clauses, and neither direction is right for every sentence. r08 needs the first clause; l01 and l15 need the nearest.

**Fix:**
1. Restore the nearest-first (reversed) walk.
2. Make absolute constructions skippable in `_skippable` instead: a clause ending in permitting, allowing, willing, wise, notwithstanding, "or not" or "and all", or containing "being". This keeps r08-r08g blocked and s16 exporting.
3. Then fail closed on any remaining ambiguity. If more than one non-skippable clause with heads stands before the verb and their heads differ, a backed row must exist for **every** candidate. The simpler option is to return an empty subject so the caller blocks.
4. Add l01, l14 and l15 (SB, must-block) and r08b, r08f (must-block) as tests, raw and apply.

### 3. Tests fail with the fix reverted: yes
With `reversed(clauses[:-1])` restored, tests/test_tender_claimcheck_t366c.py fails exactly 4 tests: r08b_bad, s16_ok, r08f_bad and s16f_ok.

### Tests (branch, own DB rev366_test)
`pytest tests/test_tender_claimcheck_t366c.py t366b t366 t357 t350`: exit 0. About 453 collected (counted from the progress dots; the summary line was cut off), 4 skipped (flat multi-row twins, as before), 0 failed.
The full suite was not run here (the Studio Lead is running it).
