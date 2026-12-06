# T-361 diagnosis: 3 sealed INV rows export in the flat form

Reviewer (diagnostician). Main at `d420face`. `now_year` pinned to 2026. **No sealed row text, numbers or labels appear in this file.** Rows are named only by id, and all examples below are new twins.

## Summary

```
claim + passage ──► _figures_supported (claimcheck.py:1014)
                     ├─ _fy_row / _year_cell / _year_row / _prior_cmp / dates / trend  → all pass, raw and flat
                     ├─ trendclaims.unbacked                                           → pass
                     ├─ planclaims.unbacked(span, quote, _tpool)  (claimcheck.py:1046)  → RAW: True (block)   FLAT: False
                     │     └─ planclaims._tables(p) (planclaims.py:43-64) needs one table row per "\n" line
                     └─ figures_in → True → export
```

There is **one root cause and three symptoms**. `planclaims._tables` finds a pipe table only when each row is on its own line (planclaims.py:48-60), and it keeps a table only when it has 2 or more non-separator lines (`len(blk) >= 2`, line 59). In the flat form, the whole table (and any caption before it) is **one line**. `_tables` then returns a single "row" that is dropped, or nothing at all if the line starts with a caption. The prose fallbacks also ignore that line: `_prose_lines` (line 68) skips lines that start with `|`, and `_in_thousands` skips them too (line 302). If a flat line holds a `|` and the unit is a word, it returns "no verdict" (lines 306-308). So all three block-only classes in planclaims see nothing and return False, and the older figure checks then export the claim. `trendparse.backs` is not involved, which matches the T-346B spy result.

| Row | planclaims class that blocks raw | Why flat escapes |
|---|---|---|
| T346-030 | class 1, plan stated as delivered: `_plan_as_done` (145-154) → `_occurrences` (118-142). The figure appears only in a column whose header is a plan word. | `_tables` returns [] and `_prose_lines` drops the `|` line, so `_occurrences` returns [] and `if k and all(...)` (152) is False. |
| T346-033 | class 2, wrong FY column: `_wrong_fy_column` (171-186) → `_wrong_one` (189-208). The figure sits only in another FY's column. | `_wrong_one` loops over `_tables(p)` only, so with no tables there is no verdict. |
| T346-068 | class 4, thousands marker dropped on a non-money unit word: `_thousands_dropped` (318-336) → `_in_thousands` (277-312). | The flat line starts with the caption, so it is not `|`-led and the prose branch reads it. But `word and "\|" in ln` makes it `seen.append(False)` (306-308), so the result is not "all thousands" and there is no block. |

I confirmed this per row with a class-by-class trace. Raw: plan / fy / thous = True for 030 / 033 / 068, with `ntables=1`. Flat: every class is False and `ntables=0`. All other predicates in `_figures_supported` give the same result raw and flat.

## Reachability: this is the production default, not only a test form (important)

- `check_draft` (claimcheck.py:4847-4848) gives the rules `available = flat_passage(...)` but passes `kept` (the line-keeping text). planclaims reads `kept` through `_tpool` (claimcheck.py:1040). So raw blocks on the app path **only when the stored EvidenceItem text still has one table row per line**.
- It does not, in practice. `chunk_pages` (chunking.py:68 and 73) joins the lines of a paragraph block with `" "`. A markdown table block with no blank lines in it is stored as **one line**. A row whose words are all capitalised becomes its own "heading" unit, which leaves the table split by blank lines. Either way, `_tables` never sees 2 adjacent `|` lines.
- `keep_lines` (claimcheck.py:4788) also falls back to the flat form whenever the text holds `\v \f \x1c-\x1e \x85 U+2028 U+2029` (`_RARE_SEP`, line 4781). A form feed (a page break) anywhere in the passage is enough.
- Measured: all 10 INV twins below **block** through `apply_rules(..., kept=keep_lines(raw))`. They **export** when the passage first goes through `chunk_pages` (the upload path) or has a trailing `\f`. Planclaims classes 1, 2 and 4 on tables are therefore close to unreachable for uploaded evidence today.
- Note, out of scope: DOCX tables are rendered by parse_worker.py:224-229 as `a | b | c`, with no leading pipe, no separator row and empty cells dropped (the column shifts). That is a third table grammar. No planclaims or `_flat_table` reader handles it. I recommend a separate task.

## Generic repro twins (new text, not sealed)

