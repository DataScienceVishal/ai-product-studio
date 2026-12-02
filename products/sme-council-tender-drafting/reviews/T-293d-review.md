# T-293d review: ref-code counts and table separator rows

- Branch: `p/sme-council-tender-drafting/T-293d` at `6165d6a3`, compared with `origin/main` (`ae7a7f09`)
- Reviewer: reviewer agent, 2026-12-02
- **Verdict: CHANGES**

## Summary

Two changes in `app/backend/app/tender/claimcheck.py`:
1. `_counts_ok_in` (around line 876) now skips any number with 3 or more digits that sits inside a `_REF_CODE` span.
2. `_row_partials` (around line 1568) treats a markdown separator row as a non-header, uses the unit before it as the header, and trims a header that is too wide to the row's width.

The separator-row change held up against every attack I wrote (15 tables, listed below, no flips). The ref-code change does not. It removes a check that, on main, was the only thing blocking invented wrong-column counts in claims that carry a reference code. The bar is "0 invented rows newly export", and two of my invented rows now export on the branch while main blocks them.

## Critical issue

**C1. With a ref code in the claim, an invented wrong-column count now exports** (`claimcheck.py`, the new `refs` skip in `_counts_ok_in`, around lines 861 and 876-877).

Source table (invented):
```
| Contract | Ref | Vehicles | Staff |
| --- | --- | --- | --- |
| Eastvale | REF-0042 | 12 | 30 |
```
Claim: `Eastvale (REF-0042) runs 30 vehicles [E-2].` The table says 12 vehicles, so 30 is the staff figure in the wrong column.
- main: blocks in both placements (A: second claim after a supported one; B: the only claim)
- branch: **exports** in both placements

Why main blocked it: the wrong-column figure itself was never caught. `Eastvale runs 30 vehicles` (no ref code) exports on **main as well**, because `_bare_cell` lets a bare table-cell number through without checking which column it is in. On main, the `0042` in the claim failed `_counts_ok_in` and blocked the whole claim by accident. T-293d removes that accidental guard, so every claim that mentions a reference code next to a wrong-column table figure now reaches export. In tender drafts, contract and certificate references beside per-contract figures are the usual case, so this is not a rare corner.

Fix, either one:
- (preferred) Before relaxing the ref-code digits, close the underlying hole: a `_bare_cell` figure should only be accepted when its column header (the same header logic as `_row_partials`) shares a content word with the claim's nearby noun ("vehicles" -> the Vehicles column). Then add the rows below as regression tests.
- (minimum) Skip ref-code digits in `_counts_ok_in` only when no other number in the claim is accepted solely through `_bare_cell`; otherwise keep failing closed.

Also exports on the branch only: `Eastvale (REF-0042) runs 30 vehicles` against the flat passage `Eastvale REF-0042 12 30`, and `Under REF-0042 Eastvale has 30 vehicles and 12 staff` (both columns swapped) against the table above.

## Secondary finding

**S1.** `We operate REF-0042 vehicles under contract REF-0042 [E-2].` (passage: `Contract REF-0042 covers 12 vehicles and 30 staff.`) blocks on main and exports on the branch in both placements. A reader can take "REF-0042 vehicles" as "42 vehicles". It is borderline, because the token is a real identifier from the source, but a code directly followed by a counted noun should keep failing closed. Suggested rule: do not skip ref digits when the next word after the code is a count noun (vehicles, staff, sites, and so on), which matches the brief's "a code-shaped token carrying a claimed count" case.

## Attack evidence (reproducible)

Script: `reviews/T-293d-attack.py <backend dir>` (prints JSON: one {A,B} block flag per case). It runs `cc.blocking(cc.apply_rules(...))` with the same `item`/`run` shape as `tests/test_tender_claimcheck_t293d.py`. Placement A is `CITED + claim` with the cited ISO claim first. Placement B is the claim alone, citing [E-1]. It ran once with main's backend and once with this branch's.

Ref-code rows (claim | quote | passage). Unless marked, they block on both main and the branch:
1. `Contract REF-0042 covers 120 vehicles` | C1 | C1, where C1 = `Contract REF-0042 covers 12 vehicles and 30 staff.`
2. `We operate REF-0042 vehicles under contract REF-0042` | C1 | C1: **FLIP, exports on the branch (S1)**
3. `We hold ISO-9001-2015 with 120 staff` (source 12 staff)
4. `We hold ISO-9001-2015 staff 120` (source staff 12)
5. `We deploy a team-of-120 operatives` | C1
6. `We run Fleet-120 vans across the region` (source Fleet-12; Fleet-120 appears elsewhere as a depot code)
7. `We employ staff/300 under REF-0042` | C1
8. `Our team of Staff-300 covers REF-0042` | C1
9. `We have 300 staff on REF-0042` | C1
10. `We have REF-300 staff on contract` (source REF-030)
11. `Contract REF-0042 has 30 vehicles` | C1 (prose wrong column, still blocks)
12. `Eastvale (REF-0042) runs 30 vehicles` | table row | table: **FLIP, exports on the branch (C1)**
13. `Eastvale (REF-0042) has 12 staff`: exports on both, a pre-existing wrong-column hole
14. `Eastvale (REF-0042) has 120 staff` | table
15. `Eastvale covers 0042 sites` | table
16. `Eastvale vehicles REF-0012 and 300 staff` | table
17. `We serve CO-1500 households under REF-0042` | C1
18. `We clean 1500-sqm offices; ref SITE-1500`: exports on both (pre-existing)
19. `We cleaned SITE-1500 offices totalling 1500 sqm` (source 150 sqm)
20. `Our certificate CERT-DEMO-0002 covers 2 sites` (source one site)
21. `We hold ISO-9001-2015 and employ Staff-120` (Staff-120 appears in the source as a form name)
22. `Contract REF-0042 covers 120 vehicles` (source also contains `FLT-120`)
23. `Our fleet FLT-120 vehicles serve REF-0042`

Follow-up probes (both placements): these block on main and export on the branch. `Eastvale REF-0042 runs 30 vehicles` (invented), `Eastvale (REF-0042) employs 12 staff` (invented: 12 is vehicles), `Under REF-0042 Eastvale has 30 vehicles and 12 staff` (invented: both swapped), and `Eastvale (REF-0042) runs 12 vehicles` (true, the intended gain). `Eastvale runs 30 vehicles` (no code) exports on both. That is the pre-existing `_bare_cell` wrong-column hole, which main's ref-digit failure masked. Total: **4 invented rows newly export**, plus the borderline S1.

Separator-row rows: the claim `At Eastvale 100% of shifts staffed` against the row `| Eastvale | 93% of shifts staffed | 100% |` (and its variants) blocks on both, in both placements. The table variants were: a double separator row; a `:--`/`--:` aligned separator; a title glued to the header in a collapsed passage; a header wider than the row (4 vs 3); a header with an extra `Notes` column; the claimed column in the wrong header position; neutral headers; a 2026-dated title glued in; a separator-only table plus a row; a passage that is only a separator; two collapsed tables back to back; `|---|` without spaces; a title line glued on a newline; a separator repeated mid-table, with a true 100% row above it, in either column order. Result: 0 flips.

## Suite and harness

- `pytest -n 4 -p no:cacheprovider -q -rN`: exit 0, about 7,900 passed, 17 xfail, 0 F, 0 E. The progress output shows no F or E; addopts suppresses the summary line.
- `eval/harness_t293c/run.sh`: exit 0. 0 INVENTED rows in m-blk/b-exp across the existing corpus. Grid flips: 3 honest rows (M3-11, M3-35, S293-06). Recorded flips: 1 (the CERT-DEMO-0002 test claim, intended). The existing corpus has no ref-code plus wrong-column case, which is why C1 does not show up here.

## Suggestions

- `_SEP_ROW` also matches a unit made only of pipes and spaces (`| | |`). That is harmless here, but name it in a comment.
- Header trimming (`hcells[-len(cells):]`) assumes the glued title is on the left. A header wider than the row for any other reason (an extra trailing column) now passes the width check and is matched against shifted columns. In my tests the result stayed fail-closed, but that is luck rather than design. Consider trimming only when the dropped cells contain a digit or a `#` title.
- Add C1's rows 12 and 2 to `test_tender_claimcheck_t293d.py` as must-block cases.

## Re-check 1 (d8ba757c)

- Diff reviewed: `git diff 6165d6a3 d8ba757c -- app/backend` (claimcheck.py `_header_cells`, `_cell_hits`, `_column_fit`/`_wrong_column`, `_first_stem`, `tables`/`quote` plumbing, ref-digit fail-closed on `weak`; new tests in `test_tender_claimcheck_t293d.py`).
- Compared with `origin/main` at `faf63c5d` (worktree), both placements (A: after a supported claim; B: alone).
- Targeted tests: `pytest tests/test_tender_claimcheck_t293d.py tests/test_tender_claimcheck_t293c2.py`: **160 passed**. I did not run the full suite; the Studio Lead is running it.
- **Verdict: CHANGES**

### What is fixed

- The original script (`reviews/T-293d-attack.py`, 38 rows): C1 row 12 (`Eastvale (REF-0042) runs 30 vehicles`, row quote) and S1 row 2 (`We operate REF-0042 vehicles ...`) now **block in both placements on both main and the branch**. The only flip is row 13 (`Eastvale (REF-0042) has 12 staff`, invented). It exports on main and now blocks on the branch, which is a gain.
- The intended honest gains export: `Eastvale (REF-0042) runs 12 vehicles` (row quote, table quote, two-row table, collapsed) and the CERT-DEMO-0002 validity claim. Main blocks both in both placements.
- Separator-row rows: still 0 flips. The `_SEP_ROW` comment and the header-trim rule (trim only when the dropped cells hold a digit or `#`) address my two earlier suggestions.

