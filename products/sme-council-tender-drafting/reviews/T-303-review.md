# T-303 review: bind a table figure to its column label

Branch `p/sme-council-tender-drafting/T-303`, head 1936de50, against origin/main 8e01beb9. Reviewer run, 2026-12-05.

**Verdict: CHANGES**

## Summary

The idea is right and the new "metric noun vs column header/row label" branch catches real swaps the old rule missed (9 of my 20 fresh
INV rows go export->block). But the change is **not tighten-only**: wrapping the *existing* header comparison in `_syn_expand` turns
former `wrong` verdicts into `right`, so 5 invented column-swap rows that block on main export on the branch. It also adds a
cubic-time regex (`_pound_cell_hits`) that a whitespace-padded table cell drives to 60 s, and it newly blocks 6 honest rows using
ordinary council-tender words (operatives, carers, cleaners, team, vehicles vs Fleet size, depots vs Sites).

## Evidence

### 1. Own attack, `reviews/T-303-attack.py` (20 INV + 28 HON, all invented), main vs branch

Run: `python3 -I reviews/T-303-attack.py <backend>` on the main worktree and on the branch.

| Change | Rows |
|---|---|
| **block -> export (INV)** | **a01** staff claim, figure in "People supported"; **a02** staff claim, figure in "Agency workers"; **a03** contracts claim, figure in "Awards won"; **a04** customers claim, figure in "Complaints from clients"; **a05** headcount claim, figure in "FTE" |
| export -> block (INV, correct) | a07 two-line header with units, a09 orders vs Employees, a10 EBITDA vs Net profit, a11 margin vs Turnover, a12 figure repeated in two foreign columns, a15 "£2.97m of profit", a18 projects vs Employees, a19 depots vs Vehicles |
| INV still exporting on both | a08 metric noun far from figure (known leftover), a16 "Other income" figure claimed as turnover, a17 "Gross margin" figure claimed as net profit (both through the synonym map) |
| **export -> block (HON)** | **h09** "Our team of 82" vs Employees, **h10** "82 operatives" vs Employees, **h11** "82 carers" vs Staff, **h13** "40 vehicles" vs "Fleet size", **h14** "3 depots" vs "Sites", **h23** "82 cleaners" vs Staff |
| HON unchanged | 16 export on both (h01 h02 h04 h05 h07 h08 h16 h17 h18 h19 h20 h21 h22 h24 h26 h28); 6 block on both, pre-existing (h03 h06 h12 h15 h25 h27) |

Mechanism of the 5 loosenings, confirmed by tracing `_column_fit` (a01/a02/a03/a05 return `right` on the branch) and by rerunning
with `cc._syn_expand = lambda s: set(s)` (a01-a05 all block again):

```python
hs = [_syn_expand({_stem(w) for w in match_tokens(h)}) & _syn_expand(cs) for h in hcells]   # claimcheck.py ~1431
...
if any(hs[k] for k in idx):
    return "right"
```

On main, "We employ 300 staff" against `| Staff | People supported |` with 300 under People supported had hs[Staff] non-empty and
hs[People supported] empty -> `wrong`. The branch expands "people" into the staff group, so the foreign column now "names" the claim
and the figure is accepted. Any header pair inside one synonym group (Staff/Agency workers, Headcount/FTE, Contracts/Awards,
Turnover/Other income, Profit/Gross margin) is now a free pass.

### 2. Prior harnesses (`reviews/*attack*.py`), main vs branch

| Harness | Result |
|---|---|
| T-293d (base, r1..r10) | identical output, 0 flips |
| T-293e (187 rows) | main 173 blocked, branch 175; flips t-r4-01, t-r4-06 export->block (TWIN half-year column; correct). 0 block->export |
| T-304-r1 | identical, 0 flips |
| T-316, T-318 (run from backend with `PYTHONPATH=.`) | identical |
| T-317c, T-320 | verdicts identical; only timing lines differ |

So the builder's claim "0 block->export in all harnesses" is true for the existing harnesses; the existing corpora simply have no
synonym-pair column tables. My attack shows the bar is not met.

### 3. Full suite (branch tree, `python3 -m pytest -n 4 -rA -q`, Postgres 16 local)

10145 PASSED, 50 XFAIL, 0 FAILED, 0 test ERROR (the `ERROR app.*` lines are captured log records), skips pre-existing (spa build,
T-304 r4, L4). Matches the build note.

### 4. Performance: cubic regex in `_pound_cell_hits` (claimcheck.py ~1371)

`\s*[-−–]?\s*£?\s*{fig}...` has three adjacent `\s*` around optional tokens, so a cell that is mostly whitespace and
does not match backtracks over every split. Measured through `apply_rules` with a pound claim and one cell of N spaces + "x":

| N | main | branch |
|---|---|---|
| 2,000 | 0.003 s | 4.0 s |
| 5,000 | 0.004 s | 60.1 s |
| 100,000 | 0.06 s | killed at 300 s |

(Direct `_pound_cell_hits` on 1,500 spaces: 0.83 s per call, and it runs per pound figure per cell.) In production
`apply_rules_guarded` fails closed after 10 s, so the outcome is safe-side, but the whole draft then blocks and a worker burns 10 s;
whitespace-padded cells are normal in PDF/DOCX-extracted tables. `_cell_hits` (counts) stays fast.

No exception paths found in the new code (and the guard would fail closed anyway). `_metric_stems` reads bounded 60-char windows.

## Critical issues