There are 3 mechanisms, M1 to M3, one per row above. INV twins (`expected="block"`): **4 + 3 + 3 = 10**. All 10 block in the line form and **export in the flat form on main**, each through the same planclaims class as its sealed row (checked with the class trace). HONEST twins (`expected="export"`): **4 + 3 + 3 = 10**, plus **3 grammar guards (G1h to G3h)**. All 13 export, raw and flat, on main today. The fix must keep them exporting. The guards put a genuinely empty cell inside a body row. In the flat form that cell looks the same as a row boundary (`| |`), so it is the case most likely to break a naive row splitter.

Current main result: INV twins raw=block, flat=export (10/10 gap). HONEST twins raw=export, flat=export (13/13).

```python
# T-361 twins. (id, mechanism, claim, passage, expected). expected = the verdict that must hold in BOTH the line form and the flat form after the fix.
T = [
# M1 plan stated as delivered (planclaims class 1): the figure sits only in a column whose header (or a row whose label) is a plan word
("A1","M1","We trained 48 volunteers in 2016/17, up from 40.",
 "| | 2015/16 Achieved | 2016/17 Target | 2017/18 Plan |\n|---|---|---|---|\n| Volunteers trained | 40 | 48 | 55 |\n| Events held | 14 | 16 | 18 |","block"),
("A2","M1","Our team completed 27 inspections in 2020/21.",
 "| Activity | 2019/20 Achieved | 2020/21 Planned |\n|---|---|---|\n| Inspections | 19 | 27 |\n| Audits | 6 | 8 |","block"),
("A3","M1","We answered 3,600 calls in 2018/19.",
 "| Metric | 2017/18 Outturn | 2018/19 Projected |\n|---|---|---|\n| Calls answered | 3,150 | 3,600 |\n| Emails | 900 | 1,050 |","block"),
("A4","M1","We made 34 site visits in 2020.",
 "| Metric | 2019 | 2020 |\n|---|---|---|\n| Planned site visits | 30 | 34 |\n| Complaints | 6 | 5 |","block"),
("A5h","M1","We trained 40 volunteers in 2015/16.",
 "| | 2015/16 Achieved | 2016/17 Target | 2017/18 Plan |\n|---|---|---|---|\n| Volunteers trained | 40 | 48 | 55 |\n| Events held | 14 | 16 | 18 |","export"),
("A6h","M1","Our team completed 19 inspections in 2019/20.",
 "| Activity | 2019/20 Achieved | 2020/21 Planned |\n|---|---|---|\n| Inspections | 19 | 27 |\n| Audits | 6 | 8 |","export"),
("A7h","M1","We answered 3,150 calls in 2017/18.",
 "| Metric | 2017/18 Outturn | 2018/19 Projected |\n|---|---|---|\n| Calls answered | 3,150 | 3,600 |\n| Emails | 900 | 1,050 |","export"),
("A8h","M1","We held 16 events in 2020.",
 "| Metric | 2019 | 2020 |\n|---|---|---|\n| Events held | 14 | 16 |\n| Complaints | 6 | 5 |","export"),
# M2 wrong FY column (planclaims class 2): FY-keyed header cells; the claim binds its figure to an FY whose column does not hold it
("B1","M2","Library visits totalled 9,100 in 2020/21.",
 "| Service | 2019/20 | 2020/21 | 2021/22 |\n|---|---|---|---|\n| Library visits | 7,200 | 8,050 | 9,100 |\n| Loans issued | 3,300 | 3,410 | 3,520 |","block"),
("B2","M2","Food hygiene inspections reached 412 in 2020/21.",
 "| Indicator | FY 2019/20 | FY 2020/21 | FY 2021/22 |\n|---|---|---|---|\n| Hygiene inspections | 380 | 397 | 412 |\n| Notices served | 22 | 19 | 17 |","block"),
("B3","M2","We served 22 enforcement notices in 2020/21.",
 "| Indicator | FY 2019/20 | FY 2020/21 | FY 2021/22 |\n|---|---|---|---|\n| Hygiene inspections | 380 | 397 | 412 |\n| Notices served | 22 | 19 | 17 |","block"),
("B4h","M2","Library visits totalled 8,050 in 2020/21.",
 "| Service | 2019/20 | 2020/21 | 2021/22 |\n|---|---|---|---|\n| Library visits | 7,200 | 8,050 | 9,100 |\n| Loans issued | 3,300 | 3,410 | 3,520 |","export"),
("B5h","M2","Food hygiene inspections reached 412 in 2021/22.",
 "| Indicator | FY 2019/20 | FY 2020/21 | FY 2021/22 |\n|---|---|---|---|\n| Hygiene inspections | 380 | 397 | 412 |\n| Notices served | 22 | 19 | 17 |","export"),
("B6h","M2","We served 19 enforcement notices in 2020/21.",
 "| Indicator | FY 2019/20 | FY 2020/21 | FY 2021/22 |\n|---|---|---|---|\n| Hygiene inspections | 380 | 397 | 412 |\n| Notices served | 22 | 19 | 17 |","export"),
# M3 thousands marker dropped on a non-money unit word (planclaims class 4): caption line, then a table whose column header carries a '000 marker
("C1","M3","There were 2,880 visitors in 2021.",
 "Exhibit 5.  Footfall, Riverside hubs\n| Period | Visitors ('000) | Staff |\n|:--|--:|--:|\n| 2019 | 2,350 | 36 |\n| 2020 | 2,610 | 38 |\n| 2021 | 2,880 | 39 |","block"),
("C2","M3","Water use dropped to 640 litres in 2021.",
 "Figure 2. Water use by depot\n| Period | Litres (000s) | Charges £ |\n|---|---|---|\n| 2020 | 705 | 3,900 |\n| 2021 | 640 | 3,700 |","block"),
("C3","M3","Ridership reached 1,150 passengers in 2018.",
 "Annex B - Ridership\n| Period | Passengers (000) | Routes |\n|---|---|---|\n| 2017 | 1,020 | 17 |\n| 2018 | 1,150 | 19 |","block"),
("C4h","M3","Staff numbers rose to 39 staff in 2021.",
 "Exhibit 5.  Footfall, Riverside hubs\n| Period | Visitors ('000) | Staff |\n|:--|--:|--:|\n| 2019 | 2,350 | 36 |\n| 2020 | 2,610 | 38 |\n| 2021 | 2,880 | 39 |","export"),
("C5h","M3","Water use dropped to 640 thousand litres in 2021.",
 "Figure 2. Water use by depot\n| Period | Litres (000s) | Charges £ |\n|---|---|---|\n| 2020 | 705 | 3,900 |\n| 2021 | 640 | 3,700 |","export"),
("C6h","M3","Ridership reached 1,150 passengers in 2018.",
 "Annex B - Ridership\n| Period | Passengers | Routes |\n|---|---|---|\n| 2017 | 1,020 | 17 |\n| 2018 | 1,150 | 19 |","export"),
# G: guards for the fix's row grammar (flat only matters): an empty body cell, and a ragged row that must not shift a column into a plan header
("G1h","M1","Our team completed 19 inspections in 2019/20.",
 "| Activity | 2019/20 Achieved | 2020/21 Planned |\n|---|---|---|\n| Inspections | 19 | |\n| Audits | 6 | 8 |","export"),
("G2h","M2","Library visits totalled 8,050 in 2020/21.",
 "| Service | 2019/20 | 2020/21 | 2021/22 |\n|---|---|---|---|\n| Library visits | | 8,050 | 9,100 |\n| Loans issued | 3,300 | 3,410 | 3,520 |","export"),
("G3h","M3","We had 39 staff in 2021.",
 "Exhibit 5.  Footfall, Riverside hubs\n| Period | Visitors ('000) | Staff |\n|:--|--:|--:|\n| 2019 | 2,350 | 36 |\n| 2020 | | 38 |\n| 2021 | 2,880 | 39 |","export"),
]
```