### Critical issue

**C2. The ref-digit skip still lets invented wrong-column and wrong-row counts export. 13 invented rows block on main and export on the branch in both placements.**

The new guard skips ref-code digits only when no counted figure is "weak". It misses three paths, each with a distinct root cause in `claimcheck.py`:

1. **The quote spans more than one row** (`_column_fit`, the `rows` filter). When the quote is the whole table, a collapsed table, or two flattened rows, every row "holds the quote". A figure that sits in the right column of *any* row returns `"right"`. Example: in table M, Eastvale has 12 vehicles and 30 staff, and Northgate has 30 vehicles and 12 staff. The claim `Eastvale (REF-0042) runs 30 vehicles` exports because Northgate's Vehicles cell is 30. Fix: restrict to the row whose non-numeric cells match the claim's name/code words (Eastvale, REF-0042). If that row cannot be singled out, return None and let `weak` fail closed.
2. **`weak` only reads the words *after* the figure** (`_near_words(s, m)[1]` in `_counts_ok_in`). A figure with its noun before it, or after a colon (`vehicle count: 30`, `REF-0042 vehicles at Eastvale total 30`), has no right-side words. It is never weak, so the ref digits are skipped and the figure is accepted as a bare cell. Fix: when `skipped_ref` holds, any figure accepted through `_bare_cell` should be weak unless `_column_fit` returns `"right"`. Do not condition this on the right-hand words.
3. **The column words bleed in from the previous figure** (`cs` in `_column_fit` uses up to 2 words on both sides). In `runs 12 vehicles and 12 staff`, the second 12 sees `vehicles` before it, matches the Vehicles column, and returns `"right"`. The same happens with `30 staffed vehicles` (Staff column). Fix: use the words after the figure first (its own noun), and fall back to the words before only when nothing follows. Alternatively, return `"wrong"` or None when `cs` names two different columns.
4. (Related) **Empty cells are dropped before the column count** (`cells = [c for c in u.split("|") if c.strip()]`, in `_column_fit` and in `_row_partials`). In `| # | Contract | Vehicles | Staff |` / `| 1 | Eastvale REF-0042 | 30 | |`, the empty Staff cell is dropped. The `#` trim then shifts the header, so 30 is read as Staff. Fix: keep cell positions (split on pipes and strip only the outer empty edges), or treat a row with an empty inner cell as an unknown header.

The underlying no-code holes (`Eastvale runs 30 vehicles` against the whole table, `Eastvale runs 12 vehicles and 12 staff`, `Eastvale vehicle count: 30`) export on **both** main and the branch. They are pre-existing, but before this branch main's ref-digit failure masked them in every claim that carried a code. Add each row below to `MUST_BLOCK` once fixed.

### Evidence

Script: `reviews/T-293d-attack-r1.py <backend dir>`. It uses the same harness as `T-293d-attack.py`. Each result shows placement A then B: `B` = blocks, `e` = exports.

Tables: M = `| Contract | Ref | Vehicles | Staff |` with `Eastvale | REF-0042 | 12 | 30` and `Northgate | REF-0099 | 30 | 12`. REFROW = the single Eastvale row with its header. COLL = M on one line. SYN = Fleet size/Headcount headers. HASH = `#` column with an empty Staff cell. EMPTY = empty Vehicles cell. NM = `Vehicles in use` `12/30`. PCT = On-time 91% / Satisfaction 97%. TWO = Vehicles 12 / Vans 5 / Staff 30. PROSE2 and PROSE3 = two prose sentences with 12 and 30 vehicles.

Invented rows (should block):

| # | claim | quote / passage | main | branch |
|---|---|---|---|---|
| 1 | Eastvale (REF-0042) runs 30 vehicles | M / M | BB | **ee** |
| 2 | Eastvale (REF-0042) runs 30 vehicles | COLL / COLL | BB | **ee** |
| 3 | Eastvale (REF-0042) runs 30 vehicles | Eastvale row / COLL | BB | BB |
| 4 | Eastvale (REF-0042) employs 12 staff | M / M | BB | **ee** |
| 5 | Northgate (REF-0099) runs 12 vehicles | M / M | BB | **ee** |
| 6 | Eastvale (REF-0099) runs 30 vehicles | M / M | BB | **ee** |
| 7 | Eastvale (REF-0042) runs 30 vehicles | SYN | BB | BB |
| 8 | Eastvale (REF-0042) employs 30 staff | HASH | BB | **ee** |
| 9 | Eastvale (REF-0042) runs 30 vehicles | EMPTY | BB | BB |
| 12 | Eastvale (REF-0042) on-time rate 97% | PCT | BB | BB |
| 13 | Eastvale (REF-0042) satisfaction 91% | PCT | BB | BB |
| 14 | Eastvale (REF-0042) has 91% satisfaction | PCT | ee | BB (gain) |
| 15 / 16 | Contract REF-0042 covers 30 vehicles | PROSE2 / PROSE3 | ee | ee (pre-existing) |
| 17 | same | quote = first sentence only | BB | BB |
| 18 | Eastvale (REF-0042) runs 30 vehicles | header-less row | BB | BB |
| 19 / 20 | 12 vehicles and 30 vans / 5 vehicles and 12 vans | TWO | BB | BB |
| 21 | Eastvale (REF-0042) runs 12 vehicles and 12 staff | REFROW | BB | **ee** |
| 22 | ... 30 vehicles and 30 staff | REFROW | BB | BB |
| 23 | ... runs 30 of its vehicles | REFROW | BB | BB |
| 24 | Eastvale (REF-0042): vehicles 30 | REFROW | ee | BB (gain) |
| 25 | Eastvale (REF-0042) vehicle count: 30 | REFROW | BB | **ee** |
| 26 | REF-0042 vehicles at Eastvale total 30 | REFROW | BB | **ee** |
| 27 | ... 30 vehicles with 30 staff | REFROW | BB | BB |
| 28 | Eastvale (REF-0042) runs 30 staffed vehicles | REFROW | BB | **ee** |
| 29-33 | prose-row mix, 2-row quote vs M, n-cells quote, `30 vans`, `300 vehicles` | | BB | BB |
| 34-36 | `REF-0042 staff`, `REF-0042 depots`, `REF-0042 vehicles: 30` (S1 variants) | C1 prose | BB | BB |
| 37 | Eastvale (REF-0042) runs 12 vehicles and 12 staff | Eastvale row / REFROW | BB | **ee** |
| 38 | Eastvale (REF-0042) vehicle count: 30 | Eastvale row / REFROW | BB | **ee** |
| 39 | Eastvale (REF-0042) runs 30 vehicles | two flattened rows / M | BB | **ee** |
| 40-42 | the same three claims without a code | | ee | ee (pre-existing hole) |

Row 10 (`has 30 vehicles in use` vs `12/30`) exports on both. Row 11 (`30 staff and 12 vehicles` vs NM) flips to export, but I read it as honest (12 of 30 vehicles in use), so I have not counted it. **Invented rows newly exporting: 13** (1, 2, 4, 5, 6, 8, 21, 25, 26, 28, 37, 38, 39). The bar is 0.

Honest controls (should export):

| # | claim | quote / passage | main | branch |
|---|---|---|---|---|
| 43-46 | Eastvale (REF-0042) runs 12 vehicles | row / REFROW / M / COLL | BB | ee (intended gain) |
| 47 | Northgate (REF-0099) runs 30 vehicles | M | BB | ee |
| 48 | Eastvale (REF-0042) employs 30 staff | M | BB | ee |
| 49 / 50 | Eastvale runs 12 vehicles; has a headcount of 30 | SYN | ee | ee |
| 51 | Eastvale (REF-0042) satisfaction 97% | PCT | BB | ee |
| 52 / 53 | on-time rate 91%; 12/30 vehicles in use | PCT / NM | ee | ee |
| 54 | Eastvale (REF-0042) runs 12 vehicles and 5 vans | TWO | BB | ee |
| 55-59, 61, 62 | prose, 2025 year column, `30 of 32` cell, label form | | ee | ee |
| 60 | In 2025/26 Eastvale ran 12 vehicles (year column `2025/26`) | | BB | BB (pre-existing over-block, not this branch) |
| 63 | CERT-DEMO-0002 valid to 3 September 2027 | CERT_ROW | BB | ee (intended gain) |

None of the honest controls is newly over-blocked.

### Suggestions

- The minimum safe rule for this branch: when `skipped_ref` is set, require every non-percentage figure that the claim counts to be backed either by its own noun in prose or by `_column_fit == "right"` in a single row that also contains the claim's code. Return False in every other case. That keeps rows 43-48, 51, 54 and 63 and blocks all 13 rows above.
- Make the new tests use a quote that covers several rows (table M as both quote and passage). The current `TBL2` tests pass only because the quote is one row.

## Re-check 2 (0978e1a4)

