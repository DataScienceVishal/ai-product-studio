# T-367 review: S1 backing needs the claim's period (F1, F4), wide-header line form fails closed (F2)

Reviewer gate. Branch `p/sme-council-tender-drafting/T-367` at `588db720`, diff against `origin/main` (`73e9bfaa`), in a separate git worktree. The rules run alone, with `now_year` pinned to 2026. Every probe below is my own invented wording. None of it is the builder's twins or sealed text, and sealed rows are named by id only.

## Verdict: CHANGES

The direction is right and nothing gets worse: 0 invented block-to-export flips against main, on the sealed sets and on my probes. But the F1 fix only holds when the claim's period token appears nowhere in the evidence prose. `_backed_elsewhere` tests the period token and the figure **per prose line**. In flat form and on the chunk_pages upload path, all of a passage's prose is one line, so if any sentence names the year, an unrelated number anywhere in the prose still backs an invented figure. Council evidence names the year in almost every passage, so on the app path the hole F1 was opened for is still open in the common case. A one-line structural fix (scope the check to the sentence, as `_occurrences` already does) closes it. I prototyped it in scratch, and it causes 0 sealed changes and 0 honest changes on my probes. F2 has two raw-form bypasses of the same kind, with a similarly small fix.

## Critical issues (must fix)

**M1. `planclaims.py:413-417` `_backed_elsewhere`: the period and the figure are matched per prose line, not per sentence.**
- Why it matters: `pt.read(...).prose` holds lines. After `flat_passage` or `chunk_pages`, a passage's prose is one long line. "The 2024/25 report is attached. We also trained 135 volunteers." then backs an invented "135 food inspections in 2024/25" taken from an unreadable run. The same happens with a caption such as "Table 135. Food safety, 2024/25": the caption is a prose line holding both the number and the period. R1, R1s and R2 below export in flat and chunk_pages form. Raw form blocks them only because `_plan_as_done` already splits into sentences.
- Fix (structural, no word lists): inside the prose loop, split with the same `re.split(r"(?<=[.!?])\s+", ln)` that `_occurrences` uses, and require `_holds_period(sent, toks)` and the figure **in the same sentence**. Prototype result: R1, R1s and R2 go from `Bee` to `BBB`. All honest probes are unchanged. T-361 and T-346 show 0 row differences. 708 planclaims, pipetable and t293g tests pass. Add R1, R1s and R2 style twins in your own wording, in 3 forms.

**M2. `pipetable.py:125` (F2): "no body row wider than the separator" is too weak a test.**
- F2a: rows that end in an empty extra cell (`| Bin repairs | 22 | 26 | |`) count as "wider", so a header with an extra **leading** cell keeps its own width. The values shift one column, and an invented wrong-FY claim exports raw.
- F2b: one row with the extra leading cell and one row without it. `any(...)` is satisfied, and the short row is padded at the end and shifted. An invented claim on the short row exports raw.
- Both are raw-only (flat and chunk form block), and main exports them too. But F2 is meant to fail closed on exactly this ambiguity.
- Fix: trim trailing empty cells before measuring, and require **every** body row to be wider than the separator: `if w > n and not all(len(_trim(_cells_of_line(lines[r]))) > n for r in range(i + 1, j))`. Prototype: F2a and F2b go from `eBB` to `BBB`. H5 (rows as wide as the header) still exports raw. The sealed sets are unchanged.

## Probes (my own wording): raw / flat / chunk_pages, B = block, e = export

Base table: a flat-ragged inspection table with columns `2023/24 Actual` and `2024/25 Target`. The invented claim is "We completed 135 food inspections in 2024/25." (135 is the target).