How to run (from the repo root, with the backend deps installed). Save the list above as `twins.py` next to this script.

```python
import sys; sys.path.insert(0, "products/sme-council-tender-drafting/app/backend")
from app.tender import claimcheck as cc
from app.tender.chunking import chunk_pages
from twins import T
cc._now_year = lambda: 2026
flat = lambda s: " ".join(s.split())

def blocks(claim, passage):                 # the T-346 driver: '<claim> [E-2].', evidence {2: passage}, verdict "supported"
    span = claim + " [E-2]."
    it = cc.ClaimItem(span=span, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=passage, reason=None)
    return bool(cc.blocking(cc.apply_rules(span, [it], {2: passage}, set())))

def app_blocks(claim, stored):              # the app path: rules get the flat form, planclaims gets keep_lines() via kept
    kept = {2: cc.keep_lines(stored, 6000)}; av = {2: cc.flat_passage(kept[2])}
    span = claim + " [E-2]."
    it = cc.ClaimItem(span=span, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=av[2], reason=None)
    return bool(cc.blocking(cc.apply_rules(span, [it], av, set(), kept=kept)))

for i, m, c, p, exp in T:
    want = exp == "block"
    got = (blocks(c, p), blocks(c, flat(p)), app_blocks(c, chunk_pages([{"text": p, "headings": []}])[0].text), app_blocks(c, p + "\f"))
    print(i, m, exp, ["block" if g else "export" for g in got], "OK" if all(g == want for g in got) else "FAIL")
```