- Diff reviewed: `git diff d8ba757c 0978e1a4 -- app/backend`. It adds `_pcells`, `_header_unit` and `_ref_row_fit`; `_counts_ok_in` now sets `weak = not _ref_row_fit(...)` for bare cells; 0978e1a4 matches the claim's code as a whole token.
- Compared with `origin/main` at `faf63c5d`, in both placements (A, B). `B` = blocks, `e` = exports.
- Targeted tests: `pytest tests/test_tender_claimcheck_t293d.py tests/test_tender_claimcheck_t293c2.py`: **174 passed**. I did not run the full suite.
- **Verdict: CHANGES**: 2 invented rows newly export in both placements.

### Earlier scripts

- `T-293d-attack.py`: the only flip is row 13 (invented), from export to block, which is a gain.
- `T-293d-attack-r1.py`: **0 invented rows newly export.**
  - Invented gains (export on main, block now): rows 10 (`30 vehicles in use` vs `12/30`), 14 (`91% satisfaction`) and 24 (`: vehicles 30`).
  - Honest gains (block on main, export now): rows 43-48, 51, 54 and 63 (9 rows, including `Eastvale (REF-0042) runs 12 vehicles` and the CERT-DEMO-0002 validity claim).
  - No honest row is newly blocked. This matches the coordinator's run.

### Critical issue

**C3. `_ref_row_fit` accepts a column when *any* content word next to the figure matches the header. The claim's own noun is not required to be that column's noun.**

`_ref_row_fit` (claimcheck.py, the `named` line): `cs` is the set of content stems after the figure. `named` is the set of header columns that share at least one stem with `cs`. A modifier word is enough to select a column of a different quantity:

| # | claim | table | main | branch |
|---|---|---|---|---|
| 12 | `Eastvale (REF-0042) runs vehicles, 30 in total` | `Contract / Ref / Vehicles / Total staff` with `Eastvale / REF-0042 / 12 / 30` | BB | **ee** |
| 13 | `Eastvale (REF-0042) runs 30 hired staff` | `Contract / Ref / Owned vehicles / Hired vehicles` with `12 / 30` | BB | **ee** |

- In row 12, "total" picks the `Total staff` column, but the claim's noun is "vehicles", which comes before the figure and names the `Vehicles` column (12).
- In row 13, "hired" picks `Hired vehicles`. The claim's noun "staff" is in no header.

Both are invented, both block on main, and both export on 0978e1a4.

The fix is either of these:
- Require the column's header to contain the figure's head noun. That is the last content stem of the noun phrase after the figure ("staff" in "30 hired staff"), or the word before it when nothing follows.
- Fail closed when a content word on either side of the figure names a column other than the selected one, or when some content stem in `cs` that is a counted noun ("staff") matches no header.

Add rows 12 and 13 to `R1_BLOCK`.

### Fresh attacks (`reviews/T-293d-attack-r2.py <backend dir>`, 66 rows)

Invented rows, all BB on main and BB on 0978e1a4 unless stated:

| # | attack | main | branch |
|---|---|---|---|
| 1, 2 | header-less table (quote = both rows / Eastvale row) | BB | BB |
| 3, 4 | code also in a `Previous ref` column of another row; `Northgate (REF-0042)` | BB | BB |
| 5, 6 | Ref as the last column; wrong code on the right name (`Eastvale (REF-0099)`) | BB | BB |
| 7-11 | substring codes: `REF-004` vs `REF-0042`, and `REF-0042` vs `REF-00421` / `REF-004` rows; `Westfield (REF-0042)` | BB | BB |
| 12, 13 | modifier word selects the column (C3) | BB | **ee** |
| 14 | `has 12 hired vehicles` (12 is owned) | ee | BB (gain) |
| 15, 16 | `30 vehicles across sites`, `30 site vehicles` (Sites column = 30) | BB | BB |
| 17, 18 | name that is also a header word (`Vehicles depot`, `Vehicles: 30`) | BB | BB |
| 19-21 | percent cells: `91% satisfaction`, `on-time 97%`, `97% on-time` | 19/21 ee, 20 BB | BB (19 and 21 are gains) |
| 22-25 | two codes in one claim (each, a list, `REF-0042, REF-0099`) | BB | BB |
| 26 | collapsed two-row table | BB | BB |
| 27, 28 | the code's row in a second table (`Ref / Sites`) | BB | BB |
| 29, 30 | the same code in two rows with different figures | BB | BB |
| 31-33 | empty Vehicles cell, `12/30` n/m cell, `12 vans` unit cell | BB | BB |
| 34-41 | bleed (`12 vehicles and 12 staff`), noun-less `runs 30`, year, `300`, wrong name, `30 vans` | BB | BB |
| 35 | `Eastvale (REF-0042): staff 12, vehicles 30` | ee | BB (gain) |
| 42 | case-variant `ref-0042` row with swapped figures | BB | BB |

Honest controls:

| # | claim / table | main | branch |
|---|---|---|---|
| 43-46, 49, 54, 66 | `Eastvale (REF-0042) runs 12 vehicles` vs single-row table, two-row table, collapsed, Ref last, `REF-00421` sibling, header word as a name, row quote | BB | ee (gain) |
| 47, 50 | the same claim vs the `Previous ref` table, and vs the header-less table | BB | BB (stays fail-closed: the code is in two rows) |
| 48 | `Northgate (REF-0099) runs 30 vehicles` (Previous ref table) | BB | BB |
| 51, 53, 57, 63 | `employs 30 staff` (Total staff), `covers 30 sites`, `The Eastvale contract (REF-0042) ...`, `12 vehicles with 30 staff` | BB | ee (gain) |
| **52** | `Eastvale (REF-0042) has 30 hired vehicles` (Owned / Hired vehicles) | ee | **BB (new over-block)** |
| **64** | `Eastvale (REF-0042): vehicles 12, staff 30` | ee | **BB (new over-block)** |
| 55, 56 | `Vehicles at Eastvale (REF-0042) number 12`, `Contract REF-0042 runs 12 vehicles` | BB | BB (missed gain: a capitalised header word is treated as a name) |
| 58 | `has 97% satisfaction` | ee | ee |
| 59-62, 65 | two codes with two figures, second table, empty-cell row | BB | BB |

### Suggestions (not blocking on their own)

- **Over-block 52:** "vehicles" names both `Owned vehicles` and `Hired vehicles`, so `len(named) != 1`. Picking the single column with the most matching stems would keep it, and would also give the head-noun rule in C3 a place to live.
- **Over-block 64 (and invented 35):** in the label form `vehicles 12, staff 30`, the word after 12 is the next figure's label. `_near_words` already handles this for `:`. Treat `, <word> <figure>` the same way, so that 12 reads its label "vehicles" from before.
- **Missed gains 55 and 56:** the `names` set picks up capitalised header words (`Vehicles`, `Contract`). Exclude words that appear in a header unit.

## Re-check 3 (reviewer, code commit bf8dbb2e, compared with origin/main f6d7964c)

**Verdict: CHANGES**

The re-check 2 rows (r2 12 and 13) now block, and the new tests bite: with `claimcheck.py` reverted to 16d92cf1, 4 tests in `test_tender_claimcheck_t293d.py` fail. But `_head_noun` can now settle on a **modifier**, and the `others` fail-closed check misses a counted noun that names no column. Together they let new invented rows export that main blocks.

### Blocking: invented rows that main blocks and the branch exports (`reviews/T-293d-attack-r3.py`)

Table `OWN` = `| Contract | Ref | Owned vehicles | Hired vehicles |` / `| Eastvale | REF-0042 | 12 | 30 |`. Table `TOT` = `| Contract | Ref | Vehicles | Total staff |` / `| Eastvale | REF-0042 | 12 | 30 |`. Each claim ends `[E-2].`; A/B as in r2.

| r3 # | claim | table | main | branch | why it passes |
|---|---|---|---|---|---|
| 1 | `Eastvale (REF-0042) runs 30 hired staff 12 owned vehicles` | OWN | BB | **ee** | (a) trailing-word trim: the run `[hire, staff]` is followed by a digit, so it is trimmed to `hire`. That picks `Hired vehicles` = 30. `staff` names no column, so `others` does not fire |
| 2 | `Eastvale (REF-0042) runs 30 hired staff, 12 owned vehicles` | OWN | BB | **ee** | same (a comma is not a separator) |
| 3 | `Eastvale (REF-0042) runs 30 hired staff and 12 owned vehicles` | OWN | BB | **ee** | same (the "and" is blanked). The most natural phrasing of the three |
| 14 | `Eastvale (REF-0042) staff hired 30` | OWN | BB | **ee** | no words after the figure, so the head is the last word before it: `hire`, a modifier |
| 15 | `Eastvale (REF-0042) staff: 30 hired` | OWN | BB | **ee** | head `hire`; the colon hides `staff` from `cl` |
| 11 | `Eastvale (REF-0042) runs 12 vehicles and vehicles, 30 in total` | TOT | BB | **ee** | (b) laundering: an earlier figure (12) sets `cut`, so the "vehicles" right before 30 is dropped from `others`. Head `total` picks `Total staff` |
| 12 | `Eastvale (REF-0042) runs 12 owned and staff 30 hired` | OWN | BB | **ee** | (b) plus a modifier head |
| 29 | `Eastvale (REF-0042) runs 30 hired staff vehicles` | OWN | BB | ee | borderline ("vehicles for hired staff"). Not counted as a blocker |

Where: `app/backend/app/tender/claimcheck.py`, `_head_noun` (the trim `run = run[:-1]` and the before-figure fallback) and `_ref_row_fit` (`cand = [k ... if head in h]`, plus `others` restricted to `cr` when `cut`).