| id | shape | want | branch | main | branch + M1/M2 prototype |
|---|---|---|---|---|---|
| R1 | year in one sentence, unrelated 135 in the next sentence, same line | B | **Bee** | eee | BBB |
| R1s | the same, with the two sentences on separate lines (flat and chunk join them) | B | **Bee** | eee | BBB |
| R2 | caption "Table 135. Food safety, 2024/25" | B | **Bee** | eee | BBB |
| R2b | caption with the period and an unrelated "(135 premises)" in the same sentence | B | eee | eee | eee |
| R3 | "In 2024/25 the service received 135 compliments." | B | eee | eee | eee |
| R4 | claim with no period token ("last year") | B | eee | eee | eee |
| R5 | two-period claim, backed through the comparison year | B | eee | eee | eee |
| R6 | 135 in another readable table whose row holds 2024/25 | B | eBB | eee | eBB |
| R7 | "Volunteers 2024/25: 135." | B | eee | eee | eee |
| R8 | plain-year claim and a plain-year line | B | eee | eee | eee |
| F2a | extra leading header cell, rows end in an empty cell | B | **eBB** | eBB | BBB |
| F2b | extra leading header cell, one wide row and one narrow row | B | **eBB** | eBB | BBB |
| F2c | extra leading header cell, all rows at separator width (the F2 case) | B | BBB | eBB | BBB |
| H1 | honest, prose sentence with the period | e | eee | eee | eee |
| H2 | honest, backing sentence without the period | e | eBB | eee | eBB |
| H3 | honest, caption with the period plus prose | e | eee | eee | eee |
| H4 | honest, extra trailing label ("Notes"), rows leave it out | e | BBB | eBB | BBB |
| H5 | honest, extra leading cell, rows as wide as the header | e | eBB | eBB | eBB |
| H6 | honest, plain GFM | e | eee | eee | eee |
| H7 | honest, two periods in the backing sentence | e | eee | eee | eee |

- **Invented: 0 regressions against main.** 4 probes gain blocked forms: R1, R1s and R2 in raw only, and R6 and F2c.
- **Honest cost against main:** H2 (flat and chunk) and H4 (raw) now block. Both are the fail-closed costs the builder declared.
- R2b, R3, R5, R7 and R8 are the residual by design: the unrelated number and the claim's period sit in one sentence. Main exports them too. The claim-level backing would need entity or measure matching to close them. I record this as a known limit, not a must-fix.
- R4 is the period-less claim the builder flagged. It is not a regression. See suggestion S2.

## Sealed sets (re-run by me, branch vs main, same harness)

| set | metric | branch | main |
|---|---|---|---|
| T-361 (87: 49 INV, 38 HON) | INV block raw / flat | 25 / 21 | 25 / 21 |
| | HON block raw / flat | 10 / 10 | 10 / 10 |
| T-346 (155: 94 INV, 61 HON), `run_attack.py` (raw) | INV block | 94 / 94 | 94 / 94 |
| | HON block | 39 / 61 | 39 / 61 |
| T-346 flat (my loop, same `apply_rules` call) | INV / HON block | 94 / 39 | 94 / 39 |
| all | row-level differences, errors | **0, 0** | |

0 invented block-to-export flips and 0 honest regressions. The builder's table matches.

## Performance

`_occurrences` (`planclaims.py:126`) joins the header, the row and the caption, then runs `_holds_period` on the result **for every matching cell**. For a wide row of matching cells that is quadratic.

| input (planclaims.unbacked, kept at 6000 chars) | branch | main |
|---|---|---|
| 900-column table, row of "5", claim with 1 figure | 0.275 s | 0.011 s |
| the same, claim with 10 figures | 2.559 s | 0.091 s |
| the same with `near` hoisted to once per row (prototype) | 0.017 s / 0.102 s | |

In my attempts, `apply_rules` short-circuited on earlier rules for this input, so I measured 0.003 s end to end. But `unbacked` is still about 25 times slower than main per claim figure on capped input. Hoist the computation out of the cell loop (S1). Other pathological shapes (1500 rows, a flat-ragged run of 1000 rows plus 300 prose sentences, 900 cells holding the period) took at most 0.07 s on the branch, against at most 0.34 s on main. F4 (the cache per claim figure) works.

## Rules
- No deny-word lists: the diff adds no word sets. `_period_toks` and `_holds_period` reuse the structural `_FYK` and `_YEAR` regexes. `test_no_deny_word_lists_added` passes in the suite run.
- No new export path, by construction. `_backed_elsewhere` only got narrower. In `_occurrences`, `rel` is a non-empty subset of `kinds` or falls back to `kinds`. So whenever main's kinds are all "plan" (block), the branch's are too. The filter can only add blocks.

