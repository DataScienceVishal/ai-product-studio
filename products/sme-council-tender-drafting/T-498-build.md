# T-498 build: a line-ending pound sign does not bind to the next cell (T-497 review O-1, O-2, O-4)

Branch `p/sme-council-tender-drafting/T-498`, from origin/main. Code: `app/backend/app/tender/claimcheck.py`. Tests: `app/backend/tests/test_tender_claimcheck_t498.py` (new).

## What changed
- O-2: new `_pmark` / `_PMARK_RE`. A `£` (plus horizontal space) followed by a line break and then a cell that is a year (19xx/20xx), or a number (optionally with a read scale) followed by another number, a `£`, or a count noun (staff, sites, hours, ...), has its break run replaced by U+0001, so the figure reads bare and a pound claim fails closed. Scale words and prose after the figure keep the T-497 reading (`£\n5m`, `£\n5 million`, `£\n5,000 per year` still export).
- Only the figure rule is affected: `figures_supported` is called with `_pmarked(...)` text (quote, evidence, passages, kept). The quote-in-passage check, names, purpose rules etc. read the original text. The mark is one char per break run, so flat and kept texts keep the same length and the kept/flat relation holds. A flat model quote takes the marks of the passage text it sits in (by position); a quote with line breaks is marked directly. In production only `kept` has the breaks, so the marks come from `kept`.
- O-1: tests in production shape (`passages={1: flat_passage(q)}, kept={1: q}`) for the T-497 newline forms, honest wrapped forms, and the draft-side row (claim `£ \n 5 bln` vs evidence `£5` blocks).
- O-4: the `_NUM` comment moved above the regex and shortened.

## Tests
- t498 (new, 40 rows: 3 O-2 pairs x prod/raw, 7 honest forms x prod/raw, 5 + 3 O-1 rows, draft-side 2, length/idempotence 1) plus t497 and t496: 157 passed.
- FULL `pytest -o addopts="" -q -p no:randomly -n 8 tests` from app/backend on the exact branch tree (before this note was added): **16154 passed, 73 skipped, 55 xfailed, 0 failed** (376 s). Main was 15,963 (T-496 note); the difference is T-497/T-498 rows.

## Grid (main = origin/main vs branch, apply_rules, raw and prod shape, E = exported)
- Grid A: 13,818 cases (4 leads x 7 claim figures x 7 evidence figures x 5 spacing forms x 7 tails x raw/prod, plus 7 tables x 7 claims x 2 shapes): main 2,532 export, branch 2,532, 0 changed.
- Grid B (identical-text pairs, claim `£5` etc. vs the same text with the sign attached, spaced, or wrapped, with 10 tails, 3 leads, raw/prod): 2,100 pairs; main exports 2,100, branch 1,722. All 378 changes are wrapped-sign forms (`£\n`, `£ \n `, `£\r\n`) with a tail that is a year, a second cell (`6m`) or a count noun (`5 staff`): the intended fail-closed shape. Attached `£5,000`, `£ 5m` on one line, `Turnover: £5m`, and wrapped forms followed by prose (`per year`, `in total`, `of turnover`, `in 2025`) are unchanged.
- Must-block pairs (from the task) all block in raw and prod shape.

## Decisions
- Did not change `flat_passage` (the model's view and the kept/flat check depend on it); marking happens only for the figure rule.
- First version unbound a wrapped sign before ANY following word; the grid showed 1,080 honest-prose changes, so it was narrowed to year / number / pound / count noun.

## Risky for the reviewer
- The count-noun list (`_PCOUNT`) is finite: `£\n5 <other noun>` still binds (same as main). A column-header `£` followed by a first cell like `5m` alone on its line, or `5m` then a word not in the list, still binds.
- `£2024` wrapped is always read as a year, never a pound figure (fail closed).
- U+0001 appears only in the text handed to `figures_supported`; check nothing downstream prints it (it is not stored).
- Draft-side wrapped sign is not unbound (T-497 behaviour kept; it already blocks against `£5`).

## Re-check 1 fixes (reviewer d5520086)
- C-1: `_pmark_quote` (new helper, type-hinted). A flat quote is located by exact position in the flat passage and takes that text's marks. A quote that is NOT an exact piece of a passage (case, double spaces, trailing full stop, ...) fails closed: `_pmark_flat` unbinds every `£ <cell>` shape in it (only when some passage carried a mark). A quote with line breaks is marked directly. Rows: 7 quote variants vs a header-pound table, 3 vs a year table, honest variants still export when no passage is marked.
- S-1: `|` counts as a cell separator (`Fee £\n5 | 6`, `5|6`, `5 | £6` block, raw and prod).
- S-2: the quote is now sliced from the FLAT marked text (flat passage and flat marked text have equal length); the raw-shape slicing bug is gone.
- S-3: with a duplicate quote, a marked occurrence wins.
- S-4: rows for tab, NBSP, three blank lines, U+2028, CRLF, two-row year table, pipe rows.
- S-5: helper split out, comment wrapped.
- Tests: t496+t497+t498 = 192 passed (t498 65). FULL suite on the exact tree: **16189 passed, 73 skipped, 55 xfailed, 0 failed** (401 s).
- Grid re-measure: grid A 13,818 cases, main 2,532 exports, branch 2,532, 0 changed. Grid B 2,100 identical-text pairs: main 2,100, branch 1,722 (378 changes), delta vs first version 0. The pipe rule and the quote fallback add no honest-cost in these grids (the grids use exact quotes and have no `|` rows).
- Left undone: count-noun list is still finite; the quote fallback over-unbinds a one-line `£ 5m 6m` quote when another passage in the same check holds a marked sign (fail closed, rare).

## Re-check 2 fixes (reviewer 2b92e4d8)
- C-2: `_PMARK_FLAT_RE` separator is now `[ \t ]*` (zero or more), so a loose quote that writes `£5m` where the passage has `£\n5m` is unbound. The 4 reviewer rows (`Turnover £5m 6m`, `turnover £5m 6m;`, `turnover £2024 5m 2025 6m`, `fee £5 | 6`) block in production shape. Honest loose quotes of an attached-£ passage (`£5m across all contracts`, `turnover £5m across all contracts.`) still export: the fallback only runs when some cited passage carries a mark.
- S-6: the `or startswith` row is its own test (`£\n5m` then a new line is a wrapped sign; it exports in both shapes).
- Counts: t496-t498 198 passed; FULL suite 16195 passed, 73 skipped, 55 xfailed, 0 failed.
- A row `Turnover: £5m` as quote was dropped from the honest test: that quote is blocked by the existing "quote too short" rule, not by this change.