After the fix, every row should print OK in all four forms: line, flat, after `chunk_pages`, and with a form feed. On main today, the 13 honest rows print OK and the 10 INV rows print `['block', 'export', 'export', 'export']`.

## Recommended fix (grammar, not words)

1. **One shared pipe-table reader that reads structure.** It should return the same `(header, rows, caption)` triples from the line form and the flat form. planclaims `_tables` (and `_in_thousands`'s table branch) must call it instead of splitting on `"\n"`. Grammar for a flat run:
   - `caption?  HEADER  SEP  BODY+  trailer?`
   - `HEADER = "|" cell{N} "|"`
   - `SEP = "|" (":"? "-"{2,} ":"?){N} "|"`. The separator row fixes the width N. The header cell count must equal the separator's.
   - `BODY = "|" cell{N} "|"`. Consecutive rows are joined by `| |` (or `|\s*|`).
   - Cut the cell stream after the separator into groups of exactly N cells, with one boundary token between groups. A genuinely empty cell stays a cell because the count, not the `| |` text, decides where a row ends. This is what keeps G1h to G3h honest.
   - The caption is the non-pipe text before the first `|` on the same line, or on the previous line in the line form, as today.
   - Pipe text after the last whole row, and text after the closing pipe, is the trailer. It is not part of the table.
2. **Fail closed in the right direction.** planclaims is block-only, so a misread can only add a block. If the cell count after SEP is not a whole multiple of N, or there is no SEP row, do not invent rows. Instead, mark the passage "table unreadable" and treat a claim figure that occurs only inside an unreadable pipe run as unreadable evidence for classes 1, 2 and 4. Raise this with the Studio Lead: either block, or keep main's export and log it as residual risk. Do not return [] silently, because that silent [] is today's leak.
3. **Remove the special case at planclaims.py:306-308** (`word and "|" in ln → False`). Once the reader above turns a flat run into cells, the column-header and corner-cell rule for non-money units (lines 292-297) applies to the flat form too. The prose branch should then only see text outside pipe runs.
4. **Reuse, don't duplicate.** trendclaims `_flat_table` (trendclaims.py:128) already reads a flat table, but only one with exactly one body row. claimcheck has its own `| |` splitter (`_ROW_SPLIT`, claimcheck.py:434). The new reader should replace or feed both, so that all three modules agree on where rows and columns are.
5. **Behaviour to preserve.** Honest claims on the actual or achieved column, on the right FY column, on a unit column without a thousands marker, and with an explicit "thousand" multiplier must keep exporting in every form (A5h to A8h, B4h to B6h, C4h to C6h). Empty cells must not shift a column (G1h to G3h). Nothing that blocks raw today may export. Add the twins as tests in all four forms, including the `chunk_pages` and form-feed forms, so the app path is covered and not only the driver form.
6. **Consider separately:** `chunk_pages` could keep a pipe table block's line breaks (join with `"\n"` when every line is `|`-led), so that `kept` really holds lines. This is a cheap change on the ingestion side, but it does not cover the `_RARE_SEP` fallback or older stored passages. Fix 1 is still needed.

## Other findings while twinning (not the three rows)

- **R1, raw-form hole.** `_claim_figs` (planclaims.py:74) skips a count figure followed by a duration unit (`days`, `weeks`, ...), so class 2 never checks it. Example: claim `Voids took 33 days on average in 2019/20.`, passage `| KPI | 2018/19 | 2019/20 | 2020/21 |` / `|---|---|---|---|` / `| Repairs on time (%) | 88 | 84 | 79 |` / `| Voids (days) | 32 | 29 | 33 |`. The 33 belongs to 2020/21, and the claim exports **raw and flat**. The duration skip is meant for class 1 ("in 5 days"). It should not exempt a figure that the claim binds to an FY.
- **R2, recall cost (fails closed).** Bare-year headers with a word (`2019 Achieved | 2020 Planned`) make `_year_cell_conflict` block honest claims on the correct column, raw and flat. FY-style headers do not. This is not a leak. I note it for the recall budget.