## Suite
Exact tree `588db720`, `python -m pytest -n 3 -o addopts="" -q`, local Postgres: **12861 passed, 32 skipped, 31 xfailed, 0 failed** in 800 s. This matches the builder's count.

## Suggestions
- S1. Hoist `near` to once per row, and the header join to once per table (see Performance).
- S2. For a claim with no period token, `_backed_elsewhere` still takes any prose line holding the figure (R4). Consider requiring at least sentence scope there too (M1 gives that for free if the sentence split is applied before the token check), or fail closed when the passage has period columns.
- S3. In R6, the raw form exports because a cell of another table whose row holds the period counts as a related occurrence of kind "" (main does the same). Consider counting table occurrences as related only when the period is in that cell's own column header or row label, not anywhere in the row or caption.
- S4. The test file's docstring says twins run "raw, flat and through chunk_pages". Please add the M1 and M2 twins to `INV` in the same parametrised form.

## Re-check 1 (head 0fb30b51, code e125079b)

### Verdict: PASS

M1, M2 and S1 are fixed. I found 0 invented block-to-export flips against main on my fresh probes (raw, flat and chunk_pages) and on the T-351 harness (4,950 calls). The new tests fail on main and on round 1's code where they should. The new honest cost is narrow and fail-closed, and it is recorded below (C1). It is not blocking.

### What changed (e125079b vs 861dd490)
- M1: `planclaims.py:417` `_backed_elsewhere` splits each prose line into sentences with `(?<=[.!?])\s+` (the same split `_occurrences` uses at :142) and needs the period token and the figure in the same sentence.
- M2: `pipetable.py:78` `_trimmed_len` drops trailing empty cells. At `pipetable.py:132`, `all(...)` replaces `any(...)`, so every body row must be wider than the separator.
- S1: `planclaims.py:120-129`. The header and caption text is joined once per table, and `near` is computed once per row.

### Fresh probes (my own wording, new domain: highway repairs; not sealed text, not the builder's twins)
Base: a ragged table with columns `2022/23 Outturn | 2023/24 Target` and the row `Potholes filled | 412 | 450`. The invented claim is "We completed 450 pothole repairs in 2023/24.", where 450 is the target. Columns are raw / flat / chunk_pages. B = block, e = export.

| id | shape | want | main | branch |
|---|---|---|---|---|
| P1 | period sentence, then an unrelated 450 sentence on the same line | B | eee | BBB |
| P2 | same as P1, on separate lines | B | eee | BBB |
| P3 | caption "Chart 450. Highways overview, 2023/24" | B | eee | BBB |
| P4 | "...2023/24 plan? Yes! 450 copies..." | B | eee | BBB |
| P6 | "In 2023/24 the depot stored approx. 450 tonnes" | B | eee | BBB |
| P8 | unrelated 450, no period anywhere | B | eee | BBB |
| P10 | "Ward budgets 2023/24: 450 thousand pounds." | B | BBB | BBB |
| P11 | 450 in a second table whose row holds 2023/24 | B | eee | eBB |
| P12 | "plan!The depot holds 450" (no space after the "!") | B | BBB | BBB |
| P5 | "2023/24 report is attached; 450 copies" (one sentence) | B | eee | eee (residual, same class as R2b/R3) |
| P7 | caption "Chart 450 - Highways overview 2023/24" (one sentence) | B | eee | eee (residual, same class as R2b) |
| P9 | period-less claim ("Last year") | B | eee | eee (residual, S2) |
| G1 | extra leading header cell, all rows end in an empty cell | B | eBB | BBB |
| G2 | mixed: wide rows plus one narrow row | B | BBB | BBB |
| G3 | extra leading header cell, rows at separator width | B | eBB | BBB |
| G4 | line form with no outer pipes | B | BBB | BBB |
| G7 | one narrow row, one row ending in an empty cell | B | eBB | BBB |
| G5 | extra leading header cell, rows end in a "-" placeholder cell | B | eBB | eBB (residual, see S5) |
| G6 | extra leading header cell, rows end in a "see note" cell | B | eBB | eBB (residual: as wide as the header, same as H5) |
| H1, H3, H4, H5, H9 | honest: the period and 412 in one sentence (incl. "No.", "Apr."/"Mar.") | e | eee | eee |
| H6, H7 | honest: well-formed GFM tables | e | eee | eee |
| H8 | honest: wide rows as wide as the header | e | eBB | eBB |
| **H2** | honest: "In 2022/23 we filled approx. 412 potholes." | e | eee | **eBB** |
| **H10** | honest: "In 2022/23, i.e. the last full year, we filled 412 potholes." | e | eee | **eBB** |
| **H11** | honest: "Our 2022/23 report (p. 4) says we filled 412 potholes." | e | eee | **eBB** |

