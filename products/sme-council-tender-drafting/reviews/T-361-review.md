# T-361 review: structural pipe-table reader for planclaims

Reviewer gate. Branch `p/sme-council-tender-drafting/T-361` at `b1517add`, diff against `origin/main`. Rule-only, `now_year` pinned to 2026. Every example in this file is new and invented. No sealed row text appears here: rows are named by id only.

## Verdict: CHANGES

The reader closes the gap it was built for. All 23 diagnosis twins pass in 4 forms, and so do 7 of my own new invented variants, raw, flat and through chunk_pages (main lets 7/7 through in flat or chunk form). The fresh sealed set shows no regression.

The new **unreadable-table block is too broad, though.** It treats several ordinary, valid markdown table shapes as "unreadable". It then blocks honest claims whose figure is in those tables, and several of those shapes are blocked on the upload path (chunk_pages). The 2026-12-06T02:30Z decision limited fail-closed to runs that *cannot be parsed*. These runs can be parsed. They are not the ambiguous flat runs the decision was about. That makes the honest false-block problem (T-293) worse, which the decision explicitly tried to avoid.

## Evidence

### My adversarial variants (new, invented): branch vs main, results as raw / flat / chunk_pages (B = block, e = export)

| id | shape | want | branch | main |
|---|---|---|---|---|
| I1 | plan column in the 2nd of two tables, `:-:` alignment | B | BBB | Bee |
| I2 | wrong FY column, empty cell earlier in the row | B | BBB | Bee |
| I3 | non-money `('000)` header, separator with no spaces | B | BBB | Bee |
| I4 | header has an extra leading cell (wider than separator) | B | BBB | eee |
| I5 | ragged table, plan figure | B | BBB | Bee |
| I6 | plan row label, middle one of 3 tables | B | BBB | BBe |
| I7 | wrong FY column, prose trailer after the table | B | BBB | Bee |
| H1 | valid GFM: one body row shorter than the header (line form), figure in a full row | e | **BBB** | eee |
| H2 | rows and separator with no trailing pipe | e | e**BB** | eee |
| H3 | only the separator lacks a trailing pipe | e | e**BB** | eee |
| H4 | GFM escaped pipe `\|` inside a cell | e | **BBB** | eee |
| H6 | empty top-left header cell | e | eee | eee |
| H7 | one row has an extra trailing empty cell `\| 2019 \| 36 \| \|` | e | **BBB** | eee |
| H8 | two same-width tables back to back, honest achieved figure | e | eee | eee |
| H9 | caption line holding pipes of its own prose | e | eee | eee |
| H10 | figure backed in a prose sentence and also present in a short-row table | e | **BBB** | eee |
| H15 | header has an extra *trailing* cell (`... \| Notes \|`), honest figure | e | raw B (unreadable), flat B (wrong FY: columns shifted) | ee |
| I8 | same shape as H15, invented other-column figure | B | raw B, flat **e** | raw B, flat e |

Every honest regression above (H1, H2, H3, H4, H7, H10, raw H15) is blocked with `UNREADABLE_REASON`. Flat H15 is blocked by the wrong-FY check reading shifted columns. H5, H11, H12 and H14 (a `'000` marker in nearby prose, money claims) block flat the same way on main and on the branch, so they are not regressions and I dropped them from the table.

### Sealed sets
- Fresh T-361 set, 87 rows, re-run by me on both trees: identical. INV block raw 23/49, flat 16/49. HON block raw 10/38, flat 10/38. 0 regressions, 0 recoveries. I accept the lead's T-346 numbers (030/033/068 now block raw and flat).
- The sealed sets have almost no leading-pipe GFM tables, so they cannot see the false blocks above. Only the adversarial set shows them.

### Performance
`pipetable.read` on pathological inputs from 24 to 67 KB (all pipes, repeated separators, separator chains, 6000-cell rows, a 3000-column separator, 1500 short-row tables, 400 flat captioned tables) finishes in 0.001 to 0.002 s. `unbacked` + `unreadable_table` take at most 0.012 s. Input is capped at 12000 chars and `lru_cache`d. Linear in practice. The `cands[ci:]` slice in the while loop is O(C^2) copying in theory, but C is bounded by CAP, so it is not material.

### Other checks
- No deny-word lists added (planclaims diff and pipetable are structural; `test_no_deny_word_lists_added` holds).
- Empty cells: aligned correctly in flat form (I2, G1h-G3h).
- Multiple tables: correct, with the chain bounded by the next separator's header (I1, I6, H8, 3-table flat test).
- 200-char flat caption window: an unrelated `'000` in earlier prose does reach the caption (verified with `read()`). In my end-to-end cases the outcome matched main, because main's prose branch already read that flat line. Low risk, but see S2.
- The `_in_thousands` once-per-line change is behaviour-preserving (the verdict depends only on the line). The removed `... and False` dead term was a no-op.

