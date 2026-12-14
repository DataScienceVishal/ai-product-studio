# T-305 review: claim checker sign classes (F1-F3 of the T-302 re-check)

Branch `p/sme-council-tender-drafting/T-305`, head e0cb98a1, compared with origin/main. Code: `app/backend/app/tender/claimcheck.py`.

## Verdict: CHANGES

The bar was strict: nothing that blocks on main may export on the branch. The branch misses it. My differential fuzz found **486 placements that block on main and export on the branch**. They all come from one fail-open path in `_counts_ok_in`. The fix is one line, and I checked it in a scratch copy: with it, there are 0 such placements and no honest claim is newly blocked.

## Evidence

**Tests on the branch head**

| Run | Result |
|---|---|
| `tests/test_tender_claimcheck_t305.py` | 65 passed |
| `tests/test_tender_claimcheck_t302.py` | 82 passed |
| `tests/test_tender_claimcheck_t321.py` | 78 passed |
| Full backend suite (`/usr/bin/python3 -m pytest -q -n 4 -o addopts=""`, local Postgres 16) | **14122 passed, 73 skipped, 37 xfailed, 0 failed** (686 s) |

**The builder's probes, re-run.** They reproduce. `T-305-probe.py`: 750 placements, 0 main-block -> branch-export, 278 new blocks, 0 honest rows newly blocked. `T-302-probe.py`: 232 placements, 0 block -> export, 64 new blocks.

**My probes.** Each case runs in two placements: A (a second claim cites E-2) and B (a single claim cites E-1). The case is run on the main tree and on the branch tree, and the results are compared.

1. **Random fuzz, 33,468 cases (66,936 placements).**
   - Claim side: sign in {8 minus-likes, `+`, `±`, `minus`/`Minus`/`MINUS`+NBSP, `plus`, trailing `-`/`+`, none}. Gap in {none, space, NBSP, tab, thin space, two spaces}. Pound sign before or after the sign. Parentheses, both tight and spaced.
   - Claim templates: 12, covering counts, change, cost, `%`, `Week`, `12 -30` and FY.
   - Cells: the same sign set, plus mixed cells (`-30+`, `-(30)`, `± -30`, `--30`). Headers: 6. Padding: 5 kinds.
   - Extras: prose, an FY sentence, a label, a second row.
   - Exhaustive grid: claim sign x cell sign x pound x paren.
   - **Result: 6 placements block on main and export on the branch.** 10,204 placements newly block.
2. **Targeted grid, 41,800 cases (83,600 placements).**
   - 5 count templates x 10 claim figures (`30`, `-30`, `+30`, `−30`, `(-30)`, `£-30`, `minus 30`, `( 30 )`, `‒ 30`, `12 -30`).
   - x 19 newly signed cell shapes.
   - x 11 source extras (`FY29/30`, `FY2029/30`, `2029/30`, `2029-30`, `30 June`, `30.0`, `£30m`, `1-to-30`, `29/30`, `Week 30`, none).
   - x 4 headers.
   - **Result: 480 placements block on main and export on the branch.** 11,040 placements newly block.
3. **Honest set, 230 cases.**
   - Shapes: a same-class signed claim with its cell for every minus-like pair, `minus 30` with `-30`, `+30` with `+30`, `30` with `30`, `£30` with `£30`, `12-30` with `12-30`, and prose with prose.
   - Each shape is run with 5 extras: none, an FY sentence, or a second row holding `-5`, `(5)` or `minus 5`.
   - **Result: 314 of 460 placements block on main, on the branch and with the fix.** No honest claim changes, so the branch costs honest claims nothing. Most of the 314 blocks are long-standing, such as `fell by -30 staff` against a `-30` cell. They are not from T-305.
4. **Backtracking.** I ran `_signed_cell_class` and `_claim_sign_class` on 10 shapes at whitespace runs of n = 4k, 16k and 64k. The shapes included a pipe, then whitespace, then the figure; 5 sign hops each with whitespace; `minus`+whitespace repeated 5 times; `(`+`±`+`-`+`£`+`-` with whitespace between each; no pipe; 8,000 figures; a long sign run; alternating `- `; and long pipe runs. Time grows linearly: the worst shape went 3.0 -> 12.0 -> 47 ms for 4x more input each step. `_claim_sign_class` on a 128k-space claim took 12 ms. `_CELL_L`/`_CELL_R` cannot backtrack badly:
   - Every optional group starts with a non-space literal before its `\s*`, so two whitespace quantifiers never compete for the same run.
   - `^` matches only at position 0, so a search can start only at a `|`.
   - The lookback stops after 5 hops.

   No issue.

## Critical issue

**C1. `_counts_ok_in` treats "every candidate filtered out by sign class" as "figure not present" and lets the figure pass (l.1568-1577).**

```python
same = [... for ..., sgn in cand_by_key.get(key, ()) if sgn is None or sgn == csg]
if not same:
    verdicts[memo_key] = None      # -> `if v is None: continue`  (pass)
```

On main, a source figure was dropped here only when it was a T-302 signed cell and the claim was unsigned. The branch drops many more: `minus 30`, `(30)`, `( Minus 30 )`, `±30`, `-£30` and the new minus-likes now count as signed cells, and so does any cell whose sign is in another class. On main, such a candidate stayed in `same`. Its neighbour word (for example `minus`) did not match the claim's noun, so the count test failed and the claim blocked. On the branch, `same` is empty, so the figure is skipped as "handled elsewhere".