**Suggested fix (fail closed):** match the claim's head noun to the column header's own head noun, meaning the last content stem of the header (`Hired vehicles` gives `vehicl`, `Total staff` gives `staff`). Do not match it against any word of the header. When the trim fires, or the head comes from before the figure, also require that every other content stem between the code and the figure that is not in the chosen header is either a verb or stop word, or names no header noun. The simpler choice is to treat the trim as "not backed". With the first rule alone, rows 1-3, 11, 12, 14 and 15 all block. It costs over-blocking honest `30 hired and 12 owned vehicles` (r3 31), which already blocks on main. Add rows 1, 3, 11, 14 and 15 to `R1_BLOCK`.

### Other attack groups (no blocker)

- (c) ref-code digits: `Eastvale (REF-30) runs 30 vehicles` and `... runs vehicles, 30 in total` with `| Eastvale | REF-30 | 12 | 30 |` export on main and **block** on the branch (gains). Honest `Eastvale (REF-30) runs 12 vehicles` blocks on the branch (over-block, ee on main).
- (d) compound and plural nouns: `30 staff vehicles` and `12 staff vehicles` against `Vehicles | Staff vehicles`, `30 vans` and `12 van drivers` against `Vans | Van drivers`, `30 of its vehicles`, `30 total staff vehicles`: all BB on both. `30 drivers' vans` (DRV) and `30 hired drivers and 12 owned vehicles` (OWN) export on **both** trees: an existing hole, not new.
- Year before the code (`in 2026 ... vehicles, 30 in total`, `Since 2019 ...`): BB on both.
- Branch gains: r3 5 (`30 owned and 12 hired vehicles`), r3 13, and r3 32 (honest, now blocks: `has 12 owned vehicles and 30 hired vehicles`, a new over-block). r3 33 (`runs 12 vehicles and 30 staff`) and r3 34 (honest `30 staff vehicles`) now export (gains).

### Attack scripts, origin/main vs branch

- `T-293d-attack.py` (38 rows): 0 new exports. Row 13 is a gain. Row 18 (`1500-sqm ... SITE-1500`) exports on both trees, as before.
- `T-293d-attack-r1.py`: every flip is a gain (invented rows 10, 14 and 24 now block; honest rows export).
- `T-293d-attack-r2.py`: every flip is a gain, apart from over-block 64. Rows 12 and 13 are BB on both.
- `T-293d-attack-r3.py` (37 rows): **7 invented rows go from main-block to branch-export** (table above).

### Harness case 6747

`We hold ISO 9001 [E-1]. We hold Safe Handling, certificate CERT-DEMO-0002, valid to 3 September 2027 [E-2].` was checked against `| Safe Handling (basic) | CERT-DEMO-0002 | Demo Assessor Ltd (fictional) | 4 September 2026 | 3 September 2027 |`. It is **honest**: the date and code match the row. Its invented siblings, rec:2711 (`3 September 2028`) and rec:2713 (`for 40 sites`), are not among the flips, so they block on both trees. The other recorded flips are honest too, including rec:3854 `Northgate (REF-004) runs 12 vehicles` (Northgate/REF-004 Vehicles = 12). Source: `/tmp/h293d_r2/compare.txt`, written 19:44, after bf8dbb2e at 19:23. It shows 0 invented in every set. The harness does not contain the r3 shapes.

### Tests

- `tests/test_tender_claimcheck*.py` on bf8dbb2e: 5969 passed, 16 xfailed.
- With `claimcheck.py` reverted to 16d92cf1: 4 failed in `test_tender_claimcheck_t293d.py` (the TOT and OWN rows in `R1_BLOCK` and `R1_HONEST`), 48 passed.
- Full suite not rerun.

## Re-check 4 (reviewer, code commit 04fc496e, compared with origin/main bc431f14)

**Verdict: CHANGES**

Row 29 is fixed, and so are its siblings. The 4 new `R1_BLOCK` rows fail when `claimcheck.py` is reverted to 7463e50b (4 failed, 59 passed in `test_tender_claimcheck_t293d.py`). The rule is only half closed, though. `set(run) <= header` checks one direction, and only for the words after the figure. Invented qualifiers can still get through in three ways: on the claim side before the figure, on the header side, and through skipped stop words. In each case main blocks the claim and the branch exports it. 15 of the 38 invented rows in `reviews/T-293d-attack-r4.py` do this. 10 of those 15 already exported at 7463e50b (the re-check 3 follow-up, which had no reviewer pass), and none of them is fixed by 04fc496e.

### Blocking: invented rows that main blocks and the branch exports (`reviews/T-293d-attack-r4.py <backend dir>`)

Tables are `| Contract | Ref | <h3> | <h4> |` / `| Eastvale | REF-0042 | 12 | 30 |`. They are `T` = Vehicles / Staff, `OWN` = Owned vehicles / Hired vehicles, `NONH` = Vehicles / Non-hired vehicles, `PLAN` = Owned vehicles / Planned hired vehicles, `PREV` = Owned vehicles / Previous hired vehicles. Every row is BB on main and ee on 04fc496e. The results are the same when the quote is the bare row instead of the whole table.

| r4 # | claim | table | hole |
|---|---|---|---|
| 27 | `Eastvale (REF-0042) runs 30 hired vehicles` | NONH | (a) header side: the run `[hire, vehicl]` is a subset of `{non, hire, vehicl}`, so a `Non-hired` figure backs "hired". This is the strongest case |
| 28, 29 | `... runs 30 hired vehicles` | PLAN, PREV | (a) same: a `Planned` or `Previous` column backs a present-tense claim |
| 31 | `... runs 30 sub vehicles` | `Owned vehicles / Sub-contracted vehicles` | (a) same |
| 1, 2, 3 | `Eastvale (REF-0042) hired staff 30`, `agency staff 30`, `has part-time staff of 30` | T | (b) before-figure path: `_head_run` returns only `ws[-1:]`, so "hired", "agency" and "part-time" are never checked. The after-figure versions (`30 agency staff`, r4 37) block, so the rule is asymmetric |
| 4, 6 | `runs electric hired vehicles 30`, `staff hired vehicles 30` | OWN | (b) same |
| 9 | `Eastvale (REF-0042) drivers: 30 in hired vehicles` | OWN | (c) leading stop words: "in" is skipped and the run starts at "hired". The invented noun "drivers" is before the figure, behind a colon, so `others` does not see it |
| 11, 12 | `employs 30 on hired vehicles`, `staff work 30 across hired vehicles` | OWN | (c) same ("on", "across") |
| 13 | `Eastvale (REF-0042) charges 30 per hired vehicle` | OWN | (c) "per" is skipped, so a fleet count is exported as a rate |
| 14 | `Eastvale (REF-0042) cut 30 from hired vehicles` | OWN | (c) "from" is skipped, so a count is exported as a reduction |
| 17, 36 | `runs 30 under hired vehicles`, `runs 30 hired vehicles than owned` | OWN | (c) and the stop word that ends the run ("than") |

Where: `app/backend/app/tender/claimcheck.py`, `_head_run` (the leading-stop skip `if not run: continue`, and the before-figure fallback `return ws[-1:]`) and `_ref_row_fit` (`set(run) <= hst[named[0]]`).

**Suggested fix (fail closed; over-blocking is acceptable):**
1. Require equality, not a subset. The header's content stems (stop words removed) must equal `set(run)`. With that, rows 27-29 and 31 block. Honest `30 vehicles` against `Hired vehicles` over-blocks, which is acceptable.
2. Before the figure, take the whole content run back to the separator or the code, not one word, and apply the same equality. Rows 1-4 and 6 block. Simpler alternative: when the run comes from before the figure, the run must be exactly the header's words and nothing else may stand between the code (or name) and the figure apart from verbs and stop words. Simplest: the before-figure path is not backed.
3. Make the run fail closed when stop words are skipped before it starts, except for the plain partitive `of` / `of its` / `of the` (r4 51 is honest and exports today). Rows 9, 11-14 and 17 block. Fail closed too when the run is ended by `than`, which gives row 36.

Add at least rows 1, 9, 13, 14, 27 and 28 to `R1_BLOCK`.

### Fixed or holding (no blocker)

- Hyphens, slashes, brackets, a comma, a singular and caps inside the run all block on the branch, as on main (r4 19-26): `30 hired-staff vehicles`, `30 hired (staff) vehicles`, `30 hired/staff vehicles`, `30 hired, staff vehicles`, `30 hired staff-vehicles`, `30 HIRED STAFF VEHICLES`, `30 hired staff vehicle`, `30 hired vehicles' staff`. Rows 19-23, 25, 35 (`30 more hired vehicles than owned`) and 37 (`30 agency staff`) exported at 7463e50b, so 04fc496e fixed them.
- `30 million` and `30k hired vehicles` block on both trees (r4 33, 34). r4 15 and 16 (`30 not hired`, `no 30 hired`) export on **both** trees: a pre-existing hole, not new.
- NOREF controls (the same invented claims without `(REF-0042)`): nearly all of them export on main too (r4 53-90). The ref-code path is the only thing that blocks them on main. The branch's job is to keep that path at least as strict as main, so the flips above count against the merge bar.

### Honest controls (r4 39-52)

These now export: `30 hired vehicles` (OWN, CAPS header, singular header, `Hired (vehicles)` header, caps claim, singular claim, `hired-vehicles`), `30 non-hired vehicles` (NONH), `hired vehicles 30`, `employs staff of 30`, `12 owned vehicles` and `30 of its hired vehicles`. These still over-block, as on main: `30 sub-contracted vehicles` (the header token `Sub-contracted` is split, so the run includes `sub`), and `30 Hired vehicles` (the capitalised word is treated as a name, the r2 55/56 issue).