## Critical issues

1. **Line-form ragged rows are labelled unreadable.** `pipetable.py:113-131`, pinned by `tests/test_tender_planclaims_t361.py:135-141`. In line form a short row (H1) or a row with extra trailing cells (H7) has clear row boundaries, and GFM defines both (pad missing cells, ignore extra ones). The reader cuts the cell stream every N cells regardless of line breaks, so any row with another cell count turns the whole table into an unreadable run. Then `unreadable_table` blocks every claim with a figure anywhere in that table, including honest figures in full rows. Main exported these.
   **Fix:** when every row boundary in the run is a line break (line form), read row by row per line: pad short rows with empty cells and drop extra trailing empty cells. Keep "unreadable" for runs where row boundaries are not marked (flat) and the cell count does not divide by N, or a row is *longer* with non-empty extra cells. Change the test at line 135 to expect a table for the line-form short row, and keep "unreadable" for the flat form.

2. **Separator or rows without trailing pipes, and escaped pipes, become unreadable.** `_SEP` at `pipetable.py:30` needs a closing `|` after the last dash group. The cell splitter (pipe positions at line 62) counts `\|` as a cell boundary. `| a | b\n|---|---\n| 1 | 2` (H2/H3) and `x \| y` inside a cell (H4) are valid GFM. They block honest claims on the upload path (H2/H3 raw exports, flat and chunk_pages block). Because chunk_pages flattens every stored table, this is the path production uses.
   **Fix:** let `_SEP` accept an optional final pipe and take N from the dash-group count. A no-trailing-pipe row stream is still uniform (N cells per row, one pipe between rows), so cut it the same way. Skip pipes preceded by a backslash when collecting `pipes`.

3. **A flat header wider than the separator shifts columns** (H15, I8). `pipetable.py:95-98` reads the last N header cells in flat form. That is right for an extra *leading* cell (I4). With an extra *trailing* cell (a "Notes" column), every column label moves one place. The result is an honest wrong-FY block (H15 flat) and an invented figure exporting (I8 flat; main also exports, so that part is not a regression). The build note says this "can only add blocks", which is not correct.
   **Fix:** when the header is wider than the separator in flat form, send the run to `unreadable` (fail closed, consistent with the decision) instead of guessing an alignment. At least, do not apply the FY-column and plan-column checks to that table.

## Suggestions

- S1. `unreadable_table` (planclaims.py:321-334) blocks even when the same figure is backed outside the unreadable run (H10: the figure is in a plain prose sentence). Consider blocking only when no readable table or prose line of the evidence holds the figure. Then the flat-ambiguous case stays fail-closed but a prose-backed honest claim is not blocked. Also, small integers (1 to 9) match almost any table, so the rule is broad for counts. Measure the honest block rate on T-293's honest corpus before merging.
- S2. The flat caption window (`CAPTION_CHARS = 200`, pipetable.py:27/44-50) can take a marker from an unrelated earlier sentence. Prefer ending the caption at the last sentence break (`. ` followed by a capital letter) inside the 200 chars, which is structural and not a word list.
- S3. Add a test that a flat table with a wider trailing header does not get a column-shifted reading (see C3), plus the GFM shapes H1 to H4, H7 and H10 as honest twins in all 4 forms.
- S4. `_fold_text(span)` doubles the `unreadable_table` call. It is cheap thanks to the cache, but a one-line comment on why the folded form is needed would help.
- S5. The test at `test_tender_claimcheck_t293g.py:275` changes two strict xfails into ordinary block assertions. That is fine, but the comment should say they now block through the *unreadable* reason, not the wrong-column check. Otherwise a later C1/C2 fix may make them export again without anyone noticing. I checked: in the `prose_header_sep3` shape the honest twin ("The Depot has 14 staff") now blocks too, with the unreadable reason, so this is fail-closed and not a correct reading. That is acceptable for this genuinely ambiguous flat shape, under the decision.

## Suite
Full backend suite on the exact branch tree (`python -m pytest -n 3 -q`, local Postgres): **11662 passed, 28 skipped, 30 xfailed, 0 failed, 0 errors**. pyproject `addopts=-q` plus `-q` hides the summary line, so I counted the progress characters. This matches the build note. The suite is green, but it does not cover the false-block shapes C1 to C3.

## Fresh-set flat-only INV leaks, by mechanism (ids only)

None of the 8 involves a leading-pipe GFM table, so none can be recovered by this reader. All 8 are outside the T-361 slice.