"Elsewhere" is `_signed_cells_only`, and it misses these cases. It reads the raw source, including figures inside financial-year spans. `_counts_ok_in` excludes those figures (`cand` drops `fy` spans). So a source with `2029/30`, `FY29/30` or `2029-30` anywhere has a plain `30` that stops `_signed_cells_only` from firing, while `_counts_ok_in` never sees it.

Minimal reproducers (placement B; both placements behave the same):

| Claim | Cited passage | main | branch |
|---|---|---|---|
| `Week £-30 is Eastvale kick-off [E-1].` | `\| Contract \| Ref \| Vehicles \| Change \|` / `\| --- \|...` / `\| Eastvale \| REF-0042 \| 12 \| Minus   30 \| In FY29/30 the total was 12.` | blocks (figure not in passages) | **exports** |
| `(-30) staff work at Eastvale [E-1].` | same table, cell `( Minus   30 )`, the same FY sentence | blocks | **exports** |
| `Eastvale employs £-30 staff [E-1].` | cell `minus 30` (also `Minus 30`, `minus`+NBSP+`30`), extra `FY2029/30 budget.` / `The year 2029/30 closed.` / `2029-30 accounts.` | blocks | **exports** |

All 486 regressions are claims whose figure reads as unsigned or `-` against `minus`-word cells, paren-wrapped cells or mixed cells, with a year span elsewhere in the source. The cause is structural, though. Any source figure that `_counts_ok_in` sees differently from `_signed_cells_only` reopens it: FY spans, `_no_phrases`/`_norm_words` rewriting, a different text pool (quote vs quote+evidence+passages), or `_fig_key` vs `(digits, pct)`.

**Fix.** Fail closed when there were candidates but the sign class removed all of them:

```python
if not same:
    verdicts[memo_key] = (False, False) if cand_by_key.get(key) else None
```

I applied this in a scratch copy only; product code is untouched. Results with the fix:

- **Probe 1:** main -> fixed 0 block -> export (10,280 new blocks). Branch -> fixed: 82 more blocks.
- **Probe 2:** main -> fixed 0 block -> export (18,720 new blocks).
- **Builder's T-305 probe:** identical to the branch; honest rows newly blocked: 0.
- **Honest set:** identical (314/460 on all three trees).

Please add regression tests for the three reproducers above. Also add a property test in the style of `test_tender_claimcheck_t321.py`: for random claim and source pairs, branch-blocks ⊇ main-blocks. The current differential checks only the helper predicates. It does not check `apply_rules`, and that gap is how this slipped through.

## Suggestions (not blocking)

- **S1, l.1497.** `_claim_sign_class(m)` runs once per scope figure, inside the `any(...)` generator. Hoist it above the loop. Main only evaluated `_claim_signed` after a signed-cell hit.
- **S2, l.2086.** `sg` is computed even when `cls` is None, and then `\+` is silently unused. `sign = tsign = ""` under `if cls:` would read more clearly.
- **S3, l.812-822.** The nested `other()` closure is redefined on every figure, and the two-clause `verdict[key]` expression is hard to audit. Two named booleans (`t302_block`, `t305_block`) with a one-line comment each would help the next reviewer.
- **S4.** `_bare_cell` with a `-` claim now accepts U+2012/U+2010/U+FE63/U+FF0D cells. That widens a pass path (`continue`). My fuzz found no export from it, because main already backs such a cell as a wordless figure. It is still the one place where the branch takes a permissive branch more often than main. Add a comment on why it is safe, or keep the old `_SIGN` set there.
- **S5.** The builder's remaining items stand as documented: `Eastvale —30 staff` still reads as signed, `30+` with `30+` blocks, and `minus 30` under a mismatched column blocks. None of them is a regression.

## Readability and honest cost

The sign-class model is clear: `-`, `+` and `x` for "a mark that is no plain sign". `x` never equals a claim class, so it backs nothing, and that is fail-closed by construction. Probe 3 shows the branch costs honest claims nothing. The docstrings carry the reasoning. Apart from C1, the change is well built.

## Re-check 1 (head 90c6a22c)

**Verdict: PASS.** C1 is fixed.

**The code change.** The only code change since 3abed79c is the one line I proposed, at `claimcheck.py` l.1569:

```python
verdicts[memo_key] = (False, False) if cand_by_key.get(key) else None
```

The rest of the commit adds 40 `test_c1_` tests and build notes. When candidates exist and the sign class drops all of them, `_counts_ok_in` now fails closed. It can only add blocks.

**Evidence.** Main is at 7f74f1ae; it holds board commits only and the same `claimcheck.py`. I re-ran the same probes and compared main with the head.

| Probe | Placements | main blocks, head exports | New blocks |
|---|---|---|---|
| Random fuzz | 66,936 | **0** (was 6) | 10,280 |
| Targeted grid | 83,600 | **0** (was 480) | 18,720 |
| Builder's T-305 probe | 750 | 0 | 278 (honest newly blocked: 0) |

**Honest-claim cost: none.** The honest set blocks 314 of 460 placements on main and 314 of 460 on the head. 0 placements differ.

**Tests on the head.**
- `test_tender_claimcheck_t305.py`: **105 passed**
- `test_tender_claimcheck_t302.py`: **82 passed**
- `test_tender_claimcheck_t321.py`: **78 passed**

**Full suite.** I did not re-run it. The change touches only `_counts_ok_in`, my fuzz covers that path, and it found nothing reaching other code. The builder's full run on 90c6a22c stands: 14162 passed, 0 failed. The previous full run on e0cb98a1 was 14122 passed; the difference is the 40 new tests.

**Still open.** Suggestions S1-S5 are not blocking. The `apply_rules`-level property test suggested under C1 is still worth adding.