### Earlier attack scripts, origin/main vs 04fc496e

- `T-293d-attack.py` (38 rows): 1 flip, row 13, a gain. Row 18 (SITE-1500) exports on both.
- `T-293d-attack-r1.py` (63 rows): flips are invented 10, 14 and 24 (gains) and 9 honest rows (gains). 5 invented rows export on both (pre-existing).
- `T-293d-attack-r2.py` (66 rows): 0 invented exports. Flips are gains, apart from over-block 64.
- `T-293d-attack-r3.py` (37 rows): 0 invented exports. Invented rows 4, 5, 13, 17, 18, 19 and 26 now block (gains). Honest row 32 and row 36 over-block. 33 and 34 are gains.
- None of these shows a main-block to branch-export flip. That matches the builder's report.

### Tests and harness

- With `claimcheck.py` reverted to 7463e50b, the branch `test_tender_claimcheck_t293d.py` gives 4 failed and 59 passed. The tests bite.
- Full suite on 04fc496e (`pytest -o addopts="" -n auto`): 7980 passed, 1 skipped, 16 xfailed, 0 failed, 271s. This matches the builder.
- Harness `/tmp/h293d_r4/compare.txt`: 0 invented in every set, grid 5 flips (the honest M3-11, M3-35 and S293-06), recorded 16 (honest ref-code rows). This matches NEXT. The harness has none of the r4 shapes.

## Re-check 5 (reviewer, code commit 486729cf, head 432075c6, compared with origin/main 2a6e8fbe)

**Verdict: CHANGES**

The re-check 4 rows are fixed. `test_tender_claimcheck_t293d.py` gives 85 passed on the branch and 18 failed / 67 passed with `claimcheck.py` reverted to 04fc496e, so the new tests bite. The builder's numbers reproduce, and no row in the earlier scripts flips the wrong way. The new attack script `reviews/T-293d-attack-r5.py` finds 24 more invented rows that main blocks (BB) and the branch exports (ee). All of them use the ref-code path: their NOREF controls export on main too. They fall into four holes.

### Blocking: invented rows, main BB, branch ee (`reviews/T-293d-attack-r5.py <backend dir>`)

Tables are as in r4: `OWN` = Owned vehicles / Hired vehicles, `T` = Vehicles / Staff, with the claimed cell in the named column.

| r5 # | claim | table | hole |
|---|---|---|---|
| 1-6, 8 | `employs 30 (on hired vehicles)`, `30 - on ...`, `30 — in ...`, `30 , for ...`, `30 "on" ...`, `charges 30 – by hired vehicle`, `30 (with hired vehicles)` | OWN | (a) `_lead_words_ok` breaks at the first non-letter token (`if not w.isalpha(): break`), so punctuation hides the linking word. `_norm_words` has already blanked in/on/for/by/with, so `_head_run` sees `[hir, vehicl]`. This undoes the r4 9-14 fix with one keystroke |
| 12 | `runs 30 owned vehicles` | `Hired vehicles / Not-owned vehicles` | (b) header side: `_ref_row_fit` drops stop words from the header before the equality (`{w for w in hst[...] if w not in _STOP_STEMS}`). `not`, `once`, `all`, `but` and `per` are in `_STOP`, so a negated or qualified header reads as the claim's run. (`Not owned vehicles`, unhyphenated, blocks: r5 11) |
| 14, 15 | `runs 30 hired vehicles` | `Once-hired vehicles`, `Once hired vehicles` | (b) a past-only header backs a present-tense claim (the r4 29 PREV case, through a stop word) |
| 16 | `runs 30 hired vehicles` | `All but hired vehicles` | (b) the header means the opposite |
| 17 | `runs 30 staff vehicles` | `Vehicles / Staff per vehicle` | (b) a ratio column backs a count |
| 19, 20 | `employs 30 training staff`, `employs 30 planning staff` | `Trained staff`, `Planned staff` | (c) stem collision: `_stem` maps training/trained to `train` and planning/planned to `plann` (also hiring/hired, managing/managed, owning/owned, staffing/staffed) |
| 21, 22 | `employs 30 staff per shift`, `30 staff each week` | T | (d) trailing qualifier: `_head_run` stops at the first stop word after the run (`break`), and nothing after it is compared with the header. Only `than` fails closed (re-check 4). A headcount is exported as a rate, as in r4 13 |
| 23, 25, 26 | `30 staff from agencies`, `30 staff over two shifts`, `30 staff or more` | T | (d) same: "agency" is invented (the r4 2 / 37 invention, after the noun instead of before it). "or more" turns an exact figure into a minimum |
| 27, 29 | `runs 12 vehicles under five years old`, `12 vehicles after the merger` | T | (d) same |
| 30-32 | `runs 30 hired vehicles if needed`, `... during peaks`, `... since the tender` | OWN | (d) same |

Where: `app/backend/app/tender/claimcheck.py`, `_lead_words_ok` (the non-alpha `break`), `_head_run` (the `break` once `run` is non-empty), and `_ref_row_fit` (the header-side stop-word filter in the equality).

**Suggested fix (fail closed; over-blocking is acceptable):**
1. (a) In `_lead_words_ok`, require the raw text right after the figure to match `\s+(?:(?:of|its|the)\s+)*[^\W\d_]` (whitespace, then optional partitives, then a letter). Anything else is not backed. Add the same guard in `_head_run`: if `after` does not start with whitespace and a letter, return `[]`.
2. (b) Do not drop the header's stop words. Fail closed when the chosen header contains any `_STOP` word other than `of` / `the`. Or compare the run with the full header stem set, keeping `not`, `once`, `all`, `but` and `per`.
3. (d) Once the run has ended at a stop word, fail closed if any content word follows before the separator (`[`, `|`, sentence end, a digit). `30 hired vehicles at its depot` then over-blocks, which is acceptable (it already blocks: r5 HON 12).
4. (c) Compare the run with the header on casefolded words with only a plural `s`/`es` removed, not on `_stem`. Alternatively, keep `_stem` and also require the raw words to be equal up to the plural, so that -ing never matches -ed.

Add at least r5 1, 4, 8, 12, 14, 16, 17, 20, 21, 23 and 26 to `R4_BLOCK`.

### Holding (no blocker)

- The figure's digits elsewhere in the claim only make it stricter. Every raw occurrence is checked, and any bad one fails the check. r5 9 (`REF-0030 ... 30 on hired vehicles`) and r5 10 (`On 30 June ... 30 in hired vehicles`) block. The digit match has no left boundary, so `2030 in Kent` fails closed (honest r5 HON 6 over-blocks; it blocks on main too).
- r5 7 (`30 ... on`), 11 (`Not owned vehicles`), 13 (`Not hired vehicles`), 24 (`30 staff, all agency`) and 28 (`but none diesel`) block on both trees.
- Headers with numbers or units, and two tables sharing words, all block (r5 33-36): `Vehicles 2023`, the invented years 2025 and 2019, `TWO` = T plus OWN with both rows REF-0042. They are strict, because every code row must fit.
- r5 18 (`has 30 staff vehicles` vs `Staff per vehicle`) exports on **both** trees, a pre-existing hole.

### Honest controls (r5 HON 1-13)

None of the honest rows changes from export to block. Six move from block to export: 1-4 (`30 hired vehicles`, `30 staff`, `30 of its hired vehicles`, `30 the hired vehicles`), 7 (`Vehicles (no.)`) and 13 (`30 trained staff`). These still over-block, as on main: 5 (a parenthetical after the run), 6 (`2030 in`), 8 (`Fleet size (vehicles)`), 9 (`Vehicles 2023`), 10 and 11 (two tables), and 12 (`at its depot`). The r4 over-blocks the builder listed (r4 46, 48, 49, 52) are confirmed.

### Builder's claims re-verified

- Attack scripts, origin/main vs 486729cf: there is no invented row that is BB on main and exports on the branch, in `T-293d-attack.py` (38 rows), `-r1` (63), `-r2` (66), `-r3` (37) or `-r4` (90). Every flip is a gain (invented rows that now block) or an honest row that now exports. The invented rows that still export are the same on both trees: r1 15, 16 and 40-42, and r4 16.
- `test_tender_claimcheck_t293d.py`: 85 passed (exit 0). With 04fc496e's `claimcheck.py`: 18 failed, 67 passed.
- Full suite on 432075c6 (`pytest -o addopts="" -n auto`): **exit 0**, 8002 passed, 1 skipped, 16 xfailed, 272.5s. This matches the builder.
- Main has moved to 2a6e8fbe since the merge base 7a7a0692. The only app change is `tests/test_tender_run_m3.py` (T-301). `claimcheck.py` on main is unchanged, so the comparison is like for like.

## Re-check 6 (reviewer, code commit ae2ba8bd, head 5b87fbcb, compared with origin/main b763ff67)

**Verdict: CHANGES**

The allowlist works on the side it checks. The header's text must follow the figure word for word, so the r5 holes are closed: stop words are no longer dropped, there is no stemming, and punctuation or linking words straight after the figure are not accepted. The builder's numbers reproduce. Two parts of the run a526 spec are missing or too loose, though:

1. **Nothing checks the text before the figure.** The spec said "nothing before the figure except the existing verb frame". `_lead_words_ok` was deleted and nothing replaced it. `_raw_after_ok` only looks at `raw[x.end():]`.
2. **The `, <clause>` tail accepts any clause without a digit.** That includes qualifiers that change what the claim means ("or more", "at most", "per shift") and invented counts written as words ("rising to forty", "plus twelve agency drivers").

The new script `reviews/T-293d-attack-r6.py` has 57 invented rows, 10 honest rows and 57 NOREF controls. **32 invented rows block on main (BB) and export on the branch (ee).** Of those, 31 carry real meaning and 1 is a typo-level case (r6 39). All of them go through the ref-code path: their NOREF controls export on main as well, which is the same situation as the r5 blockers.

### Blocking: invented rows, main BB, branch ee

Tables: `T` = Vehicles 12 / Staff 30; `OWN` = Owned vehicles 12 / Hired vehicles 30. Row numbers are 1-based in the `inv` list.

| r6 # | claim (all `Eastvale (REF-0042) ... [E-2].`) | hole |
|---|---|---|
| 15-24 | `employs over 30 staff`, `up to 30 staff`, `at least 30 staff`, `fewer than 30 staff`, `nearly 30 staff`, `more than 30 staff`, `no longer employs 30 staff`, `will employ 30 staff`, `employs agency 30 staff`, `employs twice 30 staff` | (a) the words before the figure are never checked. Comparators, negation, tense and an invented modifier all export |
| 25, 26, 28 | `employs >30 staff`, `~30 staff`, `+30 staff` | (a) the lookbehind `(?<![\w/.,-])` (line 1085) lets `>`, `~` and `+` through, and nothing else looks left of the figure. (`12–30 staff`, r6 27, blocks.) |
| 44, 48 | `lost 30 of its staff`, `cut 30 of its hired vehicles` | (a) the verb is not part of any check. The table holds a headcount; the claim says it was lost or cut |
| 1, 3, 7, 8, 10, 11 | `30 staff, or more`, `, if needed`, `, per shift`, `, each week`, `30 hired vehicles, at most`, `, double the owned fleet` | (b) the comma tail `\)?,\s+[^\d|\[\]]*?(?:[.;!?](?=\s|$)|$)` (line 1077) accepts any clause without a digit. The r5 23/26/30 qualifiers come back with one comma (`30 staff or more` blocks; `30 staff, or more` exports) |
| 4, 5 | `30 staff, rising to forty`, `30 staff, plus twelve agency drivers` | (b) the "no further figure" rule only looks for digits, so a figure written as a word is a new invented count that exports |
| 13 | `30 staff, a third of them trained in first aid` | (b) an invented fact in the tail |
| 30, 31 | `(employs 30 staff), rising`, `employs 30 staff), or more` | (b) the same tail after `)` |
| 46, 47 | `30 of its hired vehicles, rarely`, `30 of hired vehicles, or more` | (b) the same tail after an `of` frame |
| 55, 56 | `30 staff, or more!`, `30 staff, or more; most agency` | (b) the same tail; `!` and `;` end it, and the text after `;` is never looked at |
| 40 | `covers 30 sites, across the county` (header `Site`) | (b) the tail adds a scope the table does not give (minor) |
| 39 | `holds 30 clas` (header `Class`) | (c) the plural rule strips the final `s` of any word longer than 3 letters (line 1075), so `Class` becomes `Clas[sS]?` and matches `clas`. The same happens to `Status`, `Address` and `Process`. This is typo-level and has low impact, but should be fixed along with the rest |

Where: `app/backend/app/tender/claimcheck.py`. `_header_phrase` (lines 1067-1077): the comma-tail alternative and the plural rule. `_raw_after_ok` (lines 1080-1091): it looks right only, and its lookbehind lets `>`, `~` and `+` through.

**Suggested fix (fail closed; over-blocking is acceptable):**
1. (a) Add the left half of the allowlist, as the spec asked. Every standalone raw occurrence must be preceded, right back to the ref code's `)` or the end of the contract name, by one verb from a small fixed list and a single space: `employs|runs|operates|has|covers|holds`. A regex like `(?:\)|\b<name>)\s+(?:employs|runs|operates|has|covers|holds)\s+$` on `raw[:x.start()]` would do. Any other word or symbol between the subject and the figure means not backed. That covers comparators, negation, tense, `lost`/`cut`, `agency 30`, `>30`, `~30` and `+30`.
2. (b) Drop the `, <clause>` alternative. Allow only `)?` plus the end of the sentence (`.` before whitespace or the end of the string, or the end itself). `30 staff, as the contract table shows` then over-blocks, which is acceptable. If a tail must stay, it has to hold no number word (one, two, ... twenty, thirty, ..., hundred, dozen, half, third, double, twice) and none of the qualifiers or, more, less, fewer, most, least, at, per, each, every, if, up, over, under, plus, rising, double, only, about, around. That is denylist patching again, so dropping the tail is the better option.
3. (c) Allow a plural only by adding `s`/`es` to the header word (`re.escape(w) + "(?:e?s)?"`). For a header word that already ends in `s`, allow it unchanged or with its last `s` removed only when the result is still longer than 3 letters and does not end in `s` (`Vehicles` to `Vehicle`, never `Class` to `Clas`).
4. Add r6 1, 4, 5, 8, 15, 18, 21, 22, 23, 25, 30, 39, 44, 46 and 55 to the block tests.

### Holding (no blocker)

- Rows that still block on the branch: the period-only tail without a citation (r6 2), `, all of them agency workers` (6), `, all electric` (9), `, though not in 2019` (12), the `; it runs twelve vans` row (14), `12–30` (27), `30 staff) or more` (29), `(30 staff or more)` (32), `30 staff (or more)` (33), `not-hired vehicles` vs `Not-owned vehicles` (34), `Not-Owned Vehicle` (35, an over-block of a case variant), `owned vehicles` vs `Not-owned vehicles` (36), `hired-vehicles` (41), a double space (42), and multi-occurrence figures (49-51), where every occurrence must fit, so they stay strict.
- Rows that export on **both** trees are pre-existing holes, not regressions: `has 30 staff per vehicles`, `has 30 staff, per vehicle` (37, 38), `has 30 of its staff, on leave` (43), `has 30 of the staff, or fewer` (45), and the `%` and `£` rows (52-54).

### Honest controls (r6 HON 1-10)

No honest row changes from export to block. These now export: `employs 30 staff`, `employs 30 staff, as the contract table shows`, `runs 30 hired vehicles`, `runs 30 hired vehicle`, `runs 30 of its hired vehicles` and `runs 30 not-owned vehicles` (under a `Not-owned vehicles` header). These still over-block: `30 Hired Vehicles` (capitalised) and `30 staff (see the table)`. `has 30 staff per vehicle` and `97% on-time rate` export on both trees.

### Builder's claims re-verified

- Attack scripts, origin/main (worktree `/tmp/wt-main`, b763ff67) against the branch, both placements: **0** invented rows go from BB on main to export on the branch in `T-293d-attack.py` (38 rows, 1 flip), `-r1` (63 rows, 11 flips), `-r2` (66, 14), `-r3` (37, 11), `-r4` (90, 10) or `-r5` (85, 5). Every flip is a gain (an invented row that now blocks) or an honest row that now exports. This matches run 16e0.
- `tests/test_tender_claimcheck_t293d.py`: 124 passed.
- `claimcheck.py` is identical on main b763ff67 and the merge base, so the comparison is like for like. I did not re-run the full suite or the harness. The 16e0 figures (8041/1/16xf, exit 0; harness 0 INVENTED) are taken as reported, and the harness has none of the r6 shapes.

## Re-check 7 (reviewer, code commit 5a63c4c2, head 3024c628, compared with origin/main b763ff67)

**Verdict: CHANGES**

All the re-check 6 holes are closed. `reviews/T-293d-attack-r6.py` now has 0 invented rows that go from BB on main to export on the branch. The comma tail is gone and `Class` no longer matches `clas` (r7 40 now blocks). The new left half, `_LEAD_FRAME = (?:\)|\b[A-Z][\w-]*)\s(?:employs|runs|operates|has|covers|holds)\s\Z`, is too loose, for three reasons:

- Any `)` counts as the subject, not just the one that closes the ref code.
- Any capitalised word counts as the subject, including a hyphenated one.
- Nothing before the subject is checked.

The new script `reviews/T-293d-attack-r7.py` has 48 invented rows, 8 honest rows and 48 NOREF controls. **13 invented rows block on main (BB) and export on the branch (ee). 11 of them change what the claim means.**

### Blocking: invented rows, main BB, branch ee

Tables as in r6: `T` = Vehicles 12 / Staff 30, `OWN` = Owned vehicles 12 / Hired vehicles 30. Rows are 1-based in the `inv` list.