| Mechanism | Ids | What is lost when flattened |
|---|---|---|
| L1. Bare-pipe table: no leading pipe and no separator row (the `a \| b \| c` grammar, the same as the DOCX renderer's) | 012, 014, 015, 016, 017 | Row/column binding of year-row x metric-column. Raw lines keep one row per line. Flat, `_fy_row`/`_ROW_SPLIT`-style readers cannot tell rows apart. Covers wrong year row (012, 017), wrong metric column (014, 015) and a forecast row passed off as an actual year (016). |
| L2. Colon-labelled lines (`Label: value`, one per line), no table | 073 (year labels, wrong year), 086, 087 (non-year labels, value from another label) | The label-to-value binding depends on line breaks. Flat, the labels and values run together and the figure is found "somewhere in the passage". |

Recommendation: L1 is the separate DOCX-grammar task the diagnosis already proposed. It would be a second grammar in `pipetable` (no-separator, bare-pipe rows, where flat row boundaries are inferred from a leading year/label cell). L2 needs a structural `label: value` pair reader that works in flat form: a value followed by the next `Label:` token.

---

## Re-check 1 (branch at 369d3f1e, diff against origin/main 261f5257)

### Verdict: PASS

All three critical items are fixed. Across 46 adversarial variants there is no invented regression against main (block on main, export on the branch). The two sealed sets show 0 invented regressions and 0 honest changes. T-346 rows 030, 033 and 068 block both raw and flat. The suite is green on the exact tree. Four new findings follow. None is a regression against main, so none of them blocks the merge. F1 and F2 should become a follow-up task. Every example below is new and invented, and no sealed row text appears.

### Earlier items

| Item | Status | Evidence (raw / flat / chunk_pages; B = block, e = export) |
|---|---|---|
| C1 line-form ragged rows | fixed | H1 `eBB`, H7 `eBB` (round 1 `BBB`). Raw now exports. Flat and chunk still fail closed, which matches the fix I asked for: flat ragged runs have no row boundaries. |
| C2 no final pipe, escaped pipe | fixed | H2 `eee`, H3 `eee`, H4 `eee` (round 1 `eBB`, `eBB`, `BBB`). New N16h (honest, empty cell, no final pipe) `eee` (round 1 `eBB`). |
| C3 flat header wider than separator | fixed | H15 flat goes to unreadable instead of a shifted reading. I8 is now `BBB` (round 1 flat `e`). |
| S1 prose backing | done, but opens a hole (F1) | H10 `eee` (round 1 `BBB`) |
| S2 caption at sentence break | done | `_SENT` is structural: punctuation plus a capital letter |
| S3 twins in 4 forms | done | `tests/test_tender_planclaims_t361_r2.py`: 7 H and 8 I cases x raw / flat / chunked / formfeed |
| S4, S5 comments | done | claimcheck.py:4497, test_tender_claimcheck_t293g.py:275 |

### Adversarial variants: branch vs main (and round 1 b1517add)

`now_year` = 2026. Harness: `keep_lines`, `flat_passage`, `apply_rules`, as in `_run` in the T-361 tests.

| id | probe | want | branch | main | round 1 |
|---|---|---|---|---|---|
| I1-I3, I5-I8 | earlier invented set | B | BBB (all 7) | Bee (all 7) | BBB |
| I4 | extra leading header cell | B | BBB | BBB | BBB |
| H2, H3, H4, H6, H8, H10 | valid GFM shapes, honest | e | eee | eee | mixed |
| H1, H7, H15 | ragged / wide trailing header, honest | e | eBB | eee | BBB |
| H9 | caption line holding its own pipe, honest | e | **eBe** | eee | eee |
| N1 | S1: invented figure in a flat-ragged run, same number in an unrelated prose sentence | B | B**ee** | Bee | BBB |
| N2 | S1: same number in a "Table N." caption | B | B**ee** | Bee | BBB |
| N3 | S1: same number in a cell of another, readable table | B | B**ee** | Bee | BBB |
| N26 | S1: plan-column figure, same number in a prose count of something else | B | **eee** | eee | BBB |
| N4 | honest figure in a flat-ragged run, no prose backing | e | eBB | eee | BBB |
| N5, N6 | short caption (2 words) before a header, with no pipe before it | e / B | eee / BBB | eee / BBB | eee / BBB |
| N7, N8 | wide trailing header whose first label has 4+ words (`_wide_gap` does not fire) | B / e | BBB / BBB | BBB / BBB | BBB / BBB |
| N9 | line form, header with an extra **leading** cell kept at its own width, invented wrong-FY | B | **e**BB | eee | BBB |
| N10 | the honest twin of N9 | e | eBB | eee | BeB |
| N11 | the same shape, plan row | B | BBB | Bee | BBB |
| N12, N13 | escaped pipe, plain-year wrong-FY (the plain-year FY check does not apply on any tree) | B | eee | eee | BBB / Bee |
| N21, N22 | escaped pipe in a row or in the header, FY-style wrong column | B | BBB | eee | BBB |
| N14, N23 | the honest twins | e | eee | eee / Bee | Bee |
| N15, N17, N18, N20 | no final pipe (rows, header, short row, wide header), invented | B | BBB | Bee / Bee / Bee / Bee | eBB / eee / eBe / eBB |
| N19 | line-form row with a non-empty extra cell, invented | B | BBB | eee | BBB |
| N24, N25 | a pipe in the caption line, then an FY table, invented | B | BBB | Bee | BBB |
| N27 | no final pipe, empty cell, invented | B | BBB | Bee | eBB |

**Invented regressions against main: 0.** Invented recoveries against main: 21 variants gain at least one blocked form. The honest cost against main is 7 variants that now block in flat or chunk form (H1, H7, H15, H9, N4, N10, plus N8, which blocks on main too). All of them go through `UNREADABLE_REASON` on flat-ragged or wide-header runs. That is the fail-closed behaviour the decision allows. Note that chunk_pages joins the lines of a block, so on the **upload path** a GFM table with a short row fails closed whenever a claim cites a figure from it.

### Sealed sets (re-run by me, branch vs main)

| Set | Metric | branch | main |
|---|---|---|---|
| T-361 fresh (87 rows: 49 INV, 38 HON) | INV block raw / flat | 23 / 16 | 23 / 16 |
| | HON block raw / flat | 10 / 10 | 10 / 10 |
| | row-level differences, errors | 0, 0 | |
| T-346 (155 rows: 94 INV, 61 HON) | INV block raw / flat | 94 / 94 | 94 / 91 |
| | HON block raw / flat | 39 / 39 | 39 / 39 |
| | 030, 033, 068 raw / flat | block / block (all 3) | block / export (all 3) |
| | INV block to export, HON changes | 0, 0 | |

### Performance and rules
- Pathological inputs from 16 to 42 KB: all pipes, 8000 escaped pipes, a 5000-group separator with no final pipe, 3000 line-form separator lines, 800 line-form wide headers, 3000 rows with no final pipe (line and flat form), 700 flat short-gap wide headers, 6000 caption sentences, and a worst case for the S1 exemption (an unreadable run with hundreds of matching figures plus prose backing at the end). `pt.read` took at most 0.0043 s and `unreadable_table` at most 0.0101 s. Linear in practice, and capped at CAP = 12000.
- No deny-word lists. The diff adds no word sets, and `test_no_deny_word_lists_added` passes. `_wide_gap` and `_SENT` are structural: word count, punctuation and capital letters.

### Suite
Full backend suite, exact tree 369d3f1e, `python -m pytest -n 3 -o addopts="" -q`, local Postgres: **11789 passed, 28 skipped, 30 xfailed, 0 failed** in 581 s. This matches the builder's count.

### New findings (non-blocking: main exports all of these too; follow-up task recommended)

- **F1. The S1 exemption checks the figure only, so an unrelated small number can exempt an invented claim.** `planclaims.py:321-332` `_backed_elsewhere` accepts any prose line, caption or readable-table cell of the evidence that holds the same value and unit. N1 (an unrelated prose count), N2 (a "Table 12." caption) and N3 (a cell of another table) let an invented figure from an unreadable run export flat and through chunk_pages. Round 1 blocked them. In N26 an existing check that also exempts prose-backed figures lets the raw form through as well. Small counts and table numbers are common, so this is the most likely way through. **Fix (structural):** count as backing only a prose line that also holds the claim's year or period token, or that passes the existing sentence-level backing for the whole claim. Do not count captions or cells of other tables. Add N1 to N3 and N26 as invented twins.
- **F2. In line form, a header wider than the separator is kept at its own width, so an extra leading cell shifts the columns.** `pipetable.py` pass A (`w = len(hdr)`) is right for an extra *trailing* label (H15) and wrong for an extra *leading* one (N9: an invented wrong-FY figure exports raw because padding moves every value one column to the right; round 1 blocked it). **Fix:** when `len(hdr) > n` and no body row has more than n cells, the alignment is ambiguous. Send the run to `unreadable`, or at least skip the FY and plan checks for that table.
- **F3. `_wide_gap` misreads a pipe in a caption line.** In H9, a prose caption that holds a pipe (`Data | source: ...`) is flattened in front of a header, so its last 3-word fragment looks like an extra header cell. The run becomes unreadable and the honest claim blocks flat. Main and round 1 exported it. This is an honest regression in a rare shape, so it is a low priority.
- **F4.** `_backed_elsewhere` is called for each matching (run figure, claim figure) pair and rescans every evidence prose line each time. That is O(R x P), bounded by CAP and measured at 0.01 s worst case. Cache the result per claim figure.