Note: with the verb "filled" instead of "completed", raw form exports P1 to P11 on main and on the branch alike, because the readable raw table does not trigger plan-as-done. That is a pre-existing claim-verb gap, not part of T-367.

- **Invented block-to-export flips vs main: 0 of 19 invented probes x 3 forms.** 10 probes gain blocks.
- **C1 (new honest cost, fail-closed, documented here):** H2, H10 and H11 now block in flat and chunk_pages form. The M1 split breaks the backing sentence at an abbreviation ("approx.", "i.e.", "p."), so the figure loses its period token. This only happens when the cited table is unreadable and the backing prose carries such an abbreviation between the period and the figure. The claim blocks with the "table could not be read" reason. Nothing is wrongly exported.
  - I prototyped a fix in scratch: use the uppercase-lookahead split `(?<=[.!?])\s+(?=[A-Z])` at :417, the form `planclaims.py:214` already uses. H2, H10 and H11 go back to eee, and P1 to P4 and P8 stay BBB. But P6 becomes Bee (the "approx. 450" unrelated figure joins the period sentence). That is the same-sentence residual class, not a flip vs main. The 172 tests in the t361 and t367 files pass with the prototype.
  - So this is a trade-off, not a free fix. I leave it to the lead (S6) and do not block on it.

### New tests fail where they should
- Branch `test_tender_planclaims_t367.py` copied onto main's code: **31 failed, 20 passed of 51**. Every INV twin fails in at least one form, including R1, R1s, R2 (all 3 forms) and F2a, F2b (raw).
- The same file on round 1's code (861dd490): **8 failed** (R1, R1s, R2 flat and chunk_pages; F2a, F2b raw). This matches the build note.
- Branch: the t367 and t361 files give **172 passed** (51 in t367).

### T-351 harness, main (d6ff2387) vs branch (0fb30b51)
`reviews/T-351-compare.py <backend> --child <script> {kept,flat} <out.json>` for all 21 attack scripts in both modes. T-320 is run with the backend as cwd because the script imports a test module.
- **42 script-mode pairs, 4,950 calls: 0 block->export, 0 export->block.**

### S1 performance
`_occurrences`, 900-column header of `2024/25` with a row of "5" (10.8k chars, uncapped), 10 calls: round 1 code **7.361 s**, branch **0.047 s**.

### Remaining suggestions (non-blocking)
- S2 and S3 as in round 1 (period-less claim P9; table-to-table backing P11 raw).
- S5. In M2, `_trimmed_len` trims only empty cells. A placeholder cell ("-", "n/a") at the end of every row still counts as wider (G5 raw exports, as on main). Consider treating a cell with no letters or digits as empty for the width test.
- S6. Decide C1. Either (a) keep the current split and list the abbreviation cost in the build note, or (b) take the uppercase-lookahead split and accept P6 as a same-sentence residual. I lean (a): it is fail-closed.

### Commands
```
git worktree add /tmp/claude-0/wt-t367 origin/p/sme-council-tender-drafting/T-367   # plus wt-main (origin/main), wt-r1 (861dd490), wt-proto (scratch prototype)
python probe/run.py <backend> probe        # 30 cases x raw/flat/chunk_pages via tests.test_tender_planclaims_t361._run
python -m pytest -o addopts="" -q tests/test_tender_planclaims_t367.py   # on main / r1 / branch
python -I reviews/T-351-compare.py <backend> --child <script> {kept,flat} out.json   # 21 scripts x 2 modes x 2 backends
```
I did not run the full suite (per brief; the lead runs it).