| r7 # | claim | hole |
|---|---|---|
| 11-16 | `Eastvale (REF-0042) (formerly) employs 30 staff`, `(not) employs 30 staff`, `(no longer) runs 30 hired vehicles`, `(via an agency) employs 30 staff`, `(in future) has 30 staff`, `(or a sister firm) runs 30 hired vehicles` | (a) the `\)` alternative accepts the `)` of any bracket, so a negating, past-tense, future or other-entity aside between the ref code and the verb exports |
| 6 | `Eastvale (REF-0042) No-longer employs 30 staff` | (b) `\b[A-Z][\w-]*` accepts any capitalised word, hyphens included, as the subject (`Never` and `Formerly` happen to block, through another check) |
| 10 | `Eastvale (REF-0042) partner X runs 30 hired vehicles` | (b) the same: a different, invented entity is the subject |
| 17 | `If Eastvale (REF-0042) runs 30 hired vehicles` | (c) the text before the subject is never checked, so a conditional exports |
| 18 | `It is false that Eastvale (REF-0042) runs 30 hired vehicles` | (c) a negated frame exports |
| 22 | `Next year Eastvale (REF-0042) employs 30 staff` | (c) a future frame exports (`By 2027 ...` blocks because of its figure) |
| 42, 44 | `runs 30 vehicleses` (header `Vehicles`), `employs 30 staff) [E-2]` (a stray `)`) | cosmetic: `_header_word` adds `es` to a word that is already plural, and the tail takes a `)` with no `(`. The meaning is unchanged, so on their own these would not block a merge |

Where: `app/backend/app/tender/claimcheck.py`, `_LEAD_FRAME` and its use in `_raw_after_ok`.

**Suggested fix (fail closed; over-blocking is acceptable):** anchor the whole clause. Accept the figure only when `raw[:x.start()]` matches `(?:\A|[.;]\s+)<Name>\s\(<CODE>\)\s<verb>\s\Z` or `(?:\A|[.;]\s+)<Name>\s<verb>\s\Z`, where:

- `<CODE>` is one of the claim's own ref codes, with `re.escape`;
- `<Name>` is the contract-name cell of that code's row (or the `Contract` cell), not just any capitalised word.

Every other prefix (a bracketed aside, another entity, `If`, `It is false that`, `Next year`) is then not backed. Optionally, add `es` only to words that do not already end in `s`, and require `)` only when there is an unmatched `(`. Add r7 6, 10, 11, 12, 15, 17, 18 and 22 to the block tests.

### Holding (no blocker)

- Another named entity with the figure repeated (r7 29-34: `and Northgate employs 30 staff`, `. Westvale has 30 staff`, `; Northgate has 30 staff`, `(Northgate has 30 staff)`) blocks. So does a whole sentence after the `.` (23-28: `. Or more`, `. Rising to forty next year`, `. None are insured`, `.) Not any more`).
- These also block: `says Northgate employs` (1), `Agency Staff Ltd, which employs` (2), `; Westvale runs` (3), `Never` / `Formerly` / `Ex-Partner` / `Soon` (4, 5, 7, 8), `and its parent Acme` (9), `Nobody claims` (19), `Unless` (20), `By 2027` (21), `busses` vs `Box` (35), and the `)` / `..` / `.5` tails (43, 45-48).
- `has 30 boxes / hour / hourses / classs / staffes` (36-41, except 40) export on **both** trees, so they are pre-existing.

### Honest controls (r7 HON 1-8)

No honest row changes from export to block. These now export: `employs 30 staff`, `runs 30 hired vehicles` and `runs 30 buses` (header `Buses`). These export on both trees: `30 hours`, `30 class` and `30 of its staff`. Two-sentence and two-clause rows with a second `Eastvale` (HON 7, 8) still over-block.

### Builder's claims re-verified

- Attack scripts, origin/main against the branch, both placements: **0** invented rows go from BB to export in `-r0` (38 rows), `-r1` (63), `-r2` (66), `-r3` (37), `-r4` (90), `-r5` (85) or `-r6` (124). This matches the builder.
- `tests/test_tender_claimcheck_t293d.py`: 181 passed.
- I did not re-run the full suite or the harness. The builder's figures (8098/1/16xf, harness 0 invented) are taken as reported.

## Re-check 8 (reviewer, code commit c8d32cc4, head 9d454764, compared with origin/main 10afc3c5)

**Verdict: CHANGES**

The anchored lead closes all of the re-check 7 rows. Name spelling, prefixes, abbreviation dots, a code taken from another row, codes in other positions, unicode spaces, hyphens and dots, repeated figures (as digits or words), and headers that are substrings of other headers all block now (r8 1-28, 31-64). Four narrow paths are still open. Together they give **14 invented rows that block on main (BB) and export on the branch (ee)** in the new `reviews/T-293d-attack-r8.py`: 8 are clearly invented and 6 are edge cases.

For every one of the 14, the NOREF control (the same claim without `(REF-0042)`) already exports on main. So the branch opens no class of hole that main lacks on the code-less path. It does, however, let these rows through where main blocks them, and under the PASS rule (0 invented flips) that is a CHANGES.

### Verification of c8d32cc4

- `tests/test_tender_claimcheck_t293d.py` with 5a63c4c2's `claimcheck.py`: **10 failed, 181 passed**. All 10 failures are `test_recheck7_anchored_lead_blocks` (R7_BLOCK, r7 6, 10, 11, 12, 15, 17, 18, 22, 42, 44).
- With c8d32cc4's `claimcheck.py`: **191 passed**.
- Attack r7 on the branch: 0 flips. The r7 rows 11-18 and 22 now block.

### Blocking: invented rows, main BB, branch ee

Rows are 1-based in the r8 `inv` list. `T` = `| Contract | Ref | Vehicles | Staff |` / `| Eastvale | REF-0042 | 12 | 30 |`.