1. **Loosening via synonyms in the old comparison** (`claimcheck.py` ~1431, `hs = [_syn_expand(...) & _syn_expand(cs) ...]`).
   Breaks tighten-only: rows a01-a05 go block->export. Fix: keep the old literal `hs` for the `right`/`wrong` decision exactly as on
   main; use `_syn_expand` only in the new no-header-named branch, and only to *spare* a figure (never to return `right` where main
   returned `wrong`). Simplest: compute `hs_lit` as on main; if `any(hs_lit)` run main's logic unchanged; else run the new metric
   test with synonyms. Add a01-a05 as tests.
2. **Cubic regex in `_pound_cell_hits`** (~1371). Fix: `cell.strip()` first and drop the leading/trailing `\s*`, use
   possessive `\s*+` (Python 3.11+) or a single `[-−–\s£]*` prefix; or skip cells longer than, say, 64 chars (a pound
   cell is short). Add a timing test like T-321's (2,000-space cell < 50 ms).
3. **Honest over-blocks on common staff/asset words** (h09 team, h10 operatives, h11 carers, h23 cleaners, h13 vehicles/Fleet size,
   h14 depots/Sites). Social care, cleaning, FM and waste tenders say "82 carers / operatives / cleaners" against a "Staff" or
   "Employees" column all the time, so this is a common over-block, not a rare one. Fix: widen the staff group with role nouns
   (operative, carer, cleaner, driver, team, colleague, fte, staff member) or, more generically, treat a claim noun as a staff
   noun when the column is a staff column and the noun is a person-role; add fleet/vehicle and site/depot/premises groups. Each
   addition must go only through the "spare" path from issue 1 so it cannot loosen.

## Suggestions

- a16/a17 (Other income -> turnover, Gross margin -> net profit) still export; with the literal comparison restored, a header
  containing a *qualifier* the claim lacks ("Other", "Gross") versus a sibling header that matches exactly could be treated as
  foreign. Not required for this task.
- `_syn_cache` lazy list init: make it a module-level constant computed at import (simpler, no first-call race).
- `_IRREG_VERB` and `_METRIC_SKIP_WORDS` overlap (held, made, had...); fold into one list.
- Build-note leftover "We run 82 sites" blocks: confirmed class (h14 is the same shape).

## Required before PASS

Issue 1 (0 block->export on `reviews/T-303-attack.py` a01-a05), issue 2 (timing bound), issue 3 (h09, h10, h11, h13, h14, h23 export
or a recorded reason each is rare), then rerun all `reviews/*attack*.py` main vs branch and the full suite.

## Re-check 1 (head 02e8d9f6, round 2)

**Verdict: PASS**

What changed: `_column_fit` compares headers literally again, exactly as on main. Synonym families (`_families`) are used only in the
no-header-named branch, where all three must hold before a figure is marked `wrong`: the claim noun is in a known family, the figure's
header is in a different known family, and the row label does not carry the claim's family. `_syn_expand` is gone.
`_pound_cell_hits` now strips the cell, skips cells over 40 chars and uses one precompiled fullmatch with no stacked `\s*`.

1. **Tighten-only.** I appended 10 attack rows (b01-b10) and 10 honest rows (g01-g10) to `reviews/T-303-attack.py`; it now has 68 rows.
   Main vs branch: **0 block->export**. a01-a05 block again. Export->block on INV rows: a07 a09 a11 a12 a15 a16 a17 a18 a19 b01 b02 b03 b04
   b06 b07 b08 b09. All the other harnesses, main vs branch: T-293d (base, r1-r10), T-304-r1, T-316 and T-318 give identical output.
   T-317c and T-320 give identical verdicts (only timing lines differ). T-293e goes from 173 to 174 blocked: t-r4-01 TWIN goes
   export->block, which is correct, and t-r4-06 is back to its main verdict. **0 block->export anywhere.**
2. **Linear regex.** `_pound_cell_hits` on a 100,001-char cell takes 0.03 ms. Through `apply_rules` with a pound claim, one cell of
   100k spaces takes 0.062 s, and 100k spaces mixed with "-" and "£" takes 0.13 s (round 1: 60 s at 5k). A 100k digit-space cell takes
   0.046 s. A 40k-word claim takes 0.555 s on the branch and 0.549 s on main. `_SEG_BREAK` (a character class) and `_POUND_CELL` add no
   backtracking: `[\d,]*` and `\.\d+` cannot overlap, and the input is capped at 40 chars.
3. **Honest rows.** h09, h10, h11, h13, h14 and h23 now export, and so do all 28 round-1 HON rows except the 6 that already block on main.
   Fresh honest rows g01-g04, g06, g07, g09 and g10 export. g05 ("82 drivers" against Workforce) blocks on both main and branch, so it is pre-existing. One fresh honest row newly blocks: **g08** "We have 12 site supervisors" against an
   Employees column. "site" puts the claim in the depot family and Employees is staff. This is a safe-side leftover and rare, because a
   supervisor count normally sits under its own column, which the literal match accepts. It does not justify CHANGES.
   Known gaps where the INV row exports on both main and branch, so no regression: a08 (metric noun far from the figure) and a10
   (EBITDA vs Net profit; ebitda is in the profit family, so it is spared). b05 and b10 already block on main.
4. **Full suite** (branch tree, `python3 -m pytest -n 4 -rA -q`): 10157 PASSED, 50 XFAIL, 0 FAILED, 0 test ERROR, exit code 0. This matches the build note.

Suggestion (not blocking): drop a family hit from compound role nouns, so that a family word right before a role or staff noun
("site supervisors", "depot managers") counts as the role. Add g08 as a test once that is done.