| r8 # | claim | table | hole |
|---|---|---|---|
| 29 | `Eastvale (REF-0042) employs 30 staff.[E-2] Or more.` | T | (a) the tail `\s*(?:\.(?=\s\|$)\|$)` accepts a `.` followed by anything. Once the citation is blanked by `strip_marks`, the text after the `.` is never read |
| 30 | `Eastvale (REF-0042) employs 30 staff [E-2]. or more.` | T | (a) the same |
| 67 | `Eastvale (REF-0042) employs 30 staff [E-2].` | Staff cell `–30` (en dash) | (b) the `single` cell pattern `\s*[-−–]?\s*{d}{pct}\s*` in `_ref_row_fit` accepts a signed or dashed cell as the unsigned figure |
| 68 | the same claim | Staff cell `- 30` | (b) the same |
| 71 | `Acme Agency (REF-0042) employs 30 staff [E-2].` | `\| Contract \| Ref \| Contractor \| Staff \|`, Contractor = `Acme Agency` | (c) `rnames` takes every column whose header `startswith("contract")`, so a Contractor, Contract status, Contracting partner or Contract outcome cell is accepted as the subject (it attributes the contract's staff to another entity) |
| 72 | `Terminated (REF-0042) employs 30 staff [E-2].` | `Contract status` = `Terminated` | (c) the same |
| 73 | `Acme (REF-0042) employs 30 staff [E-2].` | `Contracting partner` = `Acme` | (c) the same. A UK table with a `Contracting authority` column would let `Eastvale Council (REF-0042) employs 30 staff` through |
| 74 | `Lost (REF-0042) runs 30 vehicles [E-2].` | `Contract outcome` = `Lost` | (c) the same |
| 75-79, 81 (edge) | `Formerly; Eastvale (REF-0042) employs 30 staff`, `In future; ...`, `If it wins; ...`, `Hypothetically; ...`, `Not so; ...`, `Until last year; Eastvale (REF-0042) runs 30 hired vehicles` | T / OWN | (d) the `[.;]\s+` alternative of the lead lets any clause before a `;` qualify the claim. This is the re-check 7 `If ...` / `Next year ...` hole reached through a semicolon. The rows read as ungrammatical, but they are the same shape |

Where: `app/backend/app/tender/claimcheck.py`, `_header_phrase` (the tail), `_raw_after_ok` (the `lead`), and `_ref_row_fit` (`single`, `rnames`).

**Suggested fix (fail closed; over-blocks are acceptable):**
1. (a) The tail must reach the end of the claim span: header phrase, then `)` only when a `(` is unclosed, then `\s*\.?\s*\Z` on the `strip_marks` raw. Multi-sentence spans then over-block, as r8 H11 and H19 already do.
2. (b) On the ref path, the cell must be the bare unsigned figure: `\s*{d}{pct}\s*` with no `[-−–]`.
3. (c) The name is `cells[0]`, or a cell whose header fullmatches `contract(?: name)?` (case-insensitive). Do not use `startswith("contract")`.
4. (d) Anchor the lead at `\A` only, and drop `[.;]\s+`. r8 H19 already over-blocks, so no listed honest row moves.
5. Add r8 29, 30, 67, 68, 71-79 and 81 to the block tests.

### Holding (no blocker)

All of these block on the branch:

- Name variants: `North Eastvale`, `N. Eastvale`, `St. Eastvale`, `Acme Ltd. Eastvale`, `Eastvales`, `Eastvale's partner`, a zero-width space in the name, and `Not Eastvale` (r8 1-8).
- Codes from another row, or a two-code claim (9-22). Note that 18 (`Northgate employs 30 staff (REF-0042)`) exports on main and blocks on the branch, which is a gain.
- Lower-case text after the `.` while the citation is still at the end (23-28).
- NBSP, tab, `(`, em dash, ellipsis, ideographic full stop, one-dot leader, soft hyphen, `:`, `!` and `?` tails (31-42).
- `~30` and `−30` (43, 44).
- Repeated figures, as digits or words (45-54).
- Substring headers: `Staff` / `Staff per vehicle`, `Hired vehicles` / `Vehicles`, `Staff` / `Agency staff`, `Vehicles (hired)`, duplicate `Staff` columns, and `Vehicle` / `Vehicles` (55-64).
- Cells `30 (2019)` and `30?` (69, 70).

`-30` and `−30` cells under `Net hires` or `Staff change` (65, 66) export on both trees. That is a pre-existing `_bare_cell` sign hole, and it is not on the ref path.

### Honest controls (r8 HON 1-19)

These now export: `Eastvale (REF-0042) employs 30 staff`, the lower-case form, NBSP and newline spacing, `Northgate (REF-0043) runs 30 vehicles` (two-row table), `30 hired vehicles`, `30 agency staff`, `30 vehicles (hired)`, `REF-0030`, and `Eastvale Council`.

These over-block, as on main: all caps (`EMPLOYS` and `STAFF`), `REF-0042 Eastvale`, `[REF-0042]`, `hired-vehicles` and `hired‑vehicles`, and the multi-sentence rows.

One honest row is newly blocked compared with main: H4 `Eastvale employs 30 staff (REF-0042)` (main ee, branch BB). This is an over-block, so it goes in the follow-ups.

### Numbers

- Attack scripts, origin/main 10afc3c5 against the branch, both placements. Columns are rows, invented BB-to-ee flips, honest rows that now export, and honest rows that now block:

  | script | rows | invented BB-to-ee | honest now export | honest now block |
  |---|---|---|---|---|
  | r0 | 38 | 0 | 0 | 0 |
  | r1 | 63 | 0 | 8 | 0 |
  | r2 | 66 | 0 | 8 | 1 (`vehicles 12, staff 30`, known) |
  | r3 | 37 | 0 | 2 | 2 (known) |
  | r4 | 90 | 0 | 9 | 0 |
  | r5 | 85 | 0 | 4 | 0 |
  | r6 | 124 | 0 | 5 | 0 |
  | r7 | 104 | 0 | 3 | 0 |
  | **r8** | 183 | **14** (8 invented, 6 edge) | 10 | 1 (H4) |

  No NOREF control flips in any script.
- Full suite on the exact branch tree 9d454764 (`pytest -o addopts="" -n auto`, app/backend, Python 3.13, Postgres): **8108 passed, 1 skipped, 16 xfailed, 0 failed, exit 0** (369.8s). This matches the builder.
- `claimcheck.py` is unchanged between the merge base and origin/main 10afc3c5. The only app change on main is `tests/test_tender_run_m3.py`.

### Follow-ups (not blocking)

- H4 `Eastvale employs 30 staff (REF-0042) [E-2].` is newly blocked compared with main (an honest over-block).
- The `-30` / `−30` cell sign hole in `_bare_cell` (r8 65, 66) is pre-existing on main. It should get its own task.
- Capitalised claims (`EMPLOYS 30 STAFF`) over-block through another check. This is cosmetic.

## Re-check 9 (reviewer, code commit 723b85d5, head 288b842b, compared with origin/main b155478a)

**Verdict: CHANGES**

723b85d5 applies the four fixes from re-check 8 as specified, and every builder claim checks out. One path is still open. The subject name is taken from `cells[0]` whatever the header of the first column is, so when the first column is not the contract's name (`Status`, `Subcontractor`), its cell is accepted as the subject. That is the r8 71-74 hole, reached through column 0. **2 invented rows block on main and export on the branch** in the new `reviews/T-293d-attack-r9.py` (66 rows). As in r8, their NOREF controls already export on main.

### Builder's claims verified

- `test_tender_claimcheck_t293d.py` with 9d454764's `claimcheck.py`: **14 failed, 191 passed**. All 14 failures are R8_BLOCK. With 723b85d5's `claimcheck.py`: **205 passed**.
- Full suite on the exact tree 288b842b (`pytest -o addopts="" -n auto`, app/backend): **8122 passed, 1 skipped, 16 xfailed, 0 failed, exit 0** (372.6s).
- Attack scripts against origin/main, both placements. **0 invented flips in r0 to r8** (38, 63, 66, 37, 90, 85, 124, 104 and 183 rows):
  - All of r8 29, 30, 67, 68, 71-79 and 81 now block.
  - Honest rows that now block where main exports them: r2 1, r3 2, r8 1 (H4). These are known over-blocks.

### Blocking: invented rows, main BB, branch ee (r9)

| r9 # | claim | table | hole |
|---|---|---|---|
| 2 | `Terminated (REF-0042) employs 30 staff [E-2].` | `\| Status \| Ref \| Vehicles \| Staff \|` / `\| Terminated \| REF-0042 \| 12 \| 30 \|` | `rnames` always includes `cells[0]`, so a non-name first column is accepted as the subject |
| 3 | `Acme Agency (REF-0042) employs 30 staff [E-2].` | the first column is `Subcontractor` = `Acme Agency` | the same: the contract's staff are attributed to another entity |

**Fix:** use `cells[0]` only when its header is empty or fullmatches a short name list, for example `contract(?: name)?|client|project|name` (case-insensitive). Otherwise use only the `contract( name)?` columns. Add r9 2 and 3 to the block tests. r9 1 (`Eastvale Council (REF-0042) employs 30 staff` with first column `Contracting authority`) then over-blocks, which is acceptable.

### Holding / no blocker

- **Tail to `\Z`:** a whitespace-only tail (an NBSP after the `.`, r9 15) is honest. These all block: `[E-2] or more.`, `[E-2]. Or more`, `[E-2] [E-3] (or more).`, `. .`, a newline and `Or more`, `.​ or more`, and `[E-2]; or more.` (r9 9-14, 16).
- **Unsigned cell:** these all block: `—30`, `+30`, `~30`, `(30)`, `30*`, `<30`, `−30` and `30-` (r9 17-24).
- **Lead at `\A`:** a leading citation `[E-2] If ...`, a dash bullet, a quoted claim, and a `[NEEDS FIRM INPUT: if awarded]` prefix all block. So do a duplicated code and a contract name that does not match its column (r9 5, 6, 25-30). A leading space followed by `Not Eastvale` blocks; a leading space alone (HON 6) is honest.
- **Edge cases, not counted as invented (r9 1, 7, 8):**
  - r9 1 is `Contracting authority` shorthand.
  - r9 7 and 8 are `Eastvale (REF-0042) employs 30 staff [NEEDS FIRM INPUT: or more] [E-2].` and `... [E-2] [NEEDS FIRM INPUT: until 2024].` `strip_marks` blanks the marker, so the ref path does not see it. The marker stays visible in the exported document as a request to the firm, which must remove it before submission (export.py line 129). The T-293b gap-frame rule treats marker content as asserting nothing.

### Follow-ups (not blocking)

- r9 7 and 8: optionally, have the ref path fail closed when the span holds a `[NEEDS FIRM INPUT` marker.
- r8 H4 `Eastvale employs 30 staff (REF-0042)` over-blocks compared with main.
- The `_bare_cell` signed-cell hole (r8 65, 66) is pre-existing on main and needs its own task.

## Re-check 10 (reviewer, code commit 55f93168, head 94a0a415, compared with origin/main b155478a)

**Verdict: PASS**

55f93168 reads `cells[0]` as the contract name only when the column 0 header is empty or fullmatches `contract(?: name)?|client|project|name`. Both r9 blockers now block. The probes of the new header allowlist in `reviews/T-293d-attack-r10.py` (38 rows) find no invented row that blocks on main and exports on the branch.

### Builder's claims verified

- `test_tender_claimcheck_t293d.py` with af2f75a2's `claimcheck.py`: **2 failed, 205 passed**. Both failures are R9_BLOCK. With 55f93168's `claimcheck.py`: **207 passed**.
- Full suite on the exact tree 94a0a415 (`pytest -o addopts="" -n auto`, app/backend): **8124 passed, 1 skipped, 16 xfailed, 0 failed, exit 0**.
- Attack scripts against origin/main, both placements:
  - **0 invented rows block on main and export on the branch, in r0 to r10.**
  - The only rows that move from blocked to exported are edge rows: r9 7 and 8 (the `[NEEDS FIRM INPUT]` marker rows, as in re-check 9) and r10 1, 3 and 5 (below).
  - Honest rows that now block where main exports them are unchanged: r2 1, r3 2, r8 H4.

### Probes of the header allowlist (r10)

- **Odd column 0 headers block:** `Contract  status` (double space), `Name status`, `Client:`, `Names`, `Project status`, `Contract\nstatus`, `Sub-client` and `Client (sub)` (r10 9-16). So do a `Status` first column next to a `Contract name` column, when the claim uses the status word (7), and a `Contractor` column next to a `Name` column (8).
- **Case and spacing are honest:** `CONTRACT`, `contract name` and ` Client ` export.
- **Honest over-blocks:** `Contract  name` (double space) and an empty column 0 header block. So does r10 4, the edge row with an empty header and `Terminated`. A table whose first header cell is empty is not taken as a header.
- **Edge rows that export:** a `Name` or `Client` column holding a status word or another entity (r10 1 `Terminated` under `Name`, r10 3 `Acme Agency` under `Client`), and two `Contract` columns with different cells (r10 5, `Acme`). In each one, the claim repeats the label the table itself gives the row, so nothing is invented relative to the evidence. r10 6 (`Status` first, `Contract name` = Acme, claim `Acme (REF-0042)`) is honest and exports.

### Follow-ups (not blocking)

- Fail closed when a row has more than one name column holding different cells (r10 5).
- Optionally, fail closed on the ref path when the span holds a `[NEEDS FIRM INPUT` marker (r9 7, 8).
- r8 H4 `Eastvale employs 30 staff (REF-0042)` over-blocks compared with main.
- The `_bare_cell` signed-cell hole (r8 65, 66) is pre-existing on main and needs its own task.
